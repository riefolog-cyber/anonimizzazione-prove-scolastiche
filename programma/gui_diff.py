#!/usr/bin/env python3
"""Finestra di confronto affiancato (Diff) per testi originali/anonimizzati e backup."""

import difflib
import tkinter as tk
from tkinter import ttk

from gui_tema import COLORI, FONT_PICCOLO_BOLD, FONT_TESTO, _testata_finestra


class FinestraDiff(tk.Toplevel):
    """Confronto affiancato originale/anonimizzato con evidenziazione delle righe cambiate."""

    def __init__(self, genitore, testo_originale, testo_anonimizzato,
                 titolo="Diff: originale vs anonimizzato", etichette=None,
                 sottotitolo="Confronto locale tra trascrizione originale e testo anonimizzato"):
        super().__init__(genitore)
        self.title(titolo)
        self.minsize(820, 500)
        self.configure(bg=COLORI["sfondo"])
        self.transient(genitore)

        righe_orig = testo_originale.splitlines()
        righe_anon = testo_anonimizzato.splitlines()
        operazioni = difflib.SequenceMatcher(None, righe_orig, righe_anon,
                                             autojunk=False).get_opcodes()
        modificate = sum(1 for tag, _i1, _i2, _j1, _j2 in operazioni if tag != "equal")

        _testata_finestra(
            self, "Diff del testo",
            sottotitolo,
            etichetta="Solo locale", colore_etichetta=COLORI["testata_pillola"])

        esterno = ttk.Frame(self, padding=(20, 16, 20, 16))
        esterno.pack(fill="both", expand=True)
        esterno.columnconfigure(0, weight=1)
        esterno.rowconfigure(1, weight=1)

        riepilogo = ttk.Frame(esterno, style="Strumenti.TFrame", padding=(14, 10))
        riepilogo.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        etichetta_sinistra, etichetta_destra = etichette or (
            "Testo originale (non condividere)", "Testo anonimizzato")
        ttk.Label(
            riepilogo,
            text=(f"{len(righe_orig)} righe originali · {len(righe_anon)} righe anonimizzate · "
                  f"{modificate} blocchi modificati"),
            style="EtichettaStrumenti.TLabel").pack(side="left")
        legenda = tk.Frame(riepilogo, bg=COLORI["superficie_alt"])
        legenda.pack(side="right")
        tk.Label(legenda, text=" rimosso/modificato ", bg=COLORI["diff_rimosso_sfondo"],
                 fg=COLORI["diff_rimosso_testo"],
                 font=FONT_PICCOLO_BOLD, padx=4, pady=2).pack(side="left", padx=(0, 6))
        tk.Label(legenda, text=f" {etichetta_destra} ", bg=COLORI["diff_aggiunto_sfondo"],
                 fg=COLORI["diff_aggiunto_testo"],
                 font=FONT_PICCOLO_BOLD, padx=4, pady=2).pack(side="left")

        pannello = ttk.Frame(esterno, style="Card.TFrame")
        pannello.grid(row=1, column=0, sticky="nsew")
        pannello.columnconfigure(0, weight=1, uniform="diff")
        pannello.columnconfigure(1, weight=1, uniform="diff")
        pannello.rowconfigure(1, weight=1)
        for colonna, etichetta, colore in (
            (0, etichetta_sinistra, COLORI["errore"]),
            (1, etichetta_destra, COLORI["ok"]),
        ):
            testa = tk.Frame(pannello, bg=COLORI["superficie_testa"])
            testa.grid(row=0, column=colonna, sticky="ew",
                       padx=(12 if colonna == 0 else 6, 12 if colonna == 1 else 6),
                       pady=(12, 8))
            tk.Label(testa, text=etichetta, bg=COLORI["superficie_testa"], fg=colore,
                     font=FONT_PICCOLO_BOLD, padx=8, pady=4).pack(side="left")

        self.testo_originale = self._pannello_testo(pannello, 0)
        self.testo_anonimizzato = self._pannello_testo(pannello, 1)
        self._popola(self.testo_originale, righe_orig, operazioni, originale=True)
        self._popola(self.testo_anonimizzato, righe_anon, operazioni, originale=False)

        barra = ttk.Frame(esterno, style="Strumenti.TFrame", padding=(14, 10))
        barra.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        ttk.Label(barra, text="Le modifiche restano solo su questo computer.",
                  style="TenueStrumenti.TLabel").pack(side="left")
        ttk.Button(barra, text="Chiudi", style="Primario.TButton",
                   command=self.destroy).pack(side="right")

        self.bind("<Escape>", lambda _evento: self.destroy())
        self.update_idletasks()
        larghezza = min(1180, max(820, genitore.winfo_width() + 120))
        altezza = min(760, max(520, genitore.winfo_height() + 40))
        x = genitore.winfo_rootx() + max(0, (genitore.winfo_width() - larghezza) // 2)
        y = genitore.winfo_rooty() + max(0, (genitore.winfo_height() - altezza) // 2)
        self.geometry(f"{larghezza}x{altezza}+{max(0, x)}+{max(0, y)}")

    def _pannello_testo(self, pannello, colonna):
        cornice = tk.Frame(pannello, bg=COLORI["superficie"], highlightthickness=1,
                           highlightbackground=COLORI["bordo"])
        cornice.grid(row=1, column=colonna, sticky="nsew",
                     padx=(12 if colonna == 0 else 6, 12 if colonna == 1 else 6),
                     pady=(0, 12))
        cornice.columnconfigure(0, weight=1)
        cornice.rowconfigure(0, weight=1)
        testo = tk.Text(
            cornice, wrap="word", font=FONT_TESTO, relief="flat", state="disabled",
            bg=COLORI["campo"], fg=COLORI["testo"], padx=12, pady=10,
            selectbackground=COLORI["selezione"], selectforeground=COLORI["testo"],
            highlightthickness=0, bd=0)
        scorri = ttk.Scrollbar(cornice, orient="vertical", command=testo.yview)
        testo.configure(yscrollcommand=scorri.set)
        testo.grid(row=0, column=0, sticky="nsew")
        scorri.grid(row=0, column=1, sticky="ns")
        testo.tag_configure("rimosso", background=COLORI["diff_rimosso_sfondo"],
                            foreground=COLORI["diff_rimosso_testo"])
        testo.tag_configure("aggiunto", background=COLORI["diff_aggiunto_sfondo"],
                            foreground=COLORI["diff_aggiunto_testo"])
        return testo

    def _popola(self, widget, righe, operazioni, originale):
        widget.configure(state="normal")
        for tag, i1, i2, j1, j2 in operazioni:
            if originale:
                righe_blocco = righe[i1:i2]
                tag_blocco = None if tag == "equal" else "rimosso"
            else:
                righe_blocco = righe[j1:j2]
                tag_blocco = None if tag == "equal" else "aggiunto"
            if not righe_blocco:
                continue
            # Un solo insert per blocco: molto piu' rapido sui diff grandi.
            blocco = "".join(riga + "\n" for riga in righe_blocco)
            widget.insert("end", blocco, (tag_blocco,) if tag_blocco else ())
        if not righe:
            widget.insert("end", "(testo vuoto)\n")
        widget.configure(state="disabled")
