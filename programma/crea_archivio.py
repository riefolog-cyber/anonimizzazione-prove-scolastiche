#!/usr/bin/env python3
"""Copia di sicurezza locale del progetto: uno zip datato con i file del programma.

Non usa git e non modifica il progetto: legge i file del progetto e scrive uno zip in
"archivi/" (oppure nel percorso indicato con --uscita). Nella struttura normale (cartella
principale con avvia_gui.bat e sottocartella programma/) l'archivio contiene avvia_gui.bat
e programma/: estratto, il progetto riparte con un doppio clic sullo stesso .bat.
Restano fuori le cache (__pycache__, .ruff_cache, .pytest_cache, .vulture_cache), i file
locali (impostazioni_gui.json, *.autosave, *.pyc), i temporanei e la cartella archivi/.
Gli archivi gia' creati non vengono toccati.
"""

import argparse
import contextlib
import io
import sys
import time
import zipfile
from pathlib import Path

from comuni import VERSIONE, scrivi_bytes_sicuro

CARTELLA_ARCHIVI = "archivi"
NOMI_ESCLUSI = {".git", "__pycache__", ".ruff_cache", ".pytest_cache", ".vulture_cache",
                CARTELLA_ARCHIVI, "impostazioni_gui.json", "Thumbs.db", "desktop.ini"}
SUFFISSI_ESCLUSI = (".pyc", ".pyo", ".autosave", ".zip")
PREFISSI_ESCLUSI = (".tmp-", "~$")
PREFISSO_ARCHIVIO = "progetto-"
MAX_ARCHIVI = 5  # quanti zip conservare in archivi/ (i piu' recenti)
_CARTELLA_SCRIPT = Path(__file__).resolve().parent


def _da_includere(percorso, base):
    """True se il file fa parte del progetto (niente cache, preferenze locali o archivi)."""
    relativo = percorso.relative_to(base)
    if any(parte in NOMI_ESCLUSI for parte in relativo.parts):
        return False
    return not (relativo.name.endswith(SUFFISSI_ESCLUSI)
                or relativo.name.startswith(PREFISSI_ESCLUSI))


def cartella_progetto():
    """Radice del progetto: la cartella con avvia_gui.bat e la sottocartella programma/.

    Se lo script non sta in una cartella "programma" con sopra avvia_gui.bat (es. copia
    sciolta), vale la cartella dello script stesso.
    """
    if (_CARTELLA_SCRIPT.name == "programma"
            and (_CARTELLA_SCRIPT.parent / "avvia_gui.bat").is_file()):
        return _CARTELLA_SCRIPT.parent
    return _CARTELLA_SCRIPT


def cartella_archivi(base=None):
    """Cartella degli zip: "archivi" del programma (programma/archivi nella struttura normale)."""
    base = Path(base) if base else cartella_progetto()
    radice = _CARTELLA_SCRIPT if base == _CARTELLA_SCRIPT.parent else base
    return radice / CARTELLA_ARCHIVI


def file_progetto(base=None):
    """File del progetto da mettere nell'archivio, in ordine stabile."""
    base = Path(base) if base else cartella_progetto()
    return sorted(percorso for percorso in base.rglob("*")
                  if percorso.is_file() and not percorso.is_symlink()
                  and _da_includere(percorso, base))


def pota_archivi(cartella, massimo=MAX_ARCHIVI):
    """Tiene solo i 'massimo' zip piu' recenti creati dal programma (progetto-*.zip).

    Restituisce quanti archivi vecchi sono stati rimossi; gli altri file non si toccano.
    """
    cartella = Path(cartella)
    try:
        file = [percorso for percorso in cartella.glob(f"{PREFISSO_ARCHIVIO}*.zip")
                if percorso.is_file() and not percorso.is_symlink()]
    except OSError:
        return 0

    def _data(percorso):
        try:
            return percorso.stat().st_mtime
        except OSError:
            return 0.0

    rimossi = 0
    for vecchio in sorted(file, key=_data, reverse=True)[massimo:]:
        with contextlib.suppress(OSError):
            vecchio.unlink()
            rimossi += 1
    return rimossi


def crea_archivio(destinazione=None, base=None):
    """Crea lo zip datato del progetto; restituisce {"archivio", "file", "byte", "rimossi"}.

    Nella struttura normale l'archivio contiene avvia_gui.bat e la cartella programma/ e
    viene scritto in programma/archivi; con `base` esplicito l'archivio e' relativo a quella
    cartella (usato dai test). Nella cartella degli archivi restano i piu' recenti
    (MAX_ARCHIVI): i progetto-*.zip piu' vecchi vengono rimossi.
    """
    base = Path(base) if base else cartella_progetto()
    cartella = cartella_archivi(base)
    if destinazione is None:
        cartella.mkdir(parents=True, exist_ok=True)
        base_nome = f"{PREFISSO_ARCHIVIO}{time.strftime('%Y%m%d-%H%M%S')}"
        destinazione = cartella / f"{base_nome}.zip"
        contatore = 1
        while destinazione.exists():  # due copie nello stesso secondo non si sovrascrivono
            destinazione = cartella / f"{base_nome}_{contatore}.zip"
            contatore += 1
    destinazione = Path(destinazione)
    contenitore = io.BytesIO()
    file_aggiunti = 0
    with zipfile.ZipFile(contenitore, "w", zipfile.ZIP_DEFLATED) as archivio:
        for percorso in file_progetto(base):
            archivio.write(percorso, percorso.relative_to(base).as_posix())
            file_aggiunti += 1
    dati = contenitore.getvalue()
    scrivi_bytes_sicuro(destinazione, dati)
    rimossi = 0
    # Rotazione solo nella cartella degli archivi del programma (non dove l'utente salva a mano).
    if destinazione.parent == cartella:
        rimossi = pota_archivi(cartella)
    return {"archivio": destinazione, "file": file_aggiunti, "byte": len(dati),
            "rimossi": rimossi}


def main():
    parser = argparse.ArgumentParser(
        description="Crea uno zip locale e datato con i file del programma (copia di sicurezza).")
    parser.add_argument("--uscita", help="file .zip da creare (default: archivi/progetto-<data>.zip)")
    parser.add_argument("--percorso", action="store_true",
                        help="stampa solo il percorso dell'archivio creato (usato da pubblica.bat)")
    args = parser.parse_args()
    try:
        esito = crea_archivio(args.uscita)
    except OSError as errore:
        print(f"Errore: {errore}", file=sys.stderr)
        return 2
    if args.percorso:
        print(esito["archivio"])
        return 0
    print(f"Copia di sicurezza creata (v{VERSIONE}): {esito['archivio']} "
          f"({esito['file']} file, {esito['byte']} byte)")
    if esito["rimossi"]:
        print(f"Archivi vecchi rimossi: {esito['rimossi']} (restano i {MAX_ARCHIVI} piu' recenti)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
