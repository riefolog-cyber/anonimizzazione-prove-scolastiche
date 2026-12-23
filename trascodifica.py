#!/usr/bin/env python3
"""Unisce la risposta dell'agente IA con la mappa locale e prepara la tabella per il docente.

Legge la risposta dell'agente (tabella CSV chiesta in DA_CONDIVIDERE_con_agente.md),
la incrocia con NON_CONDIVIDERE_mappa_identita.csv e produce
NON_CONDIVIDERE_valutazioni_da_confermare.csv con: codice, studente, segnalazioni
dell'agente, feedback proposto, incertezza, l'eventuale proposta di voto dell'agente
(voto_proposto_ia + motivazione_voto, NON vincolante) e tre colonne vuote da compilare
a mano (voto_docente, decisione_docente, note_docente). Nessun voto viene calcolato dal
programma: decide il docente. Il file di uscita contiene i nomi: resta solo in locale.

La risposta dell'agente e' testo esterno: viene ripulita dai caratteri di controllo
e le celle vengono neutralizzate per Excel (comuni.testo_sicuro_csv) prima di
scrivere il CSV, cosi' nessun contenuto puo' diventare una formula.

Uso:
  python trascodifica.py risposta_agente.txt --lotto uscita-classe
"""

import argparse
import contextlib
import csv
import io
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

from comuni import (
    CARTELLA_BACKUP,
    CARTELLA_FEEDBACK,
    FILE_BUNDLE,
    FILE_MAPPA,
    FILE_VALUTAZIONI,
    NOMI_RISERVATI_WINDOWS,
    VERSIONE,
    bundle_chiede_voto,
    codice_valido,
    leggi_righe_csv,
    scrivi_righe_csv,
    scrivi_testo_sicuro,
)
from excel import scrivi_xlsx

COLONNE_DOCENTE = ["voto_docente", "decisione_docente", "note_docente"]

LARGHEZZE_COLONNE = {
    "codice": 9, "studente": 22,
    "errori": 38, "omissioni": 38, "punti_di_forza": 38,
    "feedback_proposto": 42, "feedback_finale": 42, "incertezza": 11,
    "voto_proposto_ia": 10, "motivazione_voto": 38,
    "voto_docente": 11, "decisione_docente": 17, "note_docente": 30,
}

CAMPI_RISPOSTA = ["errori", "omissioni", "punti_di_forza", "feedback_proposto", "incertezza"]
CAMPI_TABELLA = [
    "codice", "studente",
    "errori", "omissioni", "punti_di_forza", "feedback_proposto", "feedback_finale", "incertezza",
    "voto_proposto_ia", "motivazione_voto",
    "voto_docente", "decisione_docente", "note_docente",
]
NESSUNA_RISPOSTA = "NESSUN ESITO DALLA RISPOSTA"
MAX_LUNGHEZZA_CELLA = 4000
MAX_DIMENSIONE_RISPOSTA = 2_000_000  # oltre: la risposta viene troncata (difesa da file enormi)
# Include marcatori bidirezionali e caratteri invisibili: possono nascondere il testo reale in Excel.
_RE_CONTROLLO = re.compile(
    r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u061c\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]")
_RE_VOTO_NUMERICO = re.compile(r"^\d+(?:\.\d+)?$")


def _pulisci(testo):
    """Rimuove caratteri di controllo e bidirezionali, compatta spazi e limita celle enormi."""
    testo = _RE_CONTROLLO.sub(" ", testo or "")
    testo = " ".join(testo.split())
    if len(testo) > MAX_LUNGHEZZA_CELLA:
        testo = testo[:MAX_LUNGHEZZA_CELLA].rstrip() + " [...]"
    return testo


def _normalizza_voto(valore):
    """Accetta solo numeri 0-10 (virgola o punto, anche '/10') oppure 'nessuno'."""
    testo = _pulisci(valore)
    if not testo or testo.lower() in ("nessuno", "nessuna", "n/d", "-"):
        return ""
    numero = testo.replace(",", ".")
    if numero.endswith("/10"):
        numero = numero[:-3].strip()
    if not _RE_VOTO_NUMERICO.fullmatch(numero):
        return testo[:40]  # testo breve: verra' comunque neutralizzato per Excel
    try:
        valore_numerico = float(numero)
    except ValueError:
        return testo[:40]
    if not 0 <= valore_numerico <= 10:
        return ""
    return f"{round(valore_numerico, 2):g}".replace(".", ",")


def leggi_mappa(percorso):
    righe = []
    for r in leggi_righe_csv(percorso):
        codice = (r.get("codice") or "").strip().upper()
        if codice and codice_valido(codice):
            righe.append({
                "codice": codice,
                "studente": (r.get("studente") or "").strip(),
                "file_originale": (r.get("file_originale") or "").strip(),
            })
    return righe


def _celle(riga):
    """Divide una riga della risposta: '|' (markdown) oppure ';' rispettando le virgolette."""
    riga = riga.strip().lstrip("\ufeff")
    if not riga or riga.startswith("```"):
        return []
    if "|" in riga:
        return [cella.strip() for cella in riga.strip("|").split("|")]
    if ";" in riga:
        try:
            return [cella.strip() for cella in next(csv.reader(io.StringIO(riga), delimiter=";"))]
        except (csv.Error, StopIteration):
            return [cella.strip() for cella in riga.split(";")]
    return [riga]


def estrai_esiti(percorso, codici_validi):
    """Righe della risposta dell'agente, indicizzate per codice.

    Restituisce (esiti, sconosciute, duplicati). duplicati elenca i codici presenti
    piu' di una volta: per ognuno resta solo l'ultima riga, quindi il docente deve saperlo.
    """
    esiti, sconosciute, duplicati = {}, [], set()
    voti_fuori = []
    # Lettura limitata: un file enorme non viene caricato per intero in memoria.
    with percorso.open("rb") as file:
        dati = file.read(MAX_DIMENSIONE_RISPOSTA + 1)
    if len(dati) > MAX_DIMENSIONE_RISPOSTA:
        # taglia sull'ultimo carattere di newline utile per non spezzare una riga a meta'
        dati = dati[:MAX_DIMENSIONE_RISPOSTA]
        taglio = dati.rfind(b"\n")
        if taglio > 0:
            dati = dati[:taglio]
    testo_risposta = dati.decode("utf-8-sig", errors="replace")
    for riga in testo_risposta.splitlines():
        celle = _celle(riga)
        if not celle:
            continue
        codice = celle[0].strip("*`\"' ").upper()
        if codice not in codici_validi:
            if codice_valido(codice):
                sconosciute.append(codice)
            continue
        valori = [c.strip().strip("\"'`") for c in celle[1:]]
        esito = {campo: _pulisci(valori[i] if i < len(valori) else "")
                 for i, campo in enumerate(CAMPI_RISPOSTA)}
        voto_originale = (valori[5] if len(valori) > 5 else "").strip()
        esito["voto_proposto"] = _normalizza_voto(voto_originale)
        if (voto_originale and esito["voto_proposto"] == ""
                and voto_originale.lower() not in ("nessuno", "nessuna", "n/d", "-")):
            voti_fuori.append(codice)
        esito["motivazione_voto"] = _pulisci(valori[6] if len(valori) > 6 else "")
        if codice in esiti:
            duplicati.add(codice)
        esiti[codice] = esito
    return esiti, sorted(set(sconosciute)), sorted(duplicati), sorted(set(voti_fuori))


def _righe_tabella(mappa, esiti, precedenti=None):
    """Righe della tabella (ordinate per studente) e prove senza esito.

    precedenti (opzionale) e' {codice: riga}: i valori del docente (voto, decisione, note)
    vengono conservati quando la tabella viene ricalcolata su una nuova risposta dell'IA.
    """
    mancanti, righe = [], []
    ordinate = sorted(mappa, key=lambda r: (r["studente"].upper(), r["codice"]))
    for riga in ordinate:
        esito = esiti.get(riga["codice"])
        if esito is None:
            mancanti.append(riga)
            esito = dict.fromkeys(CAMPI_RISPOSTA, NESSUNA_RISPOSTA)
            esito.update(voto_proposto="", motivazione_voto="")
        uscita = {
            "codice": riga["codice"],
            "studente": riga["studente"],
            "errori": esito["errori"],
            "omissioni": esito["omissioni"],
            "punti_di_forza": esito["punti_di_forza"],
            "feedback_proposto": esito["feedback_proposto"],
            "feedback_finale": esito["feedback_proposto"],  # il docente lo modifica o conferma
            "incertezza": esito["incertezza"],
            "voto_proposto_ia": esito.get("voto_proposto", ""),
            "motivazione_voto": esito.get("motivazione_voto", ""),
            "voto_docente": "",
            "decisione_docente": "",
            "note_docente": "",
        }
        if precedenti:
            vecchia = precedenti.get(riga["codice"], {})
            for campo in COLONNE_DOCENTE:
                uscita[campo] = (vecchia.get(campo) or "").strip()
            finale = (vecchia.get("feedback_finale") or "").strip()
            proposto = (vecchia.get("feedback_proposto") or "").strip()
            if finale and finale != proposto:
                # il docente aveva personalizzato il feedback: lo conserviamo
                uscita["feedback_finale"] = finale
        righe.append(uscita)
    return righe, mancanti


def _scrivi_tabelle(percorso_csv, percorso_xlsx, mappa, esiti, precedenti=None):
    """Scrive CSV e XLSX dalle stesse righe (un solo calcolo della tabella)."""
    righe, mancanti = _righe_tabella(mappa, esiti, precedenti)
    scrivi_righe_csv(percorso_csv, CAMPI_TABELLA, righe)
    scrivi_xlsx(percorso_xlsx, CAMPI_TABELLA, righe, LARGHEZZE_COLONNE, nome_foglio="Valutazioni")
    return mancanti


MAX_FILE_BACKUP = 20  # quanti file conservare in backup/ (i piu' recenti)


def _pota_backup(cartella, massimo=MAX_FILE_BACKUP, prefissi=None):
    """Mantiene solo i backup piu' recenti, per non far crescere la cartella all'infinito.

    Con prefissi (es. ("NON_CONDIVIDERE_valutazioni_da_confermare_",)) ruota solo i file
    che iniziano con quei prefissi: i backup della mappa e delle tabelle condividono backup/.
    """
    cartella = Path(cartella)
    if not cartella.is_dir():
        return

    def _data_file(percorso):
        try:
            return percorso.stat().st_mtime
        except OSError:
            return 0.0

    def _e_backup(percorso):
        try:
            if not percorso.is_file():
                return False
        except OSError:
            return False
        return prefissi is None or percorso.name.startswith(tuple(prefissi))

    try:
        voci = list(cartella.iterdir())
    except OSError:
        return
    file_backup = sorted((p for p in voci if _e_backup(p)),
                         key=_data_file, reverse=True)
    for vecchio in file_backup[massimo:]:
        with contextlib.suppress(OSError):
            vecchio.unlink()


def _backup_tabella(percorsi):
    """Prima di sovrascrivere, salva in backup/ una copia con data e ora dei file esistenti."""
    creati = []
    prefissi_per_cartella = {}
    marca = datetime.now().astimezone().strftime("%Y%m%d-%H%M%S-%f")
    for percorso in percorsi:
        percorso = Path(percorso)
        if percorso.exists():
            cartella = percorso.parent / CARTELLA_BACKUP
            cartella.mkdir(parents=True, exist_ok=True)
            base_nome = f"{percorso.stem}_{marca}"
            destinazione = cartella / f"{base_nome}{percorso.suffix}"
            contatore = 1
            while destinazione.exists():
                destinazione = cartella / f"{base_nome}_{contatore}{percorso.suffix}"
                contatore += 1
            # copyfile (non copy2): la data del backup deve essere "adesso", cosi' la
            # rotazione ordina correttamente per eta' reale dei salvataggi
            shutil.copyfile(percorso, destinazione)
            creati.append(destinazione)
            prefissi_per_cartella.setdefault(cartella, set()).add(f"{percorso.stem}_")
    for cartella, prefissi in prefissi_per_cartella.items():
        _pota_backup(cartella, prefissi=tuple(sorted(prefissi)))
    return creati


def _conta_conservati(mappa, precedenti):
    """Quante righe conservano valori del docente (voti/note) e feedback personalizzati."""
    docenti = feedback = 0
    for riga in mappa:
        vecchia = precedenti.get(riga["codice"])
        if not vecchia:
            continue
        if any((vecchia.get(campo) or "").strip() for campo in COLONNE_DOCENTE):
            docenti += 1
        finale = (vecchia.get("feedback_finale") or "").strip()
        proposto = (vecchia.get("feedback_proposto") or "").strip()
        if finale and finale != proposto:
            feedback += 1
    return docenti, feedback


def esegui_trascodifica(risposta, lotto="uscita-classe", uscita=None):
    """Incrocia la risposta dell'agente con la mappa e scrive la tabella del docente."""
    lotto_dir = Path(lotto)
    percorso_mappa = lotto_dir / FILE_MAPPA
    if not percorso_mappa.is_file():
        raise FileNotFoundError(f"Mappa non trovata: {percorso_mappa}. Esegui prima lotto.py.")
    percorso_risposta = Path(risposta)
    if not percorso_risposta.is_file():
        raise FileNotFoundError(f"Risposta dell'agente non trovata: {percorso_risposta}")
    try:
        risposta_troncata = percorso_risposta.stat().st_size > MAX_DIMENSIONE_RISPOSTA
    except OSError:
        risposta_troncata = False

    mappa = leggi_mappa(percorso_mappa)
    codici_validi = {riga["codice"] for riga in mappa}
    esiti, sconosciute, duplicati, voti_fuori = estrai_esiti(percorso_risposta, codici_validi)
    percorso_uscita = Path(uscita) if uscita else lotto_dir / FILE_VALUTAZIONI
    percorso_xlsx = percorso_uscita.with_suffix(".xlsx")

    precedenti = {}
    if percorso_uscita.exists():
        for riga in leggi_righe_csv(percorso_uscita):
            codice = (riga.get("codice") or "").strip().upper()
            if codice:
                precedenti[codice] = riga
    conservati, feedback_conservati = _conta_conservati(mappa, precedenti)
    backup = _backup_tabella([percorso_uscita, percorso_xlsx])

    mancanti = _scrivi_tabelle(percorso_uscita, percorso_xlsx, mappa, esiti, precedenti)
    avviso_voto = ""
    if bundle_chiede_voto(lotto_dir / FILE_BUNDLE) and not any(
            esito.get("voto_proposto") for esito in esiti.values()):
        avviso_voto = ("Il file per l'IA chiedeva la proposta di voto, ma la risposta non contiene "
                       "voto_proposto/motivazione_voto: chiedila di nuovo all'IA includendo le "
                       "ultime due colonne, oppure compila direttamente voto_docente.")
    return {
        "mappa": mappa,
        "esiti": len(esiti),
        "sconosciute": sconosciute,
        "duplicati": duplicati,
        "voti_fuori": voti_fuori,
        "mancanti": mancanti,
        "uscita": percorso_uscita,
        "uscita_xlsx": percorso_xlsx,
        "avviso_voto": avviso_voto,
        "conservati": conservati,
        "feedback_conservati": feedback_conservati,
        "backup": backup,
        "risposta_troncata": risposta_troncata,
    }


def _codice_sicuro_file(codice):
    """Parte di nome file ricavata dal codice: mai caratteri di percorso o separatori."""
    pulito = re.sub(r"[^0-9A-Za-z]+", "", str(codice or ""))[:20]
    return pulito or "PROVA"


def _nome_file_sicuro(testo, codice):
    """Nome file ricavato dallo studente, senza caratteri problematici e non troppo lungo."""
    pulito = re.sub(r"[^0-9A-Za-zÀ-ÖØ-öø-ÿ' _-]+", "_", testo or "").strip(" ._")
    pulito = pulito[:80].rstrip(" ._")
    if not pulito or pulito.upper() == "DA_ABBINARE":
        return f"DA_ABBINARE_{_codice_sicuro_file(codice)}"
    if pulito.upper() in NOMI_RISERVATI_WINDOWS:
        return f"_{pulito}"
    return pulito


def _ripristina_cella(valore):
    """Toglie l'apostrofo di protezione CSV, per l'uso in testo semplice."""
    valore = (valore or "").strip()
    if valore.startswith("'"):
        resto = valore[1:]
        if resto[:1] in ("\t", "\r") or resto.lstrip()[:1] in ("=", "+", "-", "@"):
            return resto
    return valore


def esporta_feedback(tabella, cartella=None):
    """Crea una scheda .txt per studente con feedback_finale (e voto_docente se compilato)."""
    tabella = Path(tabella)
    if not tabella.exists():
        raise FileNotFoundError(f"Tabella non trovata: {tabella}")
    destinazione = Path(cartella) if cartella else tabella.parent / CARTELLA_FEEDBACK
    destinazione.mkdir(parents=True, exist_ok=True)
    creati, usati = [], set()
    for riga in leggi_righe_csv(tabella):
        feedback = _ripristina_cella(riga.get("feedback_finale"))
        if not feedback:
            continue
        codice = (riga.get("codice") or "").strip() or "PROVA"
        codice_sicuro = _codice_sicuro_file(codice)
        studente = (riga.get("studente") or "").strip()
        base_nome = _nome_file_sicuro(studente, codice)
        nome = base_nome
        contatore = 1
        while nome.lower() in usati:
            nome = (f"{base_nome}_{codice_sicuro}" if contatore == 1
                    else f"{base_nome}_{codice_sicuro}_{contatore}")
            contatore += 1
        usati.add(nome.lower())
        percorso = destinazione / f"{nome}.txt"
        righe = [f"Scheda di feedback - {studente or 'studente'}", "", feedback]
        voto = _ripristina_cella(riga.get("voto_docente"))
        if voto:
            righe += ["", f"Voto: {voto}"]
        scrivi_testo_sicuro(percorso, "\n".join(righe) + "\n")
        creati.append(percorso)
    rimossi = _rimuovi_schede_orfane(destinazione, {p.name.lower() for p in creati})
    return {"cartella": destinazione, "creati": len(creati), "file": creati,
            "rimossi": rimossi}


def _rimuovi_schede_orfane(cartella, nomi_attuali):
    """Elimina le schede generate in precedenza per studenti non piu' in tabella.

    Toca solo i .txt che iniziano con l'intestazione generata da questo programma:
    eventuali file aggiunti a mano nella cartella restano intatti.
    """
    rimossi = 0
    try:
        voci = list(cartella.iterdir())
    except OSError:
        return 0
    for percorso in voci:
        try:
            if (percorso.suffix.lower() != ".txt"
                    or percorso.name.lower() in nomi_attuali
                    or percorso.is_symlink() or not percorso.is_file()):
                continue
            with percorso.open("rb") as file:
                inizio = file.read(64)
        except OSError:
            continue
        if not inizio.startswith(b"Scheda di feedback - "):
            continue
        try:
            percorso.unlink()
            rimossi += 1
        except OSError:
            pass
    return rimossi


def testo_anteprima_tabella(percorso, massimo_righe=200):
    """Anteprima leggibile della tabella per la GUI, senza aprire Excel."""
    righe = leggi_righe_csv(percorso)
    if not righe:
        return "Nessuna riga nella tabella.\n"
    con_voto = sum(1 for riga in righe if (riga.get("voto_docente") or "").strip())
    testate = [f"Tabella: {len(righe)} righe, {con_voto} con voto del docente compilato.", ""]
    campi = (
        ("Errori", "errori"), ("Omissioni", "omissioni"),
        ("Punti di forza", "punti_di_forza"), ("Feedback", "feedback_finale"),
        ("Motivazione voto", "motivazione_voto"),
        ("Decisione", "decisione_docente"), ("Note", "note_docente"),
    )
    for riga in righe[:massimo_righe]:
        codice = (riga.get("codice") or "").strip()
        studente = (riga.get("studente") or "").strip()
        testate.append(f"{codice} - {studente}".strip(" -"))
        proposto = _ripristina_cella(riga.get("voto_proposto_ia"))
        docente = _ripristina_cella(riga.get("voto_docente"))
        voti = []
        if proposto:
            voti.append(f"proposto IA: {proposto}")
        if docente:
            voti.append(f"docente: {docente}")
        if voti:
            testate.append("  Voto: " + " | ".join(voti))
        for etichetta, campo in campi:
            valore = _ripristina_cella(riga.get(campo))
            if valore:
                testate.append(f"  {etichetta}: {valore}")
        testate.append("")
    if len(righe) > massimo_righe:
        testate.append(f"... e altre {len(righe) - massimo_righe} righe: apri il file .xlsx per vederle tutte.")
    return "\n".join(testate).strip() + "\n"


def main():
    parser = argparse.ArgumentParser(
        description="Incrocia la risposta dell'agente IA con la mappa locale e prepara la tabella da confermare.")
    parser.add_argument("risposta", help="file di testo con la risposta dell'agente (tabella CSV)")
    parser.add_argument("--lotto", default="uscita-classe",
                        help="cartella del lotto uscita da lotto.py (default: uscita-classe)")
    parser.add_argument("--uscita", help="file CSV di uscita (default: dentro la cartella del lotto)")
    parser.add_argument("--esporta-feedback", action="store_true",
                        help="crea anche una scheda .txt per studente con il feedback_finale compilato")
    parser.add_argument("--versione", action="version", version=f"%(prog)s {VERSIONE}")
    args = parser.parse_args()

    try:
        risultato = esegui_trascodifica(args.risposta, lotto=args.lotto, uscita=args.uscita)
    except (OSError, RuntimeError, ValueError) as errore:
        print(f"Errore: {errore}", file=sys.stderr)
        return 2

    print(f"Prove in mappa: {len(risultato['mappa'])}; righe lette dalla risposta: {risultato['esiti']}")
    if risultato.get("risposta_troncata"):
        print(f"Attenzione: la risposta supera {MAX_DIMENSIONE_RISPOSTA} byte: letta solo la prima parte.")
    if risultato["sconosciute"]:
        print(f"Attenzione: codici sconosciuti ignorati: {', '.join(risultato['sconosciute'])}")
    if risultato.get("duplicati"):
        print(f"Attenzione: codici ripetuti nella risposta (vale solo l'ultima riga): "
              f"{', '.join(risultato['duplicati'])}")
    if risultato["mancanti"]:
        print(f"Prove senza esito nella risposta (marcate {NESSUNA_RISPOSTA}):")
        for riga in risultato["mancanti"]:
            print(f"- {riga['codice']} ({riga['studente']})")
    print(f"Tabella per il docente: {risultato['uscita']}")
    print(f"Tabella Excel con testo a capo: {risultato['uscita_xlsx']}")
    if risultato.get("conservati"):
        print(f"Valori del docente conservati dal calcolo precedente: {risultato['conservati']} righe.")
    if risultato.get("feedback_conservati"):
        print(f"Feedback personalizzati dal docente conservati: {risultato['feedback_conservati']} righe.")
    if risultato.get("backup"):
        print(f"Copia di sicurezza della tabella precedente: {len(risultato['backup'])} file "
              f"in {Path(risultato['backup'][0]).parent}")
    print("Compila solo voto_docente, decisione_docente e note_docente: la valutazione resta tua.")
    print("Il file contiene i nomi degli studenti: non condividerlo.")
    if risultato.get("avviso_voto"):
        print(f"Attenzione: {risultato['avviso_voto']}")
    if args.esporta_feedback:
        esito_feedback = esporta_feedback(risultato["uscita"])
        print(f"Schede feedback: {esito_feedback['creati']} file in {esito_feedback['cartella']}")
        if esito_feedback.get("rimossi"):
            print(f"Schede di studenti non piu' in tabella rimosse: {esito_feedback['rimossi']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
