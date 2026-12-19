#!/usr/bin/env python3
"""Piccole utilita' condivise dai moduli del prototipo.

- scrittura atomica dei file (niente file troncati se l'app viene chiusa a meta');
- scrittura/lettura CSV con punto e virgola in UTF-8 con BOM (Excel-friendly);
- protezione delle celle CSV da formule Excel (CSV injection): la risposta
  dell'agente IA e' testo esterno e non deve mai diventare una formula.
"""

import csv
import io
import os
import re
import tempfile
import unicodedata
from pathlib import Path

DELIMITATORE_CSV = ";"

# Nomi dei file prodotti dal lotto, condivisi da lotto.py, trascodifica.py e GUI.
FILE_MAPPA = "NON_CONDIVIDERE_mappa_identita.csv"
FILE_RAPPORTO = "NON_CONDIVIDERE_rapporto_revisione.md"
FILE_BUNDLE = "DA_CONDIVIDERE_con_agente.md"
FILE_VALUTAZIONI = "NON_CONDIVIDERE_valutazioni_da_confermare.csv"
FILE_VALUTAZIONI_XLSX = "NON_CONDIVIDERE_valutazioni_da_confermare.xlsx"
FILE_RISPOSTA = "risposta_agente.txt"
FILE_RICHIESTA_VOTO = "richiesta_voto.txt"
CARTELLA_FEEDBACK = "NON_CONDIVIDERE_schede_feedback"
CARTELLA_BACKUP = "backup"
VERSIONE = "0.26.0"
MAX_FILE_CONFIGURAZIONE = 5_000_000  # 5 MB per elenchi e file di testo del docente

# Nomi di file/cartelle non utilizzabili su Windows: prefisso "_" quando servono come nome.
NOMI_RISERVATI_WINDOWS = {
    "CON", "PRN", "AUX", "NUL",
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
}

_RE_CODICE = re.compile(r"^[A-Z0-9]{5}$")


def codice_valido(codice):
    """True se il codice ha esattamente il formato atteso (difesa da percorsi anomali)."""
    return bool(_RE_CODICE.fullmatch(str(codice or "")))


def senza_accenti(testo):
    """Riporta il testo a lettere base (Niccolò -> Niccolo): confronti tolleranti all'OCR."""
    normalizzato = unicodedata.normalize("NFD", testo or "")
    return "".join(carattere for carattere in normalizzato if unicodedata.category(carattere) != "Mn")


def testo_sicuro_csv(valore):
    """Rende innocuo un valore che Excel potrebbe interpretare come formula.

    Controlla anche dopo eventuali spazi iniziali: alcune versioni di Excel/LibreOffice
    ignorano gli spazi prima di valutare una cella come formula.
    """
    testo = "" if valore is None else str(valore)
    inizio = testo.lstrip(" \t\r\n\ufeff")[:1]
    if testo[:1] in ("\t", "\r") or inizio in ("=", "+", "-", "@"):
        return "'" + testo
    return testo


def controlla_dimensione_file(percorso, etichetta, massimo=MAX_FILE_CONFIGURAZIONE):
    """Solleva RuntimeError se il file supera il limite (difesa da file enormi)."""
    try:
        dimensione = Path(percorso).stat().st_size
    except OSError:
        return  # il successivo read_text segnala l'errore di lettura
    if massimo and dimensione > massimo:
        raise RuntimeError(
            f"File {etichetta} troppo grande ({dimensione} byte, limite {massimo}): {percorso}")


def scrivi_bytes_sicuro(percorso, dati):
    """Scrittura atomica di dati binari: file temporaneo nella stessa cartella, poi sostituzione."""
    percorso = Path(percorso)
    percorso.parent.mkdir(parents=True, exist_ok=True)
    descrittore, temporaneo = tempfile.mkstemp(
        dir=str(percorso.parent), prefix=".tmp-", suffix=percorso.suffix)
    try:
        with os.fdopen(descrittore, "wb") as file:
            file.write(dati)
        os.replace(temporaneo, percorso)
    except BaseException:
        try:
            os.unlink(temporaneo)
        except OSError:
            pass
        raise


def scrivi_testo_sicuro(percorso, testo, encoding="utf-8"):
    """Scrittura atomica di testo (nessun file troncato se il programma viene chiuso a meta')."""
    scrivi_bytes_sicuro(percorso, testo.encode(encoding))


def leggi_righe_csv(percorso, delimiter=DELIMITATORE_CSV):
    """Righe di un CSV come dizionari; accetta file con o senza BOM e salvati in ANSI."""
    percorso = Path(percorso)
    if not percorso.exists():
        return []
    dati = percorso.read_bytes()
    try:
        testo = dati.decode("utf-8-sig")
    except UnicodeDecodeError:
        # file modificato a mano e salvato in ANSI (es. Blocco note su Windows)
        testo = dati.decode("cp1252", errors="replace")
    return [dict(riga) for riga in csv.DictReader(io.StringIO(testo, newline=""),
                                                  delimiter=delimiter)]


def scrivi_righe_csv(percorso, campi, righe, delimiter=DELIMITATORE_CSV,
                     encoding="utf-8-sig", proteggi=True):
    """Scrive un CSV in modo atomico, neutralizzando le celle pericolose per Excel."""
    contenitore = io.StringIO(newline="")
    scrittore = csv.DictWriter(contenitore, fieldnames=campi, delimiter=delimiter,
                               extrasaction="ignore")
    scrittore.writeheader()
    for riga in righe:
        dati = dict(riga)
        if proteggi:
            dati = {chiave: testo_sicuro_csv(valore) for chiave, valore in dati.items()}
        scrittore.writerow(dati)
    scrivi_testo_sicuro(percorso, contenitore.getvalue(), encoding=encoding)
