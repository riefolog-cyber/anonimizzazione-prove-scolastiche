#!/usr/bin/env python3
"""Tema condiviso e utilita' grafiche (palette, font, zoom, testate) per la GUI."""

import contextlib
import tkinter as tk
from pathlib import Path
from tkinter import ttk

from comuni import PALETTA_REPORT

COLORI_CHIARO = {
    # Tema 0.46.0 "Ardesia e cobalto" (chiaro, conforme WCAG AA >= 4.5:1).
    "sfondo": PALETTA_REPORT["sfondo"],
    "superficie": PALETTA_REPORT["superficie"],
    "superficie_alt": PALETTA_REPORT["superficie_alt"],
    "superficie_testa": PALETTA_REPORT["superficie_testa"],
    "campo": "#FFFFFF",
    "bordo": PALETTA_REPORT["bordo"],
    "bordo_forte": "#C5D0E0",
    "ombra": "#D2DBE9",
    "testo": PALETTA_REPORT["testo"],
    "testo_tenue": PALETTA_REPORT["testo_tenue"],
    "titolo_sezione": "#111827",
    "primario_testo": "#2563EB",
    "primario": PALETTA_REPORT["primario"],
    "primario_scuro": PALETTA_REPORT["primario_scuro"],
    "primario_hover": "#1D4ED8",
    "primario_soft": PALETTA_REPORT["primario_soft"],
    "accento": PALETTA_REPORT["accento"],
    "accento_chiaro": "#FDBA74",
    "accento_scuro": "#9A3412",
    "accento_soft": "#FFEDD5",
    "testata_testo": "#CBD5E1",
    "testata_pillola": "#1E293B",
    "testata_pillola_hover": "#293548",
    "testata_bordo": "#334155",
    "testata_accento": "#93C5FD",
    "ok": PALETTA_REPORT["ok"],
    "ok_bordo": "#A7F3D0",
    "ok_sfondo": "#ECFDF5",
    "attenzione": "#B45309",
    "attenzione_bordo": "#FDE68A",
    "attenzione_sfondo": "#FFFBEB",
    "errore": "#B91C1C",
    "errore_bordo": "#FECACA",
    "errore_hover": "#FEE2E2",
    "errore_sfondo": "#FEF2F2",
    "esclusa_sfondo": "#F1F5F9",
    "selezione": "#E0ECFF",
    "stepper": "#FFFFFF",
    "stepper_testo": "#334155",
    "stepper_sep": "#94A3B8",
    "stepper_fatto": "#047857",
    "stepper_fatto_sfondo": "#ECFDF5",
    "stepper_hover": "#EEF2F8",
    "stepper_bordo": "#DCE3EE",
    "gradiente": ("#2563EB", "#6366F1", "#F97316"),
    "evidenzia": "#FEF08A",
    "disabilitato_sfondo": "#F1F5F9",
    "disabilitato_bordo": "#E2E8F0",
    "disabilitato_testo": "#94A3B8",
    "primario_disabilitato": "#93C5FD",
    "primario_disabilitato_testo": "#F8FAFC",
    "progressione_fondo": "#1E293B",
    "diff_rimosso_sfondo": "#FEF2F2",
    "diff_rimosso_testo": "#991B1B",
    "diff_aggiunto_sfondo": "#ECFDF5",
    "diff_aggiunto_testo": "#065F46",
    "barra_testo": "#F1F5F9",
    "barra_testo_tenue": "#CBD5E1",
    "barra_ok": "#34D399",
}

COLORI_SCURO = {
    # Tema 0.46.0 "Ardesia notte" (scuro, conforme WCAG AA >= 4.5:1).
    "sfondo": "#0B1120",
    "superficie": "#162032",
    "superficie_alt": "#1E293B",
    "superficie_testa": "#243247",
    "campo": "#0F172A",
    "bordo": "#334155",
    "bordo_forte": "#475569",
    "ombra": "#050914",
    "testo": "#F1F5F9",
    "testo_tenue": "#94A3B8",
    "titolo_sezione": "#F1F5F9",
    "primario_testo": "#60A5FA",
    "primario": "#2563EB",
    "primario_scuro": "#090E1A",
    "primario_hover": "#1D4ED8",
    "primario_soft": "#1E3A5F",
    "accento": "#F97316",
    "accento_chiaro": "#FB923C",
    "accento_scuro": "#FED7AA",
    "accento_soft": "#431407",
    "testata_testo": "#CBD5E1",
    "testata_pillola": "#1E293B",
    "testata_pillola_hover": "#293548",
    "testata_bordo": "#334155",
    "testata_accento": "#93C5FD",
    "ok": "#34D399",
    "ok_bordo": "#6EE7B7",
    "ok_sfondo": "#064E3B",
    "attenzione": "#FBBF24",
    "attenzione_bordo": "#FDE68A",
    "attenzione_sfondo": "#451A03",
    "errore": "#F87171",
    "errore_bordo": "#FCA5A5",
    "errore_hover": "#7F1D1D",
    "errore_sfondo": "#450A0A",
    "esclusa_sfondo": "#1E293B",
    "selezione": "#1E3A5F",
    "stepper": "#162032",
    "stepper_testo": "#CBD5E1",
    "stepper_sep": "#64748B",
    "stepper_fatto": "#6EE7B7",
    "stepper_fatto_sfondo": "#064E3B",
    "stepper_hover": "#243247",
    "stepper_bordo": "#334155",
    "gradiente": ("#2563EB", "#6366F1", "#F97316"),
    "evidenzia": "#854D0E",
    "disabilitato_sfondo": "#1E293B",
    "disabilitato_bordo": "#334155",
    "disabilitato_testo": "#64748B",
    "primario_disabilitato": "#1E3A5F",
    "primario_disabilitato_testo": "#94A3B8",
    "progressione_fondo": "#1E293B",
    "diff_rimosso_sfondo": "#450A0A",
    "diff_rimosso_testo": "#FECACA",
    "diff_aggiunto_sfondo": "#064E3B",
    "diff_aggiunto_testo": "#A7F3D0",
    "barra_testo": "#F1F5F9",
    "barra_testo_tenue": "#CBD5E1",
    "barra_ok": "#34D399",
}

# Dizionario mutabile in-place: ogni modulo che importa COLORI vede sempre il tema attivo.
COLORI = dict(COLORI_CHIARO)
_TEMA_SCURO = False


def applica_tema(scuro=False):
    """Attiva in-place la paletta chiara ("Ardesia e cobalto") o scura ("Ardesia notte")."""
    global _TEMA_SCURO
    _TEMA_SCURO = bool(scuro)
    COLORI.clear()
    COLORI.update(COLORI_SCURO if _TEMA_SCURO else COLORI_CHIARO)
    return _TEMA_SCURO


def tema_scuro_attivo():
    """True se e' attualmente attivo il tema scuro "Ardesia notte"."""
    return _TEMA_SCURO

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


def contrasto_wcag(colore1, colore2):
    """Rapporto di contrasto WCAG 2.1 tra due colori esadecimali (#RRGGBB)."""
    def _luminanza(colore):
        canali = []
        for valore in _hex_rgb(colore):
            c = valore / 255.0
            canali.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
        return 0.2126 * canali[0] + 0.7152 * canali[1] + 0.0722 * canali[2]

    l1, l2 = _luminanza(colore1), _luminanza(colore2)
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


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


def disegna_marchio(canvas, dimensione=40):
    """Disegna l'emblema geometrico arrotondato "PA" proporzionale a dimensione."""
    canvas.delete("marchio")
    d = max(24, int(dimensione))
    m = d * 0.06
    r = d * 0.24
    punti = (
        m + r, m, d - m - r, m,
        d - m, m, d - m, m + r,
        d - m, d - m - r, d - m, d - m,
        d - m - r, d - m, m + r, d - m,
        m, d - m, m, d - m - r,
        m, m + r, m, m,
    )
    canvas.create_polygon(
        *punti, fill=COLORI["primario"], outline=COLORI["testata_accento"],
        width=max(1, round(d / 28)), smooth=True, splinesteps=16, tags="marchio")
    dot_r = max(3, d * 0.085)
    dx, dy = d - m - dot_r * 0.75, m + dot_r * 0.75
    canvas.create_oval(
        dx - dot_r, dy - dot_r, dx + dot_r, dy + dot_r,
        fill=COLORI["accento"], outline=COLORI["primario_scuro"],
        width=max(1, round(d / 36)), tags="marchio")
    canvas.create_text(
        d / 2, d / 2 + 1, text="PA", fill="#FFFFFF",
        font=("Segoe UI Semibold", max(9, round(d * 0.29))), tags="marchio")


def _testata_finestra(finestra, titolo, sottotitolo, etichetta=None, colore_etichetta=None):
    """Testata coordinata per editor, anteprime e diff: marchio, titolo e striscia gradiente."""
    testata = tk.Frame(finestra, bg=COLORI["primario_scuro"])
    testata.pack(fill="x")
    interno = tk.Frame(testata, bg=COLORI["primario_scuro"])
    interno.pack(fill="x", padx=24, pady=(15, 14))
    marchio = tk.Canvas(interno, width=40, height=40, bg=COLORI["primario_scuro"],
                        highlightthickness=0, bd=0)
    marchio.pack(side="left", padx=(0, 13))
    disegna_marchio(marchio, 40)
    testo = tk.Frame(interno, bg=COLORI["primario_scuro"])
    testo.pack(side="left", fill="x", expand=True)
    riga = tk.Frame(testo, bg=COLORI["primario_scuro"])
    riga.pack(fill="x")
    tk.Label(riga, text=titolo, bg=COLORI["primario_scuro"], fg="#FFFFFF",
             font=FONT_SEZIONE, anchor="w").pack(side="left")
    if etichetta:
        tk.Label(riga, text=etichetta, bg=colore_etichetta or COLORI["testata_pillola"],
                 fg="#FFFFFF", font=FONT_CHIP, padx=10, pady=3,
                 highlightthickness=1,
                 highlightbackground=COLORI["testata_bordo"]).pack(side="right", padx=(10, 0))
    tk.Label(testo, text=sottotitolo, bg=COLORI["primario_scuro"],
             fg=COLORI["testata_testo"], font=FONT_PICCOLO, anchor="w").pack(
        anchor="w", pady=(2, 0))
    striscia = tk.Canvas(testata, height=4, bg=COLORI["primario"], highlightthickness=0, bd=0)
    striscia.pack(fill="x")
    striscia.bind("<Configure>", lambda _evento, c=striscia: _disegna_gradiente(c))
    return testata
