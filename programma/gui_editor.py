#!/usr/bin/env python3
"""Editor e anteprima testi, conferma import elenco studenti e tooltip per la GUI."""

import contextlib
import re
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

import estrai_testo
from comuni import leggi_testo_limitato, scrivi_testo_sicuro
from gui_tema import (
    COLORI,
    FONT_BASE,
    FONT_PICCOLO,
    FONT_PICCOLO_BOLD,
    FONT_TESTO,
    _mano_sui_pulsanti,
    _testata_finestra,
)

MAX_CORRISPONDENZE_CERCA = 3000
MAX_SOSTITUZIONI_TUTTE = 10_000


class _FinestraTesto(tk.Toplevel):
    """Base comune per editor e anteprima: testata, ricerca, conteggio parole."""

    def __init__(self, genitore, titolo, sottotitolo, contenuto="", modificabile=False,
                 larghezza=940, altezza=680):
        super().__init__(genitore)
        self.title(titolo)
        self.minsize(640, 420)
        self.configure(bg=COLORI["sfondo"])
        self.transient(genitore)

        _testata_finestra(
            self, titolo, sottotitolo,
            etichetta="Modifica" if modificabile else "Sola lettura",
            colore_etichetta=COLORI["primario"] if modificabile else COLORI["testata_pillola"])

        esterno = ttk.Frame(self, padding=(20, 16, 20, 16))
        esterno.pack(fill="both", expand=True)

        strumenti = ttk.Frame(esterno, style="Strumenti.TFrame", padding=(16, 11))
        strumenti.pack(fill="x", pady=(0, 12))
        riga_cerca = ttk.Frame(strumenti, style="Strumenti.TFrame")
        riga_cerca.pack(fill="x")
        ttk.Label(riga_cerca, text="Cerca nel testo", style="EtichettaStrumenti.TLabel").pack(
            side="left", padx=(0, 8))
        self.var_cerca = tk.StringVar()
        self.ent_cerca = ttk.Entry(riga_cerca, textvariable=self.var_cerca, width=32)
        self.ent_cerca.pack(side="left")
        self.ent_cerca.bind("<Return>", lambda _evento: self._cerca(True))
        self.ent_cerca.bind("<Shift-Return>", lambda _evento: self._cerca(False))
        self.ent_cerca.bind("<Escape>", lambda _evento: self._pulisci_cerca())
        ttk.Label(riga_cerca, text="Invio: successiva · Maiusc+Invio: precedente · Esc: pulisci",
                  style="TenueStrumenti.TLabel").pack(side="left", padx=(12, 0))
        self.lbl_cerca = ttk.Label(riga_cerca, text="", style="Cerca.TLabel")
        self.lbl_cerca.pack(side="right")
        self.var_capo = tk.BooleanVar(value=True)
        ttk.Checkbutton(riga_cerca, text="Capo automatico", variable=self.var_capo,
                        style="Strumenti.TCheckbutton",
                        command=self._aggiorna_capo).pack(side="right", padx=(0, 12))
        if modificabile:
            riga_sostituisci = ttk.Frame(strumenti, style="Strumenti.TFrame")
            riga_sostituisci.pack(fill="x", pady=(8, 0))
            ttk.Label(riga_sostituisci, text="Sostituisci con",
                      style="EtichettaStrumenti.TLabel").pack(side="left", padx=(0, 8))
            self.var_sostituisci = tk.StringVar()
            self.ent_sostituisci = ttk.Entry(riga_sostituisci, textvariable=self.var_sostituisci,
                                            width=32)
            self.ent_sostituisci.pack(side="left")
            self.ent_sostituisci.bind("<Return>", lambda _evento: self._sostituisci())
            ttk.Button(riga_sostituisci, text="Sostituisci", style="Strumento.TButton",
                       command=self._sostituisci).pack(side="left", padx=(10, 0))
            ttk.Button(riga_sostituisci, text="Sostituisci tutti", style="Strumento.TButton",
                       command=lambda: self._sostituisci(tutto=True)).pack(side="left", padx=(6, 0))

        # La barra in basso viene impacchettata prima dell'area testo: resta sempre
        # visibile (pulsanti Salva/Chiudi e conteggio) anche se la finestra e' bassa.
        self.barra = ttk.Frame(esterno, style="Strumenti.TFrame", padding=(16, 11))
        self.barra.pack(side="bottom", fill="x", pady=(12, 0))
        tk.Frame(esterno, bg=COLORI["bordo"], height=1).pack(side="bottom", fill="x")
        self.etichetta_stato = ttk.Label(self.barra, text="", style="TenueStrumenti.TLabel")
        self.etichetta_stato.pack(side="left")
        self.lbl_conteggio = ttk.Label(self.barra, text="", style="Cerca.TLabel")
        self.lbl_conteggio.pack(side="left", padx=(14, 0))
        self.lbl_posizione = ttk.Label(self.barra, text="", style="TenueStrumenti.TLabel")
        self.lbl_posizione.pack(side="left", padx=(14, 0))

        contenitore = ttk.Frame(esterno, style="Card.TFrame")
        contenitore.pack(fill="both", expand=True)
        contenitore.columnconfigure(1, weight=1)
        contenitore.rowconfigure(0, weight=1)
        # Margine con i numeri di riga: mostrato solo senza capo automatico,
        # cosi' una riga logica coincide sempre con una riga visuale.
        self.numeri_riga = tk.Text(
            contenitore, width=4, padx=6, pady=14, takefocus=0, bd=0,
            background=COLORI["superficie_alt"], foreground=COLORI["testo_tenue"],
            font=FONT_TESTO, state="disabled", wrap="none", spacing2=2,
            highlightthickness=0, cursor="arrow")
        self.numeri_riga.grid(row=0, column=0, sticky="ns")
        self.numeri_riga.grid_remove()
        self.testo = tk.Text(
            contenitore, wrap="word", font=FONT_TESTO, relief="flat", undo=modificabile,
            height=14, bg=COLORI["campo"], fg=COLORI["testo"], padx=16, pady=14, spacing2=2,
            insertbackground=COLORI["primario"], insertwidth=2,
            selectbackground=COLORI["selezione"], selectforeground=COLORI["testo"],
            highlightthickness=1, highlightbackground=COLORI["bordo"],
            highlightcolor=COLORI["primario"])
        scorri = ttk.Scrollbar(contenitore, command=self.testo.yview)
        self.scorri_orizzontale = ttk.Scrollbar(contenitore, orient="horizontal",
                                               command=self.testo.xview)

        def aggiorna_scorrimento(primo, ultimo):
            scorri.set(primo, ultimo)
            if self.numeri_riga.winfo_manager():
                self.numeri_riga.yview_moveto(primo)

        self.testo.configure(yscrollcommand=aggiorna_scorrimento,
                             xscrollcommand=self.scorri_orizzontale.set)
        self.testo.grid(row=0, column=1, sticky="nsew")
        scorri.grid(row=0, column=2, sticky="ns")
        self.scorri_orizzontale.grid(row=1, column=1, sticky="ew")
        # Visibile solo senza capo automatico (testo su una riga).
        self.scorri_orizzontale.grid_remove()
        self.testo.tag_configure("riga_corrente", background=COLORI["superficie_alt"])
        self.testo.tag_configure("trova", background=COLORI["evidenzia"])
        self.testo.tag_configure("corrente", background=COLORI["accento"],
                                 foreground=COLORI["titolo_sezione"])
        self.testo.insert("1.0", contenuto)
        self.testo.edit_modified(False)
        self.testo.edit_reset()
        self._dimensione_font = FONT_TESTO[1]
        self.bind("<Control-plus>", lambda _evento: self._cambia_zoom(1))
        self.bind("<Control-equal>", lambda _evento: self._cambia_zoom(1))
        self.bind("<Control-minus>", lambda _evento: self._cambia_zoom(-1))
        self.bind("<Control-0>", lambda _evento: self._cambia_zoom(0, assoluto=True))
        self.testo.bind("<Control-MouseWheel>", self._zoom_rotella)
        self._ultimo_conteggio = 0.0
        self._timer_conteggio = None
        self._timer_cerca = None
        self.bind("<Destroy>", self._annulla_timer_conteggio, add="+")
        self.bind("<Destroy>", self._annulla_timer_cerca, add="+")

        self.var_cerca.trace_add("write", lambda *_argomenti: self._pianifica_cerca())
        self.bind("<Control-f>", self._vai_cerca)
        self.bind("<Escape>", lambda _evento: self.destroy())
        self.testo.bind("<KeyRelease>", self._aggiorna_posizione, add="+")
        self.testo.bind("<ButtonRelease-1>", self._aggiorna_posizione, add="+")
        self.testo.bind("<FocusOut>", lambda _evento: self._aggiorna_conteggio(), add="+")
        self._aggiorna_conteggio()
        self._aggiorna_posizione()
        self.update_idletasks()
        x = genitore.winfo_rootx() + max(0, (genitore.winfo_width() - larghezza) // 2)
        y = genitore.winfo_rooty() + max(0, (genitore.winfo_height() - altezza) // 2)
        self.geometry(f"{larghezza}x{altezza}+{max(0, x)}+{max(0, y)}")
        self.after_idle(lambda: _mano_sui_pulsanti(self))
        self.testo.focus_set()

    def _cambia_zoom(self, passo, assoluto=False):
        """Zoom del testo: Ctrl+piu'/Ctrl+meno, Ctrl+rotella; Ctrl+0 ripristina."""
        dimensione = FONT_TESTO[1] if assoluto else self._dimensione_font + passo
        self._dimensione_font = max(7, min(28, dimensione))
        self.testo.configure(font=(FONT_TESTO[0], self._dimensione_font))
        self.numeri_riga.configure(font=(FONT_TESTO[0], self._dimensione_font))
        self._aggiorna_numeri()

    def _zoom_rotella(self, evento):
        if getattr(evento, "delta", 0):
            self._cambia_zoom(1 if evento.delta > 0 else -1)
        return "break"

    def _aggiorna_capo(self):
        """Capo automatico on/off: senza wrap compaiono barra orizzontale e numeri di riga."""
        if self.var_capo.get():
            self.testo.configure(wrap="word")
            self.scorri_orizzontale.grid_remove()
            self.numeri_riga.grid_remove()
        else:
            self.testo.configure(wrap="none")
            self.scorri_orizzontale.grid()
            self.numeri_riga.grid()
            self._aggiorna_numeri()

    def _aggiorna_numeri(self):
        """Riscrive il margine con i numeri di riga (solo quando e' visibile)."""
        if not self.numeri_riga.winfo_manager():
            return
        righe = max(1, int(self.testo.index("end-1c").split(".")[0]))
        self.numeri_riga.configure(width=max(3, len(str(righe)) + 1), state="normal")
        self.numeri_riga.delete("1.0", "end")
        self.numeri_riga.insert("1.0", "\n".join(str(numero) for numero in range(1, righe + 1)))
        self.numeri_riga.configure(state="disabled")
        self.numeri_riga.yview_moveto(self.testo.yview()[0])

    def _aggiorna_conteggio(self):
        testo = self.testo.get("1.0", "end-1c")
        self.lbl_conteggio.configure(text=f"{len(testo.split())} parole · {len(testo)} caratteri")
        self._aggiorna_numeri()

    def _annulla_timer_conteggio(self, _evento=None):
        timer = getattr(self, "_timer_conteggio", None)
        if timer is not None:
            with contextlib.suppress(tk.TclError):
                self.after_cancel(timer)
            self._timer_conteggio = None

    def _pianifica_conteggio(self):
        """Aggiorna il conteggio al massimo ogni mezzo secondo: la digitazione resta fluida."""
        try:
            if not self.winfo_exists():
                return
        except tk.TclError:
            return
        adesso = time.monotonic()
        if adesso - self._ultimo_conteggio >= 0.5:
            self._aggiorna_conteggio()
            self._ultimo_conteggio = adesso
        else:
            # Garantisce l'aggiornamento finale anche se si smette di scrivere prima
            # del mezzo secondo: evita conteggi fermi su un valore vecchio.
            if getattr(self, "_timer_conteggio", None) is None:
                try:
                    self._timer_conteggio = self.after(
                        500, self._flush_conteggio)
                except tk.TclError:
                    self._timer_conteggio = None

    def _flush_conteggio(self):
        self._timer_conteggio = None
        try:
            if not self.winfo_exists():
                return
        except tk.TclError:
            return
        try:
            self._aggiorna_conteggio()
        except tk.TclError:
            return
        self._ultimo_conteggio = time.monotonic()

    def _aggiorna_posizione(self, _evento=None):
        riga, colonna = self.testo.index("insert").split(".")
        self.lbl_posizione.configure(text=f"Riga {riga}, colonna {int(colonna) + 1}")
        self.testo.tag_remove("riga_corrente", "1.0", "end")
        self.testo.tag_add("riga_corrente", f"{riga}.0", f"{riga}.end+1c")

    def _vai_cerca(self, _evento=None):
        self.ent_cerca.focus_set()
        self.ent_cerca.select_range(0, "end")
        self.ent_cerca.icursor("end")
        return "break"

    def _pulisci_cerca(self):
        self.var_cerca.set("")
        self.testo.tag_remove("trova", "1.0", "end")
        self.testo.tag_remove("corrente", "1.0", "end")
        self.lbl_cerca.configure(text="")
        self.testo.focus_set()
        return "break"

    def _annulla_timer_cerca(self, _evento=None):
        timer = getattr(self, "_timer_cerca", None)
        if timer is not None:
            with contextlib.suppress(tk.TclError):
                self.after_cancel(timer)
            self._timer_cerca = None

    def _pianifica_cerca(self):
        """Rilancia la ricerca dopo 150 ms: digitando non si ri-scansiona a ogni tasto."""
        self._annulla_timer_cerca()
        try:
            self._timer_cerca = self.after(150, self._cerca_programmata)
        except tk.TclError:
            self._timer_cerca = None

    def _cerca_programmata(self):
        # Se invocata a mano mentre un timer e' ancora pendente, annullalo:
        # altrimenti scarterebbe dopo la chiusura della finestra (errore Tcl).
        with contextlib.suppress(tk.TclError):
            if self._timer_cerca is not None:
                self.after_cancel(self._timer_cerca)
        self._timer_cerca = None
        self._cerca(da_inizio=True)

    def _cerca(self, avanti=True, da_inizio=False):
        """Evidenzia le occorrenze (fino a un limite) e salta alla successiva (o precedente)."""
        termine = self.var_cerca.get()
        self.testo.tag_remove("trova", "1.0", "end")
        self.testo.tag_remove("corrente", "1.0", "end")
        if not termine:
            self.lbl_cerca.configure(text="")
            return "break"
        posizioni = []
        troncato = False
        inizio = "1.0"
        while len(posizioni) < MAX_CORRISPONDENZE_CERCA:
            trovato = self.testo.search(termine, inizio, stopindex="end", nocase=True)
            if not trovato:
                break
            fine = f"{trovato}+{len(termine)}c"
            posizioni.append((trovato, fine))
            self.testo.tag_add("trova", trovato, fine)
            inizio = fine
        if len(posizioni) == MAX_CORRISPONDENZE_CERCA:
            troncato = bool(self.testo.search(termine, inizio, stopindex="end", nocase=True))
        if not posizioni:
            self.lbl_cerca.configure(text="Nessuna corrispondenza")
            return "break"
        cursore = self.testo.index("insert")
        if da_inizio:
            indice = 0
        elif avanti:
            indice = next((i for i, (_a, f) in enumerate(posizioni)
                           if self.testo.compare(f, ">", cursore)), 0)
        else:
            indice = next((i for i in range(len(posizioni) - 1, -1, -1)
                           if self.testo.compare(posizioni[i][1], "<", cursore)), len(posizioni) - 1)
        a, f = posizioni[indice]
        self.testo.tag_add("corrente", a, f)
        self.testo.mark_set("insert", f)
        self.testo.see(a)
        if troncato:
            self.lbl_cerca.configure(
                text=f"{indice + 1} di {len(posizioni)}+ (fermo alle prime {len(posizioni)})")
        else:
            self.lbl_cerca.configure(text=f"{indice + 1} di {len(posizioni)}")
        return "break"

    def _sostituisci(self, tutto=False):
        """Sostituisce l'occorrenza corrente o tutte (come la ricerca: senza badare a maiuscole)."""
        if not hasattr(self, "var_sostituisci"):
            return "break"
        termine = self.var_cerca.get()
        if not termine:
            return "break"
        nuovo = self.var_sostituisci.get()
        # Ogni sostituzione e' un'unita' di undo separata (Tk fonde altrimenti le adiacenti).
        with contextlib.suppress(tk.TclError):
            self.testo.edit_separator()
        if tutto:
            quante = 0

            def _rimpiazza(_corrispondenza):
                nonlocal quante
                quante += 1
                return nuovo

            testo = self.testo.get("1.0", "end-1c")
            nuovo_testo = re.sub(re.escape(termine), _rimpiazza, testo,
                                 count=MAX_SOSTITUZIONI_TUTTE, flags=re.IGNORECASE)
            if quante:
                self._sostituisci_intervallo("1.0", "end-1c", nuovo_testo)
            self.etichetta_stato.configure(
                text=(f"Sostituite {quante} occorrenze." if quante
                      else "Nessuna occorrenza da sostituire."))
        else:
            intervalli = self.testo.tag_ranges("corrente")
            if not intervalli:
                self._cerca(avanti=True, da_inizio=True)
                intervalli = self.testo.tag_ranges("corrente")
            if intervalli:
                self._sostituisci_intervallo(intervalli[0], intervalli[1], nuovo)
                self.etichetta_stato.configure(text="Occorrenza sostituita.")
                self._cerca(avanti=True)
            else:
                self.etichetta_stato.configure(text="Nessuna occorrenza da sostituire.")
        self._aggiorna_conteggio()
        self._aggiorna_posizione()
        return "break"

    def _sostituisci_intervallo(self, inizio, fine, nuovo):
        """Sostituisce un intervallo come UNICA modifica annullabile (undo in un passo)."""
        try:
            # 'replace' del widget Text: delete + insert in un solo passo di undo.
            self.testo.tk.call(self.testo._w, "replace", inizio, fine, nuovo)
        except tk.TclError:
            self.testo.delete(inizio, fine)
            self.testo.insert(inizio, nuovo)


class EditorTesto(_FinestraTesto):
    """Finestra di modifica per un file di testo (revisione, consegna, griglia)."""

    def __init__(self, genitore, percorso, titolo=None, al_salvataggio=None,
                 prima_del_salvataggio=None):
        percorso = Path(percorso)
        titolo_base = titolo or f"Modifica - {percorso.name}"
        contenuto = ""
        errore_lettura = None
        autosave = Path(str(percorso) + ".autosave")
        ripristina_autosave = False
        try:
            da_recuperare = autosave.exists() and (
                not percorso.exists() or autosave.stat().st_mtime > percorso.stat().st_mtime)
        except OSError:
            da_recuperare = False
        if da_recuperare:
            try:
                contenuto_salvato = leggi_testo_limitato(autosave, estrai_testo.MAX_TESTO_FILE, "autosave")
                if messagebox.askyesno(
                        "Recupero automatico",
                        f"Esiste una copia di sicurezza piu' recente per {percorso.name}.\nRipristinarla?",
                        parent=genitore):
                    contenuto = contenuto_salvato
                    ripristina_autosave = True
            except (OSError, RuntimeError):
                pass
        if not ripristina_autosave and percorso.exists():
            try:
                contenuto = leggi_testo_limitato(percorso, estrai_testo.MAX_TESTO_FILE,
                                                 "testo da modificare")
            except (OSError, RuntimeError) as errore:
                errore_lettura = errore
        super().__init__(genitore, titolo=percorso.name, sottotitolo=str(percorso),
                         contenuto=contenuto, modificabile=True)
        self.percorso = percorso
        self.al_salvataggio = al_salvataggio
        # Azione facoltativa chiamata PRIMA di sovrascrivere il file (es. copia in backup/).
        self.prima_del_salvataggio = prima_del_salvataggio
        self.titolo_base = titolo_base
        self.errore_lettura = errore_lettura
        self._contenuto_iniziale = contenuto
        self._testo_su_disco = contenuto
        self.title(self.titolo_base)
        if errore_lettura is not None:
            self.etichetta_stato.configure(text=f"Lettura non riuscita: {errore_lettura}")
        self.testo.edit_modified(False)
        self.testo.bind("<<Modified>>", self._testo_modificato)
        self._timer_autosave = None
        self._pianifica_autosave()
        self.bind("<Destroy>", self._annulla_timer_autosave, add="+")

        ttk.Button(self.barra, text="Chiudi", style="Secondario.TButton",
                   command=self._chiudi).pack(side="right")
        ttk.Button(self.barra, text="Salva (Ctrl+S)", style="Primario.TButton",
                   command=self.salva).pack(side="right", padx=(0, 6))
        self.bind("<Control-s>", lambda _evento: self.salva())
        self.bind("<Control-z>", self._annulla)
        self.bind("<Control-y>", self._ripeti)
        self.bind("<Escape>", lambda _evento: self._chiudi())
        self.protocol("WM_DELETE_WINDOW", self._chiudi)
        self.testo.focus_set()

    def _testo_modificato(self, _evento=None):
        if self.testo.edit_modified():
            self.title("*" + self.titolo_base)
            self.testo.edit_modified(False)
            self.etichetta_stato.configure(text="Modifiche non salvate.")
            self._pianifica_conteggio()

    def _modificato(self):
        return self.testo.get("1.0", "end-1c") != self._contenuto_iniziale

    def _annulla_timer_autosave(self, _evento=None):
        timer = getattr(self, "_timer_autosave", None)
        if timer is not None:
            with contextlib.suppress(tk.TclError):
                self.after_cancel(timer)
            self._timer_autosave = None

    def _pianifica_autosave(self):
        """Salva una copia di sicurezza ogni 2 minuti se ci sono modifiche non salvate."""
        self._annulla_timer_autosave()
        try:
            self._timer_autosave = self.after(120000, self._autosave)
        except tk.TclError:
            self._timer_autosave = None

    def _autosave(self):
        self._timer_autosave = None
        try:
            if not self.winfo_exists():
                return
        except tk.TclError:
            return
        if not self._modificato():
            self._pianifica_autosave()
            return
        try:
            autosave = Path(str(self.percorso) + ".autosave")
            scrivi_testo_sicuro(autosave, self.testo.get("1.0", "end-1c"))
        except OSError:
            pass
        self._pianifica_autosave()

    def _chiudi(self):
        self._annulla_timer_conteggio()
        self._annulla_timer_autosave()
        if self._modificato() and not messagebox.askyesno(
                "Modifiche non salvate", "Chiudere senza salvare le modifiche?", parent=self):
            return
        self.destroy()

    def _annulla(self, _evento=None):
        with contextlib.suppress(tk.TclError):
            self.testo.edit_undo()
        self._aggiorna_conteggio()
        self._aggiorna_posizione()
        return "break"

    def _ripeti(self, _evento=None):
        with contextlib.suppress(tk.TclError):
            self.testo.edit_redo()
        self._aggiorna_conteggio()
        self._aggiorna_posizione()
        return "break"

    def _cambiato_su_disco(self):
        """True se il file e' stato modificato da un altro programma dopo l'apertura."""
        try:
            attuale = leggi_testo_limitato(self.percorso, estrai_testo.MAX_TESTO_FILE,
                                           "testo da modificare")
        except RuntimeError:
            return True  # file diventato troppo grande: chiedi conferma prima di sovrascrivere
        except OSError:
            return True  # stato del file non verificabile: chiedi conferma prima di sovrascrivere
        return attuale != self._testo_su_disco

    def salva(self):
        if self.errore_lettura is not None:
            messagebox.showerror(
                "Salvataggio non possibile",
                f"Il file {self.percorso.name} non e' stato letto all'apertura: "
                "per sicurezza non viene sovrascritto.", parent=self)
            return
        contenuto = self.testo.get("1.0", "end-1c")
        da_scrivere = contenuto if contenuto.endswith("\n") else contenuto + "\n"
        if self._cambiato_su_disco() and not messagebox.askyesno(
                "File modificato su disco",
                f"Il file {self.percorso.name} e' cambiato dopo l'apertura.\n"
                "Sovrascrivere comunque con il testo di questa finestra?",
                parent=self, default=messagebox.NO):
            self.etichetta_stato.configure(
                text="Salvataggio annullato: il file e' cambiato su disco.")
            return
        if self.prima_del_salvataggio:
            # Copia di sicurezza prima di sovrascrivere (se fallisce, il salvataggio prosegue).
            with contextlib.suppress(OSError, RuntimeError):
                self.prima_del_salvataggio()
        try:
            scrivi_testo_sicuro(self.percorso, da_scrivere)
            try:
                autosave = Path(str(self.percorso) + ".autosave")
                if autosave.exists():
                    autosave.unlink()
            except OSError:
                pass
        except OSError as errore:
            messagebox.showerror("Salvataggio non riuscito", str(errore), parent=self)
            return
        self._contenuto_iniziale = contenuto
        self._testo_su_disco = da_scrivere
        self.testo.edit_modified(False)
        self.title(self.titolo_base)
        self.etichetta_stato.configure(text="Salvato.")
        if self.al_salvataggio:
            self.al_salvataggio()


class AnteprimaTesto(_FinestraTesto):
    """Finestra di sola lettura per controllare un file o un testo (file per l'IA, diagnostica)."""

    def __init__(self, genitore, percorso=None, titolo="Anteprima", contenuto=None, nome=None):
        percorso_obj = Path(percorso) if percorso is not None else None
        nome_mostrato = nome or (percorso_obj.name if percorso_obj else titolo)
        if contenuto is not None:
            testo_mostrato = contenuto
        elif percorso_obj is not None:
            try:
                testo_mostrato = leggi_testo_limitato(percorso_obj, estrai_testo.MAX_TESTO_FILE,
                                                      "anteprima")
            except (OSError, RuntimeError) as errore:
                testo_mostrato = f"(lettura non riuscita: {errore})"
        else:
            testo_mostrato = ""
        sottotitolo = str(percorso_obj) if percorso_obj is not None else "Sola lettura"
        super().__init__(genitore, titolo=nome_mostrato, sottotitolo=sottotitolo,
                         contenuto=testo_mostrato, modificabile=False)
        self.percorso = percorso_obj
        self.testo.configure(state="disabled")
        ttk.Button(self.barra, text="Chiudi", style="Primario.TButton",
                   command=self.destroy).pack(side="right")
        ttk.Button(self.barra, text="Copia testo", style="Secondario.TButton",
                   command=self._copia).pack(side="right", padx=(0, 6))
        if percorso_obj is not None:
            ttk.Button(self.barra, text="Ricarica", style="Secondario.TButton",
                       command=self._ricarica).pack(side="right", padx=(0, 6))

    def _copia(self):
        self.clipboard_clear()
        self.clipboard_append(self.testo.get("1.0", "end-1c"))
        self.update_idletasks()
        self.etichetta_stato.configure(text="Copiato negli appunti.")

    def _ricarica(self):
        """Rilegge il file dal disco (utile dopo aver rigenerato file per l'IA o tabella)."""
        if self.percorso is None:
            return
        try:
            testo = leggi_testo_limitato(self.percorso, estrai_testo.MAX_TESTO_FILE, "anteprima")
        except (OSError, RuntimeError) as errore:
            self.etichetta_stato.configure(text=f"Lettura non riuscita: {errore}")
            return
        self.testo.configure(state="normal")
        self.testo.delete("1.0", "end")
        self.testo.insert("1.0", testo)
        self.testo.edit_modified(False)
        self.testo.configure(state="disabled")
        self._aggiorna_conteggio()
        self._aggiorna_posizione()
        if self.var_cerca.get():
            self._cerca(da_inizio=True)
        self.etichetta_stato.configure(text="Contenuto ricaricato dal file.")


class _FinestraConfermaImport(tk.Toplevel):
    """Conferma dell'import dell'elenco studenti: numero di nomi, percorso e anteprima completa."""

    def __init__(self, genitore, origine, nomi, destinazione, calcola=None):
        super().__init__(genitore)
        self.title("Importa elenco studenti")
        self.configure(bg=COLORI["sfondo"])
        self.transient(genitore)
        self.resizable(False, False)
        self.nomi = list(nomi)
        self.destinazione = Path(destinazione)
        self.esito = False
        # calcola(scambia) -> nomi: presente solo se l'elenco NON ha intestazione ed e' a due
        # colonne, cosi' il docente puo' invertire "cognome; nome" in "Nome Cognome".
        self.calcola = calcola
        self.scambia = False
        self.var_scambia = None
        self.chk_scambia = None
        _testata_finestra(
            self, "Importa elenco studenti",
            f"{len(self.nomi)} nomi trovati in {Path(origine).name}",
            etichetta="Solo locale", colore_etichetta=COLORI["testata_pillola"])
        corpo = tk.Frame(self, bg=COLORI["sfondo"])
        corpo.pack(fill="both", expand=True, padx=20, pady=16)
        self.lbl_riepilogo = tk.Label(
            corpo, text=f"{len(self.nomi)} nomi pronti da importare.", bg=COLORI["sfondo"],
            fg=COLORI["testo"], font=FONT_BASE, anchor="w", justify="left")
        self.lbl_riepilogo.pack(fill="x")
        tk.Label(corpo, text="Verrà sovrascritto l'elenco in:", bg=COLORI["sfondo"],
                 fg=COLORI["testo_tenue"], font=FONT_PICCOLO, anchor="w").pack(
            fill="x", pady=(10, 2))
        self.lbl_destinazione = tk.Label(
            corpo, text=str(self.destinazione), bg=COLORI["superficie"],
            fg=COLORI["titolo_sezione"], font=FONT_PICCOLO_BOLD, anchor="w",
            justify="left", padx=8, pady=6, highlightthickness=1,
            highlightbackground=COLORI["bordo"], wraplength=460)
        self.lbl_destinazione.pack(fill="x")
        self.lbl_anteprima = tk.Label(
            corpo, text="", bg=COLORI["sfondo"], fg=COLORI["testo"],
            font=FONT_PICCOLO, anchor="w", justify="left")
        self.lbl_anteprima.pack(fill="x", pady=(10, 0))
        if calcola is not None:
            self.var_scambia = tk.BooleanVar(value=False)
            self.chk_scambia = tk.Checkbutton(
                corpo, text="Le colonne sono cognome; nome (inverti l'ordine)",
                variable=self.var_scambia, command=self._cambia_ordine,
                bg=COLORI["sfondo"], fg=COLORI["testo"],
                activebackground=COLORI["sfondo"], activeforeground=COLORI["testo"],
                selectcolor=COLORI["campo"], highlightthickness=0, bd=0, anchor="w",
                cursor="hand2", font=FONT_PICCOLO)
            self.chk_scambia.pack(fill="x", pady=(8, 0))
        self._aggiorna_testi()
        barra = tk.Frame(corpo, bg=COLORI["sfondo"])
        barra.pack(fill="x", pady=(14, 0))
        self.btn_anteprima = ttk.Button(barra, text="Anteprima elenco", style="Secondario.TButton",
                                        command=self._anteprima)
        self.btn_anteprima.pack(side="left")
        self.btn_importa = ttk.Button(barra, text="Importa", style="Primario.TButton",
                                      command=self._conferma)
        self.btn_importa.pack(side="right")
        self.btn_annulla = ttk.Button(barra, text="Annulla", style="Secondario.TButton",
                                      command=self._annulla)
        self.btn_annulla.pack(side="right", padx=(0, 6))
        self.bind("<Escape>", lambda _evento: self._annulla())
        self.protocol("WM_DELETE_WINDOW", self._annulla)
        self.update_idletasks()
        x = genitore.winfo_rootx() + max(0, (genitore.winfo_width() - self.winfo_width()) // 2)
        y = genitore.winfo_rooty() + max(0, (genitore.winfo_height() - self.winfo_height()) // 2)
        self.geometry(f"+{max(0, x)}+{max(0, y)}")
        self.btn_annulla.focus_set()
        _mano_sui_pulsanti(self)

    def _aggiorna_testi(self):
        """Riscrive riepilogo e anteprima dai nomi correnti (cambiano se si inverte l'ordine)."""
        self.lbl_riepilogo.configure(text=f"{len(self.nomi)} nomi pronti da importare.")
        anteprima = "\n".join(self.nomi[:5])
        if len(self.nomi) > 5:
            anteprima += f"\n… e altri {len(self.nomi) - 5}"
        self.lbl_anteprima.configure(text=anteprima)

    def _cambia_ordine(self):
        """Inverte nome e cognome quando l'elenco non ha intestazione (scelta del docente)."""
        if self.calcola is None:
            return
        nomi = self.calcola(bool(self.var_scambia.get()))
        if not nomi:
            return
        self.nomi = list(nomi)
        self.scambia = bool(self.var_scambia.get())
        self._aggiorna_testi()

    def _anteprima(self):
        """Apre l'elenco completo in una finestra di sola lettura."""
        AnteprimaTesto(self, titolo="Elenco studenti",
                       contenuto="\n".join(self.nomi) + "\n",
                       nome=f"Elenco studenti ({len(self.nomi)} nomi)")

    def _conferma(self):
        self.esito = True
        self.destroy()

    def _annulla(self):
        self.esito = False
        self.destroy()


class _Tooltip:
    """Piccolo fumetto di aiuto al passaggio del mouse (tkinter non lo offre nativo)."""

    def __init__(self, widget, testo):
        self.widget = widget
        self.testo = testo
        self.finestra = None
        self._timer = None
        widget.bind("<Enter>", self._pianifica, add="+")
        widget.bind("<Leave>", self._nascondi, add="+")
        widget.bind("<Destroy>", self._nascondi, add="+")

    def _pianifica(self, _evento=None):
        if self.finestra is not None or self._timer is not None:
            return
        try:
            self._timer = self.widget.after(350, self._mostra)
        except tk.TclError:
            self._timer = None

    def _mostra(self, _evento=None):
        self._timer = None
        if self.finestra is not None:
            return
        try:
            if not self.widget.winfo_exists():
                return
            x = self.widget.winfo_rootx() + 10
            y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        except tk.TclError:
            return
        self.finestra = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        etichetta = tk.Label(tw, text=self.testo, bg=COLORI["primario_scuro"],
                             fg="#FFFFFF", font=FONT_PICCOLO, padx=10, pady=6,
                             justify="left", wraplength=280,
                             highlightthickness=1, highlightbackground=COLORI["accento"])
        etichetta.pack()

    def _nascondi(self, _evento=None):
        if self._timer is not None:
            with contextlib.suppress(tk.TclError):
                self.widget.after_cancel(self._timer)
            self._timer = None
        if self.finestra is not None:
            with contextlib.suppress(tk.TclError):
                self.finestra.destroy()
            self.finestra = None
