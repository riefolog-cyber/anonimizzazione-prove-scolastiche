#!/usr/bin/env python3
"""Tema condiviso e utilita' grafiche (palette, font, zoom, testate) per la GUI."""

import contextlib
import tkinter as tk
from pathlib import Path
from tkinter import ttk

COLORI = {
    # Tema 0.41.7 "petrolio e ottone": fondo carta calda, superfici bianche, testata
    # petrolio profondo con accento ottone e gradiente ottone -> terracotta -> petrolio.
    "sfondo": "#F2F0E9",
    "superficie": "#FFFFFF",
    "superficie_alt": "#F8F6EF",
    "superficie_testa": "#EDF2EF",
    "bordo": "#DCE1DA",
    "bordo_forte": "#C4CBC2",
    "ombra": "#E4E1D4",
    "testo": "#1B2422",
    "testo_tenue": "#5E675F",
    "primario": "#1F5A63",
    "primario_scuro": "#0D262B",
    "primario_hover": "#174A52",
    "primario_soft": "#E2EFF0",
    "accento": "#C08A2E",
    "accento_chiaro": "#E8CF9C",
    "accento_scuro": "#6B4A0F",
    "accento_soft": "#FAF1DD",
    "testata_testo": "#B7CACB",
    "testata_pillola": "#173A41",
    "testata_bordo": "#3C6168",
    "testata_accento": "#F0D89B",
    "ok": "#0E7C5B",
    "ok_bordo": "#A8DFCC",
    "ok_sfondo": "#E3F4ED",
    "attenzione": "#9A5408",
    "attenzione_bordo": "#F3D3A2",
    "attenzione_sfondo": "#FDF0DC",
    "errore": "#B4233C",
    "errore_bordo": "#F0BCC5",
    "errore_hover": "#FBE0E5",
    "errore_sfondo": "#FCEBEF",
    "esclusa_sfondo": "#ECEAE4",
    "selezione": "#D8E9EA",
    "stepper": "#0A1F23",
    "stepper_testo": "#A2BFBF",
    "stepper_sep": "#4A7276",
    "stepper_fatto": "#8CE0BE",
    "stepper_hover": "#123238",
    "gradiente": ("#C08A2E", "#A85A44", "#1F5A63"),
    "evidenzia": "#F6DFA8",
    "disabilitato_sfondo": "#F1EFE9",
    "disabilitato_bordo": "#E5E0D7",
    "disabilitato_testo": "#A39F93",
    "primario_disabilitato": "#B9CFD1",
    "primario_disabilitato_testo": "#F3F8F8",
    "progressione_fondo": "#124A52",
    "diff_rimosso_sfondo": "#FFF1F2",
    "diff_rimosso_testo": "#9F1239",
    "diff_aggiunto_sfondo": "#ECFDF5",
    "diff_aggiunto_testo": "#065F46",
    "barra_testo": "#E9F1F1",
    "barra_testo_tenue": "#AFC4C4",
    "barra_ok": "#8CE0BE",
}

FONT_BASE = ("Segoe UI", 10)
FONT_PICCOLO = ("Segoe UI", 9)
FONT_PICCOLO_BOLD = ("Segoe UI Semibold", 9)
FONT_SEZIONE = ("Segoe UI Semibold", 14)
FONT_PULSANTE = ("Segoe UI Semibold", 10)
FONT_TESTO = ("Consolas", 10)
FONT_TITOLO = ("Segoe UI Semibold", 24)
FONT_STEPPER = ("Segoe UI Semibold", 9)
FONT_BADGE = ("Segoe UI Semibold", 12)
FONT_CHIP = ("Segoe UI Semibold", 9)
FONT_ETICHETTA = ("Segoe UI Semibold", 9)

_SCALING_BASE = None  # valore di tk scaling a 100% (impostato all'avvio dell'app)


def imposta_scaling_base(valore):
    """Registra il valore di tk scaling al 100% usato da _fattore_scaling."""
    global _SCALING_BASE
    _SCALING_BASE = valore


def _mano_sui_pulsanti(widget):
    """Cursore a mano su tutti i pulsanti (ttk non lo imposta da solo)."""
    try:
        figli = widget.winfo_children()
    except tk.TclError:
        return
    for figlio in figli:
        if isinstance(figlio, (ttk.Button, tk.Button)):
            with contextlib.suppress(tk.TclError):
                figlio.configure(cursor="hand2")
        _mano_sui_pulsanti(figlio)


def _rendi_cliccabile(widget, comando):
    """Rende un'etichetta-pulsante raggiungibile da tastiera (Tab, Invio, Spazio).

    L'anello di focus usa highlightcolor, visibile solo se il widget ha highlightthickness > 0.
    """
    with contextlib.suppress(tk.TclError):
        widget.configure(takefocus=1)
    widget.bind("<Return>", lambda _evento: comando())
    widget.bind("<space>", lambda _evento: comando())
    return widget


def _fattore_scaling(widget):
    """Fattore di zoom dell'interfaccia (1.0 = 100%), da tk scaling rispetto all'avvio."""
    try:
        scala = float(widget.tk.call("tk", "scaling"))
    except (tk.TclError, ValueError, TypeError):
        return 1.0
    base = _SCALING_BASE or scala
    return max(0.5, min(3.0, scala / base)) if base else 1.0


def _px_zoom(widget, valore):
    """Misura in pixel adattata allo zoom dell'interfaccia (colonne, altezze)."""
    return int(round(valore * _fattore_scaling(widget)))


def _esiste(percorso):
    """True se il percorso esiste; un percorso salvato non valido non blocca l'avvio."""
    try:
        return Path(percorso).exists()
    except (OSError, ValueError):
        return False


def _hex_rgb(colore):
    colore = colore.lstrip("#")
    return tuple(int(colore[i:i + 2], 16) for i in (0, 2, 4))


def _rgb_hex(rgb):
    return "#{:02X}{:02X}{:02X}".format(*(max(0, min(255, int(valore))) for valore in rgb))


def _gradiente(colori, frazione):
    """Colore interpolato lungo una scala di colori (0.0 -> primo, 1.0 -> ultimo)."""
    if frazione <= 0:
        return colori[0]
    if frazione >= 1:
        return colori[-1]
    posizione = frazione * (len(colori) - 1)
    indice = min(int(posizione), len(colori) - 2)
    quota = posizione - indice
    inizio, fine = _hex_rgb(colori[indice]), _hex_rgb(colori[indice + 1])
    return _rgb_hex(a + (b - a) * quota for a, b in zip(inizio, fine, strict=True))


def _disegna_gradiente(canvas, colori=None, passi=56):
    """Disegna una sottile striscia multicolore sul canvas (usata come accento grafico).

    La firma di dimensioni/colori evita di ricreare i rettangoli a ogni <Configure>
    quando la dimensione non e' cambiata davvero.
    """
    colori = tuple(colori or COLORI["gradiente"])
    larghezza = max(1, canvas.winfo_width())
    altezza = max(1, canvas.winfo_height())
    firma = (larghezza, altezza, colori, passi)
    if getattr(canvas, "_gradiente_firma", None) == firma:
        return
    canvas._gradiente_firma = firma
    canvas.delete("gradiente")
    for indice in range(passi):
        x1 = int(larghezza * indice / passi)
        x2 = int(larghezza * (indice + 1) / passi) + 1
        canvas.create_rectangle(x1, 0, x2, altezza,
                                fill=_gradiente(colori, indice / max(1, passi - 1)),
                                outline="", tags="gradiente")


def _testata_finestra(finestra, titolo, sottotitolo, etichetta=None, colore_etichetta=None):
    """Testata coordinata per editor, anteprime e diff: marchio, titolo e striscia gradiente."""
    testata = tk.Frame(finestra, bg=COLORI["primario_scuro"])
    testata.pack(fill="x")
    interno = tk.Frame(testata, bg=COLORI["primario_scuro"])
    interno.pack(fill="x", padx=24, pady=(15, 14))
    marchio = tk.Canvas(interno, width=40, height=40, bg=COLORI["primario_scuro"],
                        highlightthickness=0, bd=0)
    marchio.pack(side="left", padx=(0, 13))
    marchio.create_polygon(9, 2, 31, 2, 38, 9, 38, 31, 31, 38, 9, 38, 2, 31, 2, 9,
                           fill=COLORI["accento"], outline=COLORI["testata_accento"],
                           width=1, smooth=True, splinesteps=12)
    marchio.create_text(20, 20, text="PA", fill=COLORI["primario_scuro"], font=FONT_BADGE)
    testo = tk.Frame(interno, bg=COLORI["primario_scuro"])
    testo.pack(side="left", fill="x", expand=True)
    riga = tk.Frame(testo, bg=COLORI["primario_scuro"])
    riga.pack(fill="x")
    tk.Label(riga, text=titolo, bg=COLORI["primario_scuro"], fg="#FFFFFF",
             font=FONT_SEZIONE, anchor="w").pack(side="left")
    if etichetta:
        tk.Label(riga, text=etichetta, bg=colore_etichetta or COLORI["primario"],
                 fg="#FFFFFF", font=FONT_CHIP, padx=10, pady=3,
                 highlightthickness=1,
                 highlightbackground=COLORI["testata_testo"]).pack(side="right", padx=(10, 0))
    tk.Label(testo, text=sottotitolo, bg=COLORI["primario_scuro"],
             fg=COLORI["testata_testo"], font=FONT_PICCOLO, anchor="w").pack(
        anchor="w", pady=(2, 0))
    striscia = tk.Canvas(testata, height=4, bg=COLORI["accento"], highlightthickness=0, bd=0)
    striscia.pack(fill="x")
    striscia.bind("<Configure>", lambda _evento, c=striscia: _disegna_gradiente(c))
    return testata
