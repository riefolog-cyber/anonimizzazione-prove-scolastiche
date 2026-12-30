#!/usr/bin/env python3
"""Finestre di ricerca/sostituzione in blocco e scansione privacy dei testi di revisione."""

import contextlib
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

import lotto
from gui_controllo import _righe_testo
from gui_tema import (
    COLORI,
    FONT_BASE,
    FONT_PICCOLO,
    _mano_sui_pulsanti,
    _px_zoom,
    _testata_finestra,
)


class FinestraCercaRevisione(tk.Toplevel):
    """Cerca un testo in tutti i testi di revisione/ e lo sostituisce in blocco."""

    COLONNE = (("codice", "Codice", 90), ("occorrenze", "Occorrenze", 100),
               ("esempio", "Prima riga trovata", 520))

    def __init__(self, genitore, uscita, al_dopo=None):
        super().__init__(genitore)
        self.title("Cerca e sostituisci nelle prove")
        self.minsize(760, 480)
        self.configure(bg=COLORI["sfondo"])
        self.transient(genitore)
        self.uscita = Path(uscita)
        self.al_dopo = al_dopo
        self._risultati = []
        self._termine_cercato = None
        self._ignora_cercato = True
        _testata_finestra(
            self, "Cerca nelle prove",
            "Cerca e sostituisci in tutti i testi di revisione/ (le prove escluse restano intatte)",
            etichetta="Solo locale", colore_etichetta=COLORI["testata_pillola"])

        esterno = ttk.Frame(self, padding=(20, 16, 20, 16))
        esterno.pack(fill="both", expand=True)
        strumenti = ttk.Frame(esterno, style="Strumenti.TFrame", padding=(14, 10))
        strumenti.pack(fill="x", pady=(0, 10))
        riga1 = ttk.Frame(strumenti, style="Strumenti.TFrame")
        riga1.pack(fill="x")
        ttk.Label(riga1, text="Trova", style="EtichettaStrumenti.TLabel").pack(
            side="left", padx=(0, 8))
        self.var_trova = tk.StringVar()
        self.ent_trova = ttk.Entry(riga1, textvariable=self.var_trova, width=34)
        self.ent_trova.pack(side="left")
        self.ent_trova.bind("<Return>", lambda _evento: self._cerca())
        self.var_ignora = tk.BooleanVar(value=True)
        ttk.Checkbutton(riga1, text="Ignora maiuscole e minuscole", variable=self.var_ignora,
                        style="Strumenti.TCheckbutton").pack(side="left", padx=(12, 0))
        # Se il termine o l'opzione cambiano, i risultati mostrati non sono piu' validi:
        # serve di nuovo "Cerca".
        self.var_trova.trace_add("write", lambda *_argomenti: self._termine_cambiato())
        self.var_ignora.trace_add("write", lambda *_argomenti: self._opzioni_cambiate())
        riga2 = ttk.Frame(strumenti, style="Strumenti.TFrame")
        riga2.pack(fill="x", pady=(8, 0))
        ttk.Label(riga2, text="Sostituisci con", style="EtichettaStrumenti.TLabel").pack(
            side="left", padx=(0, 8))
        self.var_sostituisci = tk.StringVar()
        self.ent_sostituisci = ttk.Entry(riga2, textvariable=self.var_sostituisci, width=34)
        self.ent_sostituisci.pack(side="left")
        self.btn_cerca = ttk.Button(riga2, text="Cerca", style="Secondario.TButton",
                                    command=self._cerca)
        self.btn_cerca.pack(side="left", padx=(12, 0))
        self.btn_sostituisci = ttk.Button(riga2, text="Sostituisci in tutte le prove",
                                          style="Secondario.TButton",
                                          command=self._sostituisci, state="disabled")
        self.btn_sostituisci.pack(side="left", padx=(8, 0))

        cornice = ttk.Frame(esterno, style="Card.TFrame")
        cornice.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(cornice, columns=tuple(c for c, _t, _l in self.COLONNE),
                                 show="headings", selectmode="browse", height=6)
        for colonna, titolo, larghezza in self.COLONNE:
            self.tree.heading(colonna, text=titolo)
            self.tree.column(colonna, width=_px_zoom(self, larghezza), anchor="w")
        self.tree.pack(side="left", fill="both", expand=True)
        scorri = ttk.Scrollbar(cornice, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scorri.set)
        scorri.pack(side="right", fill="y")
        self.tree.tag_configure("dispari", background=COLORI["superficie_alt"])

        barra = ttk.Frame(esterno)
        barra.pack(fill="x", pady=(10, 0))
        self.lbl_esito = tk.Label(barra, text="Scrivi un testo e premi Cerca.", bg=COLORI["sfondo"],
                                  fg=COLORI["testo_tenue"], font=FONT_PICCOLO, anchor="w",
                                  justify="left", wraplength=520)
        self.lbl_esito.pack(side="left", fill="x", expand=True)
        ttk.Button(barra, text="Chiudi", style="Primario.TButton",
                   command=self.destroy).pack(side="right")
        self.bind("<Escape>", lambda _evento: self.destroy())
        self.ent_trova.focus_set()
        _mano_sui_pulsanti(self)

    def _mostra_risultati(self):
        for elemento in self.tree.get_children():
            self.tree.delete(elemento)
        for indice, voce in enumerate(self._risultati):
            self.tree.insert("", "end", iid=str(indice),
                             values=(voce["codice"], voce["occorrenze"], voce["esempio"]),
                             tags=("dispari",) if indice % 2 else ())

    def _termine_cambiato(self):
        """Il termine da cercare e' cambiato: disattiva la sostituzione finche' non si cerca."""
        if self.var_trova.get() == self._termine_cercato:
            return
        with contextlib.suppress(tk.TclError):
            self.btn_sostituisci.configure(state="disabled")
            if self._termine_cercato is not None:
                self.lbl_esito.configure(
                    text="Termine cambiato: premi Cerca per aggiornare i risultati.")

    def _opzioni_cambiate(self):
        """Ignora maiuscole cambiato: i risultati mostrati non sono piu' validi."""
        if bool(self.var_ignora.get()) == self._ignora_cercato:
            return
        with contextlib.suppress(tk.TclError):
            self.btn_sostituisci.configure(state="disabled")
            if self._termine_cercato is not None:
                self.lbl_esito.configure(
                    text="Opzioni cambiate: premi Cerca per aggiornare i risultati.")

    def _cerca(self):
        termine = self.var_trova.get()
        self._termine_cercato = termine
        self._ignora_cercato = bool(self.var_ignora.get())
        try:
            self._risultati = lotto.cerca_in_revisione(
                self.uscita, termine, bool(self.var_ignora.get()))
        except (OSError, RuntimeError) as errore:
            self._risultati = []
            self._mostra_risultati()
            self.lbl_esito.configure(text=str(errore))
            self.btn_sostituisci.configure(state="disabled")
            return self._risultati
        self._mostra_risultati()
        totale = sum(voce["occorrenze"] for voce in self._risultati)
        if not self._risultati:
            self.lbl_esito.configure(text="Nessuna occorrenza trovata nei testi in revisione/.")
        else:
            self.lbl_esito.configure(
                text=(f"{totale} occorrenze in {len(self._risultati)} file. "
                      "La sostituzione copia prima i testi in backup/."))
        self.btn_sostituisci.configure(
            state="normal" if self._risultati and self.var_trova.get().strip() else "disabled")
        return self._risultati

    def _sostituisci(self):
        termine = self.var_trova.get()
        if not termine.strip():
            return
        nuovo = self.var_sostituisci.get()
        if termine == nuovo:
            messagebox.showinfo(
                "Sostituzione in blocco",
                "Il testo da cercare e quello di sostituzione sono uguali: nessuna modifica.",
                parent=self)
            return
        if (termine != self._termine_cercato or not self._risultati
                or bool(self.var_ignora.get()) != self._ignora_cercato):
            # Ricalcola sempre per il termine/opzioni attuali: i numeri del riepilogo restano veri.
            self._cerca()
        if not self._risultati:
            return
        totale = sum(voce["occorrenze"] for voce in self._risultati)
        elenco = ", ".join(voce["codice"] for voce in self._risultati[:12])
        altro = f" e altri {len(self._risultati) - 12}" if len(self._risultati) > 12 else ""
        if not messagebox.askyesno(
                "Sostituzione in blocco",
                f"Sostituire {termine!r} con {nuovo!r} in {totale} "
                f"occorrenze ({len(self._risultati)} file: {elenco}{altro})?\n\n"
                "I testi attuali vengono prima copiati in backup/. "
                "Dopo la sostituzione va rigenerato il file per l'IA (punto 2).", parent=self):
            return
        try:
            esito = lotto.sostituisci_in_revisione(
                self.uscita, termine, nuovo, bool(self.var_ignora.get()))
        except (OSError, RuntimeError) as errore:
            messagebox.showerror("Sostituzione non riuscita", str(errore), parent=self)
            return
        self._cerca()
        self.lbl_esito.configure(
            text=(f"Sostituite {esito['sostituzioni']} occorrenze in {esito['file']} file "
                  f"(copie originali in backup/). Rigenera il file per l'IA (punto 2)."))
        if self.al_dopo:
            self.al_dopo()


class FinestraScansionePrivacy(tk.Toplevel):
    """Scansione dei testi di revisione: nomi della classe, dati personali, termini extra."""

    COLONNE = (("codice", "Codice", 80), ("riga", "Riga", 55), ("tipo", "Tipo", 120),
               ("trovato", "Trovato", 170), ("testo", "Riga del testo", 330))

    def __init__(self, genitore, uscita, classe=None, elenco=None, al_apri=None):
        super().__init__(genitore)
        self.title("Scansione testi in revisione")
        self.minsize(820, 480)
        self.configure(bg=COLORI["sfondo"])
        self.transient(genitore)
        self.uscita = Path(uscita)
        self.classe = classe
        self.elenco = elenco
        self.al_apri = al_apri
        self._segnalazioni = []
        _testata_finestra(
            self, "Scansione testi in revisione",
            "Nomi della classe, dati personali e termini extra nei testi di revisione/",
            etichetta="Solo locale", colore_etichetta=COLORI["testata_pillola"])

        esterno = ttk.Frame(self, padding=(20, 16, 20, 16))
        esterno.pack(fill="both", expand=True)
        self.lbl_riepilogo = tk.Label(esterno, text="", bg=COLORI["sfondo"], fg=COLORI["testo"],
                                      font=FONT_BASE, anchor="w", justify="left",
                                      wraplength=760)
        self.lbl_riepilogo.pack(fill="x", pady=(0, 10))
        cornice = ttk.Frame(esterno, style="Card.TFrame")
        cornice.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(cornice, columns=tuple(c for c, _t, _l in self.COLONNE),
                                 show="headings", selectmode="browse", height=9,
                                 style="Controllo.Treeview")
        for colonna, titolo, larghezza in self.COLONNE:
            self.tree.heading(colonna, text=titolo)
            self.tree.column(colonna, width=_px_zoom(self, larghezza), anchor="w",
                             stretch=colonna == "testo")
        self.tree.pack(side="left", fill="both", expand=True)
        scorri = ttk.Scrollbar(cornice, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scorri.set)
        scorri.pack(side="right", fill="y")
        self.tree.tag_configure("nome", foreground=COLORI["errore"])
        self.tree.tag_configure("dato", foreground=COLORI["errore"])
        self.tree.tag_configure("termine", foreground=COLORI["attenzione"])
        self.tree.tag_configure("dispari", background=COLORI["superficie_alt"])
        self.tree.bind("<<TreeviewSelect>>", lambda _evento: self._aggiorna_pulsanti())
        self.tree.bind("<Double-1>", lambda _evento: self._apri_selezionato())
        self.tree.bind("<Return>", lambda _evento: self._apri_selezionato())

        barra = ttk.Frame(esterno)
        barra.pack(fill="x", pady=(10, 0))
        ttk.Button(barra, text="Scansiona", style="Secondario.TButton",
                   command=self._scansiona).pack(side="left")
        self.btn_apri = ttk.Button(barra, text="Apri testo selezionato",
                                   style="Secondario.TButton",
                                   command=self._apri_selezionato, state="disabled")
        self.btn_apri.pack(side="left", padx=(8, 0))
        ttk.Button(barra, text="Chiudi", style="Primario.TButton",
                   command=self.destroy).pack(side="right")
        self.lbl_esito = tk.Label(barra, text="", bg=COLORI["sfondo"], fg=COLORI["testo_tenue"],
                                  font=FONT_PICCOLO, anchor="w", justify="left",
                                  wraplength=400)
        self.lbl_esito.pack(side="left", fill="x", expand=True, padx=(12, 0))
        self.bind("<Escape>", lambda _evento: self.destroy())
        self._scansiona()
        _mano_sui_pulsanti(self)

    def _scansiona(self):
        for elemento in self.tree.get_children():
            self.tree.delete(elemento)
        try:
            esito = lotto.scansione_privacy(self.uscita, classe=self.classe, elenco=self.elenco)
        except (OSError, RuntimeError) as errore:
            self._segnalazioni = []
            self.lbl_riepilogo.configure(text=f"Scansione non riuscita: {errore}")
            self.lbl_esito.configure(text="")
            self._aggiorna_pulsanti()
            return
        self._segnalazioni = esito["segnalazioni"]
        for indice, voce in enumerate(self._segnalazioni):
            tag = ("nome" if voce["tipo"] == "nome classe"
                   else "termine" if voce["tipo"] == "termine extra" else "dato")
            tags = (tag, "dispari") if indice % 2 else (tag,)
            self.tree.insert("", "end", iid=str(indice),
                             values=(voce["codice"], voce["riga"], voce["tipo"],
                                     voce["valore"], voce["testo"]), tags=tags)
        parti = [f"{esito['testi']} testi esaminati"]
        if self.classe:
            parti.append("nomi da classe.txt")
        if self.elenco:
            parti.append("termini extra")
        self.lbl_riepilogo.configure(text=" - ".join(parti) + ".")
        if self._segnalazioni:
            codici = sorted({voce["codice"] for voce in self._segnalazioni})
            self.lbl_esito.configure(
                text=(f"{_righe_testo(len(self._segnalazioni), 'elemento', 'elementi')} in "
                      f"{_righe_testo(len(codici), 'testo', 'testi')}. "
                      "Doppio clic per aprire il testo."),
                fg=COLORI["errore"])
        else:
            self.lbl_esito.configure(
                text="Nessun nome, dato personale o termine extra trovato.", fg=COLORI["ok"])
        self._aggiorna_pulsanti()

    def _selezionata(self):
        selezione = self.tree.selection()
        if not selezione:
            return None
        indice = int(selezione[0])
        return self._segnalazioni[indice] if 0 <= indice < len(self._segnalazioni) else None

    def _aggiorna_pulsanti(self):
        with contextlib.suppress(tk.TclError):
            self.btn_apri.configure(
                state="normal" if self._selezionata() and self.al_apri else "disabled")

    def _apri_selezionato(self):
        voce = self._selezionata()
        if voce and self.al_apri:
            self.al_apri(voce["codice"])
