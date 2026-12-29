#!/usr/bin/env python3
"""Estrazione locale del testo da TXT, DOCX, ODT, PDF e immagini.

- DOCX/ODT: solo zip + XML interno (nessuna libreria esterna).
- PDF con testo incorporato: usa `pdftotext` (Poppler) se disponibile, altrimenti un
  lettore PDF nativo minimale (solo stdlib: zlib + parser dei flussi di contenuto).
- PDF scansionati e immagini: renderizza/prepara le pagine in locale e usa
  Tesseract OCR. Nessuna chiamata di rete.
- Le pagine di un PDF scansionato vengono OCR-izzate in parallelo (fino a 4
  processi), mantenendo l'ordine delle pagine.
- I file temporanei delle pagine vengono creati in una cartella temporanea
  e cancellati al termine. L'originale non viene modificato ne' copiato
  nella cartella di uscita.
"""

from __future__ import annotations

import contextlib
import csv
import functools
import io
import os
import re
import shutil
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
import zipfile
import zlib
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import dataclass, field
from pathlib import Path

from comuni import leggi_bytes_limitato, leggi_testo_limitato

ESTENSIONI_IMMAGINE = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp", ".bmp"}
ESTENSIONI_DOCUMENTO = {".docx", ".odt"}
SOGLIA_CONFIDENZA_BASSA = 70
MAX_OCR_PARALLELI = 4
MAX_PAGINE_PDF = 100  # limite di sicurezza: evita di renderizzare PDF enormi
TIMEOUT_COMANDO = 300  # secondi per pagina/comando: evita blocchi se un tool si impianta
MAX_TESTO_FILE = 20_000_000  # 20 MB per i .txt: limite di sicurezza su file enormi
MAX_PIXEL_IMMAGINE = 80_000_000  # limite di sicurezza contro immagini enormi (bomba di decompressione)
_percorsi_aggiunti = False


@dataclass
class RisultatoEstrazione:
    testo: str
    tipo: str
    pagine: int = 1
    ocr_usato: bool = False
    confidenza_media: float | None = None
    avvisi: list[str] = field(default_factory=list)


@functools.cache
def _ha(programma: str) -> bool:
    """Presenza di un eseguibile nel PATH (calcolata una sola volta per sessione)."""
    return bool(shutil.which(programma))


def aggiungi_percorsi_comuni():
    """Aggiunge al PATH i percorsi tipici di Tesseract/Poppler su Windows, se esistono.

    Serve quando il programma viene avviato senza avvia_gui.bat (es. direttamente con
    python gui_lotto.py) e gli strumenti non sono configurati a livello di sistema.
    """
    global _percorsi_aggiunti
    if _percorsi_aggiunti or os.name != "nt":
        return
    _percorsi_aggiunti = True
    candidati = [
        Path(os.environ.get("PROGRAMFILES") or r"C:\Program Files") / "Tesseract-OCR",
        Path(os.environ.get("PROGRAMFILES(X86)") or r"C:\Program Files (x86)") / "Tesseract-OCR",
        Path(os.environ.get("LOCALAPPDATA") or str(Path.home())) / "Programs" / "Tesseract-OCR",
    ]
    for base in (Path(os.environ.get("PROGRAMFILES") or r"C:\Program Files"),
                 Path(r"C:\tools"),
                 Path(os.environ.get("USERPROFILE") or str(Path.home())) / "scoop" / "apps"):
        with contextlib.suppress(OSError):
            candidati.extend(cartella / "Library" / "bin" for cartella in base.glob("poppler*"))
    voci_path = {os.path.normcase(str(Path(voce.strip().strip('"'))))
                 for voce in os.environ.get("PATH", "").split(os.pathsep) if voce.strip()}
    aggiunti = False
    for cartella in candidati:
        chiave = os.path.normcase(str(cartella))
        if cartella.is_dir() and chiave not in voci_path:
            os.environ["PATH"] = str(cartella) + os.pathsep + os.environ.get("PATH", "")
            voci_path.add(chiave)
            aggiunti = True
    if aggiunti:
        _ha.cache_clear()
        _lingua_ocr.cache_clear()


def ricontrolla_strumenti():
    """Rilegge PATH e cache: F5 riconosce un OCR o Poppler installato dopo l'avvio."""
    global _percorsi_aggiunti
    _percorsi_aggiunti = False
    _ha.cache_clear()
    _lingua_ocr.cache_clear()
    aggiungi_percorsi_comuni()


def strumenti_disponibili() -> dict[str, bool]:
    """Stato di OCR e PDF, usato dalla GUI per mostrare gli indicatori.

    La lettura dei PDF con testo incorporato funziona sempre (lettore nativo);
    "pdf" indica la disponibilita' di pdftoppm per OCR-izzare i PDF scansionati.
    """
    aggiungi_percorsi_comuni()
    return {
        "ocr": _ha("tesseract"),
        "pdf": _ha("pdftoppm"),
    }


def versioni_strumenti() -> dict[str, str]:
    """Versioni leggibili di Tesseract e Poppler per la diagnostica (chiave assente se manca)."""
    aggiungi_percorsi_comuni()
    versioni = {}
    if _ha("tesseract"):
        try:
            versioni["tesseract"] = _esegui(["tesseract", "--version"]).stdout.splitlines()[0].strip()
        except (OSError, RuntimeError, IndexError):
            versioni["tesseract"] = "presente"
    if _ha("pdftotext"):
        try:
            risultato = _esegui(["pdftotext", "-v"])
            testo = (risultato.stdout + risultato.stderr).strip()
            versioni["pdftotext"] = testo.splitlines()[0].strip() if testo else "presente"
        except (OSError, RuntimeError, IndexError):
            versioni["pdftotext"] = "presente"
    return versioni


def _controlla_annulla(annulla):
    """Solleva RuntimeError se il docente ha richiesto l'annullamento."""
    if annulla is not None and annulla():
        raise RuntimeError("Operazione annullata dal docente.")


def _esegui(comando: list[str], annulla=None) -> subprocess.CompletedProcess:
    """Esegue un programma locale e decodifica l'output come UTF-8.

    Tesseract e Poppler scrivono UTF-8: con `text=True` Python userebbe la
    codifica locale di Windows (cp1252) e gli accenti diventerebbero errati.
    Se `annulla` e' fornito, il processo viene terminato rapidamente quando richiesto.
    """
    _controlla_annulla(annulla)
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    if annulla is None:
        try:
            risultato = subprocess.run(comando, check=True, capture_output=True,
                                       stdin=subprocess.DEVNULL, timeout=TIMEOUT_COMANDO,
                                       creationflags=creationflags)
        except subprocess.TimeoutExpired as errore:
            raise RuntimeError(
                f"{comando[0]} non ha risposto entro {TIMEOUT_COMANDO} secondi: "
                "prova ad aumentare il contrasto/ridurre le pagine o riavvia il programma.") from errore
        except subprocess.CalledProcessError as errore:
            dettaglio = (errore.stderr or b"").decode("utf-8", errors="replace").strip().splitlines()
            messaggio = dettaglio[-1] if dettaglio else f"codice di uscita {errore.returncode}"
            raise RuntimeError(f"{comando[0]} ha segnalato un errore: {messaggio}") from errore
        risultato.stdout = risultato.stdout.decode("utf-8", errors="replace")
        risultato.stderr = risultato.stderr.decode("utf-8", errors="replace")
        return risultato

    proc = subprocess.Popen(
        comando, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        creationflags=creationflags)
    scadenza = time.monotonic() + TIMEOUT_COMANDO
    stdout_bytes = stderr_bytes = b""
    try:
        while True:
            _controlla_annulla(annulla)
            rimanente = scadenza - time.monotonic()
            if rimanente <= 0:
                proc.kill()
                proc.communicate()
                raise RuntimeError(
                    f"{comando[0]} non ha risposto entro {TIMEOUT_COMANDO} secondi: "
                    "prova ad aumentare il contrasto/ridurre le pagine o riavvia il programma.")
            try:
                stdout_bytes, stderr_bytes = proc.communicate(timeout=min(0.1, rimanente))
                break
            except subprocess.TimeoutExpired:
                continue
    except RuntimeError:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=1.0)
            except subprocess.TimeoutExpired:
                proc.kill()
            with contextlib.suppress(OSError, ValueError):
                proc.communicate(timeout=1.0)
        raise
    if proc.returncode != 0:
        dettaglio = stderr_bytes.decode("utf-8", errors="replace").strip().splitlines()
        messaggio = dettaglio[-1] if dettaglio else f"codice di uscita {proc.returncode}"
        raise RuntimeError(f"{comando[0]} ha segnalato un errore: {messaggio}")
    return subprocess.CompletedProcess(
        comando, proc.returncode,
        stdout_bytes.decode("utf-8", errors="replace"),
        stderr_bytes.decode("utf-8", errors="replace"))


@functools.cache
def _lingua_ocr() -> str:
    """Preferisce italiano+inglese; ripiega sulle lingue installate."""
    try:
        out = _esegui(["tesseract", "--list-langs"]).stdout
    except (OSError, RuntimeError):
        return "ita+eng"
    lingue = {r.strip() for r in out.splitlines()[1:] if r.strip()}
    if {"ita", "eng"} <= lingue:
        return "ita+eng"
    if "ita" in lingue:
        return "ita"
    return "eng"


def _avviso_confidenza(confidenza: float | None) -> list[str]:
    if confidenza is not None and confidenza < SOGLIA_CONFIDENZA_BASSA:
        return [f"Confidenza OCR media bassa ({confidenza:.0f}%): ricontrolla la trascrizione parola per parola."]
    return []


def _prepara_immagine(sorgente: Path, destinazione: Path) -> Path:
    """Scala di grigi, ingrandimento se piccola, contrasto. Solo locale.

    Ritorna il file da passare a Tesseract: l'originale se Pillow manca
    (nessuna copia inutile), altrimenti l'immagine preparata.
    """
    try:
        from PIL import Image, ImageEnhance, ImageOps
    except ImportError:
        return sorgente
    try:
        with Image.open(sorgente) as img:
            if img.width * img.height > MAX_PIXEL_IMMAGINE:
                raise RuntimeError(
                    f"Immagine troppo grande ({img.width}x{img.height} pixel, "
                    f"limite {MAX_PIXEL_IMMAGINE}): ridimensionala e riprova.")
            img = ImageOps.exif_transpose(img).convert("L")
            # Tesseract lavora meglio intorno ai 300 dpi: ingrandisci le immagini piccole.
            if max(img.size) < 2000:
                fattore = 2000 / max(img.size)
                img = img.resize((round(img.width * fattore), round(img.height * fattore)))
            img = ImageOps.autocontrast(img)
            img = ImageEnhance.Sharpness(img).enhance(1.5)
            # Salva senza EXIF/metadati dell'originale.
            img.save(destinazione, format="PNG")
            return destinazione
    except RuntimeError:
        raise
    except Image.DecompressionBombError as errore:
        raise RuntimeError(f"Immagine troppo grande ({sorgente.name}): {errore}") from errore
    except (OSError, ValueError) as errore:
        raise RuntimeError(f"Immagine non leggibile ({sorgente.name}): {errore}") from errore


def _ocr_immagine(percorso: Path, lingua: str, annulla=None) -> tuple[str, float | None]:
    _controlla_annulla(annulla)
    if not _ha("tesseract"):
        raise RuntimeError(
            "Tesseract OCR non trovato. Installalo in locale "
            "(Linux: tesseract-ocr e tesseract-ocr-ita; macOS: brew install tesseract tesseract-lang; "
            "Windows: installer UB Mannheim) e riprova."
        )
    with tempfile.TemporaryDirectory(prefix="ocr-prova-") as tmp:
        preparata = _prepara_immagine(percorso, Path(tmp) / "pagina.png")
        # TSV per ricavare testo e confidenza media per parola.
        out = _esegui(["tesseract", str(preparata), "stdout", "-l", lingua, "--psm", "6",
                       "--dpi", "300", "tsv"], annulla=annulla).stdout
    if len(out.encode("utf-8", errors="ignore")) > MAX_TESTO_FILE:
        raise RuntimeError(f"Testo OCR troppo grande (limite {MAX_TESTO_FILE} byte): {percorso.name}")
    righe: dict[tuple[str, str, str, str], list[str]] = {}
    confidenze: list[float] = []
    lettore = csv.DictReader(io.StringIO(out, newline=""), delimiter="\t", quoting=csv.QUOTE_NONE)
    for riga in lettore:
        parola = (riga.get("text") or "").strip()
        if not parola:
            continue
        chiave_pagina = riga.get("page_num") or ""
        chiave = (chiave_pagina, riga.get("block_num") or "",
                  riga.get("par_num") or "", riga.get("line_num") or "")
        righe.setdefault(chiave, []).append(parola)
        try:
            conf = float(riga.get("conf") or -1)
        except (TypeError, ValueError):
            conf = -1
        if 0 <= conf <= 100:
            confidenze.append(conf)
    testo = "\n".join(" ".join(parole) for parole in righe.values())
    media = sum(confidenze) / len(confidenze) if confidenze else None
    return testo, media


MAX_XML_DOCUMENTO = 20_000_000  # 20 MB: limite di sicurezza per gli XML interni di docx/odt


def _leggi_xml(archivio: zipfile.ZipFile, nome: str, etichetta: str) -> bytes:
    """Legge un XML interno dello zip con un limite di dimensione (difesa da archivi anomali)."""
    try:
        info = archivio.getinfo(nome)
    except KeyError as errore:
        raise RuntimeError(f"{etichetta}: manca {nome} nell'archivio") from errore
    if info.file_size > MAX_XML_DOCUMENTO:
        raise RuntimeError(
            f"{etichetta}: {nome} troppo grande ({info.file_size} byte, limite {MAX_XML_DOCUMENTO})")
    # Lettura limitata: anche se l'intestazione zip mente sulla dimensione, non si
    # decomprime oltre il limite (difesa da archivi bomba).
    with archivio.open(nome) as file:
        contenuto = file.read(MAX_XML_DOCUMENTO + 1)
    if len(contenuto) > MAX_XML_DOCUMENTO:
        raise RuntimeError(
            f"{etichetta}: {nome} troppo grande (limite {MAX_XML_DOCUMENTO})")
    # Controllo su tutto il contenuto: un DTD o un'entita' potrebbero comparire
    # dopo un lungo commento iniziale, oltre i primi 64 KB. La scansione in byte
    # senza NUL copre UTF-8 e UTF-16 (con o senza BOM) prima di passare a Expat.
    contenuto_scansione = contenuto.replace(b"\x00", b"").lower()
    if b"<!doctype" in contenuto_scansione or b"<!entity" in contenuto_scansione:
        raise RuntimeError(f"{etichetta}: {nome} contiene DTD o entita' non ammessi")
    return contenuto


def _testo_docx(percorso: Path) -> str:
    """Testo di un documento Word .docx (solo zip + XML, senza librerie esterne)."""
    try:
        with zipfile.ZipFile(percorso) as archivio:
            contenuto = _leggi_xml(archivio, "word/document.xml", f"DOCX {percorso.name}")
        radice = ET.fromstring(contenuto)
    except (zipfile.BadZipFile, ET.ParseError, OSError) as errore:
        raise RuntimeError(f"DOCX non leggibile ({percorso.name}): {errore}") from errore
    spazio = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    righe = []
    for paragrafo in radice.iter(f"{spazio}p"):
        pezzi = []
        for nodo in paragrafo.iter():
            locale = nodo.tag.rsplit("}", 1)[-1]
            if locale == "t":
                pezzi.append(nodo.text or "")
            elif locale == "tab":
                pezzi.append("\t")
            elif locale in ("br", "cr"):
                pezzi.append("\n")
        righe.append("".join(pezzi))
    return "\n".join(righe).strip()


def _testo_odt(percorso: Path) -> str:
    """Testo di un documento OpenDocument .odt (solo zip + XML)."""
    try:
        with zipfile.ZipFile(percorso) as archivio:
            contenuto = _leggi_xml(archivio, "content.xml", f"ODT {percorso.name}")
        radice = ET.fromstring(contenuto)
    except (zipfile.BadZipFile, ET.ParseError, OSError) as errore:
        raise RuntimeError(f"ODT non leggibile ({percorso.name}): {errore}") from errore
    righe = []
    for nodo in radice.iter():
        locale = nodo.tag.rsplit("}", 1)[-1]
        if locale in ("p", "h"):
            righe.append("".join(nodo.itertext()))
    return "\n".join(righe).strip()


_RE_PDF_STREAM = re.compile(rb"(?<!end)stream\r?\n")
_RE_PDF_OGGETTO = re.compile(rb"\d+\s+\d+\s+obj\b")
_SPAZI_PDF = b" \t\r\n\f\x00"
_DELIMITATORI_PDF = b"()<>[]{}/%"


def _pdf_letterale(corpo, inizio):
    """Legge una stringa letterale PDF (...) gestendo escape e parentesi annidate."""
    pezzi = []
    profondita = 1
    i = inizio
    while i < len(corpo):
        carattere = corpo[i:i + 1]
        if carattere == b"\\":
            prossimo = corpo[i + 1:i + 2]
            if prossimo in (b"n", b"r", b"t", b"b", b"f"):
                pezzi.append({b"n": b"\n", b"r": b"\r", b"t": b"\t",
                              b"b": b"\b", b"f": b"\f"}[prossimo])
                i += 2
            elif prossimo in (b"(", b")", b"\\"):
                pezzi.append(prossimo)
                i += 2
            elif prossimo == b"\r":
                i += 3 if corpo[i + 2:i + 3] == b"\n" else 2
            elif prossimo == b"\n":
                i += 2
            elif prossimo.isdigit():
                ottale = b""
                j = i + 1
                while j < len(corpo) and len(ottale) < 3 and corpo[j:j + 1] in b"01234567":
                    ottale += corpo[j:j + 1]
                    j += 1
                pezzi.append(bytes([int(ottale, 8) & 0xFF]))
                i = j
            else:
                pezzi.append(prossimo)
                i += 2
        elif carattere == b"(":
            profondita += 1
            pezzi.append(carattere)
            i += 1
        elif carattere == b")":
            profondita -= 1
            if profondita == 0:
                return b"".join(pezzi), i + 1
            pezzi.append(carattere)
            i += 1
        else:
            pezzi.append(carattere)
            i += 1
    return b"".join(pezzi), i


def _pdf_esadecimale(corpo, inizio):
    """Legge una stringa esadecimale PDF <...> e restituisce (bytes, posizione)."""
    fine = corpo.find(b">", inizio)
    grezzo = re.sub(rb"[^0-9A-Fa-f]", b"",
                    corpo[inizio:fine if fine >= 0 else len(corpo)])
    if len(grezzo) % 2:
        grezzo += b"0"
    return bytes.fromhex(grezzo.decode("ascii")), (fine + 1 if fine >= 0 else len(corpo))


def _pdf_testo_stringa(valore):
    """Decodifica una stringa PDF: UTF-16 con BOM, UTF-8 valido oppure cp1252."""
    if valore.startswith(b"\xfe\xff"):
        return valore[2:].decode("utf-16-be", errors="replace")
    try:
        return valore.decode("utf-8")
    except UnicodeDecodeError:
        return valore.decode("cp1252", errors="replace")


def _pdf_testo_flusso(corpo):
    """Testo mostrato dagli operatori Tj/TJ/'/\" di un flusso di contenuto PDF."""
    pezzi = []
    operandi = []
    i = 0
    while i < len(corpo):
        carattere = corpo[i:i + 1]
        if carattere == b"%":
            fine = corpo.find(b"\n", i)
            i = len(corpo) if fine < 0 else fine + 1
        elif carattere in _SPAZI_PDF:
            i += 1
        elif carattere == b"(":
            valore, i = _pdf_letterale(corpo, i + 1)
            operandi.append(("stringa", valore))
        elif carattere == b"<" and corpo[i:i + 2] != b"<<":
            valore, i = _pdf_esadecimale(corpo, i + 1)
            operandi.append(("stringa", valore))
        elif carattere == b"[":
            operandi.append(("array-inizio", None))
            i += 1
        elif carattere == b"]":
            elementi = []
            while operandi and operandi[-1][0] != "array-inizio":
                elementi.append(operandi.pop())
            if operandi:
                operandi.pop()
            elementi.reverse()
            operandi.append(("array", elementi))
            i += 1
        elif carattere == b"/":
            j = i + 1
            while j < len(corpo) and corpo[j:j + 1] not in _SPAZI_PDF + _DELIMITATORI_PDF:
                j += 1
            operandi.append(("nome", corpo[i + 1:j]))
            i = j
        elif carattere in b"+-.0123456789":
            j = i + 1
            while j < len(corpo) and corpo[j:j + 1] in b"0123456789+-.eE":
                j += 1
            operandi.append(("numero", corpo[i:j]))
            i = j
        else:
            j = i
            while j < len(corpo) and corpo[j:j + 1] not in _SPAZI_PDF + _DELIMITATORI_PDF:
                j += 1
            operatore = corpo[i:j]
            i = max(j, i + 1)
            if operatore in (b"Tj", b"'", b'"'):
                if operatore != b"Tj":
                    pezzi.append("\n")
                for tipo, valore in reversed(operandi):
                    if tipo == "stringa":
                        pezzi.append(_pdf_testo_stringa(valore))
                        break
            elif operatore == b"TJ":
                for tipo, valore in reversed(operandi):
                    if tipo == "array":
                        for elemento_tipo, elemento in valore:
                            if elemento_tipo == "stringa":
                                pezzi.append(_pdf_testo_stringa(elemento))
                            elif elemento_tipo == "numero":
                                with contextlib.suppress(ValueError):
                                    # kern negativo ampio: nel PDF e' uno spazio
                                    if float(elemento) < -180:
                                        pezzi.append(" ")
                        break
            elif operatore in (b"Td", b"TD", b"T*"):
                pezzi.append("\n")
            operandi = []
    return "".join(pezzi)


def _pdf_flussi_testo(dati):
    """Flussi di contenuto decodificati da cui ha senso estrarre testo.

    Esclude immagini, font, indici e oggetti compressi; decompressione solo
    FlateDecode (la piu' comune), con zlib della libreria standard.
    """
    flussi = []
    oggetti = list(_RE_PDF_OGGETTO.finditer(dati))
    for indice, oggetto in enumerate(oggetti):
        inizio_corpo = oggetto.end()
        fine_corpo = oggetti[indice + 1].start() if indice + 1 < len(oggetti) else len(dati)
        corpo_oggetto = dati[inizio_corpo:fine_corpo]
        corrispondenza = _RE_PDF_STREAM.search(corpo_oggetto)
        if not corrispondenza:
            continue
        dizionario = corpo_oggetto[:corrispondenza.start()]
        if any(re.search(marcatore, dizionario) for marcatore in (
                rb"/Subtype\s*/Image\b", rb"/Type\s*/Font\b", rb"/FontFile\d?\b",
                rb"/Type\s*/ObjStm\b", rb"/Type\s*/XRef\b", rb"/Subtype\s*/XML\b")):
            continue
        inizio = inizio_corpo + corrispondenza.end()
        lunghezza = re.search(rb"/Length\s+(\d+)\b(?!\s+\d+\s+R)", dizionario)
        if lunghezza:
            fine = inizio + int(lunghezza.group(1))
            if fine > len(dati):
                continue
        else:
            fine = dati.find(b"endstream", inizio)
            if fine < 0:
                continue
        corpo = dati[inizio:fine].rstrip(b"\r\n")
        filtro = re.search(rb"/Filter\s*(\[[^\]]*\]|/\w+)", dizionario)
        if filtro:
            if b"FlateDecode" not in filtro.group(1):
                continue
            try:
                corpo = zlib.decompress(corpo)
            except zlib.error:
                continue
        if b"BT" not in corpo and b"Tj" not in corpo and b"TJ" not in corpo:
            continue
        flussi.append(corpo)
    return flussi


def _testo_pdf_puro(percorso: Path) -> str:
    """Lettore PDF minimale senza librerie esterne: testo dei flussi FlateDecode.

    Non sostituisce Poppler (niente font complessi, crittografia o rendering), ma
    permette di leggere i PDF con testo anche quando Poppler non e' installato.
    """
    try:
        dati = leggi_bytes_limitato(percorso, MAX_TESTO_FILE, "PDF")
    except RuntimeError as errore:
        raise RuntimeError(
            f"PDF troppo grande per il lettore interno (limite {MAX_TESTO_FILE} byte): "
            f"{percorso.name}. Installa Poppler per leggerlo.") from errore
    if b"%PDF" not in dati[:1024]:
        raise RuntimeError(f"PDF non valido ({percorso.name}): intestazione mancante")
    pezzi = []
    for flusso in _pdf_flussi_testo(dati):
        testo = _pdf_testo_flusso(flusso)
        if testo.strip():
            pezzi.append(testo)
    return "\n".join(pezzi)


def _testo_pdf_incorporato(percorso: Path, annulla=None) -> str:
    _controlla_annulla(annulla)
    if not _ha("pdftotext"):
        # Compatibilita' PDF senza Poppler: lettore nativo minimale.
        return _testo_pdf_puro(percorso)
    with tempfile.TemporaryDirectory(prefix="pdf-prova-") as tmp:
        uscita = Path(tmp) / "testo.txt"
        _esegui(["pdftotext", "-layout", str(percorso), str(uscita)], annulla=annulla)
        try:
            dati = leggi_bytes_limitato(uscita, MAX_TESTO_FILE, "testo del PDF")
        except RuntimeError as errore:
            raise RuntimeError(
                f"Testo del PDF troppo grande (limite {MAX_TESTO_FILE} byte): {percorso.name}") from errore
        except OSError as errore:
            raise RuntimeError(f"Testo del PDF non leggibile ({percorso.name}): {errore}") from errore
        return dati.decode("utf-8", errors="replace")


def _chiave_pagina(percorso: Path) -> tuple[int, str]:
    """Ordina pagina-1, pagina-2, ..., pagina-10 in ordine numerico."""
    numeri = re.findall(r"\d+", percorso.stem)
    return (int(numeri[-1]) if numeri else 0, percorso.name)


def _pagine_pdf_contate(percorso: Path) -> int | None:
    """Numero di pagine del PDF se `pdfinfo` (Poppler) e' disponibile, altrimenti None.

    Permette di rifiutare un PDF troppo lungo PRIMA di renderizzarne le pagine
    (renderizzare 101 pagine a 300 dpi per poi scartarle costa tempo e disco).
    """
    if not _ha("pdfinfo"):
        return None
    try:
        uscita = _esegui(["pdfinfo", str(percorso)]).stdout
    except (OSError, RuntimeError):
        return None
    corrispondenza = re.search(r"^Pages:\s*(\d+)", uscita, re.MULTILINE)
    return int(corrispondenza.group(1)) if corrispondenza else None


def _errore_troppe_pagine() -> RuntimeError:
    return RuntimeError(
        f"PDF con troppe pagine (oltre {MAX_PAGINE_PDF}): dividilo in piu' parti e riprova.")


def _pagine_pdf_come_immagini(percorso: Path, cartella: Path, dpi: int = 300,
                              annulla=None) -> list[Path]:
    _controlla_annulla(annulla)
    if not _ha("pdftoppm"):
        raise RuntimeError(
            "pdftoppm (Poppler) non trovato: serve per trasformare un PDF scansionato in immagini da OCR. "
            "Linux: poppler-utils; macOS: brew install poppler; Windows: Poppler for Windows."
        )
    pagine_contate = _pagine_pdf_contate(percorso)
    if pagine_contate is not None and pagine_contate > MAX_PAGINE_PDF:
        raise _errore_troppe_pagine()
    prefisso = cartella / "pagina"
    # -l limita il numero di pagine renderizzate: un PDF enorme non riempie disco e CPU.
    _esegui(["pdftoppm", "-png", "-r", str(dpi), "-l", str(MAX_PAGINE_PDF + 1),
             str(percorso), str(prefisso)], annulla=annulla)
    immagini = sorted(cartella.glob("pagina-*.png"), key=_chiave_pagina)
    if len(immagini) > MAX_PAGINE_PDF:
        raise _errore_troppe_pagine()
    return immagini


def _ocr_pagina_sicuro(immagine: Path, lingua: str, annulla=None) -> tuple[str, float | None]:
    """Esegue OCR su una pagina se non e' stato richiesto l'annullamento."""
    _controlla_annulla(annulla)
    if annulla is None:
        return _ocr_immagine(immagine, lingua)
    return _ocr_immagine(immagine, lingua, annulla=annulla)


def estrai_testo(percorso: str | Path, lingua_ocr: str | None = None,
                 annulla=None) -> RisultatoEstrazione:
    _controlla_annulla(annulla)
    aggiungi_percorsi_comuni()
    percorso = Path(percorso)
    if not percorso.is_file():
        raise FileNotFoundError(f"File non trovato: {percorso}")
    ext = percorso.suffix.lower()

    if ext == ".txt":
        try:
            testo = leggi_testo_limitato(percorso, MAX_TESTO_FILE, "testo")
        except OSError as errore:
            raise RuntimeError(f"File non leggibile ({percorso}): {errore}") from errore
        return RisultatoEstrazione(testo, "testo")

    if ext == ".docx":
        return RisultatoEstrazione(_testo_docx(percorso), "DOCX")

    if ext == ".odt":
        return RisultatoEstrazione(_testo_odt(percorso), "ODT")

    if ext in ESTENSIONI_IMMAGINE:
        lingua = lingua_ocr or _lingua_ocr()
        testo, conf = _ocr_pagina_sicuro(percorso, lingua, annulla=annulla)
        return RisultatoEstrazione(testo, "immagine OCR", 1, True, conf, _avviso_confidenza(conf))

    if ext == ".pdf":
        incorporato = _testo_pdf_incorporato(percorso, annulla=annulla)
        # Se il PDF contiene gia' testo leggibile, evitiamo l'OCR.
        caratteri_utili = sum(c.isalnum() for c in incorporato)
        if caratteri_utili >= 100:
            pagine = max(1, incorporato.count("\f") + (0 if incorporato.endswith("\f") else 1))
            return RisultatoEstrazione(incorporato.replace("\f", "\n"), "PDF con testo", pagine)
        # PDF scansionato: renderizza le pagine e applica OCR locale in parallelo.
        lingua = lingua_ocr or _lingua_ocr()
        with tempfile.TemporaryDirectory(prefix="pdf-ocr-") as tmp:
            immagini = _pagine_pdf_come_immagini(percorso, Path(tmp), annulla=annulla)
            if not immagini:
                raise RuntimeError("Nessuna pagina ricavata dal PDF.")
            lavoratori = min(MAX_OCR_PARALLELI, len(immagini))
            risultati_ordinati: list[tuple[str, float | None] | None] = [None] * len(immagini)
            pool = ThreadPoolExecutor(max_workers=lavoratori)
            try:
                futuri = {
                    pool.submit(_ocr_pagina_sicuro, immagine, lingua, annulla): indice
                    for indice, immagine in enumerate(immagini)
                }
                in_attesa = set(futuri)
                while in_attesa:
                    if annulla is not None and annulla():
                        for futuro in in_attesa:
                            futuro.cancel()
                        raise RuntimeError("Operazione annullata dal docente.")
                    fatti, in_attesa = wait(in_attesa, timeout=0.1, return_when=FIRST_COMPLETED)
                    for futuro in fatti:
                        risultati_ordinati[futuri[futuro]] = futuro.result()
            finally:
                pool.shutdown(wait=True, cancel_futures=True)
            risultati = [voce for voce in risultati_ordinati if voce is not None]
            testi, confidenze = [], []
            for indice, (testo, conf) in enumerate(risultati, start=1):
                testi.append(f"\n--- Pagina {indice} ---\n{testo}")
                if conf is not None:
                    confidenze.append(conf)
            media = sum(confidenze) / len(confidenze) if confidenze else None
            avvisi = ["PDF senza testo incorporato sufficiente: usato OCR locale sulle pagine scansionate."]
            avvisi += _avviso_confidenza(media)
            return RisultatoEstrazione("\n".join(testi).strip(), "PDF scansionato OCR",
                                       len(immagini), True, media, avvisi)

    raise ValueError(f"Formato non supportato: {ext}. Usa .txt, .docx, .odt, .pdf, .png, .jpg, .jpeg, .tif, .tiff, .webp o .bmp.")
