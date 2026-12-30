#!/usr/bin/env python3
"""Statistiche del lotto e grafici a barre su Canvas (senza librerie esterne)."""

import csv
import time
import tkinter as tk
from html import escape as html_escape
from pathlib import Path
from tkinter import font as tkfont
from tkinter import messagebox, ttk

import lotto
import trascodifica
from comuni import PALETTA_REPORT, VERSIONE, leggi_righe_csv, scrivi_testo_sicuro
from gui_tema import (
    COLORI,
    FONT_BASE,
    FONT_PICCOLO,
    FONT_PICCOLO_BOLD,
    _mano_sui_pulsanti,
    _px_zoom,
    _testata_finestra,
)

CARTELLA_REVISIONE = lotto.CARTELLA_REVISIONE


def dati_statistiche(uscita):
    """Dati del riepilogo del lotto (mappa, revisione, tabella): fonte unica di GUI ed export."""
    uscita = Path(uscita)
    mappa = lotto.leggi_mappa(uscita / lotto.FILE_MAPPA)
    codici = [riga["codice"] for riga in mappa.values()]
    stati = lotto.stati_prove(uscita / CARTELLA_REVISIONE, codici)
    pronta = sum(1 for stato in stati.values() if stato == "pronta")
    esclusa = sum(1 for stato in stati.values() if stato == "esclusa")
    tabella = uscita / lotto.FILE_VALUTAZIONI
    riepilogo = None
    if tabella.is_file():
        try:
            riepilogo = trascodifica.riepilogo_tabella(leggi_righe_csv(tabella))
        except (OSError, RuntimeError, csv.Error):
            riepilogo = None
    return {
        "prove": len(mappa),
        "pronta": pronta,
        "esclusa": esclusa,
        "mancante": len(codici) - pronta - esclusa,
        "da_abbinare": sum(1 for riga in mappa.values()
                           if (riga.get("studente") or "").strip().upper() == "DA_ABBINARE"),
        "bundle": (uscita / lotto.FILE_BUNDLE).exists(),
        "tabella": tabella.is_file(),
        "riepilogo": riepilogo,
    }


def _media_voti(voti):
    if not voti:
        return "-"
    return trascodifica._formatta_voto(sum(voti) / len(voti))


def esporta_statistiche_html(uscita):
    """Rapporto HTML stampabile con riepilogo, stati delle prove e voti del docente."""
    uscita = Path(uscita)
    dati = dati_statistiche(uscita)
    riepilogo = dati["riepilogo"] or {}
    voti = riepilogo.get("voti_docente", [])
    gruppi = {}
    for voto in voti:
        gruppi[round(voto, 2)] = gruppi.get(round(voto, 2), 0) + 1

    def esc(testo):
        return html_escape(str(testo))

    def barre(righe, colore):
        massimo = max((valore for _etichetta, valore in righe), default=0) or 1
        pezzi = []
        for etichetta, valore in righe:
            percentuale = int(valore / massimo * 100)
            pezzi.append(
                "<div class='barra'>"
                f"<span class='et'>{esc(etichetta)}</span>"
                f"<span class='pista'><span class='valore' style='width:{percentuale}%;"
                f"background:{colore}'></span></span>"
                f"<span class='num'>{valore}</span></div>")
        return "\n".join(pezzi)

    barre_stati = barre([
        ("Pronta per la revisione", dati["pronta"]),
        ("Da abbinare", dati["da_abbinare"]),
        ("Esclusa dal lotto", dati["esclusa"]),
        ("Manca il testo", dati["mancante"]),
    ], PALETTA_REPORT["ok"])
    barre_voti = barre(
        [(f"voto {trascodifica._formatta_voto(voto)}", numero)
         for voto, numero in sorted(gruppi.items())],
        PALETTA_REPORT["primario"]) or "<p>Nessun voto del docente nella tabella.</p>"

    righe_info = [
        ("Prove in mappa", dati["prove"]),
        ("File per l'IA", "presente" if dati["bundle"] else "assente"),
        ("Tabella voti", "presente" if dati["tabella"] else "assente"),
        ("Voti del docente",
         (f"{len(voti)} validi (media {_media_voti(voti)}), "
          f"{riepilogo.get('voti_docente_non_validi', 0)} non numerici")),
        ("Proposte IA",
         (f"{len(riepilogo.get('voti_ia', []))} "
          f"(media {_media_voti(riepilogo.get('voti_ia', []))})")),
        ("Confermate / modificate",
         f"{riepilogo.get('confermati', 0)} / {riepilogo.get('modificati', 0)}"),
    ]
    p = PALETTA_REPORT
    documento = (
        "<!DOCTYPE html><html lang='it'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        "<title>Statistiche del lotto</title><style>"
        f"body{{font-family:Segoe UI,Arial,sans-serif;max-width:860px;margin:28px auto;"
        f"padding:0 18px;background:{p['sfondo']};color:{p['testo']};line-height:1.55;}}"
        f"main{{background:{p['superficie']};border:1px solid {p['bordo']};"
        f"border-top:4px solid {p['primario']};border-radius:10px;padding:24px 28px;}}"
        f"h1{{font-size:22px;color:{p['primario_scuro']};margin:0 0 6px;}}"
        f".meta{{color:{p['testo_tenue']};font-size:13px;margin:0 0 18px;}}"
        f"h2{{font-size:15px;color:{p['primario_scuro']};margin:24px 0 10px;"
        f"border-bottom:1px solid {p['bordo']};padding-bottom:6px;}}"
        f"dl{{display:grid;grid-template-columns:max-content 1fr;gap:6px 18px;"
        f"background:{p['superficie_alt']};border:1px solid {p['bordo']};"
        f"border-radius:8px;padding:14px 18px;margin:0;}}"
        f"dt{{color:{p['testo_tenue']};}}dd{{margin:0;font-weight:600;}}"
        ".barra{display:flex;align-items:center;gap:12px;margin:6px 0;}"
        f".et{{width:190px;color:{p['testo_tenue']};font-size:14px;}}"
        f".pista{{flex:1;background:{p['superficie_testa']};border:1px solid {p['bordo']};"
        "border-radius:999px;height:14px;overflow:hidden;}"
        ".valore{display:block;height:100%;border-radius:999px;}"
        f".num{{width:38px;text-align:right;font-weight:600;color:{p['primario_scuro']};}}"
        f"footer{{margin-top:24px;color:{p['testo_tenue']};font-size:12px;"
        f"border-top:1px solid {p['bordo']};padding-top:12px;}}"
        f"@media print{{body{{background:{p['superficie']};margin:0;max-width:none;}}"
        "main{border:none;padding:0;}}"
        "</style></head><body><main>"
        "<h1>Statistiche del lotto</h1>"
        f"<p class='meta'>{esc(uscita)}<br>Generato il {time.strftime('%d/%m/%Y %H:%M')}.</p>"
        "<dl>" + "".join(f"<dt>{esc(chiave)}</dt><dd>{esc(valore)}</dd>"
                          for chiave, valore in righe_info) + "</dl>"
        "<h2>Stato delle prove</h2>" + barre_stati
        + "<h2>Voti del docente</h2>" + barre_voti
        + f"<footer>Rapporto locale generato da Prove anonimizzate v{VERSIONE}: "
          "contiene solo conteggi, nessun nome.</footer>"
          "</main></body></html>")
    destinazione = uscita / lotto.FILE_STATISTICHE_HTML
    scrivi_testo_sicuro(destinazione, documento)
    return destinazione


class FinestraStatistiche(tk.Toplevel):
    """Riepilogo visivo del lotto: stati delle prove, voti del docente e proposte IA.

    Tutti i dati vengono dal disco locale (mappa, revisione/ e tabella); nessun grafico
    esterno: le barre sono disegnate su Canvas con la sola libreria standard.
    """

    LARGHEZZA_BARRA = 300
    LARGHEZZA_ETICHETTA = 150
    PASSO_RIGA = 26

    def __init__(self, genitore, uscita):
        super().__init__(genitore)
        self.title("Statistiche del lotto")
        self.minsize(_px_zoom(self, 600), _px_zoom(self, 460))
        self.configure(bg=COLORI["sfondo"])
        self.transient(genitore)
        self.uscita = Path(uscita)
        # Le misure del grafico seguono lo zoom dell'interfaccia (1.0 = 100%).
        self.LARGHEZZA_BARRA = _px_zoom(self, self.LARGHEZZA_BARRA)
        self.LARGHEZZA_ETICHETTA = _px_zoom(self, self.LARGHEZZA_ETICHETTA)
        self.PASSO_RIGA = _px_zoom(self, self.PASSO_RIGA)
        _testata_finestra(
            self, "Statistiche del lotto",
            "Riepilogo locale di prove, testi in revisione e tabella voti",
            etichetta="Solo locale", colore_etichetta=COLORI["testata_pillola"])

        esterno = ttk.Frame(self, padding=(20, 16, 20, 16))
        esterno.pack(fill="both", expand=True)
        self.lbl_riepilogo = tk.Label(
            esterno, text="", bg=COLORI["sfondo"], fg=COLORI["testo"], justify="left",
            anchor="w", font=FONT_BASE)
        self.lbl_riepilogo.pack(fill="x", pady=(0, 12))

        self.canvas_stati = self._nuovo_canvas(esterno, "Stato delle prove")
        self.canvas_voti = self._nuovo_canvas(
            esterno, "Voti del docente (proposte IA a confronto)")

        barra = ttk.Frame(esterno)
        barra.pack(fill="x", pady=(6, 0))
        ttk.Button(barra, text="Aggiorna", style="Secondario.TButton",
                   command=self._aggiorna).pack(side="left")
        ttk.Button(barra, text="Esporta HTML", style="Secondario.TButton",
                   command=self._esporta_html).pack(side="left", padx=(8, 0))
        ttk.Button(barra, text="Chiudi", style="Primario.TButton",
                   command=self.destroy).pack(side="right")
        self.lbl_esito = tk.Label(barra, text="", bg=COLORI["sfondo"],
                                  fg=COLORI["testo_tenue"], font=FONT_PICCOLO)
        self.lbl_esito.pack(side="left", padx=(12, 0))
        self._aggiorna()

    def _nuovo_canvas(self, genitore, titolo):
        etichetta = tk.Label(genitore, text=titolo, bg=COLORI["sfondo"],
                             fg=COLORI["titolo_sezione"], font=FONT_PICCOLO_BOLD, anchor="w")
        etichetta.pack(fill="x", pady=(4, 4))
        canvas = tk.Canvas(genitore, bg=COLORI["superficie"],
                           highlightthickness=1, highlightbackground=COLORI["bordo"],
                           height=40)
        canvas.pack(fill="x", pady=(0, 12))
        return canvas

    def _disegna_barre(self, canvas, dati, colore, x_barra=None):
        """Barre orizzontali con etichetta e valore, disegnate su Canvas senza sovrapposizioni."""
        canvas.delete("all")
        font_et = tkfont.Font(root=self, font=FONT_PICCOLO)
        font_val = tkfont.Font(root=self, font=FONT_PICCOLO_BOLD)
        altezza_testo = font_et.metrics("linespace")
        max_et = max((font_et.measure(etichetta) for etichetta, _valore in dati), default=0)
        max_val = max((font_val.measure(str(valore)) for _etichetta, valore in dati), default=0)
        if x_barra is None:
            x_barra = max(self.LARGHEZZA_ETICHETTA, 10 + max_et + 14)
        altezza_barra = max(14, int(altezza_testo * 0.85))
        passo = max(self.PASSO_RIGA, altezza_testo + 10)
        larghezza_tot = x_barra + self.LARGHEZZA_BARRA + 10 + max_val + 16
        canvas.configure(width=larghezza_tot, height=16 + passo * max(1, len(dati)))
        massimo = max((valore for _etichetta, valore in dati), default=0) or 1
        for indice, (etichetta, valore) in enumerate(dati):
            y = 8 + indice * passo
            y_centro = y + altezza_barra / 2
            if indice:
                canvas.create_line(
                    10, y - 5, larghezza_tot - 10, y - 5,
                    fill=COLORI["superficie_testa"])
            canvas.create_text(10, y_centro, text=etichetta, anchor="w",
                               font=FONT_PICCOLO, fill=COLORI["testo"])
            canvas.create_rectangle(
                x_barra, y,
                x_barra + self.LARGHEZZA_BARRA, y + altezza_barra,
                fill=COLORI["superficie_testa"], outline=COLORI["bordo"])
            if valore:
                lunghezza = max(2, int(valore / massimo * self.LARGHEZZA_BARRA))
                canvas.create_rectangle(
                    x_barra, y,
                    x_barra + lunghezza, y + altezza_barra,
                    fill=colore, outline=colore)
            canvas.create_text(
                x_barra + self.LARGHEZZA_BARRA + 10, y_centro,
                text=str(valore), anchor="w", font=FONT_PICCOLO_BOLD,
                fill=COLORI["titolo_sezione"])

    @staticmethod
    def _gruppi_voti(voti):
        gruppi = {}
        for voto in voti:
            gruppi[round(voto, 2)] = gruppi.get(round(voto, 2), 0) + 1
        return gruppi

    def _aggiorna(self):
        """Rilegge mappa, revisione e tabella e ridisegna riepilogo e grafici."""
        dati = dati_statistiche(self.uscita)
        riepilogo = dati["riepilogo"]
        righe = [f"Prove in mappa: {dati['prove']}",
                 f"File per l'IA: {'presente' if dati['bundle'] else 'assente'}",
                 f"Tabella voti: {'presente' if dati['tabella'] else 'assente'}"]
        if riepilogo:
            righe.append(
                f"Voti del docente: {len(riepilogo['voti_docente'])} validi "
                f"(media {_media_voti(riepilogo['voti_docente'])}), "
                f"{riepilogo['voti_docente_non_validi']} non numerici")
            righe.append(
                f"Proposte IA: {len(riepilogo['voti_ia'])} "
                f"(media {_media_voti(riepilogo['voti_ia'])}); "
                f"{riepilogo['confermati']} confermate, {riepilogo['modificati']} modificate")
        self.lbl_riepilogo.configure(text="\n".join(righe))

        barre_stati = [
            ("Pronta per la revisione", dati["pronta"]),
            ("Da abbinare", dati["da_abbinare"]),
            ("Esclusa dal lotto", dati["esclusa"]),
            ("Manca il testo", dati["mancante"]),
        ]
        gruppi = self._gruppi_voti(riepilogo["voti_docente"] if riepilogo else [])
        if gruppi:
            dati_barre = [(f"voto {trascodifica._formatta_voto(voto)}", numero)
                          for voto, numero in sorted(gruppi.items())]
        else:
            dati_barre = [("Nessun voto del docente", 0)]
        font_et = tkfont.Font(root=self, font=FONT_PICCOLO)
        max_et = max(
            (font_et.measure(etichetta) for etichetta, _valore in barre_stati + dati_barre),
            default=0)
        x_barra = max(self.LARGHEZZA_ETICHETTA, 10 + max_et + 14)
        self._disegna_barre(self.canvas_stati, barre_stati, COLORI["ok"], x_barra=x_barra)
        self._disegna_barre(self.canvas_voti, dati_barre, COLORI["primario"], x_barra=x_barra)
        _mano_sui_pulsanti(self)

    def _esporta_html(self):
        """Salva un rapporto HTML stampabile delle statistiche correnti."""
        try:
            destinazione = esporta_statistiche_html(self.uscita)
        except OSError as errore:
            messagebox.showerror("Esportazione non riuscita", str(errore), parent=self)
            return
        self.lbl_esito.configure(text=f"Rapporto salvato: {destinazione.name}")
