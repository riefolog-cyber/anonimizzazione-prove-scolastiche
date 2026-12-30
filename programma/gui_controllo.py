#!/usr/bin/env python3
"""Finestra di Controllo del lotto: verifiche locali pre-condivisione e navigazione."""

import contextlib
import csv
import time
import tkinter as tk
from pathlib import Path
from tkinter import ttk

import anonimizza
import lotto
import trascodifica
from comuni import bundle_chiede_voto, leggi_righe_csv, leggi_testo_limitato, senza_accenti
from gui_tema import (
    COLORI,
    FONT_BASE,
    FONT_PICCOLO,
    _esiste,
    _mano_sui_pulsanti,
    _px_zoom,
    _testata_finestra,
)

CARTELLA_REVISIONE = lotto.CARTELLA_REVISIONE

LIVELLI_CONTROLLO = {"ok": "OK", "attenzione": "Attenzione", "problema": "Da fare"}
# Gravita' per l'ordinamento per esito nel Controllo del lotto (prima i problemi).
LIVELLI_ORDINE = {"problema": 0, "attenzione": 1, "ok": 2}


def _righe_testo(numero, singolare="riga", plurale="righe"):
    """Accordo singolare/plurale per i conteggi mostrati nei controlli."""
    return f"{numero} {singolare if numero == 1 else plurale}"


def dati_controllo(uscita, classe=None, proponi_voto=None, elenco=None):
    """Controlli prima di condividere il file per l'IA e prima di chiudere il lotto.

    Restituisce un elenco di voci {"livello", "titolo", "dettaglio", "consiglio"} con
    livello "ok", "attenzione" o "problema". Legge solo file locali del lotto.
    """
    uscita = Path(uscita)
    voci = []

    def aggiungi(livello, titolo, dettaglio, consiglio=""):
        voci.append({"livello": livello, "titolo": titolo,
                     "dettaglio": dettaglio, "consiglio": consiglio})

    percorso_mappa = uscita / lotto.FILE_MAPPA
    try:
        mappa = lotto.leggi_mappa(percorso_mappa)
    except (OSError, RuntimeError):
        mappa = {}
    codici = [riga["codice"] for riga in mappa.values()]
    cifrata = (uscita / lotto.FILE_MAPPA_CIFRATA).is_file()
    stati = lotto.stati_prove(uscita / CARTELLA_REVISIONE, codici) if codici else {}
    pronte = sum(1 for stato in stati.values() if stato == "pronta")
    escluse = sum(1 for stato in stati.values() if stato == "esclusa")
    mancanti = len(codici) - pronte - escluse
    if not codici and cifrata:
        aggiungi("problema", "Prove",
                 "Mappa cifrata: le prove non sono visibili.",
                 "Premi 'Decifra mappa' con la password.")
    elif not codici:
        aggiungi("problema", "Prove", "Nessuna prova in mappa.",
                 "Premi '1) Anonimizza le prove'.")
    elif mancanti > 0:
        aggiungi("problema", "Testi in revisione",
                 f"{_righe_testo(mancanti, 'prova senza testo', 'prove senza testo')} "
                 f"in revisione/ (pronte {pronte}, escluse {escluse}).",
                 "Esegui di nuovo il punto 1.")
    else:
        aggiungi("ok", "Testi in revisione",
                 f"{pronte} testi pronti, {escluse} escluse dal docente.")
    if pronte and not cifrata:
        try:
            esito_scan = lotto.scansione_privacy(uscita, classe=classe, elenco=elenco)
        except (OSError, RuntimeError):
            aggiungi("attenzione", "Nomi e dati nei testi",
                     "Scansione non riuscita (classe.txt o termini extra illeggibili).",
                     "Controlla i percorsi e riprova.")
        else:
            trovate = esito_scan["segnalazioni"]
            if trovate:
                coinvolti = sorted({voce["codice"] for voce in trovate})
                elenco_codici = ", ".join(coinvolti[:5]) + (" ..." if len(coinvolti) > 5 else "")
                aggiungi("problema", "Nomi e dati nei testi",
                         f"{_righe_testo(len(trovate), 'elemento', 'elementi')} in "
                         f"{_righe_testo(len(coinvolti), 'testo', 'testi')}: {elenco_codici}.",
                         "Apri 'Scansiona privacy' e correggi.")
            else:
                extra = " o termine extra" if elenco else ""
                aggiungi("ok", "Nomi e dati nei testi",
                         f"Nessun nome, dato personale{extra} nei testi.")
    percorso_classe = None
    if isinstance(classe, (str, Path)) and str(classe).strip():
        try:
            percorso_classe = Path(classe)
        except (OSError, ValueError):
            percorso_classe = None
    if percorso_classe is None:
        aggiungi("attenzione", "Elenco studenti",
                 "Nessun elenco studenti indicato: l'abbinamento codice-studente sara' manuale.",
                 "Indica classe.txt in Percorsi (o importa l'elenco).")
    elif not _esiste(percorso_classe):
        aggiungi("problema", "Elenco studenti",
                 f"File non trovato: {percorso_classe}.",
                 "Correggi il percorso o importa l'elenco da CSV/Excel.")
    else:
        try:
            nomi_classe = lotto.carica_classe(percorso_classe)
        except (OSError, RuntimeError, ValueError):
            aggiungi("problema", "Elenco studenti",
                     f"Elenco non leggibile: {percorso_classe.name}.",
                     "Controlla il file o reimportalo da CSV/Excel.")
        else:
            copie_elenco = lotto.elenco_backup_classe(uscita)
            if not nomi_classe:
                aggiungi("problema", "Elenco studenti",
                         f"Nessun nome in {percorso_classe.name}.",
                         "Aggiungi i nomi o reimporta l'elenco da CSV/Excel.")
            else:
                try:
                    modifica = time.strftime("%d/%m/%Y %H:%M",
                                             time.localtime(percorso_classe.stat().st_mtime))
                except OSError:
                    modifica = "sconosciuta"
                stato_copie = (f"backup dell'elenco: {len(copie_elenco)}" if copie_elenco
                               else "nessun backup dell'elenco")
                aggiungi("ok", "Elenco studenti",
                         f"{len(nomi_classe)} nomi in {percorso_classe.name}, "
                         f"ultima modifica {modifica}, {stato_copie}.")
    da_abbinare = [riga["codice"] for riga in mappa.values()
                   if (riga.get("studente") or "").strip().upper() == "DA_ABBINARE"]
    if da_abbinare:
        codici_da_abbinare = ", ".join(da_abbinare[:6]) + (" ..." if len(da_abbinare) > 6 else "")
        aggiungi("attenzione", "Abbinamenti",
                 f"{len(da_abbinare)} codici da abbinare: {codici_da_abbinare}.",
                 "Riga -> 'Studente...'.")
    elif codici:
        aggiungi("ok", "Abbinamenti", "Ogni codice e' abbinato a uno studente.")

    percorso_bundle = uscita / lotto.FILE_BUNDLE
    if percorso_bundle.is_file():
        try:
            testo_bundle = leggi_testo_limitato(percorso_bundle, lotto.MAX_TESTO_BUNDLE,
                                                "file per l'IA")
        except (OSError, RuntimeError):
            testo_bundle = ""
        if proponi_voto is not None:
            ha_voto = bundle_chiede_voto(percorso_bundle)
            if ha_voto is not None and ha_voto != bool(proponi_voto):
                aggiungi("attenzione", "File per l'IA",
                         "Non allineato alla casella 'proposta di voto'.",
                         "Rigeneralo con il punto 2.")
            else:
                aggiungi("ok", "File per l'IA",
                         "Allineato alla casella 'proposta di voto'.")
        else:
            aggiungi("ok", "File per l'IA", "Creato.")
        nomi = []
        classe_leggibile = False
        if classe:
            try:
                percorso_classe = Path(classe)
                classe_leggibile = percorso_classe.is_file()
                if classe_leggibile:
                    nomi = lotto.trova_studenti(testo_bundle,
                                                lotto.carica_classe(percorso_classe))
            except (OSError, ValueError, RuntimeError):
                classe_leggibile = False
        residui = anonimizza.dati_personali_residui(testo_bundle)
        if nomi or residui:
            parti = []
            if nomi:
                elenco_nomi = ", ".join(nomi[:4]) + (" ..." if len(nomi) > 4 else "")
                parti.append(f"Nomi della classe nel file: {elenco_nomi}")
            if residui:
                esempi = ", ".join(f"{categoria}: {valore}" for categoria, valore in residui[:3])
                parti.append(f"Dati personali residui: {esempi}")
            aggiungi("problema", "Dati nel file per l'IA",
                     "; ".join(parti) + ".",
                     "Correggi revisione/, rigenera il punto 2.")
        elif not classe_leggibile:
            aggiungi("attenzione", "Dati nel file per l'IA",
                     "Controllo dei nomi non eseguito (classe.txt).",
                     "Indica classe.txt e aggiorna.")
        else:
            aggiungi("ok", "Dati nel file per l'IA",
                     "Nessun nome della classe o dato personale residuo.")
    else:
        aggiungi("problema" if pronte else "attenzione", "File per l'IA",
                 "Non ancora creato.",
                 "Conferma la revisione e premi il punto 2.")

    percorso_tabella = uscita / lotto.FILE_VALUTAZIONI
    if not percorso_tabella.is_file():
        aggiungi("attenzione", "Tabella voti", "Non ancora creata.",
                 "Incolla la risposta dell'IA e premi '3) Crea la tabella finale'.")
    else:
        try:
            righe = leggi_righe_csv(percorso_tabella)
        except (OSError, RuntimeError, csv.Error):
            righe = None
        if righe is None:
            aggiungi("problema", "Tabella voti", "Tabella non leggibile.",
                     "Rigenerala con il punto 3 (la tabella attuale va in backup/).")
        elif not righe:
            aggiungi("attenzione", "Tabella voti", "La tabella non contiene righe.",
                     "Ricreala con il punto 3.")
        else:
            riepilogo = trascodifica.riepilogo_tabella(righe)
            senza_esito = sum(1 for riga in righe
                              if (riga.get("errori") or "").strip() == trascodifica.NESSUNA_RISPOSTA)
            questioni = []
            if senza_esito:
                questioni.append(
                    f"{_righe_testo(senza_esito)} senza esito dalla risposta IA")
            if riepilogo["voti_docente_non_validi"]:
                questioni.append(f"{riepilogo['voti_docente_non_validi']} voti non numerici")
            if riepilogo["decisione_senza_voto"]:
                questioni.append(
                    f"{riepilogo['decisione_senza_voto']} con decisione ma senza voto")
            if riepilogo["voto_senza_decisione"]:
                questioni.append(
                    f"{riepilogo['voto_senza_decisione']} con voto ma senza decisione")
            if questioni:
                aggiungi("attenzione", "Tabella voti",
                         "; ".join(questioni) + ".",
                         "Completa in Excel, poi 'Importa da Excel'.")
            else:
                aggiungi("ok", "Tabella voti",
                         f"{riepilogo['righe']} righe, "
                         f"{riepilogo['con_voto_docente']} con voto del docente.")
        if trascodifica.tabella_excel_piu_recente(uscita):
            aggiungi("attenzione", "Excel e tabella CSV",
                     "Excel salvato dopo il CSV: modifiche non in tabella.",
                     "Premi 'Importa da Excel' (con backup).")

    if cifrata:
        aggiungi("ok", "Mappa dei nomi", "Mappa cifrata (serve la password).")
    elif percorso_mappa.is_file():
        aggiungi("attenzione", "Mappa dei nomi",
                 "Mappa codici-nomi in chiaro, solo in locale.",
                 "Valuta 'Cifra mappa' se il PC e' condiviso.")
    else:
        aggiungi("attenzione", "Mappa dei nomi", "Mappa assente.", "Esegui il punto 1.")
    return voci


class FinestraControllo(tk.Toplevel):
    """Elenco dei controlli del lotto, con esito e cosa fare per ogni punto."""

    COLONNE = (("esito", "Esito", 84), ("controllo", "Controllo", 160),
               ("dettaglio", "Situazione", 390), ("consiglio", "Cosa fare", 280))

    def __init__(self, genitore, uscita, classe=None, proponi_voto=None, elenco=None,
                 al_apri_elenco=None, azioni=None):
        super().__init__(genitore)
        self.title("Controllo del lotto")
        self.minsize(940, 440)
        self.configure(bg=COLORI["sfondo"])
        self.transient(genitore)
        self.uscita = Path(uscita)
        self.classe = classe
        self.proponi_voto = proponi_voto
        self.elenco = elenco
        self.al_apri_elenco = al_apri_elenco
        # Azioni collegate alle righe (per titolo del controllo): doppio clic o Invio.
        self.azioni = dict(azioni or {})
        if al_apri_elenco is not None:
            self.azioni.setdefault("Elenco studenti", al_apri_elenco)
        self._voci = []
        self._ordina_per_esito = False
        _testata_finestra(
            self, "Controllo del lotto",
            "Verifiche prima di condividere il file per l'IA e prima di chiudere il lotto",
            etichetta="Solo locale", colore_etichetta=COLORI["testata_pillola"])

        esterno = ttk.Frame(self, padding=(20, 16, 20, 16))
        esterno.pack(fill="both", expand=True)
        self.lbl_riepilogo = tk.Label(esterno, text="", bg=COLORI["sfondo"],
                                      fg=COLORI["testo"], font=FONT_BASE, anchor="w",
                                      justify="left", wraplength=820)
        self.lbl_riepilogo.pack(fill="x", pady=(0, 10))
        # Filtri: ricerca nel testo e "solo problemi e attenzioni".
        filtri = ttk.Frame(esterno, style="Strumenti.TFrame", padding=(12, 9))
        filtri.pack(fill="x", pady=(0, 10))
        ttk.Label(filtri, text="Cerca nei controlli", style="EtichettaStrumenti.TLabel").pack(
            side="left", padx=(0, 8))
        self.var_filtro = tk.StringVar()
        self.ent_filtro = ttk.Entry(filtri, textvariable=self.var_filtro, width=30)
        self.ent_filtro.pack(side="left")
        self.ent_filtro.bind("<Escape>", lambda _evento: self._pulisci_filtro())
        self.var_solo_problemi = tk.BooleanVar(value=False)
        ttk.Checkbutton(filtri, text="Solo problemi e attenzioni",
                        variable=self.var_solo_problemi, style="Strumenti.TCheckbutton",
                        command=self._popola).pack(side="left", padx=(12, 0))
        self.lbl_filtro = ttk.Label(filtri, text="", style="TenueStrumenti.TLabel")
        self.lbl_filtro.pack(side="right")
        self.var_filtro.trace_add("write", lambda *_argomenti: self._popola())
        cornice = ttk.Frame(esterno, style="Card.TFrame")
        cornice.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(cornice, columns=tuple(c for c, _t, _l in self.COLONNE),
                                 show="headings", selectmode="browse", height=8,
                                 style="Controllo.Treeview")
        for colonna, titolo, larghezza in self.COLONNE:
            self.tree.heading(colonna, text=titolo)
            self.tree.column(colonna, width=_px_zoom(self, larghezza), anchor="w",
                             stretch=colonna in ("dettaglio", "consiglio"))
        # Clic sull'intestazione "Esito": mette in cima i problemi (secondo clic: ordine originale).
        self.tree.heading("esito", command=self._alterna_ordinamento)
        self.tree.pack(side="left", fill="both", expand=True)
        scorri = ttk.Scrollbar(cornice, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scorri.set)
        scorri.pack(side="right", fill="y")
        self.tree.tag_configure("ok", foreground=COLORI["ok"])
        self.tree.tag_configure("attenzione", foreground=COLORI["attenzione"])
        self.tree.tag_configure("problema", foreground=COLORI["errore"])
        self.tree.tag_configure("dispari", background=COLORI["superficie_alt"])
        # Doppio clic (o Invio) sulla riga "Elenco studenti": apre l'elenco o i suoi backup.
        self.tree.bind("<Double-1>", self._apri_riga)
        self.tree.bind("<Return>", lambda _evento: self._apri_riga())
        if self.azioni:
            # Cursore a mano solo sulle righe con un'azione: si vede dove il doppio clic funziona.
            self.tree.bind("<Motion>", self._aggiorna_cursore)
            self.tree.bind("<Leave>", lambda _evento: self.tree.configure(cursor=""))

        barra = ttk.Frame(esterno)
        barra.pack(fill="x", pady=(10, 0))
        ttk.Button(barra, text="Aggiorna", style="Secondario.TButton",
                   command=self._aggiorna).pack(side="left")
        if self.azioni:
            tk.Label(barra, text="Doppio clic (o Invio) su una riga per aprirla",
                     bg=COLORI["sfondo"], fg=COLORI["testo_tenue"],
                     font=FONT_PICCOLO).pack(side="left", padx=(12, 0))
        ttk.Button(barra, text="Chiudi", style="Primario.TButton",
                   command=self.destroy).pack(side="right")
        self.bind("<Escape>", lambda _evento: self.destroy())
        self._aggiorna()
        _mano_sui_pulsanti(self)

    def _voce_di_riga(self, riga):
        """Voce di dati della riga della tabella (l'iid e' l'indice in self._voci)."""
        try:
            indice = int(riga)
        except (TypeError, ValueError):
            return None
        return self._voci[indice] if 0 <= indice < len(self._voci) else None

    def _apri_riga(self, evento=None):
        """Apre l'azione collegata alla riga (doppio clic o Invio), se ce n'e' una."""
        if not self.azioni:
            return
        if evento is not None and getattr(evento, "y", None) is not None:
            # Doppio clic: vale solo la riga sotto il puntatore (l'area vuota non fa nulla).
            riga = self.tree.identify_row(evento.y)
        else:
            selezione = self.tree.selection()
            riga = selezione[0] if selezione else None
        voce = self._voce_di_riga(riga) if riga else None
        if voce is None:
            return
        azione = self.azioni.get(voce["titolo"])
        if azione is not None:
            azione()

    def _aggiorna_cursore(self, evento):
        """Cursore a mano sulle righe che hanno un'azione (doppio clic o Invio)."""
        if not self.azioni:
            return
        voce = self._voce_di_riga(self.tree.identify_row(evento.y))
        cursore = "hand2" if voce is not None and voce["titolo"] in self.azioni else ""
        with contextlib.suppress(tk.TclError):
            self.tree.configure(cursor=cursore)

    def _pulisci_filtro(self):
        """Svuota ricerca e casella 'Solo problemi e attenzioni'."""
        self.var_filtro.set("")
        self.var_solo_problemi.set(False)
        self._popola()
        return "break"

    def _alterna_ordinamento(self):
        """Ordina per esito (prima i problemi) oppure torna all'ordine originale."""
        self._ordina_per_esito = not self._ordina_per_esito
        self.tree.heading("esito",
                          text="Esito " + ("\u25b2" if self._ordina_per_esito else ""))
        self._popola()

    def _voci_visibili(self):
        """Voci da mostrare secondo filtro testuale, 'solo problemi' e ordinamento."""
        testo = senza_accenti(self.var_filtro.get().strip()).casefold()
        solo_problemi = bool(self.var_solo_problemi.get())
        voci = list(enumerate(self._voci))
        if solo_problemi:
            voci = [(i, v) for i, v in voci if v["livello"] in ("problema", "attenzione")]
        if testo:
            voci = [(i, v) for i, v in voci
                    if testo in senza_accenti(
                        " ".join((v["titolo"], v["dettaglio"], v["consiglio"]))).casefold()]
        if self._ordina_per_esito:
            voci.sort(key=lambda coppia: (LIVELLI_ORDINE.get(coppia[1]["livello"], 9), coppia[0]))
        return voci

    def _aggiorna(self):
        """Rilegge i controlli dal disco e riempie la tabella."""
        try:
            self._voci = dati_controllo(self.uscita, classe=self.classe,
                                        proponi_voto=self.proponi_voto, elenco=self.elenco)
        except (OSError, RuntimeError) as errore:
            self._voci = [{"livello": "problema", "titolo": "Controllo",
                           "dettaglio": f"Non riuscito: {errore}", "consiglio": ""}]
        problemi = sum(1 for voce in self._voci if voce["livello"] == "problema")
        attenzioni = sum(1 for voce in self._voci if voce["livello"] == "attenzione")
        if problemi:
            testo = f"{problemi} punti da sistemare prima di condividere o chiudere il lotto."
        elif attenzioni:
            testo = f"Nessun blocco: {attenzioni} punti da controllare."
        else:
            testo = "Tutto in ordine: il lotto e' pronto."
        self.lbl_riepilogo.configure(text=testo)
        self._popola()

    def _popola(self):
        """Mostra le righe filtrate; gli iid restano l'indice in self._voci."""
        for elemento in self.tree.get_children():
            self.tree.delete(elemento)
        visibili = self._voci_visibili()
        for posizione, (indice, voce) in enumerate(visibili):
            etichetta = LIVELLI_CONTROLLO.get(voce["livello"], "OK")
            tags = [voce["livello"]] + (["dispari"] if posizione % 2 else [])
            self.tree.insert("", "end", iid=str(indice),
                             values=(etichetta, voce["titolo"],
                                     voce["dettaglio"], voce["consiglio"]),
                             tags=tuple(tags))
        if len(visibili) == len(self._voci):
            self.lbl_filtro.configure(text=f"{len(self._voci)} controlli")
        else:
            self.lbl_filtro.configure(
                text=f"mostrati {len(visibili)} di {len(self._voci)} controlli")
