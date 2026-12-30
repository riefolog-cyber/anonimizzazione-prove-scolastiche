#!/usr/bin/env python3
"""Finestre di gestione dei backup (tabella/mappa ed elenco studenti)."""

import csv
import sys
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

import lotto
import trascodifica
from comuni import MAX_FILE_CONFIGURAZIONE, leggi_righe_csv, leggi_testo_limitato
from gui_diff import FinestraDiff
from gui_tema import COLORI, FONT_PICCOLO, _mano_sui_pulsanti, _px_zoom, _testata_finestra


def _classe_diff():
    """Risoluzione di FinestraDiff compatibile con eventuali mock su gui_lotto.FinestraDiff."""
    modulo_gui = sys.modules.get("gui_lotto")
    return getattr(modulo_gui, "FinestraDiff", FinestraDiff) if modulo_gui else FinestraDiff


def _dimensione_leggibile(byte):
    """Dimensione file breve e leggibile (es. 812 byte, 12 KB, 1,4 MB)."""
    if byte >= 1_000_000:
        return f"{byte / 1_000_000:.1f} MB".replace(".", ",")
    if byte >= 1_000:
        return f"{byte / 1_000:.0f} KB"
    return f"{byte} byte"


class FinestraBackup(tk.Toplevel):
    """Elenco dei backup del lotto (tabella e mappa) con anteprima e ripristino in un clic."""

    def __init__(self, genitore, uscita, al_ripristino=None):
        super().__init__(genitore)
        self.title("Backup del lotto")
        self.minsize(820, 540)
        self.configure(bg=COLORI["sfondo"])
        self.transient(genitore)
        self.uscita = Path(uscita)
        self.al_ripristino = al_ripristino
        self._voci = []
        _testata_finestra(
            self, "Backup del lotto",
            "Copie di tabella e mappa salvate in backup/ prima di ogni ricalcolo o ripristino",
            etichetta="Solo locale", colore_etichetta=COLORI["testata_pillola"])

        esterno = ttk.Frame(self, padding=(20, 16, 20, 16))
        esterno.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(
            esterno, columns=("tipo", "file", "data", "dimensione"),
            show="headings", height=7, selectmode="browse")
        for colonna, titolo, larghezza in (
                ("tipo", "Tipo", 80), ("file", "File di backup", 340),
                ("data", "Data e ora", 160), ("dimensione", "Dimensione", 100)):
            self.tree.heading(colonna, text=titolo)
            self.tree.column(colonna, width=_px_zoom(self, larghezza), anchor="w")
        self.tree.pack(fill="both", expand=True)
        self.tree.tag_configure("dispari", background=COLORI["superficie_alt"])
        self.tree.bind("<<TreeviewSelect>>", lambda _evento: self._mostra_anteprima())
        self.tree.bind("<Double-1>", lambda _evento: self._ripristina())

        anteprima = ttk.Frame(esterno, style="Card.TFrame")
        anteprima.pack(fill="both", expand=True, pady=(10, 10))
        self.testo = tk.Text(
            anteprima, height=10, wrap="word", font=FONT_PICCOLO, relief="flat",
            bg=COLORI["campo"], fg=COLORI["testo"], padx=12, pady=10, state="disabled",
            selectbackground=COLORI["selezione"], selectforeground=COLORI["testo"],
            highlightthickness=1, highlightbackground=COLORI["bordo"])
        scorri = ttk.Scrollbar(anteprima, command=self.testo.yview)
        self.testo.configure(yscrollcommand=scorri.set)
        self.testo.pack(side="left", fill="both", expand=True)
        scorri.pack(side="right", fill="y")

        barra = ttk.Frame(esterno)
        barra.pack(fill="x")
        ttk.Button(barra, text="Ripristina selezionato", style="Primario.TButton",
                   command=self._ripristina).pack(side="left")
        ttk.Button(barra, text="Aggiorna elenco", style="Secondario.TButton",
                   command=self._carica).pack(side="left", padx=(8, 0))
        ttk.Button(barra, text="Confronta con l'attuale", style="Secondario.TButton",
                   command=self._confronta).pack(side="left", padx=(8, 0))
        ttk.Button(barra, text="Chiudi", style="Secondario.TButton",
                   command=self.destroy).pack(side="right")
        self.lbl_conteggio = tk.Label(barra, text="", bg=COLORI["sfondo"],
                                      fg=COLORI["testo_tenue"], font=FONT_PICCOLO)
        self.lbl_conteggio.pack(side="right", padx=(0, 12))
        self._carica()
        _mano_sui_pulsanti(self)

    def _carica(self):
        """Rilegge backup/ (tabella e mappa) e riempie l'elenco dal piu' recente."""
        for elemento in self.tree.get_children():
            self.tree.delete(elemento)
        voci = [(percorso, "Tabella")
                for percorso in trascodifica.elenco_backup_tabella(self.uscita)]
        voci += [(percorso, "Mappa") for percorso in lotto.elenco_backup_mappa(self.uscita)]

        def _data(voce):
            try:
                return voce[0].stat().st_mtime
            except OSError:
                return 0.0

        self._voci = []
        for percorso, tipo in sorted(voci, key=_data, reverse=True):
            try:
                stato = percorso.stat()
            except OSError:
                continue
            self._voci.append((tipo, percorso))
            self.tree.insert(
                "", "end",
                values=(tipo, percorso.name,
                        time.strftime("%d/%m/%Y %H:%M:%S", time.localtime(stato.st_mtime)),
                        _dimensione_leggibile(stato.st_size)),
                tags=("dispari",) if len(self._voci) % 2 == 0 else ())
        figli = self.tree.get_children()
        if figli:
            self.tree.selection_set(figli[0])
            self.tree.focus(figli[0])
        self.lbl_conteggio.configure(text=f"Backup disponibili: {len(self._voci)}")

    def _voce_scelta(self):
        selezione = self.tree.selection()
        if not selezione:
            return None
        indice = self.tree.index(selezione[0])
        return self._voci[indice] if 0 <= indice < len(self._voci) else None

    def _mostra_anteprima(self):
        voce = self._voce_scelta()
        self.testo.configure(state="normal")
        self.testo.delete("1.0", "end")
        if voce is not None:
            tipo, percorso = voce
            try:
                if tipo == "Tabella":
                    contenuto = trascodifica.testo_anteprima_tabella(percorso, massimo_righe=20)
                else:
                    contenuto = leggi_testo_limitato(percorso, lotto.MAX_FILE_CSV, "backup mappa")
            except (OSError, RuntimeError, ValueError) as errore:
                contenuto = f"(backup non leggibile: {errore})"
            self.testo.insert("1.0", contenuto)
        self.testo.configure(state="disabled")

    @staticmethod
    def _righe_confronto(righe):
        campi = ("codice", "studente", "voto_proposto_ia", "voto_docente",
                 "decisione_docente", "note_docente", "feedback_finale")
        return "\n".join(
            ";".join((riga.get(campo) or "").strip() for campo in campi) for riga in righe)

    def _confronta(self):
        """Diff affiancato tra il backup scelto (a sinistra) e lo stato attuale."""
        voce = self._voce_scelta()
        if voce is None:
            messagebox.showinfo("Backup", "Scegli un backup dall'elenco.", parent=self)
            return
        tipo, percorso = voce
        try:
            if tipo == "Tabella":
                vecchia = self._righe_confronto(leggi_righe_csv(percorso))
                attuale = self._righe_confronto(
                    leggi_righe_csv(self.uscita / lotto.FILE_VALUTAZIONI))
                etichette = ("Backup tabella", "Tabella attuale")
            else:
                vecchia = leggi_testo_limitato(percorso, lotto.MAX_FILE_CSV, "backup mappa")
                mappa = self.uscita / lotto.FILE_MAPPA
                attuale = (leggi_testo_limitato(mappa, lotto.MAX_FILE_CSV, "mappa")
                           if mappa.is_file() else "")
                etichette = ("Backup mappa", "Mappa attuale")
        except (OSError, RuntimeError, csv.Error) as errore:
            messagebox.showerror("Confronto non riuscito", str(errore), parent=self)
            return
        finestra = _classe_diff()(
            self, vecchia, attuale, titolo=f"Confronto: {etichette[0]} vs attuale",
            etichette=etichette,
            sottotitolo="Confronto locale tra il backup scelto e lo stato attuale")
        finestra.focus_set()

    def _ripristina(self):
        """Ripristina il backup scelto (lo stato attuale viene prima salvato)."""
        voce = self._voce_scelta()
        if voce is None:
            messagebox.showinfo("Backup", "Scegli un backup dall'elenco.", parent=self)
            return
        tipo, percorso = voce
        if not messagebox.askyesno(
                "Ripristina da backup",
                f"Ripristinare {tipo.lower()} da:\n{percorso.name}?\n\n"
                "Lo stato attuale verra' prima salvato in backup/.",
                parent=self):
            return
        try:
            if tipo == "Tabella":
                esito = trascodifica.ripristina_backup_tabella(self.uscita, percorso)
                info = {"tipo": "tabella", "backup_scelto": esito["backup_scelto"]}
            else:
                ripristinata = lotto.ripristina_mappa_da_backup(self.uscita, percorso)
                info = {"tipo": "mappa", "backup_scelto": percorso,
                        "ripristinato": ripristinata}
        except (OSError, RuntimeError, ValueError) as errore:
            messagebox.showerror("Ripristino non riuscito", str(errore), parent=self)
            return
        if self.al_ripristino:
            self.al_ripristino(info)
        self.destroy()


class FinestraBackupClasse(tk.Toplevel):
    """Elenco dei backup dell'elenco studenti (classe.txt) con anteprima e ripristino in un clic."""

    def __init__(self, genitore, uscita, destinazione, al_ripristino=None):
        super().__init__(genitore)
        self.title("Backup elenco studenti")
        self.minsize(760, 500)
        self.configure(bg=COLORI["sfondo"])
        self.transient(genitore)
        self.uscita = Path(uscita)
        self.destinazione = Path(destinazione)
        self.al_ripristino = al_ripristino
        self._voci = []
        _testata_finestra(
            self, "Backup elenco studenti",
            "Copie di classe.txt salvate in backup/ prima di ogni import",
            etichetta="Solo locale", colore_etichetta=COLORI["testata_pillola"])

        esterno = ttk.Frame(self, padding=(20, 16, 20, 16))
        esterno.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(
            esterno, columns=("file", "data", "dimensione"),
            show="headings", height=7, selectmode="browse")
        for colonna, titolo, larghezza in (
                ("file", "File di backup", 360), ("data", "Data e ora", 160),
                ("dimensione", "Dimensione", 100)):
            self.tree.heading(colonna, text=titolo)
            self.tree.column(colonna, width=_px_zoom(self, larghezza), anchor="w")
        self.tree.pack(fill="both", expand=True)
        self.tree.tag_configure("dispari", background=COLORI["superficie_alt"])
        self.tree.bind("<<TreeviewSelect>>", lambda _evento: self._mostra_anteprima())
        self.tree.bind("<Double-1>", lambda _evento: self._ripristina())

        anteprima = ttk.Frame(esterno, style="Card.TFrame")
        anteprima.pack(fill="both", expand=True, pady=(10, 10))
        self.testo = tk.Text(
            anteprima, height=10, wrap="none", font=FONT_PICCOLO, relief="flat",
            bg=COLORI["campo"], fg=COLORI["testo"], padx=12, pady=10, state="disabled",
            selectbackground=COLORI["selezione"], selectforeground=COLORI["testo"],
            highlightthickness=1, highlightbackground=COLORI["bordo"])
        scorri = ttk.Scrollbar(anteprima, command=self.testo.yview)
        self.testo.configure(yscrollcommand=scorri.set)
        self.testo.pack(side="left", fill="both", expand=True)
        scorri.pack(side="right", fill="y")

        barra = ttk.Frame(esterno)
        barra.pack(fill="x")
        ttk.Button(barra, text="Ripristina selezionato", style="Primario.TButton",
                   command=self._ripristina).pack(side="left")
        ttk.Button(barra, text="Aggiorna elenco", style="Secondario.TButton",
                   command=self._carica).pack(side="left", padx=(8, 0))
        ttk.Button(barra, text="Confronta con l'attuale", style="Secondario.TButton",
                   command=self._confronta).pack(side="left", padx=(8, 0))
        ttk.Button(barra, text="Chiudi", style="Secondario.TButton",
                   command=self.destroy).pack(side="right")
        self.lbl_conteggio = tk.Label(barra, text="", bg=COLORI["sfondo"],
                                      fg=COLORI["testo_tenue"], font=FONT_PICCOLO)
        self.lbl_conteggio.pack(side="right", padx=(0, 12))
        self._carica()
        _mano_sui_pulsanti(self)

    def _carica(self):
        """Rilegge i backup dell'elenco in backup/ e riempie l'elenco dal piu' recente."""
        for elemento in self.tree.get_children():
            self.tree.delete(elemento)
        self._voci = []
        for percorso in lotto.elenco_backup_classe(self.uscita):
            try:
                stato = percorso.stat()
            except OSError:
                continue
            self._voci.append(percorso)
            self.tree.insert(
                "", "end",
                values=(percorso.name,
                        time.strftime("%d/%m/%Y %H:%M:%S", time.localtime(stato.st_mtime)),
                        _dimensione_leggibile(stato.st_size)),
                tags=("dispari",) if len(self._voci) % 2 == 0 else ())
        figli = self.tree.get_children()
        if figli:
            self.tree.selection_set(figli[0])
            self.tree.focus(figli[0])
        self.lbl_conteggio.configure(text=f"Backup disponibili: {len(self._voci)}")

    def _voce_scelta(self):
        selezione = self.tree.selection()
        if not selezione:
            return None
        indice = self.tree.index(selezione[0])
        return self._voci[indice] if 0 <= indice < len(self._voci) else None

    def _mostra_anteprima(self):
        percorso = self._voce_scelta()
        self.testo.configure(state="normal")
        self.testo.delete("1.0", "end")
        if percorso is not None:
            try:
                contenuto = leggi_testo_limitato(percorso, MAX_FILE_CONFIGURAZIONE,
                                                 "backup elenco studenti")
            except (OSError, RuntimeError, ValueError) as errore:
                contenuto = f"(backup non leggibile: {errore})"
            self.testo.insert("1.0", contenuto)
        self.testo.configure(state="disabled")

    def _confronta(self):
        """Diff affiancato tra il backup scelto e l'elenco studenti attuale."""
        percorso = self._voce_scelta()
        if percorso is None:
            messagebox.showinfo("Backup", "Scegli un backup dall'elenco.", parent=self)
            return
        try:
            vecchio = leggi_testo_limitato(percorso, MAX_FILE_CONFIGURAZIONE,
                                           "backup elenco studenti")
            attuale = (leggi_testo_limitato(self.destinazione, MAX_FILE_CONFIGURAZIONE,
                                            "elenco studenti")
                       if self.destinazione.is_file() else "")
        except (OSError, RuntimeError, ValueError) as errore:
            messagebox.showerror("Confronto non riuscito", str(errore), parent=self)
            return
        finestra = _classe_diff()(
            self, vecchio, attuale,
            titolo="Confronto: backup elenco studenti vs attuale",
            etichette=("Backup elenco studenti", "Elenco attuale"),
            sottotitolo="Confronto locale tra il backup scelto e l'elenco studenti attuale")
        finestra.focus_set()

    def _ripristina(self):
        """Ripristina il backup scelto (l'elenco attuale viene prima salvato in backup/)."""
        percorso = self._voce_scelta()
        if percorso is None:
            messagebox.showinfo("Backup", "Scegli un backup dall'elenco.", parent=self)
            return
        if not messagebox.askyesno(
                "Ripristina elenco studenti",
                f"Ripristinare l'elenco studenti da:\n{percorso.name}\n\n"
                f"Sovrascrivere {self.destinazione}?\n"
                "L'elenco attuale verra' prima salvato in backup/.",
                parent=self):
            return
        try:
            ripristinato = lotto.ripristina_classe(self.uscita, percorso, self.destinazione)
        except (OSError, RuntimeError, ValueError) as errore:
            messagebox.showerror("Ripristino non riuscito", str(errore), parent=self)
            return
        if self.al_ripristino:
            self.al_ripristino({"backup_scelto": percorso, "ripristinato": ripristinato})
        self.destroy()
