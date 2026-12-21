#!/usr/bin/env python3
"""Profili di valutazione: cartelle in <base>/profili con consegna, griglia e istruzioni.

Un profilo non ha un formato proprietario: e' una cartella con tre file di testo
(consegna.txt, griglia.txt, istruzioni.txt) che la GUI collega in un clic ai percorsi
di consegna, griglia e istruzioni per l'IA. Si modificano con l'editor integrato.
"""

import re
from pathlib import Path

from comuni import NOMI_RISERVATI_WINDOWS, scrivi_testo_sicuro

CARTELLA_PROFILI = "profili"
NOMI_FILE = {
    "consegna": "consegna.txt",
    "griglia": "griglia.txt",
    "istruzioni": "istruzioni.txt",
}


def _cartella_profili(base):
    return Path(base) / CARTELLA_PROFILI


def nome_profilo_sicuro(nome):
    """Nome cartella valido: solo caratteri sicuri, mai nomi riservati di Windows."""
    pulito = re.sub(r"[^0-9A-Za-zÀ-ÖØ-öø-ÿ' _-]+", "_", nome or "").strip(" ._")
    pulito = pulito[:60].strip(" ._")
    if not pulito:
        pulito = "profilo"
    if pulito.upper() in NOMI_RISERVATI_WINDOWS:
        pulito = f"_{pulito}"
    return pulito


def elenco_profili(base):
    """Nomi dei profili disponibili (cartelle che contengono consegna.txt)."""
    cartella = _cartella_profili(base)
    if not cartella.is_dir():
        return []
    try:
        voci = list(cartella.iterdir())
    except OSError:
        return []
    nomi = [voce.name for voce in voci
            if voce.is_dir() and nome_profilo_sicuro(voce.name) == voce.name
            and (voce / NOMI_FILE["consegna"]).exists()]
    return sorted(nomi, key=str.lower)


def percorsi_profilo(base, nome):
    """Percorsi dei tre file del profilo; rifiuta nomi non validi (difesa da percorsi anomali)."""
    if nome_profilo_sicuro(nome) != nome:
        raise ValueError(f"Nome profilo non valido: {nome!r}")
    cartella = _cartella_profili(base) / nome
    return {chiave: cartella / file for chiave, file in NOMI_FILE.items()}


def crea_profilo(base, nome, consegna="", griglia="", istruzioni=""):
    """Crea la cartella del profilo con i tre file di testo; rifiuta i nomi gia' usati."""
    pulito = nome_profilo_sicuro(nome)
    cartella = _cartella_profili(base) / pulito
    if cartella.exists():
        raise FileExistsError(f"Profilo gia' esistente: {pulito}")
    cartella.mkdir(parents=True, exist_ok=False)
    contenuti = {"consegna": consegna, "griglia": griglia, "istruzioni": istruzioni}
    percorsi = {}
    for chiave, file in NOMI_FILE.items():
        testo = (contenuti[chiave] or "").strip()
        scrivi_testo_sicuro(cartella / file, (testo + "\n") if testo else "")
        percorsi[chiave] = cartella / file
    return {"nome": pulito, "cartella": cartella, "percorsi": percorsi}
