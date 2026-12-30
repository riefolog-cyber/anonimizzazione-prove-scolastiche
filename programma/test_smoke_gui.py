#!/usr/bin/env python3
"""Smoke test della finestra reale: apre la GUI su dati temporanei e salva otto screenshot in TEMP.

Esecuzione:  python -m unittest test_smoke_gui -v

Non fa parte di avvia_test.bat (che resta senza finestre) ma viene eseguito da
verifiche_sviluppo.bat con un avviso. Usa una BASE temporanea (nessun file del programma o
dell'utente viene toccato); senza desktop o senza un modo di catturare lo schermo si salta
dichiarandolo. Gli screenshot (Percorsi, elenco prove popolato, conferma dell'import,
ripristino elenco studenti da backup, statistiche del lotto al 100%, statistiche, Percorsi
e Controllo del lotto al 140%) vengono salvati nella cartella temporanea del sistema, i
percorsi sono stampati e in TEMP restano solo i piu' recenti. Su Windows la cattura di ogni
finestra usa PrintWindow (funziona anche se un'altra applicazione e' in primo piano), con il
fattore di scala DPI.
"""

import contextlib
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

import lotto

try:
    import tkinter as tk
    from tkinter import messagebox
    _TK_OK = True
except Exception:  # noqa: BLE001 - tkinter puo' mancare in un ambiente senza desktop
    _TK_OK = False

TEMPO_VISIBILE = 0.6  # secondi con la finestra mostrata prima dello screenshot


def _cattura_schermo_windows(riquadro, percorso, schermo_logico=None):
    """Screenshot su Windows con PowerShell (System.Drawing), senza librerie esterne.

    Su schermi con scala DPI diversa dal 100% le coordinate viste da Python (processo
    non DPI-aware) sono piu' piccole di quelle fisiche: il riquadro viene moltiplicato per
    il fattore di scala (schermo fisico / schermo logico) prima di catturare.
    """
    if not shutil.which("powershell"):
        return False
    x, y, larghezza, altezza = riquadro
    destinazione = str(percorso).replace("'", "''")
    script = (
        "Add-Type -AssemblyName System.Windows.Forms,System.Drawing;"
        "Add-Type -TypeDefinition 'using System.Runtime.InteropServices; public class Dpi {"
        " [DllImport(\"user32.dll\")] public static extern bool SetProcessDPIAware(); }';"
        "[Dpi]::SetProcessDPIAware() | Out-Null;"
        "$f = 1.0;"
    )
    if schermo_logico:
        script += ("$f = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds.Width / "
                   f"{float(schermo_logico)}; if ($f -lt 1) {{ $f = 1.0 }};")
    script += (
        f"$x = [int]({x} * $f); $y = [int]({y} * $f);"
        f"$w = [int]({larghezza} * $f); $h = [int]({altezza} * $f);"
        "$b = New-Object System.Drawing.Bitmap $w,$h;"
        "$g = [System.Drawing.Graphics]::FromImage($b);"
        "$g.CopyFromScreen($x,$y,0,0,$b.Size);"
        f"$b.Save('{destinazione}', [System.Drawing.Imaging.ImageFormat]::Png)"
    )
    try:
        esito = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
            stdin=subprocess.DEVNULL, capture_output=True, timeout=60, check=False,
            creationflags=_flags_senza_console())
    except (OSError, subprocess.TimeoutExpired):
        return False
    return esito.returncode == 0 and Path(percorso).is_file()


def _flags_senza_console():
    """Su Windows evita che PowerShell apra una finestra console (coprirebbe la GUI)."""
    return getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0


def _cattura_finestra_windows(hwnd, percorso, flag=2):
    """Screenshot di una singola finestra Windows con PrintWindow (funziona anche se e' coperta).

    Il riquadro viene chiesto alla finestra stessa (GetClientRect), quindi non serve che sia
    in primo piano: utile per i dialoghi mentre altre applicazioni sono aperte. `flag` e'
    quello di PrintWindow: 2 usa la superficie DWM (di solito migliore), 0 il WM_PRINT classico.
    """
    if not shutil.which("powershell"):
        return False
    destinazione = str(percorso).replace("'", "''")
    script = f"""Add-Type -AssemblyName System.Drawing
$src = @'
using System;
using System.Runtime.InteropServices;
public class Finestra {{
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr hwnd, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr hwnd, out RECT rect);
  public struct RECT {{ public int Left; public int Top; public int Right; public int Bottom; }}
}}
'@
Add-Type -TypeDefinition $src
$h = [IntPtr]{int(hwnd)}
$r = New-Object Finestra+RECT
[Finestra]::GetClientRect($h, [ref]$r) | Out-Null
$w = $r.Right - $r.Left
$hh = $r.Bottom - $r.Top
if ($w -le 0 -or $hh -le 0) {{ exit 2 }}
$b = New-Object System.Drawing.Bitmap $w, $hh
$g = [System.Drawing.Graphics]::FromImage($b)
$hdc = $g.GetHdc()
$ok = [Finestra]::PrintWindow($h, $hdc, {int(flag)})
$g.ReleaseHdc($hdc)
$b.Save('{destinazione}', [System.Drawing.Imaging.ImageFormat]::Png)
if (-not $ok) {{ exit 3 }}
"""
    with tempfile.TemporaryDirectory(prefix="smoke-ps-") as tmp:
        file_script = Path(tmp) / "cattura.ps1"
        file_script.write_text(script, encoding="utf-8-sig")
        try:
            esito = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                 "-File", str(file_script)],
                stdin=subprocess.DEVNULL, capture_output=True, timeout=60, check=False,
                creationflags=_flags_senza_console())
        except (OSError, subprocess.TimeoutExpired):
            return False
    return esito.returncode == 0 and Path(percorso).is_file()


def _cattura_schermo(riquadro, percorso, schermo_logico=None):
    """Screenshot della regione (x, y, larghezza, altezza); False se non e' possibile."""
    x, y, larghezza, altezza = riquadro
    try:
        from PIL import ImageGrab
    except ImportError:
        ImageGrab = None
    if ImageGrab is not None:
        try:
            ImageGrab.grab(bbox=(x, y, x + larghezza, y + altezza)).save(percorso)
            return True
        except (OSError, ValueError):
            pass
    if os.name == "nt":
        return _cattura_schermo_windows(riquadro, percorso, schermo_logico)
    if sys.platform == "darwin" and shutil.which("screencapture"):
        esito = subprocess.run(
            ["screencapture", "-x", f"-R{x},{y},{larghezza},{altezza}", str(percorso)],
            capture_output=True, timeout=30, check=False)
        return esito.returncode == 0 and Path(percorso).is_file()
    return False


def _screenshot_valido(percorso, minimo=3000):
    """True se il PNG esiste ed e' abbastanza grande (non un'immagine vuota o uniforme)."""
    try:
        return Path(percorso).is_file() and Path(percorso).stat().st_size >= minimo
    except OSError:
        return False


def _trova_bottone(widget, testo):
    """Primo widget con il testo indicato (ricerca in profondita'); None se non c'e'."""
    for figlio in widget.winfo_children():
        try:
            if figlio.cget("text") == testo:
                return figlio
        except tk.TclError:
            pass
        trovato = _trova_bottone(figlio, testo)
        if trovato is not None:
            return trovato
    return None


def _pulisci_screenshot_vecchi(cartella, massimo=8):
    """Tiene solo i `massimo` screenshot piu' recenti dello smoke test nella cartella (TEMP).

    Restituisce quanti file vecchi sono stati rimossi.
    """
    try:
        file = list(Path(cartella).glob("anonimizza-gui-smoke-*.png"))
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


@unittest.skipUnless(_TK_OK, "tkinter non disponibile")
class TestFinestraReale(unittest.TestCase):
    """Apre la finestra vera su dati temporanei, verifica che sia disegnata e ne salva uno screenshot."""

    @classmethod
    def setUpClass(cls):
        try:
            import gui_lotto
        except Exception as errore:  # la GUI puo' non essere importabile in un ambiente senza desktop
            raise unittest.SkipTest(f"gui non importabile: {errore}") from errore
        cls.gui = gui_lotto
        cls.tmp = Path(tempfile.mkdtemp(prefix="smoke-gui-"))
        (cls.tmp / "prove").mkdir()
        (cls.tmp / "prove" / "a.txt").write_text(
            "Nome: Mario Rossi\nClasse: 4^B\n\nTema: prova\nTesto di prova.\n", encoding="utf-8")
        (cls.tmp / "classe.txt").write_text("Mario Rossi\n", encoding="utf-8")
        (cls.tmp / "consegna.txt").write_text("Scrivi un breve testo.", encoding="utf-8")
        (cls.tmp / "griglia.txt").write_text("- Chiarezza\n- Completezza\n", encoding="utf-8")
        cls._salvati = (gui_lotto.BASE, gui_lotto.DEMO, gui_lotto.FILE_IMPOSTAZIONI,
                        {nome: getattr(messagebox, nome)
                         for nome in ("showwarning", "showerror", "showinfo")})
        gui_lotto.BASE = cls.tmp
        gui_lotto.DEMO = cls.tmp / "demo"
        gui_lotto.FILE_IMPOSTAZIONI = "impostazioni_gui_smoke.json"
        for nome in ("showwarning", "showerror", "showinfo"):
            setattr(messagebox, nome, lambda *_a, **_k: None)

    @classmethod
    def tearDownClass(cls):
        cls.gui.BASE, cls.gui.DEMO, cls.gui.FILE_IMPOSTAZIONI, originali = cls._salvati
        for nome, funzione in originali.items():
            setattr(messagebox, nome, funzione)
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def _scatta(self, finestra, percorso):
        """Salva lo screenshot della finestra indicata (su Windows anche se e' coperta).

        Riprova qualche volta portando la finestra in primo piano: una finestra appena creata
        puo' non essere ancora disegnata e la cattura uscirebbe vuota (immagine uniforme,
        pochissimi byte), oppure un'altra applicazione puo' coprirla.
        """
        for _tentativo in range(4):
            with contextlib.suppress(tk.TclError):
                if finestra.state() == "iconic":
                    finestra.deiconify()
                finestra.lift()
                finestra.attributes("-topmost", True)
            # Repaint completo prima della cattura: senza questo lo screenshot puo' mostrare
            # la disposizione precedente al ridimensionamento.
            finestra.update_idletasks()
            finestra.update()
            time.sleep(0.25)
            finestra.update()
            if os.name == "nt":
                for flag in (2, 0):
                    with contextlib.suppress(tk.TclError):
                        if (self._scatta_printwindow(finestra, percorso, flag)
                                and _screenshot_valido(percorso)):
                            return True
            riquadro = (finestra.winfo_rootx(), finestra.winfo_rooty(),
                        max(1, finestra.winfo_width()), max(1, finestra.winfo_height()))
            if (_cattura_schermo(riquadro, percorso, finestra.winfo_screenwidth())
                    and _screenshot_valido(percorso)):
                return True
        return False

    @staticmethod
    def _scatta_printwindow(finestra, percorso, flag=2):
        """Cattura della finestra Windows con PrintWindow, tenendo attivo il ciclo di eventi Tk.

        PrintWindow chiede alla finestra di ridisegnarsi (WM_PRINT): se il thread Tk fosse
        fermo in attesa del comando, la finestra non potrebbe rispondere e la cattura
        resterebbe bloccata. Per questo PowerShell lavora in un thread mentre qui si
        continua a chiamare update(); l'handle si legge qui, nel thread principale.
        """
        hwnd = finestra.winfo_id()
        esito = {}

        def cattura():
            esito["ok"] = _cattura_finestra_windows(hwnd, percorso, flag)

        thread = threading.Thread(target=cattura, daemon=True)
        thread.start()
        scadenza = time.monotonic() + 30
        while thread.is_alive() and time.monotonic() < scadenza:
            try:
                finestra.update()
            except tk.TclError:
                break
            time.sleep(0.02)
        thread.join(timeout=1)
        return bool(esito.get("ok"))

    def test_finestra_reale_e_screenshot(self):
        try:
            app = self.gui.App()
        except tk.TclError as errore:  # pragma: no cover
            self.skipTest(f"interfaccia non disponibile: {errore}")
        base = Path(tempfile.gettempdir()) / (
            f"anonimizza-gui-smoke-{time.strftime('%Y%m%d-%H%M%S')}")
        percorso_percorsi = base.with_name(base.name + "-percorsi.png")
        percorso_elenco = base.with_name(base.name + "-elenco.png")
        percorso_conferma = base.with_name(base.name + "-conferma.png")
        percorso_backup = base.with_name(base.name + "-backup-elenco.png")
        percorso_statistiche = base.with_name(base.name + "-statistiche.png")
        percorso_statistiche_140 = base.with_name(base.name + "-statistiche-140.png")
        percorso_percorsi_140 = base.with_name(base.name + "-percorsi-140.png")
        percorso_controllo_140 = base.with_name(base.name + "-controllo-140.png")
        percorso_scuro = base.with_name(base.name + "-scuro.png")
        catturati = []
        try:
            app.state("normal")
            app.geometry("1120x820+40+30")
            app.var_prove.set(str(self.tmp / "prove"))
            app.var_classe.set(str(self.tmp / "classe.txt"))
            app.var_uscita.set(str(self.tmp / "uscita"))
            app.var_consegna.set(str(self.tmp / "consegna.txt"))
            app.var_griglia.set(str(self.tmp / "griglia.txt"))
            app.deiconify()
            # In primo piano per tutte le catture: -topmost resta attivo fino alla fine, cosi'
            # un'altra finestra sempre-in-primo-piano non copre gli screenshot.
            app.attributes("-topmost", True)
            app.lift()
            app.focus_force()
            app.update()
            if not app.winfo_viewable():
                self.skipTest("finestra non visualizzabile in questa sessione (desktop assente?)")
            self.assertGreaterEqual(app.winfo_width(), 700)
            # 1) screenshot della schermata iniziale (Percorsi, prima di elaborare nulla)
            catturati.append(self._scatta(app, percorso_percorsi))
            # I pulsanti dell'elenco studenti devono stare dentro la finestra predefinita
            # (controllo qui: la card Percorsi e' in vista, prima di scorrere al passo 1).
            # Si guarda la geometria, non la visibilita' sullo schermo: il test non deve
            # dipendere da cosa l'utente ha in primo piano.
            for testo in ("Importa...", "Incolla..."):
                bottone = _trova_bottone(app, testo)
                self.assertIsNotNone(bottone, f"pulsante '{testo}' non trovato")
                self.assertTrue(bottone.winfo_manager(), f"pulsante '{testo}' non disposto")
                self.assertLessEqual(bottone.winfo_rootx() + bottone.winfo_width(),
                                     app.winfo_rootx() + app.winfo_width(),
                                     f"pulsante '{testo}' tagliato fuori dalla finestra")
            # 2) un passo vero in background, cosi' nel secondo screenshot l'elenco e' popolato
            app._passo1()
            scadenza = time.monotonic() + 30
            while app._occupato and time.monotonic() < scadenza:
                app.update()
                time.sleep(0.05)
            self.assertFalse(app._occupato, "l'elaborazione non e' terminata")
            self.assertEqual(len(app.tree.get_children()), 1)
            for _ in range(int(TEMPO_VISIBILE / 0.05)):
                app.update()
                time.sleep(0.05)
            # Scorre sulla card del passo 1, cosi' nel secondo screenshot si vede l'elenco prove.
            app._vai_al_passo("passo1")
            app.update()
            catturati.append(self._scatta(app, percorso_elenco))
            # 3) finestra di conferma dell'import, con la casella per invertire cognome;nome.
            nomi_invertiti = ["Rossi Mario", "Bianchi Giulia"]
            dialogo = self.gui._FinestraConfermaImport(
                app, "elenco.csv", nomi_invertiti, self.tmp / "classe.txt",
                calcola=lambda scambia: (["Mario Rossi", "Giulia Bianchi"] if scambia
                                         else nomi_invertiti))
            dialogo.deiconify()
            dialogo.lift()
            dialogo.update()
            try:
                self.assertIsNotNone(dialogo.chk_scambia)
                dialogo.chk_scambia.invoke()
                dialogo.update()
                self.assertEqual(dialogo.nomi, ["Mario Rossi", "Giulia Bianchi"])
                catturati.append(self._scatta(dialogo, percorso_conferma))
            finally:
                dialogo.destroy()
            # 4) finestra "Ripristina elenco studenti da backup" con un backup di esempio
            classe_esempio = self.tmp / "classe-backup.txt"
            classe_esempio.write_text("Mario Rossi\nGiulia Bianchi\n", encoding="utf-8")
            uscita_backup = self.tmp / "uscita-backup"
            lotto.backup_classe(uscita_backup, classe_esempio)
            finestra_backup = self.gui.FinestraBackupClasse(
                app, uscita_backup, classe_esempio)
            finestra_backup.deiconify()
            finestra_backup.lift()
            finestra_backup.update()
            try:
                self.assertEqual(len(finestra_backup.tree.get_children()), 1)
                finestra_backup._mostra_anteprima()
                self.assertIn("Giulia Bianchi", finestra_backup.testo.get("1.0", "end-1c"))
                catturati.append(self._scatta(finestra_backup, percorso_backup))
            finally:
                finestra_backup.destroy()
            # 5) finestra "Statistiche del lotto" con i grafici, da una tabella di esempio
            uscita = self.tmp / "uscita"
            codice = lotto.leggi_mappa(uscita / lotto.FILE_MAPPA)["a.txt"]["codice"]
            (uscita / lotto.FILE_VALUTAZIONI).write_text(
                "codice;studente;errori;omissioni;punti_di_forza;feedback_proposto;"
                "feedback_finale;incertezza;voto_proposto_ia;motivazione_voto;voto_docente;"
                "decisione_docente;note_docente\n"
                f"{codice};Mario Rossi;nessuno;nessuna;tesi chiara;prova completa;"
                "prova completa;bassa;6,5;buon lavoro;7;confermato;ok\n", encoding="utf-8")
            statistiche = self.gui.FinestraStatistiche(app, uscita)
            statistiche.deiconify()
            statistiche.lift()
            statistiche.update()
            try:
                riepilogo = statistiche.lbl_riepilogo.cget("text")
                self.assertIn("Prove in mappa: 1", riepilogo)
                self.assertIn("Tabella voti: presente", riepilogo)
                self.assertIn("Voti del docente: 1 validi", riepilogo)
                self.assertTrue(statistiche.canvas_stati.find_all())
                self.assertTrue(statistiche.canvas_voti.find_all())
                catturati.append(self._scatta(statistiche, percorso_statistiche))
            finally:
                statistiche.destroy()
            # 6) finestra "Statistiche del lotto" allo zoom massimo (140%)
            zoom_precedente = app._zoom_interfaccia
            try:
                app._zoom_interfaccia = 140
                app._applica_zoom_interfaccia()
                app.update()
                statistiche_140 = self.gui.FinestraStatistiche(app, uscita)
                statistiche_140.deiconify()
                statistiche_140.lift()
                statistiche_140.update()
                try:
                    for canvas in (statistiche_140.canvas_stati, statistiche_140.canvas_voti):
                        rettangoli = [
                            canvas.bbox(elemento)
                            for elemento in canvas.find_all()
                            if canvas.type(elemento) == "rectangle"
                        ]
                        min_x_barra = min(r[0] for r in rettangoli if r is not None)
                        larghezza_canvas = canvas.winfo_width()
                        for elemento in canvas.find_all():
                            if canvas.type(elemento) != "text":
                                continue
                            testo = canvas.itemcget(elemento, "text")
                            riquadro = canvas.bbox(elemento)
                            self.assertIsNotNone(riquadro)
                            if not testo.isdigit():
                                self.assertLessEqual(
                                    riquadro[2], min_x_barra,
                                    f"zoom 140%: etichetta '{testo}' sovrapposta alla barra")
                            self.assertLessEqual(
                                riquadro[2], larghezza_canvas,
                                f"zoom 140%: testo '{testo}' tagliato a destra")
                    catturati.append(self._scatta(statistiche_140, percorso_statistiche_140))
                finally:
                    statistiche_140.destroy()
                # 7) schermata Percorsi allo zoom massimo (140%)
                app._vai_al_passo("percorsi")
                app.update()
                barra_w = app.barra_stato.winfo_width()
                ris_x = app.lbl_riservatezza.master.winfo_x()
                ris_w = app.lbl_riservatezza.master.winfo_width()
                self.assertGreaterEqual(ris_x, 0)
                self.assertLessEqual(ris_x + ris_w, barra_w + 1,
                                     "zoom 140%: badge 'Solo locale' tagliato nella barra di stato")
                for testo in ("Importa...", "Incolla..."):
                    bottone = _trova_bottone(app, testo)
                    self.assertIsNotNone(bottone, f"pulsante '{testo}' non trovato a 140%")
                    self.assertTrue(bottone.winfo_manager(), f"pulsante '{testo}' non disposto a 140%")
                catturati.append(self._scatta(app, percorso_percorsi_140))
                # 8) finestra "Controllo del lotto" allo zoom massimo (140%)
                controllo_140 = self.gui.FinestraControllo(
                    app, uscita, classe=self.tmp / "classe.txt", proponi_voto=True)
                controllo_140.deiconify()
                controllo_140.lift()
                controllo_140.update()
                try:
                    self.assertGreaterEqual(len(controllo_140.tree.get_children()), 4)
                    btn_chiudi = _trova_bottone(controllo_140, "Chiudi")
                    self.assertIsNotNone(btn_chiudi)
                    self.assertLessEqual(
                        btn_chiudi.winfo_rootx() + btn_chiudi.winfo_width(),
                        controllo_140.winfo_rootx() + controllo_140.winfo_width() + 1,
                        "zoom 140%: pulsante 'Chiudi' tagliato in Controllo del lotto")
                    catturati.append(self._scatta(controllo_140, percorso_controllo_140))
                finally:
                    controllo_140.destroy()
            finally:
                app._zoom_interfaccia = zoom_precedente
                app._applica_zoom_interfaccia()
                app.update()
            # 9) schermata Percorsi in tema scuro "Ardesia notte" (100%)
            import gui_tema
            try:
                app._cambia_tema_scuro(True)
                app._vai_al_passo("percorsi")
                app.update()
                catturati.append(self._scatta(app, percorso_scuro))
            finally:
                app._cambia_tema_scuro(False)
                gui_tema.applica_tema(False)
                app.update()
            if not all(catturati):
                self.skipTest("cattura dello schermo non disponibile in questo momento "
                              "(altra finestra in primo piano o desktop non visibile)")
            tutti_screenshot = (
                percorso_percorsi, percorso_elenco, percorso_conferma,
                percorso_backup, percorso_statistiche, percorso_statistiche_140,
                percorso_percorsi_140, percorso_controllo_140, percorso_scuro)
            for percorso in tutti_screenshot:
                self.assertTrue(percorso.is_file(), f"screenshot non creato: {percorso}")
                self.assertGreater(percorso.stat().st_size, 3000,
                                   f"screenshot sospettosamente piccolo: {percorso}")
                print(f"Screenshot della finestra: {percorso}")
        finally:
            # Igiene: via gli screenshot non validi e quelli vecchi dello smoke test.
            for percorso in (percorso_percorsi, percorso_elenco, percorso_conferma,
                             percorso_backup, percorso_statistiche, percorso_statistiche_140,
                             percorso_percorsi_140, percorso_controllo_140, percorso_scuro):
                if percorso.is_file() and not _screenshot_valido(percorso):
                    with contextlib.suppress(OSError):
                        percorso.unlink()
            _pulisci_screenshot_vecchi(tempfile.gettempdir())
            with contextlib.suppress(tk.TclError):
                app.attributes("-topmost", False)
            app.destroy()


class TestPuliziaScreenshot(unittest.TestCase):
    """La pulizia degli screenshot dello smoke test tiene solo i piu' recenti."""

    def test_tiene_solo_i_piu_recenti(self):
        with tempfile.TemporaryDirectory() as tmp:
            for indice in range(8):
                percorso = Path(tmp) / f"anonimizza-gui-smoke-20260101-00000{indice}-elenco.png"
                percorso.write_bytes(b"png")
                os.utime(percorso, (1000 + indice, 1000 + indice))
            altro = Path(tmp) / "altro.png"
            altro.write_bytes(b"png")
            self.assertEqual(_pulisci_screenshot_vecchi(tmp, massimo=5), 3)
            rimasti = sorted(p.name for p in Path(tmp).glob("anonimizza-gui-smoke-*.png"))
            self.assertEqual(len(rimasti), 5)
            self.assertNotIn("anonimizza-gui-smoke-20260101-000000-elenco.png", rimasti)
            self.assertNotIn("anonimizza-gui-smoke-20260101-000002-elenco.png", rimasti)
            self.assertIn("anonimizza-gui-smoke-20260101-000007-elenco.png", rimasti)
            self.assertTrue(altro.exists())  # i file di altri programmi non si toccano
            self.assertEqual(_pulisci_screenshot_vecchi(tmp, massimo=5), 0)
            self.assertEqual(_pulisci_screenshot_vecchi(Path(tmp) / "assente"), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
