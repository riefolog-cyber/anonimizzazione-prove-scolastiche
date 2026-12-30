#!/usr/bin/env python3
"""Vista strutturata della tabella valutazioni con filtro e dettaglio per studente."""

import contextlib
import csv
import tkinter as tk
from pathlib import Path
from tkinter import ttk

import trascodifica
from comuni import leggi_righe_csv, senza_accenti
from gui_tema import COLORI, FONT_PICCOLO, _mano_sui_pulsanti, _px_zoom, _testata_finestra


class FinestraTabella(tk.Toplevel):
    """Vista strutturata della tabella voti: righe filtrabili e dettaglio per studente."""

    COLONNE = (
        ("codice", "Codice", 70),
        ("studente", "Studente", 180),
        ("voto_ia", "Voto IA", 70),
        ("voto_docente", "Voto docente", 95),
        ("decisione", "Decisione", 110),
        ("stato", "Stato", 150),
    )
    CAMPI_DETTAGLIO = (
        ("Errori", "errori"), ("Omissioni", "omissioni"),
        ("Punti di forza", "punti_di_forza"), ("Feedback proposto", "feedback_proposto"),
        ("Feedback finale", "feedback_finale"), ("Motivazione voto", "motivazione_voto"),
        ("Note docente", "note_docente"),
    )

    def __init__(self, genitore, percorso, righe=None):
        super().__init__(genitore)
        self.percorso = Path(percorso)
        self.title(f"Tabella - {self.percorso.name}")
        self.minsize(880, 560)
        self.configure(bg=COLORI["sfondo"])
        self.transient(genitore)
        self._righe = []
        _testata_finestra(
            self, "Tabella delle valutazioni", str(self.percorso),
            etichetta="Solo locale", colore_etichetta=COLORI["testata_pillola"])

        esterno = ttk.Frame(self, padding=(20, 16, 20, 16))
        esterno.pack(fill="both", expand=True)
        strumenti = ttk.Frame(esterno, style="Strumenti.TFrame", padding=(14, 10))
        strumenti.pack(fill="x", pady=(0, 10))
        ttk.Label(strumenti, text="Filtra", style="EtichettaStrumenti.TLabel").pack(
            side="left", padx=(0, 8))
        self.var_filtro = tk.StringVar()
        self.ent_filtro = ttk.Entry(strumenti, textvariable=self.var_filtro, width=28)
        self.ent_filtro.pack(side="left")
        self.ent_filtro.bind("<Escape>", lambda _evento: self.var_filtro.set(""))
        self._timer_filtro = None
        self.bind("<Destroy>", self._annulla_timer_filtro, add="+")
        self.var_filtro.trace_add("write", lambda *_argomenti: self._pianifica_filtro())
        self.lbl_riepilogo = ttk.Label(strumenti, text="", style="Cerca.TLabel")
        self.lbl_riepilogo.pack(side="right")

        pannello = ttk.Panedwindow(esterno, orient="vertical")
        pannello.pack(fill="both", expand=True)
        elenco = ttk.Frame(pannello, style="Card.TFrame")
        self.tree = ttk.Treeview(
            elenco, columns=tuple(colonna for colonna, _titolo, _larghezza in self.COLONNE),
            show="headings", selectmode="browse")
        for colonna, titolo, larghezza in self.COLONNE:
            self.tree.heading(colonna, text=titolo)
            self.tree.column(colonna, width=_px_zoom(self, larghezza), anchor="w")
        self.tree.pack(side="left", fill="both", expand=True)
        scorri = ttk.Scrollbar(elenco, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scorri.set)
        scorri.pack(side="right", fill="y")
        self.tree.tag_configure("dispari", background=COLORI["superficie_alt"])
        self.tree.bind("<<TreeviewSelect>>", lambda _evento: self._mostra_dettaglio())
        pannello.add(elenco, weight=3)

        dettaglio = ttk.Frame(pannello, style="Card.TFrame")
        self.testo_dettaglio = tk.Text(
            dettaglio, height=8, wrap="word", font=FONT_PICCOLO, relief="flat",
            bg=COLORI["campo"], fg=COLORI["testo"], padx=12, pady=10, state="disabled",
            selectbackground=COLORI["selezione"], selectforeground=COLORI["testo"],
            highlightthickness=1, highlightbackground=COLORI["bordo"])
        self.testo_dettaglio.pack(side="left", fill="both", expand=True)
        scorri_dettaglio = ttk.Scrollbar(dettaglio, command=self.testo_dettaglio.yview)
        self.testo_dettaglio.configure(yscrollcommand=scorri_dettaglio.set)
        scorri_dettaglio.pack(side="right", fill="y")
        pannello.add(dettaglio, weight=2)

        barra = ttk.Frame(esterno)
        barra.pack(fill="x", pady=(10, 0))
        ttk.Button(barra, text="Ricarica", style="Secondario.TButton",
                   command=self._ricarica).pack(side="left")
        ttk.Button(barra, text="Chiudi", style="Primario.TButton",
                   command=self.destroy).pack(side="right")
        self._imposta_righe(righe if righe is not None else self._leggi())
        _mano_sui_pulsanti(self)

    def _leggi(self):
        try:
            return leggi_righe_csv(self.percorso)
        except (OSError, RuntimeError, csv.Error) as errore:
            self.lbl_riepilogo.configure(text=f"Lettura non riuscita: {errore}")
            return []

    def _ricarica(self):
        self._imposta_righe(self._leggi())

    def _imposta_righe(self, righe):
        self._righe = list(righe)
        self._popola()

    @staticmethod
    def _stato_riga(riga):
        voto = bool((riga.get("voto_docente") or "").strip())
        decisione = bool((riga.get("decisione_docente") or "").strip())
        if voto and decisione:
            return "completa"
        if voto:
            return "senza decisione"
        if decisione:
            return "senza voto"
        return "da compilare"

    def _annulla_timer_filtro(self, _evento=None):
        if self._timer_filtro is not None:
            with contextlib.suppress(tk.TclError):
                self.after_cancel(self._timer_filtro)
            self._timer_filtro = None

    def _pianifica_filtro(self):
        """Filtra dopo 150 ms: su 1000 righe il popolamento costa ~44 ms, non va ripetuto a ogni tasto."""
        self._annulla_timer_filtro()
        try:
            self._timer_filtro = self.after(150, self._filtro_programmato)
        except tk.TclError:
            self._timer_filtro = None

    def _filtro_programmato(self):
        # Se invocata a mano mentre un timer e' ancora pendente, annullalo:
        # altrimenti scatterebbe dopo la chiusura della finestra (errore Tcl).
        with contextlib.suppress(tk.TclError):
            if self._timer_filtro is not None:
                self.after_cancel(self._timer_filtro)
        self._timer_filtro = None
        self._popola()

    def _popola(self):
        for elemento in self.tree.get_children():
            self.tree.delete(elemento)
        filtro = senza_accenti(self.var_filtro.get().strip()).casefold()
        mostrate = 0
        for indice, riga in enumerate(self._righe):
            valori = (
                (riga.get("codice") or "").strip(),
                " ".join((riga.get("studente") or "").split()),
                trascodifica._ripristina_cella(riga.get("voto_proposto_ia")).strip(),
                trascodifica._ripristina_cella(riga.get("voto_docente")).strip(),
                trascodifica._ripristina_cella(riga.get("decisione_docente")).strip(),
                self._stato_riga(riga),
            )
            if filtro and filtro not in senza_accenti(" ".join(valori)).casefold():
                continue
            self.tree.insert("", "end", iid=str(indice), values=valori,
                             tags=("dispari",) if mostrate % 2 else ())
            mostrate += 1
        self.lbl_riepilogo.configure(
            text=(f"{mostrate} di {len(self._righe)} righe" if filtro
                  else f"{len(self._righe)} righe"))
        primo = self.tree.get_children()
        if primo:
            self.tree.selection_set(primo[0])
        else:
            self._mostra_dettaglio()

    def _mostra_dettaglio(self):
        selezione = self.tree.selection()
        self.testo_dettaglio.configure(state="normal")
        self.testo_dettaglio.delete("1.0", "end")
        if selezione:
            riga = self._righe[int(selezione[0])]
            testate = [f"{(riga.get('codice') or '').strip()} - "
                       f"{' '.join((riga.get('studente') or '').split())}".strip(" -"),
                       ""]
            for etichetta, campo in self.CAMPI_DETTAGLIO:
                valore = trascodifica._ripristina_cella(riga.get(campo))
                if valore:
                    testate += [f"{etichetta}:", valore, ""]
            self.testo_dettaglio.insert("1.0", "\n".join(testate).rstrip() + "\n")
        self.testo_dettaglio.configure(state="disabled")
