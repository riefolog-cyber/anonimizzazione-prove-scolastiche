#!/usr/bin/env python3
"""Test automatici dell'interfaccia grafica (tkinter) con finestra nascosta.

Esecuzione:  python -m unittest test_gui -v
Senza desktop/interfaccia i test vengono saltati automaticamente.
"""

import shutil
import tempfile
import unittest
from pathlib import Path

import comuni
import lotto
import profili

try:
    import tkinter as tk
    from tkinter import messagebox
    _TK_OK = True
except Exception:  # pragma: no cover
    _TK_OK = False


def _cartella_prove(base):
    (base / "prove").mkdir(parents=True)
    (base / "prove" / "a.txt").write_text(
        "Nome: Mario Rossi\nClasse: 4^B\nData: 12/12/2026\n\nTema: prova\nTesto di prova.\n",
        encoding="utf-8")
    (base / "prove" / "b.txt").write_text(
        "Nome: Giulia Bianchi\nClasse: 3^A\n\nTema: prova\nAltro testo di prova.\n",
        encoding="utf-8")
    (base / "classe.txt").write_text("Mario Rossi\nGiulia Bianchi\n", encoding="utf-8")
    (base / "consegna.txt").write_text("Scrivi un breve testo.", encoding="utf-8")
    (base / "griglia.txt").write_text("- Tesi chiara\n- Due argomenti\n", encoding="utf-8")


@unittest.skipUnless(_TK_OK, "tkinter non disponibile")
class TestGui(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import gui_lotto
        except Exception as errore:  # pragma: no cover
            raise unittest.SkipTest(f"gui non importabile: {errore}")
        cls.gui = gui_lotto
        cls.tmp = Path(tempfile.mkdtemp(prefix="test-gui-"))
        _cartella_prove(cls.tmp)
        cls._salvati = (gui_lotto.BASE, gui_lotto.DEMO, gui_lotto.FILE_IMPOSTAZIONI,
                        {nome: getattr(messagebox, nome)
                         for nome in ("showwarning", "showerror", "showinfo", "askyesno")})
        gui_lotto.BASE = cls.tmp
        gui_lotto.DEMO = cls.tmp / "demo"
        gui_lotto.FILE_IMPOSTAZIONI = "impostazioni_gui_test.json"
        for nome in ("showwarning", "showerror", "showinfo"):
            setattr(messagebox, nome, lambda *a, **k: None)
        messagebox.askyesno = lambda *a, **k: True

    @classmethod
    def tearDownClass(cls):
        cls.gui.BASE, cls.gui.DEMO, cls.gui.FILE_IMPOSTAZIONI, originali = cls._salvati
        for nome, funzione in originali.items():
            setattr(messagebox, nome, funzione)
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def _nuova_app(self):
        try:
            app = self.gui.App()
        except tk.TclError as errore:  # pragma: no cover
            self.skipTest(f"interfaccia non disponibile: {errore}")
        app.withdraw()
        app.update()
        app._in_background = lambda azione, dopo, _m=None: dopo(azione())
        return app

    def test_flusso_completo(self):
        app = self._nuova_app()
        try:
            app.var_prove.set(str(self.tmp / "prove"))
            app.var_classe.set(str(self.tmp / "classe.txt"))
            app.var_uscita.set(str(self.tmp / "uscita"))
            app.var_consegna.set(str(self.tmp / "consegna.txt"))
            app.var_griglia.set(str(self.tmp / "griglia.txt"))
            app.var_istruzioni.set("")
            app.var_proponi_voto.set(True)
            app._passo1()
            self.assertEqual(len(app.tree.get_children()), 2)
            self.assertEqual(app.lbl_conteggio.cget("text"), "2 prove")
            self.assertIn("non ancora creato", app.lbl_bundle.cget("text"))
            # correzione manuale dello studente dalla GUI
            app.tree.selection_set(app.tree.get_children()[0])
            app._selezione_cambiata()
            self.assertEqual(str(app.btn_studente.cget("state")), "normal")
            salva_ask = self.gui.simpledialog.askstring
            self.gui.simpledialog.askstring = lambda *a, **k: "Nome Corretto"
            try:
                app._correggi_studente()
            finally:
                self.gui.simpledialog.askstring = salva_ask
            nomi = [app.tree.item(i, "values")[1] for i in app.tree.get_children()]
            self.assertIn("Nome Corretto", nomi)
            app.var_conferma.set(True)
            app._aggiorna_pulsanti()
            app._passo2()
            self.assertTrue((self.tmp / "uscita" / lotto.FILE_BUNDLE).exists())
            self.assertIn("include la proposta di voto", app.lbl_bundle.cget("text"))

            mappa = lotto.leggi_mappa(self.tmp / "uscita" / lotto.FILE_MAPPA)
            righe = ["codice;errori;omissioni;punti_di_forza;feedback_proposto;incertezza;"
                     "voto_proposto;motivazione_voto"]
            for riga in mappa.values():
                righe.append(f"{riga['codice']};nessuno;nessuna;punti;feedback;media;6,5;motivo")
            app.txt_risposta.delete("1.0", "end")
            app.txt_risposta.insert("1.0", "\n".join(righe))
            app._passo3()
            self.assertTrue((self.tmp / "uscita" / lotto.FILE_VALUTAZIONI).exists())
            self.assertTrue((self.tmp / "uscita" / comuni.FILE_VALUTAZIONI_XLSX).exists())
            self.assertIn("2 esiti letti", app.lbl_esito.cget("text"))
            app._esporta_feedback()
            feedback = self.tmp / "uscita" / comuni.CARTELLA_FEEDBACK
            self.assertEqual(len(list(feedback.glob("*.txt"))), 2)
            app._nuovo_lotto()
            self.assertEqual(len(app.tree.get_children()), 0)
        finally:
            app.destroy()

    def test_profilo_e_preferenze(self):
        profili.crea_profilo(self.tmp, "Profilo Test", consegna="Scrivi X",
                             griglia="Criteri", istruzioni="Tono")
        app = self._nuova_app()
        try:
            self.assertIn("Profilo Test", app.cmb_profilo.cget("values"))
            app.var_profilo.set("Profilo Test")
            app._carica_profilo()
            self.assertEqual(Path(app.var_griglia.get()).parent.name, "Profilo Test")
            self.assertEqual(Path(app.var_istruzioni.get()).parent.name, "Profilo Test")
            app._salva_impostazioni()
            salvate = (self.gui.BASE / self.gui.FILE_IMPOSTAZIONI).read_text(encoding="utf-8")
            self.assertIn("Profilo Test", salvate)
        finally:
            app.destroy()

    def test_diagnostica(self):
        app = self._nuova_app()
        try:
            app._mostra_diagnostica()
            app.update()
            finestre = [w for w in app.winfo_children() if isinstance(w, tk.Toplevel)]
            self.assertTrue(finestre)
            testo = finestre[-1].testo.get("1.0", "end-1c")
            self.assertIn("Prove anonimizzate v", testo)
            self.assertIn("Strumenti:", testo)
            self.assertIn("Stato della cartella di uscita:", testo)
            finestre[-1].destroy()
        finally:
            app.destroy()

    def test_riepilogo_cartella_prove(self):
        solo_altri = self.tmp / "solo_non_supportati"
        solo_altri.mkdir()
        (solo_altri / "tabella.xlsx").write_text("x", encoding="utf-8")
        (solo_altri / "sottocartella").mkdir()
        app = self._nuova_app()
        try:
            app.var_prove.set(str(solo_altri))
            app._riepiloga_cartella_prove(avvisa=False)
            registro = app.txt_log.get("1.0", "end-1c")
            self.assertIn("Nessuna prova supportata", registro)
            self.assertIn(".xlsx", registro)
            self.assertIn("sottocartelle", registro)
            app.var_prove.set(str(self.tmp / "prove"))
            app._riepiloga_cartella_prove(avvisa=False)
            registro = app.txt_log.get("1.0", "end-1c")
            self.assertIn("2 file trovati (2 .txt)", registro)
        finally:
            app.destroy()


if __name__ == "__main__":
    unittest.main(verbosity=2)
