#!/usr/bin/env python3
"""Scrittura di un file Excel (.xlsx) minimale, senza librerie esterne (solo zipfile + XML).

Il foglio prodotto ha: intestazione in grassetto con sfondo, prima riga bloccata (freeze),
filtro automatico, larghezze di colonna impostate e TESTO A CAPO automatico con altezza
riga calcolata: cosi' la tabella resta leggibile senza scorrere orizzontalmente.
"""

import io
import math
import re
import zipfile
from xml.sax.saxutils import escape

from comuni import scrivi_bytes_sicuro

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
<font><b/><sz val="11"/><name val="Calibri"/></font>
</fonts>
<fills count="3">
<fill><patternFill patternType="none"/></fill>
<fill><patternFill patternType="gray125"/></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFDCE6F1"/><bgColor indexed="64"/></patternFill></fill>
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
