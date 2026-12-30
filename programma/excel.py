#!/usr/bin/env python3
"""Scrittura di un file Excel (.xlsx) minimale, senza librerie esterne (solo zipfile + XML).

Il foglio prodotto ha: intestazione in grassetto con sfondo, prima riga bloccata (freeze),
filtro automatico, larghezze di colonna impostate e TESTO A CAPO automatico con altezza
riga calcolata: cosi' la tabella resta leggibile senza scorrere orizzontalmente.
"""

import io
import math
import re
import xml.etree.ElementTree as ET
import zipfile
from xml.sax.saxutils import escape

from comuni import MAX_FILE_CSV, leggi_bytes_limitato, scrivi_bytes_sicuro

MAX_XML_FOGLIO = 30_000_000  # limite di sicurezza per i XML interni letti da un .xlsx
MAX_CARATTERI_CELLA = 32_767  # limite di Excel per il testo di una cella

_NS_FOGLIO = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_NS_RELAZIONI = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
_RE_RIFERIMENTO = re.compile(r"^([A-Z]+)(\d+)$")

_RE_XML_VIETATI = re.compile(
    r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\u202a-\u202e\u2066-\u2069\ufeff\ufffe\uffff]")

_CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
</Types>
"""

_REL_ROOT = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>
"""

_REL_WORKBOOK = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>
"""

_STILI = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
<fonts count="2">
<font><sz val="11"/><name val="Calibri"/></font>
<font><b/><sz val="11"/><color rgb="FF1E3A8A"/><name val="Calibri"/></font>
</fonts>
<fills count="3">
<fill><patternFill patternType="none"/></fill>
<fill><patternFill patternType="gray125"/></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFDBEAFE"/><bgColor indexed="64"/></patternFill></fill>
</fills>
<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="3">
<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1" applyAlignment="1"><alignment wrapText="1" vertical="center"/></xf>
<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment wrapText="1" vertical="top"/></xf>
</cellXfs>
<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
</styleSheet>
"""


def _lettera_colonna(numero: int) -> str:
    """1 -> A, 26 -> Z, 27 -> AA."""
    lettera = ""
    while numero > 0:
        numero, resto = divmod(numero - 1, 26)
        lettera = chr(65 + resto) + lettera
    return lettera


def _testo_pulito(valore) -> str:
    return _RE_XML_VIETATI.sub(" ", "" if valore is None else str(valore))


def _riga_xml(numero, valori, stile, altezza=None):
    """Riga XML; valori gia' ripuliti da _testo_pulito."""
    attributi = f' r="{numero}"'
    if altezza:
        attributi += f' ht="{altezza}" customHeight="1"'
    celle = []
    for indice, testo in enumerate(valori, start=1):
        riferimento = f"{_lettera_colonna(indice)}{numero}"
        celle.append(f'<c r="{riferimento}" s="{stile}" t="inlineStr"><is>'
                     f'<t xml:space="preserve">{escape(testo)}</t></is></c>')
    return f"<row{attributi}>{''.join(celle)}</row>"


def _altezza_riga(valori, larghezze) -> int:
    """Altezza stimata per il testo a capo; valori gia' ripuliti da _testo_pulito."""
    righe = 1
    for valore, larghezza in zip(valori, larghezze, strict=True):
        caratteri_per_riga = max(8, int(larghezza * 1.05))
        lunghezza = len(valore)
        righe = max(righe, math.ceil(lunghezza / caratteri_per_riga) if lunghezza else 1)
    return int(min(409, max(17, 15 * righe + 2)))


def scrivi_xlsx(percorso, campi, righe, larghezze=None, nome_foglio="Valutazioni"):
    """Scrive un .xlsx leggibile: intestazione fissata, filtro, colonne larghe, testo a capo."""
    larghezze = dict(larghezze or {})
    elenco_larghezze = [float(larghezze.get(campo, 20)) for campo in campi]
    colonne_xml = "".join(
        f'<col min="{indice}" max="{indice}" width="{larghezza:g}" customWidth="1"/>'
        for indice, larghezza in enumerate(elenco_larghezze, start=1))
    righe_xml = [_riga_xml(1, [_testo_pulito(campo) for campo in campi], stile=1)]
    for numero, riga in enumerate(righe, start=2):
        # Ripulisci una sola volta per cella: la stessa stringa serve per XML e altezza.
        valori = [_testo_pulito(riga.get(campo, "")) for campo in campi]
        righe_xml.append(_riga_xml(numero, valori, stile=2,
                                   altezza=_altezza_riga(valori, elenco_larghezze)))
    ultima_riga = len(righe) + 1
    area = f"A1:{_lettera_colonna(len(campi))}{ultima_riga}"
    filtro = f'<autoFilter ref="{area}"/>' if righe else ""
    foglio = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<dimension ref="{area}"/>'
        '<sheetViews><sheetView workbookViewId="0">'
        '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
        '</sheetView></sheetViews>'
        '<sheetFormatPr defaultRowHeight="15"/>'
        f'<cols>{colonne_xml}</cols>'
        f'<sheetData>{"".join(righe_xml)}</sheetData>'
        f'{filtro}'
        '</worksheet>'
    )
    # Nome foglio valido per Excel: niente caratteri vietati, niente apostrofi ai bordi,
    # massimo 31 caratteri.
    foglio_nome = _testo_pulito(nome_foglio or "Foglio")
    foglio_nome = re.sub(r"[\[\]:*?/\\]", "_", foglio_nome)[:31]
    foglio_nome = foglio_nome.strip(" '") or "Foglio"
    foglio_nome = escape(foglio_nome, {'"': "&quot;"})  # attributo XML sicuro anche con virgolette
    workbook = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets><sheet name="{foglio_nome}" sheetId="1" r:id="rId1"/></sheets>'
        '</workbook>'
    )
    contenitore = io.BytesIO()
    with zipfile.ZipFile(contenitore, "w", zipfile.ZIP_DEFLATED) as pacchetto:
        pacchetto.writestr("[Content_Types].xml", _CONTENT_TYPES)
        pacchetto.writestr("_rels/.rels", _REL_ROOT)
        pacchetto.writestr("xl/workbook.xml", workbook)
        pacchetto.writestr("xl/_rels/workbook.xml.rels", _REL_WORKBOOK)
        pacchetto.writestr("xl/styles.xml", _STILI)
        pacchetto.writestr("xl/worksheets/sheet1.xml", foglio)
    scrivi_bytes_sicuro(percorso, contenitore.getvalue())


def _leggi_membro(archivio, nome):
    """Contenuto di un XML interno dello zip, con limite di dimensione e senza DTD.

    Restituisce None se il membro non esiste (es. sharedStrings.xml facoltativo).
    """
    try:
        with archivio.open(nome) as file:
            contenuto = file.read(MAX_XML_FOGLIO + 1)
    except KeyError:
        return None
    except (OSError, zipfile.BadZipFile, RuntimeError) as errore:
        raise RuntimeError(f"Excel non leggibile ({nome}): {errore}") from errore
    if len(contenuto) > MAX_XML_FOGLIO:
        raise RuntimeError(
            f"Excel non leggibile: {nome} troppo grande (limite {MAX_XML_FOGLIO} byte)")
    senza_nul = contenuto.replace(b"\x00", b"").lower()
    if b"<!doctype" in senza_nul or b"<!entity" in senza_nul:
        raise RuntimeError(f"Excel non leggibile: {nome} contiene DTD o entita' non ammessi")
    return contenuto


def _colonna_numero(lettere: str) -> int:
    """A -> 1, Z -> 26, AA -> 27."""
    numero = 0
    for lettera in lettere:
        numero = numero * 26 + (ord(lettera) - 64)
    return numero


def _percorso_primo_foglio(archivio) -> str:
    """Percorso del primo foglio dentro lo zip; ripiega su xl/worksheets/sheet1.xml."""
    predefinito = "xl/worksheets/sheet1.xml"
    workbook = _leggi_membro(archivio, "xl/workbook.xml")
    relazioni = _leggi_membro(archivio, "xl/_rels/workbook.xml.rels")
    if workbook is None or relazioni is None:
        return predefinito
    try:
        radice = ET.fromstring(workbook)
        radice_relazioni = ET.fromstring(relazioni)
    except ET.ParseError:
        return predefinito
    foglio = radice.find(f"{_NS_FOGLIO}sheets/{_NS_FOGLIO}sheet")
    if foglio is None:
        return predefinito
    identificativo = foglio.get(f"{_NS_RELAZIONI}id") or ""
    for relazione in radice_relazioni:
        if relazione.get("Id") == identificativo:
            destinazione = (relazione.get("Target") or "").lstrip("/")
            if not destinazione:
                break
            return destinazione if destinazione.startswith("xl/") else "xl/" + destinazione
    return predefinito


def _stringhe_condivise(archivio) -> list[str]:
    """Testi condivisi del file (xl/sharedStrings.xml), nell'ordine degli indici."""
    contenuto = _leggi_membro(archivio, "xl/sharedStrings.xml")
    if contenuto is None:
        return []
    try:
        radice = ET.fromstring(contenuto)
    except ET.ParseError as errore:
        raise RuntimeError(f"Excel non leggibile (sharedStrings): {errore}") from errore
    return ["".join(nodo.text or "" for nodo in voce.iter(f"{_NS_FOGLIO}t"))
            for voce in radice.findall(f"{_NS_FOGLIO}si")]


def _valore_cella(cella, condivise) -> str:
    """Testo di una cella: inlineStr, testo condiviso, valore letterale o numerico."""
    tipo = cella.get("t") or ""
    if tipo == "inlineStr":
        blocco = cella.find(f"{_NS_FOGLIO}is")
        if blocco is None:
            return ""
        return "".join(nodo.text or "" for nodo in blocco.iter(f"{_NS_FOGLIO}t"))
    nodo_valore = cella.find(f"{_NS_FOGLIO}v")
    testo = (nodo_valore.text or "") if nodo_valore is not None else ""
    if tipo == "s":
        try:
            indice = int(testo)
        except ValueError:
            return ""
        return condivise[indice] if 0 <= indice < len(condivise) else ""
    if tipo == "b":
        return "1" if testo.strip() == "1" else ""
    return testo


def leggi_xlsx(percorso):
    """Legge il primo foglio di un file .xlsx (solo zip + XML, nessuna libreria esterna).

    Restituisce (campi, righe): la prima riga non vuota fa da intestazione e ogni riga
    diventa un dizionario campo -> testo (celle mancanti = stringa vuota). I testi
    condivisi sono risolti; i numeri restano come scritti nel file (es. "6.5").
    Difese: dimensione massima del file e degli XML interni, nessun DTD/entita'.
    """
    percorso = str(percorso)
    dati = leggi_bytes_limitato(percorso, MAX_FILE_CSV, "Excel")
    try:
        archivio = zipfile.ZipFile(io.BytesIO(dati))
    except zipfile.BadZipFile as errore:
        raise RuntimeError(f"Excel non leggibile ({percorso}): {errore}") from errore
    with archivio:
        condivise = _stringhe_condivise(archivio)
        foglio = _percorso_primo_foglio(archivio)
        contenuto = _leggi_membro(archivio, foglio)
        if contenuto is None:
            raise RuntimeError(f"Excel non leggibile ({percorso}): manca {foglio}")
        try:
            radice = ET.fromstring(contenuto)
        except ET.ParseError as errore:
            raise RuntimeError(f"Excel non leggibile ({percorso}): {errore}") from errore

    tabella = []
    for riga in radice.iter(f"{_NS_FOGLIO}row"):
        valori = {}
        for cella in riga.findall(f"{_NS_FOGLIO}c"):
            corrispondenza = _RE_RIFERIMENTO.match((cella.get("r") or "").upper())
            colonna = (_colonna_numero(corrispondenza.group(1)) if corrispondenza
                       else len(valori) + 1)
            valori[colonna] = _valore_cella(cella, condivise)[:MAX_CARATTERI_CELLA]
        if valori:
            tabella.append([valori.get(indice, "") for indice in range(1, max(valori) + 1)])
    while tabella and not any(cella.strip() for cella in tabella[0]):
        tabella.pop(0)
    if not tabella:
        return [], []
    campi = [cella.strip() for cella in tabella[0]]
    while campi and not campi[-1]:
        campi.pop()
    righe = []
    for valori in tabella[1:]:
        if not any(cella.strip() for cella in valori):
            continue
        righe.append({campo: (valori[indice] if indice < len(valori) else "")
                      for indice, campo in enumerate(campi) if campo})
    return campi, righe
