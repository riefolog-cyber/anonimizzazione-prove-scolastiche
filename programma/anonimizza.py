#!/usr/bin/env python3
"""
Prototipo locale di anonimizzazione di una prova (testo, PDF e immagini con OCR locale).

- Nessuna chiamata di rete, nessuna libreria esterna: solo Python 3.
- Sostituisce i termini di un elenco locale (nomi, scuola, ecc.) e i
  pattern riconoscibili (email, telefono, codice fiscale, date, classe).
- Segnala, senza cancellarle, le righe con riferimenti personali da
  ricontrollare a mano: l'anonimizzazione automatica puo' sbagliare.
- Genera il prompt per l'agente IA solo se il docente conferma
  esplicitamente di aver revisionato il testo anonimizzato
  (opzione --conferma-revisione). Il prompt chiede feedback e, al piu', una
  proposta di voto NON vincolante: il voto finale resta del docente.

Uso:
  python3 anonimizza.py prova.txt --elenco elenco_locale.txt --uscita uscita/
  python3 anonimizza.py prova.txt --elenco elenco_locale.txt --uscita uscita/ \
      --consegna consegna.txt --griglia griglia.txt --conferma-revisione
"""

import argparse
import re
import sys
from pathlib import Path

from comuni import (
    MAX_FILE_CONFIGURAZIONE,
    leggi_testo_limitato,
    scrivi_testo_sicuro,
    senza_accenti,
)
from estrai_testo import MAX_TESTO_FILE, estrai_testo

PATTERN = [
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    ("CODICE_FISCALE", re.compile(r"\b[A-Za-z]{6}\d{2}[A-Za-z]\d{2}[A-Za-z]\d{3}[A-Za-z]\b")),
    # cellulari e telefoni fissi italiani (con o senza prefisso +39)
    ("TELEFONO", re.compile(
        r"(?<!\d)(?:\+39[\s.-]?)?(?:3\d{2}[\s.-]?\d{6,7}|0\d{1,3}[\s.-]?\d{6,8})(?!\d)")),
    ("DATA", re.compile(r"\b\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}\b")),
    # Riga di intestazione "Classe: ..." anche con OCR imperfetto (4*B, 47 B):
    ("CLASSE", re.compile(r"(?im)^[ \t]*(?:classe|sezione|sez\.)[ \t]*[:\-][^\n]*$")),
    ("CLASSE", re.compile(r"\b(?:classe|sez(?:ione)?\.?)\s*[1-5]\s*[\^°*]?\s*[A-Za-z]\b|\b[1-5]\s*[\^°*]\s*[A-Za-z]\b", re.IGNORECASE)),
    ("DATO_SCOLASTICO_SENSIBILE", re.compile(r"\b(?:PEI|PDP|DSA|BES|104)\b")),
]

# Riferimenti che un pattern non puo' giudicare: vanno letti dal docente.
SPIE_PERSONALI = [
    "mio padre", "mia madre", "mio fratello", "mia sorella", "casa mia",
    "la mia famiglia", "il mio medico", "ospedale", "malattia",
    "il mio paese", "il mio quartiere", "la mia parrocchia",
]
_RE_SPIE = re.compile("|".join(re.escape(spia) for spia in SPIE_PERSONALI), re.IGNORECASE)


def carica_elenco(percorso):
    if not percorso:
        return []
    try:
        contenuto = leggi_testo_limitato(percorso, MAX_FILE_CONFIGURAZIONE, "elenco termini")
    except OSError as errore:
        raise RuntimeError(f"File elenco termini non leggibile ({percorso}): {errore}") from errore
    termini = []
    for riga in contenuto.splitlines():
        riga = riga.strip()
        if riga and not riga.startswith("#"):
            termini.append(riga)
    # Prima i termini piu' lunghi: "Mario Rossi" prima di "Mario".
    return sorted(termini, key=len, reverse=True)


def _bordo_parola(carattere):
    r"""`\b` solo se il termine inizia o finisce con un carattere di parola.

    Un `\b` accanto a un carattere non di parola non puo' combaciare: senza questo
    controllo i termini con punteggiatura ("Prof.", "(MI)", "Liceo 'Galilei'")
    non verrebbero mai sostituiti.
    """
    return r"\b" if re.match(r"\w", carattere) else ""


def compila_termini(termini):
    """Compila una sola volta l'espressione regolare dei termini (con varianti senza accenti).

    I termini piu' lunghi vengono prima: "Mario Rossi" prima di "Mario". Si aggiungono
    anche le varianti senza accenti: se l'OCR legge "Niccolo", "Niccolò" viene tolto.
    I termini vuoti (o di soli spazi) vengono ignorati: un'alternativa vuota combacerebbe
    con ogni spazio tra due parole e inserirebbe segnaposto dentro il testo.
    """
    if not termini:
        return None
    tutte = set()
    for termine in termini:
        if not isinstance(termine, str) or not termine.strip():
            continue
        tutte.add(termine)
        variante = senza_accenti(termine)
        if variante:
            tutte.add(variante)
    if not tutte:
        return None
    parti = [f"{_bordo_parola(termine[0])}{re.escape(termine)}{_bordo_parola(termine[-1])}"
             for termine in sorted(tutte, key=len, reverse=True)]
    return re.compile("(?:" + "|".join(parti) + ")", re.IGNORECASE)


def anonimizza(testo, termini, schema=None):
    conteggi = {}
    mappa = {}  # (categoria, originale) -> segnaposto; resta solo in locale
    contatori = {}  # quanti segnaposto gia' assegnati per categoria

    def segnaposto(categoria, originale):
        chiave = (categoria, originale.lower())
        if chiave not in mappa:
            contatori[categoria] = contatori.get(categoria, 0) + 1
            mappa[chiave] = f"[{categoria}_{contatori[categoria]}]"
        conteggi[categoria] = conteggi.get(categoria, 0) + 1
        return mappa[chiave]

    # Prima i pattern strutturati: un'email va rimossa intera, prima che
    # l'elenco locale ne sostituisca pezzi lasciando il dominio visibile.
    for categoria, pattern in PATTERN:
        testo = pattern.sub(lambda m, c=categoria: segnaposto(c, m.group(0)), testo)

    if termini:
        # Un'unica espressione regolare con i termini piu' lunghi prima: una sola
        # scansione del testo invece di una per ogni termine. Lo schema puo' essere
        # precompilato una volta e riusato su tutte le prove del lotto.
        if schema is None:
            schema = compila_termini(termini)
        if schema is not None:
            testo = schema.sub(
                lambda m: segnaposto("TERMINE_ELENCO", m.group(0)),
                testo,
            )

    return testo, conteggi, mappa


def righe_da_ricontrollare(testo_anonimizzato):
    trovate = []
    ordine_spie = {spia: indice for indice, spia in enumerate(SPIE_PERSONALI)}
    for numero, riga in enumerate(testo_anonimizzato.splitlines(), start=1):
        match = {voce.group(0).lower() for voce in _RE_SPIE.finditer(riga)}
        if match:
            spie = sorted(match, key=ordine_spie.__getitem__)
            trovate.append((numero, spie, riga.strip()))
    return trovate


CATEGORIE_IDENTIFICATIVE = ("EMAIL", "TELEFONO", "CODICE_FISCALE")


def dati_personali_residui(testo):
    """Valori identificativi ancora riconoscibili nel testo (email, telefono, codice fiscale).

    Controllo di difesa in profondita' prima di condividere un file che dovrebbe
    essere gia' anonimizzato: restituisce coppie (categoria, valore) senza duplicati.
    """
    trovati = []
    visti = set()
    for categoria, pattern in PATTERN:
        if categoria not in CATEGORIE_IDENTIFICATIVE:
            continue
        for corrispondenza in pattern.finditer(testo or ""):
            valore = corrispondenza.group(0).strip()
            chiave = (categoria, valore)
            if valore and chiave not in visti:
                visti.add(chiave)
                trovati.append(chiave)
    return trovati


def _leggi_contesto(percorso, predefinito, etichetta):
    """Legge un file di contesto opzionale (consegna, griglia) con errore chiaro."""
    if not percorso:
        return predefinito
    try:
        return leggi_testo_limitato(percorso, MAX_FILE_CONFIGURAZIONE, etichetta).strip() or predefinito
    except OSError as errore:
        raise RuntimeError(f"File {etichetta} non leggibile ({percorso}): {errore}") from errore


def genera_prompt(uscita, anonimizzato, percorso_consegna, percorso_griglia):
    """Scrive prompt_agente.txt a partire dal testo anonimizzato (idealmente gia' revisionato)."""
    consegna = _leggi_contesto(percorso_consegna, "(consegna non fornita)", "consegna")
    griglia = _leggi_contesto(percorso_griglia, "(griglia non fornita)", "griglia")
    prompt = f"""Sei un assistente del docente. Analizza la prova anonimizzata qui sotto
rispetto alla consegna e alla griglia.

Regole:
- segnala possibili errori, omissioni e passaggi da ricontrollare, citando il testo;
- proponi un feedback formativo;
- NON stimare l'identita' dello studente; puoi proporre un voto NON vincolante, il voto finale lo decide il docente;
- se un passaggio e' ambiguo, dichiaralo invece di inventare.

CONSEGNA
{consegna}

GRIGLIA
{griglia}

PROVA ANONIMIZZATA
{anonimizzato}
"""
    scrivi_testo_sicuro(uscita / "prompt_agente.txt", prompt)
    print(f"Prompt agente: {uscita / 'prompt_agente.txt'}")


def _esegui(args):
    uscita = Path(args.uscita)
    file_anonimizzato = uscita / "prova_anonimizzata.txt"

    # Se il docente ha gia' revisionato (ed eventualmente corretto) il testo, con
    # --conferma-revisione si usa quel file: rigenerarlo cancellerebbe le correzioni.
    if args.conferma_revisione and file_anonimizzato.exists():
        try:
            testo_revisionato = leggi_testo_limitato(file_anonimizzato, MAX_TESTO_FILE,
                                                     "testo anonimizzato")
        except OSError as errore:
            raise RuntimeError(f"Testo anonimizzato non leggibile ({file_anonimizzato}): {errore}") from errore
        print(f"Uso il testo anonimizzato gia' revisionato: {file_anonimizzato}")
        genera_prompt(uscita, testo_revisionato, args.consegna, args.griglia)
        return 0

    estrazione = estrai_testo(args.prova, lingua_ocr=args.lingua_ocr)
    testo = estrazione.testo
    termini = carica_elenco(args.elenco)
    anonimizzato, conteggi, mappa = anonimizza(testo, termini)
    da_ricontrollare = righe_da_ricontrollare(anonimizzato)

    uscita.mkdir(parents=True, exist_ok=True)
    scrivi_testo_sicuro(uscita / "prova_anonimizzata.txt", anonimizzato)
    # Trascrizione grezza: contiene ancora i dati identificativi, resta solo in locale.
    scrivi_testo_sicuro(uscita / "testo_estratto.txt", testo)

    righe_rapporto = [
        "# Rapporto di revisione (resta in locale, non condividere)",
        "",
        "## Estrazione del testo",
        f"- Tipo di ingresso: {estrazione.tipo}; pagine: {estrazione.pagine}; OCR usato: {'si' if estrazione.ocr_usato else 'no'}",
    ]
    if estrazione.confidenza_media is not None:
        righe_rapporto.append(f"- Confidenza OCR media: {estrazione.confidenza_media:.0f}% (indicativa, non una garanzia)")
    righe_rapporto += [f"- Avviso: {a}" for a in estrazione.avvisi]
    righe_rapporto += [
        "- testo_estratto.txt e' la trascrizione grezza: contiene ancora i dati identificativi, non condividerlo.",
        "",
        "## Sostituzioni effettuate",
    ]
    if conteggi:
        righe_rapporto += [f"- {categoria}: {n}" for categoria, n in sorted(conteggi.items())]
    else:
        righe_rapporto.append("- Nessuna: verifica che l'elenco locale sia completo.")
    righe_rapporto += [
        "",
        "## Corrispondenze segnaposto -> originale (solo locale)",
    ]
    righe_rapporto += [f"- {segnaposto} = {originale}" for (_, originale), segnaposto in mappa.items()] or ["- Nessuna."]
    righe_rapporto += [
        "",
        "## Righe con possibili riferimenti personali: leggile e correggile a mano",
    ]
    if da_ricontrollare:
        righe_rapporto += [f"- Riga {n} ({', '.join(spie)}): {riga}" for n, spie, riga in da_ricontrollare]
    else:
        righe_rapporto.append("- Nessuna spia rilevata. Resta comunque necessaria la lettura integrale.")
    righe_rapporto += [
        "",
        "Prima di qualsiasi analisi IA: leggi integralmente prova_anonimizzata.txt.",
        "Se e' pulita, rilancia con --conferma-revisione per generare il prompt agente.",
    ]
    scrivi_testo_sicuro(uscita / "rapporto_revisione.md", "\n".join(righe_rapporto) + "\n")

    print(f"Ingresso: {estrazione.tipo}, pagine {estrazione.pagine}, OCR: {'si' if estrazione.ocr_usato else 'no'}")
    print(f"Testo estratto (solo locale): {uscita / 'testo_estratto.txt'}")
    print(f"Testo anonimizzato: {uscita / 'prova_anonimizzata.txt'}")
    print(f"Rapporto di revisione: {uscita / 'rapporto_revisione.md'}")
    print(f"Sostituzioni: {sum(conteggi.values())}; righe da ricontrollare: {len(da_ricontrollare)}")

    if not args.conferma_revisione:
        print("Prompt agente NON generato: manca --conferma-revisione (revisione del docente).")
        return 0

    genera_prompt(uscita, anonimizzato, args.consegna, args.griglia)
    return 0


def main():
    parser = argparse.ArgumentParser(description="Anonimizzazione locale di una prova: testo, PDF o immagine con OCR locale.")
    parser.add_argument("prova", help="prova .txt, .pdf o immagine (.png/.jpg/.tif/.webp)")
    parser.add_argument("--lingua-ocr", help="lingue Tesseract, es. ita+eng (default: automatico)")
    parser.add_argument("--elenco", help="file con un termine da rimuovere per riga (nomi, scuola, ...)")
    parser.add_argument("--uscita", default="uscita", help="cartella di uscita (default: uscita)")
    parser.add_argument("--consegna", help="file .txt con la consegna, per il prompt agente")
    parser.add_argument("--griglia", help="file .txt con la griglia, per il prompt agente")
    parser.add_argument("--conferma-revisione", action="store_true",
                        help="dichiara di aver letto e revisionato il testo anonimizzato; "
                             "solo con questa opzione viene generato il prompt per l'agente")
    args = parser.parse_args()
    try:
        return _esegui(args)
    except (RuntimeError, OSError, ValueError) as errore:
        print(f"Errore: {errore}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
