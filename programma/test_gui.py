#!/usr/bin/env python3
"""Test automatici dell'interfaccia grafica (tkinter) con finestra nascosta.

Esecuzione:  python -m unittest test_gui -v
Senza desktop/interfaccia i test vengono saltati automaticamente.
"""

import contextlib
import importlib.util
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import comuni
import excel
import lotto
import profili
import trascodifica

try:
    import tkinter as tk
    from tkinter import messagebox, ttk
    _TK_OK = True
except Exception:  # noqa: BLE001 - tkinter puo' mancare in un ambiente senza desktop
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
        except Exception as errore:  # la GUI puo' non essere importabile
            raise unittest.SkipTest(f"gui non importabile: {errore}") from errore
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
            setattr(messagebox, nome, lambda *_a, **_k: None)
        messagebox.askyesno = lambda *_a, **_k: True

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
        def in_background(azione, dopo, _m=None, progresso=False):
            del progresso  # firma compatibile con App._in_background (chiamata per keyword)
            dopo(azione())

        app._in_background = in_background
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
            self.assertIn("\u2713", app._lbl_stepper["passo1"].cget("text"))
            app.var_conferma.set(True)
            app._passo1()
            self.assertFalse(app.var_conferma.get())
            app._aggiorna_tutto()
            self.assertEqual(app.lbl_conteggio.cget("text"), "2 prove")
            self.assertEqual(app.lbl_stato_pronte.cget("text"), "● Pronte: 2")
            self.assertEqual(app.lbl_stato_attenzione.cget("text"), "● Da controllare: 0")
            self.assertEqual(app.lbl_stato_escluse.cget("text"), "● Escluse: 0")
            self.assertIn("non ancora creato", app.lbl_bundle.cget("text"))
            # filtro cliccabile per stato
            app._filtra_per_stato("pronta")
            self.assertEqual(app._filtro_stato, "pronta")
            self.assertEqual(len(app.tree.get_children()), 2)
            self.assertEqual(app.lbl_conteggio.cget("text"), "2 di 2 prove")
            self.assertEqual(str(app.lbl_stato_pronte.cget("highlightbackground")).upper(),
                             self.gui.COLORI["ok"].upper())
            app._filtra_per_stato("esclusa")
            self.assertEqual(len(app.tree.get_children()), 0)
            self.assertEqual(app.lbl_conteggio.cget("text"), "0 di 2 prove")
            app._filtra_per_stato("esclusa")
            self.assertIsNone(app._filtro_stato)
            self.assertEqual(len(app.tree.get_children()), 2)
            self.assertEqual(app.lbl_conteggio.cget("text"), "2 prove")
            # correzione manuale dello studente dalla GUI
            app.tree.selection_set(app.tree.get_children()[0])
            app._selezione_cambiata()
            self.assertEqual(str(app.btn_studente.cget("state")), "normal")
            salva_ask = self.gui.simpledialog.askstring
            self.gui.simpledialog.askstring = lambda *_a, **_k: "Nome Corretto"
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
            self.assertIn("\u2713", app._lbl_stepper["passo2"].cget("text"))

            mappa = lotto.leggi_mappa(self.tmp / "uscita" / lotto.FILE_MAPPA)
            righe = [("codice;errori;omissioni;punti_di_forza;feedback_proposto;incertezza;"
                      "voto_proposto;motivazione_voto")]
            righe.extend(
                f"{riga['codice']};nessuno;nessuna;punti;feedback;media;6,5;motivo"
                for riga in mappa.values()
            )
            app.txt_risposta.delete("1.0", "end")
            app.txt_risposta.insert("1.0", "\n".join(righe))
            app._salva_risposta()
            salvata = (self.tmp / "uscita" / lotto.FILE_RISPOSTA).read_text(encoding="utf-8")
            self.assertIn("voto_proposto", salvata)
            app.txt_risposta.delete("1.0", "end")
            app.txt_risposta.insert("1.0", "\n".join(righe))
            app._passo3()
            self.assertTrue((self.tmp / "uscita" / lotto.FILE_VALUTAZIONI).exists())
            self.assertTrue((self.tmp / "uscita" / comuni.FILE_VALUTAZIONI_XLSX).exists())
            self.assertIn("\u2713", app._lbl_stepper["passo3"].cget("text"))
            self.assertIn("\u2713", app._lbl_stepper["passo3"].cget("text"))
            self.assertIn("2 esiti letti", app.lbl_esito.cget("text"))
            app._anteprima_tabella()
            app.update()
            anteprime = [w for w in app.winfo_children()
                         if isinstance(w, self.gui.FinestraTabella)]
            self.assertEqual(len(anteprime), 1)
            self.assertIn(lotto.FILE_VALUTAZIONI, anteprime[0].title())
            self.assertEqual(len(anteprime[0].tree.get_children()), 2)
            anteprime[0].destroy()
            app._esporta_feedback()
            feedback = self.tmp / "uscita" / comuni.CARTELLA_FEEDBACK
            self.assertEqual(len(list(feedback.glob("*.txt"))), 2)
            app._nuovo_lotto()
            self.assertEqual(len(app.tree.get_children()), 0)
        finally:
            app.destroy()

    def test_editor_modifica_e_cerca(self):
        app = self._nuova_app()
        try:
            percorso = self.tmp / "editor_test.txt"
            percorso.write_text("Prima riga di prova. Seconda prova.\n", encoding="utf-8")
            salvati = []
            editor = self.gui.EditorTesto(app, percorso, titolo="Revisione test",
                                         al_salvataggio=lambda: salvati.append(True))
            editor.withdraw()
            editor.update()
            self.assertEqual(editor.title(), "Revisione test")
            self.assertIn("parole", editor.lbl_conteggio.cget("text"))
            editor.testo.mark_set("insert", "1.5")
            editor._aggiorna_posizione()
            self.assertEqual(editor.lbl_posizione.cget("text"), "Riga 1, colonna 6")
            editor.var_cerca.set("prova")
            editor._cerca_programmata()
            self.assertEqual(editor.lbl_cerca.cget("text"), "1 di 2")
            editor._cerca(True)
            self.assertEqual(editor.lbl_cerca.cget("text"), "2 di 2")
            editor._cerca(True)
            self.assertEqual(editor.lbl_cerca.cget("text"), "1 di 2")
            editor._cerca(False)
            self.assertEqual(editor.lbl_cerca.cget("text"), "2 di 2")
            editor._cerca(False)
            self.assertEqual(editor.lbl_cerca.cget("text"), "1 di 2")
            # sostituzione: una occorrenza e poi tutte (con undo raggruppato)
            editor.var_sostituisci.set("esame")
            editor._sostituisci()
            self.assertIn("Prima riga di esame. Seconda prova.",
                          editor.testo.get("1.0", "end-1c"))
            editor._sostituisci(tutto=True)
            self.assertIn("Prima riga di esame. Seconda esame.",
                          editor.testo.get("1.0", "end-1c"))
            editor._annulla()
            self.assertIn("Prima riga di esame. Seconda prova.",
                          editor.testo.get("1.0", "end-1c"))
            editor.testo.insert("end", "Seconda riga.\n")
            editor.update()
            self.assertTrue(editor._modificato())
            self.assertEqual(editor.title(), "*Revisione test")
            editor.salva()
            editor.update()
            self.assertEqual(salvati, [True])
            self.assertIn("Seconda riga.", percorso.read_text(encoding="utf-8"))
            self.assertEqual(editor.title(), "Revisione test")
            editor.destroy()
        finally:
            app.destroy()

    def test_editor_annulla_e_ripeti(self):
        app = self._nuova_app()
        try:
            percorso = self.tmp / "editor_undo.txt"
            percorso.write_text("Prima riga\n", encoding="utf-8")
            editor = self.gui.EditorTesto(app, percorso, titolo="Undo test")
            editor.withdraw()
            editor.update()
            editor.testo.insert("end", "Aggiunta\n")
            editor.update()
            self.assertTrue(editor._modificato())
            editor._annulla()
            editor.update()
            self.assertNotIn("Aggiunta", editor.testo.get("1.0", "end-1c"))
            editor._ripeti()
            editor.update()
            self.assertIn("Aggiunta", editor.testo.get("1.0", "end-1c"))
            editor.destroy()
        finally:
            app.destroy()

    def test_editor_file_troppo_grande_non_sovrascritto(self):
        app = self._nuova_app()
        originale = self.gui.estrai_testo.MAX_TESTO_FILE
        try:
            percorso = self.tmp / "editor_grande.txt"
            percorso.write_text("contenuto originale\n", encoding="utf-8")
            self.gui.estrai_testo.MAX_TESTO_FILE = 5
            editor = self.gui.EditorTesto(app, percorso, titolo="Grande")
            editor.withdraw()
            editor.update()
            self.assertIn("Lettura non riuscita", editor.etichetta_stato.cget("text"))
            editor.salva()
            self.assertEqual(percorso.read_text(encoding="utf-8"), "contenuto originale\n")
            editor.destroy()
        finally:
            self.gui.estrai_testo.MAX_TESTO_FILE = originale
            app.destroy()

    def test_anteprima_ricarica(self):
        app = self._nuova_app()
        try:
            percorso = self.tmp / "anteprima_ricarica.txt"
            percorso.write_text("prima versione\n", encoding="utf-8")
            anteprima = self.gui.AnteprimaTesto(app, percorso)
            anteprima.withdraw()
            anteprima.update()
            self.assertIn("prima versione", anteprima.testo.get("1.0", "end-1c"))
            percorso.write_text("seconda versione\n", encoding="utf-8")
            anteprima._ricarica()
            self.assertIn("seconda versione", anteprima.testo.get("1.0", "end-1c"))
            self.assertIn("ricaricato", anteprima.etichetta_stato.cget("text"))
            anteprima.destroy()
        finally:
            app.destroy()

    def test_editor_avviso_modifica_esterna(self):
        app = self._nuova_app()
        try:
            percorso = self.tmp / "esterno.txt"
            percorso.write_text("originale\n", encoding="utf-8")
            editor = self.gui.EditorTesto(app, percorso, titolo="Revisione esterna")
            editor.withdraw()
            editor.update()
            percorso.write_text("modificato da altro programma\n", encoding="utf-8")
            editor.testo.insert("end", "aggiunta locale\n")
            originale_ask = messagebox.askyesno
            domande = []
            messagebox.askyesno = lambda *_a, **_k: (domande.append(_a), False)[1]
            try:
                editor.salva()
            finally:
                messagebox.askyesno = originale_ask
            self.assertTrue(domande)
            self.assertEqual(percorso.read_text(encoding="utf-8"),
                             "modificato da altro programma\n")
            self.assertIn("cambiato su disco", editor.etichetta_stato.cget("text"))
            messagebox.askyesno = lambda *_a, **_k: True
            try:
                editor.salva()
            finally:
                messagebox.askyesno = originale_ask
            self.assertIn("aggiunta locale", percorso.read_text(encoding="utf-8"))
            editor.destroy()
        finally:
            app.destroy()

    def test_guida_strumenti(self):
        app = self._nuova_app()
        try:
            chiamate = []
            originale = messagebox.showinfo
            messagebox.showinfo = lambda *a, **k: chiamate.append((a, k))
            try:
                app._mostra_guida_strumenti()
            finally:
                messagebox.showinfo = originale
            self.assertTrue(chiamate)
            titolo = chiamate[0][0][0]
            testo = " ".join(str(argomento) for argomento in chiamate[0][0])
            self.assertEqual(titolo, "Strumenti OCR e PDF")
            self.assertIn("Tesseract", testo)
            self.assertIn("Poppler", testo)
        finally:
            app.destroy()

    def test_editor_unico_per_file(self):
        app = self._nuova_app()
        try:
            percorso = self.tmp / "unico.txt"
            percorso.write_text("Testo di prova.\n", encoding="utf-8")
            app._apri_editor(percorso, titolo="Revisione test")
            app.update()
            finestre = [w for w in app.winfo_children()
                        if isinstance(w, self.gui.EditorTesto)]
            self.assertEqual(len(finestre), 1)
            primo = finestre[0]
            alias = percorso.parent / "." / percorso.name
            app._apri_editor(alias, titolo="Revisione test")
            app.update()
            finestre = [w for w in app.winfo_children()
                        if isinstance(w, self.gui.EditorTesto)]
            self.assertEqual(finestre, [primo])
            self.assertEqual(len(app._editori), 1)
            primo.destroy()
            app.update()
            self.assertEqual(app._editori, {})
            app._apri_editor(percorso, titolo="Revisione test")
            app.update()
            finestre = [w for w in app.winfo_children()
                        if isinstance(w, self.gui.EditorTesto)]
            self.assertEqual(len(finestre), 1)
            self.assertIsNot(finestre[0], primo)
            self.assertTrue(finestre[0].winfo_exists())
            finestre[0].destroy()
            app.update()
            self.assertEqual(app._editori, {})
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

    def test_percorsi_ricordati_per_profilo(self):
        impostazioni = self.tmp / self.gui.FILE_IMPOSTAZIONI
        impostazioni.unlink(missing_ok=True)
        creati = [profili.crea_profilo(self.tmp, nome, consegna="C", griglia="G", istruzioni="")
                  for nome in ("Profilo Uno", "Profilo Due")]
        cartelle = [self.tmp / "prove-uno", self.tmp / "prove-due",
                    self.tmp / "uscita-uno", self.tmp / "uscita-due"]
        for cartella in cartelle:
            cartella.mkdir(exist_ok=True)
        prova_uno, prova_due, uscita_uno, uscita_due = (str(c) for c in cartelle)
        try:
            app = self._nuova_app()
            try:
                app.var_prove.set(prova_uno)
                app.var_uscita.set(uscita_uno)
                app.var_profilo.set("Profilo Uno")
                app._carica_profilo()
                self.assertEqual(app._profilo_attivo, "Profilo Uno")
                # Si lavora con il Profilo Uno usando altri percorsi...
                app.var_prove.set(prova_due)
                app.var_uscita.set(uscita_due)
                app.var_profilo.set("Profilo Due")
                app._carica_profilo()
                self.assertEqual(app._profilo_attivo, "Profilo Due")
                self.assertEqual(app._percorsi_profilo["Profilo Uno"],
                                 {"prove": prova_due, "uscita": uscita_due})
                # ...poi si torna al Profilo Uno e tornano i suoi percorsi.
                app.var_prove.set(prova_uno)
                app.var_uscita.set(uscita_uno)
                app.var_profilo.set("Profilo Uno")
                app._carica_profilo()
                self.assertEqual(app.var_prove.get(), prova_due)
                self.assertEqual(app.var_uscita.get(), uscita_due)
                self.assertEqual(app._percorsi_profilo["Profilo Due"],
                                 {"prove": prova_uno, "uscita": uscita_uno})
                salvate = json.loads(impostazioni.read_text(encoding="utf-8"))
                self.assertIn("Profilo Uno", salvate["profilo_percorsi"])
            finally:
                app.destroy()
            # Al riavvio le memorie vengono rilette; percorsi spariti e profili
            # inesistenti vengono scartati senza bloccare l'avvio.
            dati = json.loads(impostazioni.read_text(encoding="utf-8"))
            dati["profilo_percorsi"]["Profilo Uno"]["prove"] = str(self.tmp / "sparita")
            dati["profilo_percorsi"]["Profilo Fantasma"] = {"prove": prova_uno}
            impostazioni.write_text(json.dumps(dati), encoding="utf-8")
            app2 = self._nuova_app()
            try:
                self.assertEqual(app2._percorsi_profilo["Profilo Uno"],
                                 {"uscita": uscita_due})
                self.assertNotIn("Profilo Fantasma", app2._percorsi_profilo)
            finally:
                app2.destroy()
        finally:
            for profilo in creati:
                shutil.rmtree(profilo["cartella"], ignore_errors=True)
            impostazioni.unlink(missing_ok=True)

    def test_importa_elenco_studenti(self):
        impostazioni = self.tmp / self.gui.FILE_IMPOSTAZIONI
        csv_file = self.tmp / "elenco.csv"
        csv_file.write_text("nome;cognome;classe\nAnna;Verdi;3A\nLuca;Neri;3A\nAnna;Verdi;3A\n",
                            encoding="utf-8")
        destinazione = self.tmp / "classe-importata.txt"
        destinazione.write_text("Vecchio Nome\n", encoding="utf-8")
        uscita = self.tmp / "uscita-elenco"
        app = self._nuova_app()
        originale = self.gui.filedialog.askopenfilename
        try:
            app.var_classe.set(str(destinazione))
            app.var_uscita.set(str(uscita))
            self.gui.filedialog.askopenfilename = lambda *_a, **_k: str(csv_file)
            conferme = []

            def conferma(*argomenti, **_opzioni):
                conferme.append(argomenti)
                return argomenti[1]  # i nomi confermati (come fa la finestra di conferma)

            app._chiedi_conferma_import = conferma
            app._importa_elenco()
            self.assertEqual(destinazione.read_text(encoding="utf-8"), "Anna Verdi\nLuca Neri\n")
            self.assertEqual(app.var_classe.get(), str(destinazione))
            self.assertEqual(len(conferme), 1)
            self.assertEqual(list(conferme[0][1]), ["Anna Verdi", "Luca Neri"])
            self.assertIn("2 nomi", app.lbl_stato.cget("text"))
            self.assertIn("backup/", app.lbl_stato.cget("text"))
            salvate = json.loads(impostazioni.read_text(encoding="utf-8"))
            self.assertEqual(salvate["classe"], str(destinazione))
            # l'elenco precedente e' in backup/ della cartella di uscita, con il marcatore del lotto
            copie = list((uscita / comuni.CARTELLA_BACKUP).glob("classe_*.txt"))
            self.assertEqual(len(copie), 1)
            self.assertEqual(copie[0].read_text(encoding="utf-8"), "Vecchio Nome\n")
            self.assertTrue((uscita / lotto.FILE_MARCATORE).exists())
            # "Riporta l'elenco studenti allo stato precedente" riporta l'elenco precedente
            app._ripristina_elenco_precedente()
            self.assertEqual(destinazione.read_text(encoding="utf-8"), "Vecchio Nome\n")
            self.assertIn("ripristinato", app.lbl_stato.cget("text"))
            self.assertIsNone(app._ultimo_backup_classe)
            self.assertEqual(len(list((uscita / comuni.CARTELLA_BACKUP).glob("classe_*.txt"))), 2)
            # Conferma negata: nessuna modifica (e nessun nuovo backup)
            destinazione.write_text("Mario Rossi\n", encoding="utf-8")
            app._chiedi_conferma_import = lambda *_a, **_k: False
            app._importa_elenco()
            self.assertEqual(destinazione.read_text(encoding="utf-8"), "Mario Rossi\n")
            self.assertEqual(len(list((uscita / comuni.CARTELLA_BACKUP).glob("classe_*.txt"))), 2)
            # Dialogo di scelta annullato: nessuna modifica
            self.gui.filedialog.askopenfilename = lambda *_a, **_k: ""
            app._importa_elenco()
            self.assertEqual(destinazione.read_text(encoding="utf-8"), "Mario Rossi\n")
        finally:
            self.gui.filedialog.askopenfilename = originale
            app.destroy()
            impostazioni.unlink(missing_ok=True)
            csv_file.unlink(missing_ok=True)
            destinazione.unlink(missing_ok=True)
            shutil.rmtree(uscita, ignore_errors=True)

    def test_finestra_conferma_import_elenco(self):
        app = self._nuova_app()
        try:
            nomi = [f"Studente {numero}" for numero in range(1, 9)]
            finestra = self.gui._FinestraConfermaImport(
                app, self.tmp / "elenco.csv", nomi, self.tmp / "classe.txt")
            finestra.withdraw()
            finestra.update()
            try:
                self.assertIn("8 nomi", finestra.lbl_riepilogo.cget("text"))
                self.assertEqual(finestra.lbl_destinazione.cget("text"),
                                 str(self.tmp / "classe.txt"))
                self.assertIn("Studente 5", finestra.lbl_anteprima.cget("text"))
                self.assertIn("e altri 3", finestra.lbl_anteprima.cget("text"))
                self.assertFalse(finestra.esito)
                self.assertIsNone(finestra.chk_scambia)  # nessuna casella senza `calcola`
                # "Anteprima elenco" apre l'elenco completo in sola lettura
                finestra._anteprima()
                anteprime = [w for w in finestra.winfo_children()
                             if isinstance(w, self.gui.AnteprimaTesto)]
                self.assertEqual(len(anteprime), 1)
                anteprime[0].withdraw()
                anteprime[0].update()
                self.assertIn("Studente 8", anteprime[0].testo.get("1.0", "end-1c"))
                anteprime[0].destroy()
                finestra._conferma()
                self.assertTrue(finestra.esito)
                self.assertFalse(finestra.winfo_exists())
            finally:
                if finestra.winfo_exists():
                    finestra.destroy()
        finally:
            app.destroy()

    def test_finestra_conferma_scambia_colonne(self):
        app = self._nuova_app()
        try:
            invertiti = ["Rossi Mario", "Bianchi Giulia"]
            finestra = self.gui._FinestraConfermaImport(
                app, "elenco.csv", invertiti, self.tmp / "classe.txt",
                calcola=lambda scambia: (["Mario Rossi", "Giulia Bianchi"] if scambia
                                         else invertiti))
            finestra.withdraw()
            finestra.update()
            try:
                self.assertIsNotNone(finestra.chk_scambia)
                self.assertIn("Rossi Mario", finestra.lbl_anteprima.cget("text"))
                finestra.chk_scambia.invoke()  # come spuntare la casella "cognome; nome"
                finestra.update()
                self.assertEqual(finestra.nomi, ["Mario Rossi", "Giulia Bianchi"])
                self.assertTrue(finestra.scambia)
                self.assertIn("Mario Rossi", finestra.lbl_anteprima.cget("text"))
                self.assertIn("2 nomi", finestra.lbl_riepilogo.cget("text"))
                # Togliendo la spunta torna l'ordine del file.
                finestra.chk_scambia.invoke()
                self.assertEqual(finestra.nomi, invertiti)
                finestra.chk_scambia.invoke()
                finestra._conferma()
                self.assertTrue(finestra.esito)
                self.assertEqual(finestra.nomi, ["Mario Rossi", "Giulia Bianchi"])
            finally:
                if finestra.winfo_exists():
                    finestra.destroy()
        finally:
            app.destroy()

    def test_controllo_elenco_studenti(self):
        uscita = self.tmp / "uscita-controllo-elenco"
        classe = self.tmp / "classe-controllo.txt"
        classe.write_text("Mario Rossi\nGiulia Bianchi\n", encoding="utf-8")

        def voce(classe_percorso):
            voci = {riga["titolo"]: riga for riga in self.gui.dati_controllo(
                uscita, classe=classe_percorso, proponi_voto=None)}
            return voci["Elenco studenti"]

        try:
            self.assertEqual(voce(str(classe))["livello"], "ok")
            dettaglio = voce(str(classe))["dettaglio"]
            self.assertIn("2 nomi in classe-controllo.txt", dettaglio)
            self.assertIn("ultima modifica", dettaglio)
            self.assertIn("nessun backup dell'elenco", dettaglio)
            # Con un backup in backup/ il controllo lo conta
            lotto.backup_classe(uscita, classe)
            self.assertIn("backup dell'elenco: 1", voce(str(classe))["dettaglio"])
            # Elenco vuoto
            vuota = self.tmp / "classe-vuota.txt"
            vuota.write_text("# commenti soltanto\n", encoding="utf-8")
            self.assertEqual(voce(str(vuota))["livello"], "problema")
            self.assertIn("Nessun nome", voce(str(vuota))["dettaglio"])
            vuota.unlink(missing_ok=True)
            # File mancante
            self.assertEqual(voce(str(self.tmp / "non_esiste.txt"))["livello"], "problema")
            self.assertIn("File non trovato", voce(str(self.tmp / "non_esiste.txt"))["dettaglio"])
            # Percorso non leggibile (una cartella): nessuna eccezione, esito "problema"
            self.assertEqual(voce(str(self.tmp))["livello"], "problema")
            self.assertIn("non leggibile", voce(str(self.tmp))["dettaglio"])
            # Elenco non indicato
            self.assertEqual(voce(None)["livello"], "attenzione")
            self.assertIn("Nessun elenco studenti indicato", voce(None)["dettaglio"])
        finally:
            classe.unlink(missing_ok=True)
            shutil.rmtree(uscita, ignore_errors=True)

    def test_editor_elenco_crea_backup(self):
        uscita = self.tmp / "uscita-editor-elenco"
        classe = self.tmp / "classe-editor.txt"
        classe.write_text("Mario Rossi\n", encoding="utf-8")
        consegna = self.tmp / "consegna-editor.txt"
        consegna.write_text("Consegna\n", encoding="utf-8")
        app = self._nuova_app()
        try:
            app.var_classe.set(str(classe))
            app.var_uscita.set(str(uscita))
            app._apri_editor(classe, "Elenco studenti")
            app.update()
            editor = app._editori[os.path.normcase(str(classe.resolve()))]
            editor.withdraw()
            editor.update()
            editor.testo.delete("1.0", "end")
            editor.testo.insert("1.0", "Mario Rossi\nGiulia Bianchi")
            editor.update()
            editor.salva()
            editor.update()
            self.assertEqual(classe.read_text(encoding="utf-8"),
                             "Mario Rossi\nGiulia Bianchi\n")
            copie = lotto.elenco_backup_classe(uscita)
            self.assertEqual(len(copie), 1)
            self.assertEqual(copie[0].read_text(encoding="utf-8"), "Mario Rossi\n")
            self.assertIn("backup/", app.lbl_stato.cget("text"))
            # Un file diverso dall'elenco studenti non produce backup
            app._apri_editor(consegna, "Consegna")
            app.update()
            editor_consegna = app._editori[os.path.normcase(str(consegna.resolve()))]
            editor_consegna.withdraw()
            editor_consegna.update()
            editor_consegna.testo.insert("end", "nuova riga\n")
            editor_consegna.salva()
            self.assertEqual(len(lotto.elenco_backup_classe(uscita)), 1)
            self.assertIn("nuova riga", consegna.read_text(encoding="utf-8"))
            # "Riporta l'elenco allo stato precedente" usa il backup creato dall'editor
            app._ripristina_elenco_precedente()
            self.assertEqual(classe.read_text(encoding="utf-8"), "Mario Rossi\n")
            self.assertIn("ripristinato", app.lbl_stato.cget("text"))
            # Senza memoria di sessione vale il backup piu' recente in backup/
            app._ultimo_backup_classe = None
            app._ripristina_elenco_precedente()
            self.assertEqual(classe.read_text(encoding="utf-8"),
                             "Mario Rossi\nGiulia Bianchi\n")
        finally:
            for finestra in list(app._editori.values()):
                with contextlib.suppress(tk.TclError):
                    finestra.destroy()
            app.destroy()
            classe.unlink(missing_ok=True)
            consegna.unlink(missing_ok=True)
            shutil.rmtree(uscita, ignore_errors=True)

    def test_controllo_apre_elenco_studenti(self):
        uscita = self.tmp / "uscita-controllo-apri"
        classe = self.tmp / "classe-controllo-apri.txt"
        classe.write_text("Mario Rossi\n", encoding="utf-8")
        app = self._nuova_app()
        try:
            app.var_classe.set(str(classe))
            app.var_uscita.set(str(uscita))
            # Una mappa minima in uscita: fa comparire anche la riga "Testi in revisione".
            lotto.scrivi_mappa(uscita / lotto.FILE_MAPPA, [
                {"codice": "K7QM2", "studente": "Mario Rossi",
                 "file_originale": "a.txt", "nota_abbinamento": ""}])
            # La finestra del Controllo chiama l'azione della riga giusta (doppio clic/Invio).
            chiamate = []
            finestra = self.gui.FinestraControllo(
                app, uscita, classe=str(classe), proponi_voto=None,
                al_apri_elenco=lambda: chiamate.append("elenco"),
                azioni={"Testi in revisione": lambda: chiamate.append("revisione")})
            finestra.withdraw()
            finestra.update()
            try:
                righe = {finestra.tree.item(iid, "values")[1]: iid
                         for iid in finestra.tree.get_children()}
                self.assertIn("Elenco studenti", righe)
                self.assertIn("Testi in revisione", righe)
                senza_azione = next(iid for titolo, iid in righe.items()
                                    if titolo not in ("Elenco studenti", "Testi in revisione"))
                finestra.tree.selection_set(senza_azione)
                finestra._apri_riga()
                self.assertEqual(chiamate, [])
                finestra.tree.selection_set(righe["Elenco studenti"])
                finestra._apri_riga()
                self.assertEqual(chiamate, ["elenco"])
                finestra.tree.selection_set(righe["Testi in revisione"])
                finestra._apri_riga()
                self.assertEqual(chiamate, ["elenco", "revisione"])
            finally:
                finestra.destroy()
            # Con l'elenco leggibile si apre l'editor di classe.txt
            app._apri_elenco_dal_controllo()
            app.update()
            self.assertIn(os.path.normcase(str(classe.resolve())), app._editori)
            # Elenco vuoto ma con backup: si apre la finestra di ripristino
            lotto.backup_classe(uscita, classe)
            classe.write_text("# nessun nome\n", encoding="utf-8")
            app._apri_elenco_dal_controllo()
            app.update()
            finestre_backup = [w for w in app.winfo_children()
                               if isinstance(w, self.gui.FinestraBackupClasse)]
            self.assertEqual(len(finestre_backup), 1)
            finestre_backup[0].destroy()
            # Elenco mancante e nessun backup: parte l'import (scelta del file)
            shutil.rmtree(uscita, ignore_errors=True)
            classe.unlink(missing_ok=True)
            importate = []
            app._importa_elenco = lambda: importate.append(True)
            app._apri_elenco_dal_controllo()
            self.assertEqual(importate, [True])
            # La finestra aperta dal menu collega le azioni alle righe principali
            app._mostra_controllo()
            app.update()
            finestre_controllo = [w for w in app.winfo_children()
                                  if isinstance(w, self.gui.FinestraControllo)]
            self.assertEqual(len(finestre_controllo), 1)
            self.assertTrue({"Elenco studenti", "Testi in revisione",
                             "Nomi e dati nei testi", "File per l'IA",
                             "Dati nel file per l'IA", "Tabella voti",
                             "Mappa dei nomi", "Abbinamenti"}
                            <= set(finestre_controllo[0].azioni))
            finestre_controllo[0].destroy()
        finally:
            for finestra in list(app._editori.values()):
                with contextlib.suppress(tk.TclError):
                    finestra.destroy()
            app.destroy()
            classe.unlink(missing_ok=True)
            shutil.rmtree(uscita, ignore_errors=True)

    def test_controllo_azioni_e_cursore(self):
        uscita = self.tmp / "uscita-controllo-azioni"
        classe = self.tmp / "classe-controllo-azioni.txt"
        classe.write_text("Mario Rossi\n", encoding="utf-8")
        app = self._nuova_app()
        try:
            app.var_classe.set(str(classe))
            app.var_uscita.set(str(uscita))
            # Una mappa minima: fa comparire le righe "Testi in revisione" e "Abbinamenti".
            lotto.scrivi_mappa(uscita / lotto.FILE_MAPPA, [
                {"codice": "K7QM2", "studente": "DA_ABBINARE",
                 "file_originale": "a.txt", "nota_abbinamento": ""}])
            chiamate = []
            finestra = self.gui.FinestraControllo(
                app, uscita, classe=str(classe), proponi_voto=None,
                azioni={"Elenco studenti": lambda: chiamate.append("elenco"),
                        "Testi in revisione": lambda: chiamate.append("revisione")})
            finestra.withdraw()
            finestra.update()
            try:
                righe = {finestra.tree.item(iid, "values")[1]: iid
                         for iid in finestra.tree.get_children()}

                class Evento:
                    y = 100000  # sotto le righe: area vuota della tabella

                # Doppio clic sull'area vuota: nessuna azione, anche con una riga selezionata.
                finestra.tree.selection_set(righe["Elenco studenti"])
                finestra._apri_riga(Evento())
                self.assertEqual(chiamate, [])
                # Cursore a mano solo sulle righe con un'azione
                senza_azione = next(titolo for titolo in righe
                                    if titolo not in ("Elenco studenti", "Testi in revisione"))
                originale = finestra.tree.identify_row
                try:
                    finestra.tree.identify_row = lambda _y: righe["Elenco studenti"]
                    finestra._aggiorna_cursore(Evento())
                    self.assertEqual(str(finestra.tree.cget("cursor")), "hand2")
                    finestra.tree.identify_row = lambda _y: righe[senza_azione]
                    finestra._aggiorna_cursore(Evento())
                    self.assertEqual(str(finestra.tree.cget("cursor")), "")
                finally:
                    finestra.tree.identify_row = originale
            finally:
                finestra.destroy()
            # "Mappa dei nomi": apre la cartella della mappa, o backup/ se la mappa manca
            aperte = []
            app._apri = lambda percorso: aperte.append(Path(percorso))
            app._apri_cartella_mappa()
            self.assertEqual(aperte, [uscita])
            (uscita / lotto.FILE_MAPPA).unlink()
            (uscita / comuni.CARTELLA_BACKUP).mkdir(parents=True, exist_ok=True)
            app._apri_cartella_mappa()
            self.assertEqual(aperte[-1], uscita / comuni.CARTELLA_BACKUP)
            # "Abbinamenti": seleziona nell'elenco la prima prova DA_ABBINARE
            app.tree.insert("", "end", iid="zz1",
                            values=("AAAAA", "Mario Rossi", "a.txt", "pronta"))
            app.tree.insert("", "end", iid="zz2",
                            values=("K7QM2", "DA_ABBINARE", "a.txt", "pronta"))
            try:
                app._apri_primo_da_abbinare()
                self.assertEqual(app.tree.selection(), ("zz2",))
                self.assertIn("da abbinare", app.lbl_stato.cget("text"))
            finally:
                app.tree.delete("zz1")
                app.tree.delete("zz2")
        finally:
            app.destroy()
            classe.unlink(missing_ok=True)
            shutil.rmtree(uscita, ignore_errors=True)

    def test_controllo_filtro_e_ordinamento(self):
        uscita = self.tmp / "uscita-controllo-filtro"
        classe = self.tmp / "classe-controllo-filtro.txt"
        classe.write_text("Mario Rossi\n", encoding="utf-8")
        app = self._nuova_app()
        try:
            app.var_classe.set(str(classe))
            app.var_uscita.set(str(uscita))
            finestra = self.gui.FinestraControllo(
                app, uscita, classe=str(classe), proponi_voto=True)
            finestra.withdraw()
            finestra.update()
            try:
                tutte = len(finestra.tree.get_children())
                self.assertGreaterEqual(tutte, 4)
                self.assertIn(f"{tutte} controlli", finestra.lbl_filtro.cget("text"))
                # "Solo problemi e attenzioni": restano solo le righe da sistemare
                finestra.var_solo_problemi.set(True)
                finestra._popola()
                visibili = finestra.tree.get_children()
                self.assertGreaterEqual(len(visibili), 1)
                self.assertLess(len(visibili), tutte)
                etichette_ok = (self.gui.LIVELLI_CONTROLLO["problema"],
                                self.gui.LIVELLI_CONTROLLO["attenzione"])
                for iid in visibili:
                    self.assertIn(finestra.tree.item(iid, "values")[0], etichette_ok)
                self.assertIn(f"mostrati {len(visibili)} di {tutte} controlli",
                              finestra.lbl_filtro.cget("text"))
                # Ricerca testuale (senza badare a maiuscole e accenti)
                finestra.var_solo_problemi.set(False)
                finestra.var_filtro.set("ELENCO")
                finestra._popola()
                visibili = finestra.tree.get_children()
                self.assertEqual(len(visibili), 1)
                self.assertEqual(finestra.tree.item(visibili[0], "values")[1],
                                 "Elenco studenti")
                finestra.var_filtro.set("")
                finestra._popola()
                self.assertEqual(len(finestra.tree.get_children()), tutte)
                # Ordinamento per esito (clic su "Esito"): prima i problemi
                finestra._alterna_ordinamento()
                esiti = [finestra.tree.item(iid, "values")[0]
                         for iid in finestra.tree.get_children()]
                rango = {v: self.gui.LIVELLI_ORDINE[k]
                         for k, v in self.gui.LIVELLI_CONTROLLO.items()}
                self.assertEqual([rango[e] for e in esiti],
                                 sorted(rango[e] for e in esiti))
                self.assertTrue(finestra._ordina_per_esito)
                finestra._alterna_ordinamento()
                self.assertFalse(finestra._ordina_per_esito)
            finally:
                finestra.destroy()
        finally:
            app.destroy()
            classe.unlink(missing_ok=True)
            shutil.rmtree(uscita, ignore_errors=True)

    def test_incolla_elenco_studenti(self):
        impostazioni = self.tmp / self.gui.FILE_IMPOSTAZIONI
        destinazione = self.tmp / "classe-incollata.txt"
        uscita = self.tmp / "uscita-incolla"
        app = self._nuova_app()
        try:
            try:
                appunti_prima = app.clipboard_get()
            except tk.TclError:
                appunti_prima = None
            app.var_classe.set(str(destinazione))
            app.var_uscita.set(str(uscita))
            app._chiedi_conferma_import = lambda *_a, **_k: True
            # Elenco copiato da un foglio: tabulazioni e intestazione con le colonne invertite
            app.clipboard_clear()
            app.clipboard_append("cognome\tnome\nRossi\tMario\nBianchi\tGiulia\n")
            app.update()
            app._incolla_elenco()
            self.assertEqual(destinazione.read_text(encoding="utf-8"),
                             "Mario Rossi\nGiulia Bianchi\n")
            self.assertEqual(app.var_classe.get(), str(destinazione))
            self.assertIn("2 nomi", app.lbl_stato.cget("text"))
            self.assertIn("appunti", app.lbl_stato.cget("text"))
            # Appunti senza nomi: nessuna modifica
            destinazione.write_text("Mario Rossi\n", encoding="utf-8")
            app.clipboard_clear()
            app.clipboard_append("# solo commenti\n")
            app.update()
            app._incolla_elenco()
            self.assertEqual(destinazione.read_text(encoding="utf-8"), "Mario Rossi\n")
            # Ripristina gli appunti di prima del test
            with contextlib.suppress(tk.TclError):
                app.clipboard_clear()
                if appunti_prima:
                    app.clipboard_append(appunti_prima)
                app.update()
        finally:
            app.destroy()
            impostazioni.unlink(missing_ok=True)
            destinazione.unlink(missing_ok=True)
            shutil.rmtree(uscita, ignore_errors=True)

    def test_ripristina_elenco_da_backup(self):
        uscita = self.tmp / "uscita-backup-elenco"
        classe = self.tmp / "classe-ripristino.txt"
        classe.write_text("Prima Versione\n", encoding="utf-8")
        lotto.backup_classe(uscita, classe)
        classe.write_text("Seconda Versione\n", encoding="utf-8")
        app = self._nuova_app()
        try:
            app.var_classe.set(str(classe))
            app.var_uscita.set(str(uscita))
            # Voce di menu: apre l'elenco dei backup
            app._ripristina_backup_classe()
            app.update()
            finestre = [w for w in app.winfo_children()
                        if isinstance(w, self.gui.FinestraBackupClasse)]
            self.assertEqual(len(finestre), 1)
            finestre[0].destroy()
            finestra = self.gui.FinestraBackupClasse(
                app, uscita, classe, al_ripristino=app._dopo_ripristino_classe)
            finestra.withdraw()
            finestra.update()
            try:
                self.assertEqual(len(finestra.tree.get_children()), 1)
                self.assertIn("Backup disponibili: 1", finestra.lbl_conteggio.cget("text"))
                finestra._mostra_anteprima()
                self.assertIn("Prima Versione", finestra.testo.get("1.0", "end-1c"))
                # "Confronta con l'attuale": diff affiancato tra backup ed elenco attuale
                finestra._confronta()
                finestra.update()
                diff = [w for w in finestra.winfo_children()
                        if isinstance(w, self.gui.FinestraDiff)]
                self.assertEqual(len(diff), 1)
                self.assertIn("Prima Versione", diff[0].testo_originale.get("1.0", "end-1c"))
                self.assertIn("Seconda Versione",
                              diff[0].testo_anonimizzato.get("1.0", "end-1c"))
                diff[0].destroy()
                finestra._ripristina()  # la conferma (askyesno) e' forzata a True in setUpClass
                self.assertFalse(finestra.winfo_exists())
            finally:
                if finestra.winfo_exists():
                    finestra.destroy()
            self.assertEqual(classe.read_text(encoding="utf-8"), "Prima Versione\n")
            self.assertIn("ripristinato", app.lbl_stato.cget("text"))
            # La versione sostituita e' stata salvata a sua volta in backup/
            self.assertEqual(len(lotto.elenco_backup_classe(uscita)), 2)
        finally:
            app.destroy()
            classe.unlink(missing_ok=True)
            shutil.rmtree(uscita, ignore_errors=True)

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

    def test_impostazioni_vecchie_scartate(self):
        sparita = self.tmp / "cartella_sparita"
        self.assertFalse(sparita.exists())
        dati = {
            "prove": str(self.tmp / "prove"),
            "classe": str(sparita / "classe.txt"),
            "uscita": str(sparita / "uscita"),
            "consegna": str(sparita / "consegna.txt"),
            "profilo": "Profilo Che Non Esiste",
            "proponi_voto": "false",
        }
        (self.gui.BASE / self.gui.FILE_IMPOSTAZIONI).write_text(json.dumps(dati), encoding="utf-8")
        avvisi = []
        originale = messagebox.showwarning
        messagebox.showwarning = lambda *argomenti, **_opzioni: avvisi.append(
            " ".join(str(argomento) for argomento in argomenti))
        try:
            app = self._nuova_app()
            try:
                testo = " ".join(avvisi)
                self.assertIn("Impostazioni non piu' valide", testo)
                self.assertIn("Percorso salvato non trovato", testo)
                self.assertEqual(app.var_prove.get(), str(self.tmp / "prove"))
                self.assertNotIn("cartella_sparita", app.var_classe.get())
                self.assertNotIn("cartella_sparita", app.var_uscita.get())
                self.assertNotIn("cartella_sparita", app.var_consegna.get())
                self.assertEqual(app.var_profilo.get(), "")
                self.assertTrue(app.var_proponi_voto.get())
            finally:
                app.destroy()
        finally:
            messagebox.showwarning = originale
            (self.gui.BASE / self.gui.FILE_IMPOSTAZIONI).unlink(missing_ok=True)

    def test_percorsi_inesistenti_bloccano_i_passi(self):
        app = self._nuova_app()
        avvisi = []
        originale = messagebox.showwarning
        messagebox.showwarning = lambda *_a, **_k: avvisi.append(_a)
        try:
            app.var_prove.set(str(self.tmp / "prove"))
            app.var_uscita.set(str(self.tmp / "uscita"))
            app.var_classe.set(str(self.tmp / "classe_sparita.txt"))
            app._passo1()
            app._passo2()
            self.assertTrue(avvisi)
            self.assertIn("non esistono", " ".join(str(a) for a in avvisi))
            self.assertFalse((self.tmp / "uscita" / lotto.FILE_MAPPA).exists())
        finally:
            messagebox.showwarning = originale
            app.destroy()

    def test_controllo_nomi_nel_bundle(self):
        """Controllo di fuga: il file per l'IA non deve contenere nomi della classe."""
        app = self._nuova_app()
        try:
            app.var_prove.set(str(self.tmp / "prove"))
            app.var_classe.set(str(self.tmp / "classe.txt"))
            app.var_uscita.set(str(self.tmp / "uscita-nomi"))
            app.var_consegna.set(str(self.tmp / "consegna.txt"))
            app.var_griglia.set(str(self.tmp / "griglia.txt"))
            app.var_istruzioni.set("")
            app._passo1()
            app.var_conferma.set(True)
            app._aggiorna_pulsanti()
            app._passo2()
            self.assertEqual(app._nomi_nel_bundle(), [])
            bundle = self.tmp / "uscita-nomi" / lotto.FILE_BUNDLE
            bundle.write_text(bundle.read_text(encoding="utf-8") + "\nMario Rossi\n",
                              encoding="utf-8")
            self.assertEqual(app._nomi_nel_bundle(), ["Mario Rossi"])
            domande = []
            originale = messagebox.askyesno
            messagebox.askyesno = lambda *argomenti, **_opzioni: (domande.append(argomenti), False)[1]
            try:
                self.assertFalse(app._conferma_nomi_nel_bundle("Aprire comunque?"))
            finally:
                messagebox.askyesno = originale
            self.assertTrue(domande)
            self.assertIn("Mario Rossi", " ".join(str(argomento) for argomento in domande[0]))
        finally:
            app.destroy()

    def test_fine_lavoro_senza_console(self):
        """Senza console (pythonw) la gestione dell'errore non deve andare in errore."""
        import sys
        app = self._nuova_app()
        stdout, stderr = sys.stdout, sys.stderr
        try:
            sys.stdout = sys.stderr = None
            app._fine_lavoro(lambda _esito: None, None, RuntimeError("guasto di prova"),
                             "Traceback di prova")
            self.assertEqual(app.lbl_stato.cget("text"), "Operazione non riuscita")
            self.assertFalse(app._occupato)
        finally:
            sys.stdout, sys.stderr = stdout, stderr
            app.destroy()

    def test_cache_pulsanti_secondari(self):
        app = self._nuova_app()
        try:
            pulsanti = app._pulsanti_secondari()
            self.assertTrue(pulsanti)
            self.assertEqual(app._pulsanti_secondari(), pulsanti)
            self.assertIsNotNone(app._cache_pulsanti_secondari)
            vittima = pulsanti[-1]
            vittima.destroy()
            rimasti = app._pulsanti_secondari()
            self.assertNotIn(vittima, rimasti)
            self.assertEqual(len(rimasti), len(pulsanti) - 1)
        finally:
            app.destroy()

    def test_chip_non_riconfigurati_se_invariati(self):
        app = self._nuova_app()
        try:
            self.assertIsNotNone(app._stato_chip)
            with mock.patch.object(app.chip_ocr, "configure",
                                   wraps=app.chip_ocr.configure) as configura:
                app._aggiorna_chip()
                configura.assert_not_called()
            reale = self.gui.estrai_testo.strumenti_disponibili()
            invertito = {"ocr": not reale["ocr"], "pdf": not reale["pdf"]}
            with (mock.patch.object(self.gui.estrai_testo, "strumenti_disponibili",
                                    return_value=invertito),
                  mock.patch.object(app.chip_ocr, "configure",
                                    wraps=app.chip_ocr.configure) as configura):
                app._aggiorna_chip()
                self.assertEqual(configura.call_count, 1)
                app._aggiorna_chip()
                self.assertEqual(configura.call_count, 1)
        finally:
            app.destroy()

    def test_bundle_contiene_voto(self):
        """_bundle_contiene_voto: None se il file manca, True/False in base all'intestazione."""
        cartella = self.tmp / "bundle-voce"
        cartella.mkdir(exist_ok=True)
        percorso = cartella / "b.md"
        self.assertIsNone(self.gui.App._bundle_contiene_voto(percorso))
        percorso.write_text("codice;incertezza;voto_proposto;motivazione_voto\n", encoding="utf-8")
        self.assertTrue(self.gui.App._bundle_contiene_voto(percorso))
        percorso.write_text("codice;errori;omissioni\n", encoding="utf-8")
        self.assertFalse(self.gui.App._bundle_contiene_voto(percorso))

    def test_riepilogo_tabella(self):
        """F5: il riepilogo conta le righe e quante hanno il voto del docente compilato."""
        uscita = self.tmp / "uscita-riepilogo"
        uscita.mkdir(exist_ok=True)
        comuni.scrivi_righe_csv(
            uscita / lotto.FILE_VALUTAZIONI, ["codice", "studente", "voto_docente"],
            [{"codice": "ABCDE", "studente": "Mario Rossi", "voto_docente": "7"},
             {"codice": "FGHIJ", "studente": "Giulia Bianchi", "voto_docente": ""}])
        app = self._nuova_app()
        try:
            app.var_uscita.set(str(uscita))
            app._riepiloga_tabella()
            self.assertEqual(app.lbl_stato.cget("text"),
                             "Tabella: 2 righe, 1 con voto del docente compilato. - "
                             "1 con voto ma senza decisione.")
        finally:
            app.destroy()

    def test_esporta_registro_voti_gui(self):
        uscita = self.tmp / "uscita-registro-gui"
        uscita.mkdir(exist_ok=True)
        comuni.scrivi_righe_csv(
            uscita / lotto.FILE_VALUTAZIONI,
            ["codice", "studente", "voto_docente", "decisione_docente"],
            [{"codice": "ABCDE", "studente": "Mario Rossi", "voto_docente": "7",
              "decisione_docente": "CONFERMO"}])
        app = self._nuova_app()
        try:
            app.var_uscita.set(str(uscita))
            with (mock.patch.object(messagebox, "askyesnocancel", return_value=True),
                  mock.patch.object(messagebox, "askyesno", return_value=False)):
                app._esporta_registro_voti()
            self.assertTrue((uscita / comuni.FILE_REGISTRO).exists())
            self.assertIn("Registro voti (1 righe)", app.lbl_stato.cget("text"))
            with (mock.patch.object(messagebox, "askyesnocancel", return_value=None),
                  mock.patch.object(messagebox, "askyesno", return_value=False)):
                app._esporta_registro_voti()
            self.assertFalse((uscita / comuni.FILE_REGISTRO_ANONIMO).exists())
        finally:
            app.destroy()

    def test_controllo_dati_residui_nel_bundle(self):
        app = self._nuova_app()
        try:
            uscita = self.tmp / "uscita-residui"
            uscita.mkdir(exist_ok=True)
            app.var_uscita.set(str(uscita))
            app.var_classe.set("")
            (uscita / lotto.FILE_BUNDLE).write_text(
                "Contatta mario.rossi@esempio.it\n", encoding="utf-8")
            domande = []
            originale = messagebox.askyesno
            messagebox.askyesno = lambda *argomenti, **_opzioni: (
                domande.append(argomenti), False)[1]
            try:
                self.assertFalse(app._conferma_nomi_nel_bundle("Copiare?"))
            finally:
                messagebox.askyesno = originale
            self.assertTrue(domande)
            messaggio = " ".join(str(argomento) for argomento in domande[0])
            self.assertIn("mario.rossi@esempio.it", messaggio)
            self.assertIn("EMAIL", messaggio)
        finally:
            app.destroy()

    def test_riepilogo_tabella_dettagliato(self):
        """Il riepilogo della tabella riporta anche decisioni, note, feedback e voti non validi."""
        uscita = self.tmp / "uscita-riepilogo-dettagli"
        uscita.mkdir(exist_ok=True)
        comuni.scrivi_righe_csv(
            uscita / lotto.FILE_VALUTAZIONI,
            ["codice", "studente", "voto_docente", "decisione_docente",
             "note_docente", "feedback_finale"],
            [{"codice": "ABCDE", "studente": "Mario Rossi", "voto_docente": "sette",
              "decisione_docente": "MODIFICO", "note_docente": "da rivedere",
              "feedback_finale": "Bravo."}])
        app = self._nuova_app()
        try:
            app.var_uscita.set(str(uscita))
            app._riepiloga_tabella()
            self.assertEqual(
                app.lbl_stato.cget("text"),
                "Tabella: 1 righe, 1 con voto del docente compilato. - "
                "1 con decisione, 1 con note, 1 con feedback, 1 voti non numerici.")
        finally:
            app.destroy()

    def test_ripristina_backup_tabella_gui(self):
        uscita = self.tmp / "uscita-ripristino"
        cartella_backup = uscita / comuni.CARTELLA_BACKUP
        cartella_backup.mkdir(parents=True)
        tabella = uscita / lotto.FILE_VALUTAZIONI
        comuni.scrivi_righe_csv(
            tabella, ["codice", "studente", "voto_docente"],
            [{"codice": "ABCDE", "studente": "Mario Rossi", "voto_docente": "8"}])
        backup = cartella_backup / f"{trascodifica.PREFISSO_BACKUP_TABELLA}20260101-000000-000000.csv"
        comuni.scrivi_righe_csv(
            backup, ["codice", "studente", "voto_docente"],
            [{"codice": "ABCDE", "studente": "Mario Rossi", "voto_docente": "6"}])
        app = self._nuova_app()
        try:
            app.var_uscita.set(str(uscita))
            finestra = self.gui.FinestraBackup(app, uscita, al_ripristino=app._dopo_ripristino_backup)
            finestra.withdraw()
            finestra.update()
            try:
                self.assertEqual(len(finestra.tree.get_children()), 1)
                self.assertIn("Backup disponibili: 1", finestra.lbl_conteggio.cget("text"))
                self.assertIn("Tabella: 1 righe", finestra.testo.get("1.0", "end-1c"))
                with mock.patch.object(self.gui, "FinestraDiff") as diff:
                    finestra._confronta()
                diff.assert_called_once()
                argomenti = diff.call_args.args
                self.assertIn(";6;", argomenti[1])
                self.assertIn(";8;", argomenti[2])
                finestra._ripristina()
            finally:
                if finestra.winfo_exists():
                    finestra.destroy()
            self.assertEqual(comuni.leggi_righe_csv(tabella)[0]["voto_docente"], "6")
            self.assertIn("Tabella ripristinata da backup:", app.lbl_esito.cget("text"))
            self.assertIn("Tabella ripristinata dal backup",
                          app.lbl_stato.cget("text"))
            copie = trascodifica.elenco_backup_tabella(uscita)
            self.assertEqual(len(copie), 2)
            self.assertTrue(any(
                riga["voto_docente"] == "8"
                for copia in copie for riga in comuni.leggi_righe_csv(copia)))
        finally:
            app.destroy()

    def test_zoom_editor(self):
        app = self._nuova_app()
        try:
            percorso = self.tmp / "zoom.txt"
            percorso.write_text("Testo da ingrandire.\n", encoding="utf-8")
            editor = self.gui.EditorTesto(app, percorso, titolo="Zoom")
            editor.withdraw()
            editor.update()
            iniziale = editor.testo.cget("font")
            editor._cambia_zoom(+3)
            ingrandito = editor.testo.cget("font")
            self.assertNotEqual(ingrandito, iniziale)
            editor._cambia_zoom(-1)
            self.assertNotEqual(editor.testo.cget("font"), ingrandito)
            editor._cambia_zoom(0, assoluto=True)
            self.assertEqual(editor.testo.cget("font"), iniziale)
            editor.destroy()
        finally:
            app.destroy()

    def test_finestra_statistiche(self):
        app = self._nuova_app()
        try:
            uscita = self.tmp / "uscita-statistiche"
            app.var_prove.set(str(self.tmp / "prove"))
            app.var_classe.set(str(self.tmp / "classe.txt"))
            app.var_uscita.set(str(uscita))
            app.var_consegna.set("")
            app.var_griglia.set("")
            app.var_istruzioni.set("")
            app.var_elenco.set("")
            app._passo1()
            finestra = self.gui.FinestraStatistiche(app, uscita)
            finestra.withdraw()
            finestra.update()
            try:
                self.assertIn("Prove in mappa: 2", finestra.lbl_riepilogo.cget("text"))
                self.assertTrue(finestra.canvas_stati.find_all())
                self.assertTrue(finestra.canvas_voti.find_all())
                comuni.scrivi_righe_csv(
                    uscita / lotto.FILE_VALUTAZIONI,
                    ["codice", "studente", "voto_docente", "voto_proposto_ia"],
                    [{"codice": "ABCDE", "studente": "Mario Rossi",
                      "voto_docente": "7", "voto_proposto_ia": "6,5"}])
                finestra._aggiorna()
                testo = finestra.lbl_riepilogo.cget("text")
                self.assertIn("Voti del docente: 1 validi", testo)
                self.assertIn("0 confermate, 1 modificate", testo)
            finally:
                finestra.destroy()
        finally:
            app.destroy()

    def test_colonna_voto_elenco(self):
        app = self._nuova_app()
        try:
            uscita = self.tmp / "uscita-voti-elenco"
            app.var_prove.set(str(self.tmp / "prove"))
            app.var_classe.set(str(self.tmp / "classe.txt"))
            app.var_uscita.set(str(uscita))
            app.var_consegna.set("")
            app.var_griglia.set("")
            app.var_istruzioni.set("")
            app.var_elenco.set("")
            app._passo1()
            mappa = lotto.leggi_mappa(uscita / lotto.FILE_MAPPA)
            codice = next(r["codice"] for r in mappa.values() if r["studente"] == "Mario Rossi")
            comuni.scrivi_righe_csv(
                uscita / lotto.FILE_VALUTAZIONI, ["codice", "studente", "voto_docente"],
                [{"codice": codice, "studente": "Mario Rossi", "voto_docente": "8"}])
            app._aggiorna_tabella()
            voti = {app.tree.item(i, "values")[0]: app.tree.item(i, "values")[4]
                    for i in app.tree.get_children()}
            self.assertEqual(voti[codice], "8")
            app._ordina_per("voto")
            self.assertEqual(len(app.tree.get_children()), 2)
            self.assertEqual(app.tree.heading("voto", "text"), "Voto docente \u25b2")
        finally:
            app.destroy()

    def test_verifica_bundle(self):
        app = self._nuova_app()
        try:
            uscita = self.tmp / "uscita-verifica"
            uscita.mkdir(exist_ok=True)
            app.var_uscita.set(str(uscita))
            app.var_classe.set(str(self.tmp / "classe.txt"))
            (uscita / lotto.FILE_BUNDLE).write_text(
                "Testo con Mario Rossi e contatti mario.rossi@esempio.it\n", encoding="utf-8")
            with mock.patch.object(self.gui, "AnteprimaTesto") as anteprima:
                app._verifica_bundle()
            contenuto = anteprima.call_args.kwargs["contenuto"]
            self.assertIn("Mario Rossi", contenuto)
            self.assertIn("EMAIL", contenuto)
            self.assertIn("mario.rossi@esempio.it", contenuto)
        finally:
            app.destroy()

    def test_finestra_tabella_filtro_e_dettaglio(self):
        uscita = self.tmp / "uscita-vista-tabella"
        uscita.mkdir(exist_ok=True)
        tabella = uscita / lotto.FILE_VALUTAZIONI
        comuni.scrivi_righe_csv(
            tabella, trascodifica.CAMPI_TABELLA,
            [{"codice": "ABCDE", "studente": "Mario Rossi", "voto_docente": "7",
              "decisione_docente": "CONFERMO", "feedback_finale": "Bravo."},
             {"codice": "FGHIJ", "studente": "Giulia Bianchi", "voto_proposto_ia": "5,5"}])
        app = self._nuova_app()
        try:
            finestra = self.gui.FinestraTabella(app, tabella)
            finestra.withdraw()
            finestra.update()
            try:
                self.assertEqual(len(finestra.tree.get_children()), 2)
                valori = finestra.tree.item("0", "values")
                self.assertEqual(valori[0], "ABCDE")
                self.assertEqual(valori[5], "completa")
                self.assertEqual(finestra.tree.item("1", "values")[5], "da compilare")
                finestra.var_filtro.set("giulia")
                finestra._filtro_programmato()
                self.assertEqual(len(finestra.tree.get_children()), 1)
                self.assertIn("1 di 2 righe", finestra.lbl_riepilogo.cget("text"))
                finestra.var_filtro.set("")
                finestra._filtro_programmato()
                finestra.tree.selection_set("0")
                finestra._mostra_dettaglio()
                dettaglio = finestra.testo_dettaglio.get("1.0", "end-1c")
                self.assertIn("ABCDE - Mario Rossi", dettaglio)
                self.assertIn("Feedback finale:", dettaglio)
                self.assertIn("Bravo.", dettaglio)
            finally:
                finestra.destroy()
        finally:
            app.destroy()

    def test_capo_automatico_editor(self):
        app = self._nuova_app()
        try:
            percorso = self.tmp / "capo.txt"
            percorso.write_text("una riga molto lunga " * 20 + "\n", encoding="utf-8")
            editor = self.gui.EditorTesto(app, percorso, titolo="Capo")
            editor.withdraw()
            editor.update()
            self.assertEqual(str(editor.testo.cget("wrap")), "word")
            self.assertEqual(editor.scorri_orizzontale.winfo_manager(), "")
            editor.var_capo.set(False)
            editor._aggiorna_capo()
            self.assertEqual(str(editor.testo.cget("wrap")), "none")
            self.assertEqual(editor.scorri_orizzontale.winfo_manager(), "grid")
            editor.var_capo.set(True)
            editor._aggiorna_capo()
            self.assertEqual(str(editor.testo.cget("wrap")), "word")
            self.assertEqual(editor.scorri_orizzontale.winfo_manager(), "")
            editor.destroy()
        finally:
            app.destroy()

    def test_esporta_statistiche_html(self):
        uscita = self.tmp / "uscita-stat-html"
        uscita.mkdir(exist_ok=True)
        comuni.scrivi_righe_csv(
            uscita / lotto.FILE_VALUTAZIONI, ["codice", "studente", "voto_docente"],
            [{"codice": "ABCDE", "studente": "Mario Rossi", "voto_docente": "7"},
             {"codice": "FGHIJ", "studente": "Giulia Bianchi", "voto_docente": "7"}])
        app = self._nuova_app()
        try:
            finestra = self.gui.FinestraStatistiche(app, uscita)
            finestra.withdraw()
            finestra.update()
            try:
                finestra._esporta_html()
                percorso = uscita / lotto.FILE_STATISTICHE_HTML
                self.assertTrue(percorso.exists())
                contenuto = percorso.read_text(encoding="utf-8")
                self.assertIn("<h1>Statistiche del lotto</h1>", contenuto)
                self.assertIn("voto 7", contenuto)
                self.assertIn(self.gui.COLORI["primario"], contenuto)
                self.assertIn(self.gui.COLORI["ok"], contenuto)
                self.assertIn(comuni.PALETTA_REPORT["sfondo"], contenuto)
                self.assertNotIn("#1F5A63", contenuto)
                self.assertNotIn("#F2F0E9", contenuto)
                self.assertNotIn("Mario Rossi", contenuto)  # il rapporto non contiene nomi
                self.assertIn(lotto.FILE_STATISTICHE_HTML, finestra.lbl_esito.cget("text"))
            finally:
                finestra.destroy()
        finally:
            app.destroy()

    def test_numeri_riga_editor(self):
        app = self._nuova_app()
        try:
            percorso = self.tmp / "numeri.txt"
            percorso.write_text("prima\nseconda\nterza\n", encoding="utf-8")
            editor = self.gui.EditorTesto(app, percorso, titolo="Numeri")
            editor.withdraw()
            editor.update()
            self.assertEqual(editor.numeri_riga.winfo_manager(), "")
            editor.var_capo.set(False)
            editor._aggiorna_capo()
            self.assertEqual(editor.numeri_riga.winfo_manager(), "grid")
            self.assertEqual(editor.numeri_riga.get("1.0", "end-1c").splitlines(),
                             ["1", "2", "3", "4"])
            editor.testo.insert("4.0", "quarta\n")
            editor._aggiorna_conteggio()
            self.assertEqual(editor.numeri_riga.get("1.0", "end-1c").splitlines(),
                             ["1", "2", "3", "4", "5"])
            editor.destroy()
        finally:
            app.destroy()

    def test_ripristina_mappa_da_backup_gui(self):
        uscita = self.tmp / "uscita-ripristino-mappa"
        cartella_backup = uscita / comuni.CARTELLA_BACKUP
        cartella_backup.mkdir(parents=True)
        mappa = uscita / lotto.FILE_MAPPA
        mappa.write_text(
            "codice;studente;file_originale;nota_abbinamento\nABCDE;Mario Rossi;a.txt;\n",
            encoding="utf-8")
        backup = cartella_backup / f"{lotto.FILE_MAPPA}.20260101_000000_000000.bak"
        backup.write_text(
            "codice;studente;file_originale;nota_abbinamento\nABCDE;Luigi Verdi;a.txt;\n",
            encoding="utf-8")
        app = self._nuova_app()
        try:
            app.var_uscita.set(str(uscita))
            finestra = self.gui.FinestraBackup(app, uscita,
                                               al_ripristino=app._dopo_ripristino_backup)
            finestra.withdraw()
            finestra.update()
            try:
                self.assertEqual(len(finestra.tree.get_children()), 1)
                self.assertIn("Luigi Verdi", finestra.testo.get("1.0", "end-1c"))
                finestra._ripristina()
            finally:
                if finestra.winfo_exists():
                    finestra.destroy()
            self.assertIn("Luigi Verdi", mappa.read_text(encoding="utf-8"))
            self.assertIn("Mappa ripristinata da backup:", app.lbl_esito.cget("text"))
        finally:
            app.destroy()

    def test_cartella_dentro_e_cartella_uscita(self):
        app = self._nuova_app()
        try:
            prove = self.tmp / "prove"
            app.var_prove.set(str(prove))
            app.var_uscita.set(str(prove / "uscita"))
            self.assertTrue(self.gui._cartella_dentro(prove / "uscita", prove))
            self.assertIn("dentro la cartella delle prove",
                          app._problema_cartella_uscita())
            app.var_uscita.set(str(self.tmp / "uscita"))
            self.assertEqual(app._problema_cartella_uscita(), "")
            self.assertFalse(self.gui._cartella_dentro(self.tmp / "uscita", prove))
        finally:
            app.destroy()

    def test_riepilogo_cartella_prove(self):
        solo_altri = self.tmp / "solo_non_supportati"
        solo_altri.mkdir()
        (solo_altri / "tabella.xlsx").write_text("x", encoding="utf-8")
        (solo_altri / "sottocartella").mkdir()
        avvisi = []
        originale = messagebox.showwarning
        messagebox.showwarning = lambda *argomenti, **_opzioni: avvisi.append(
            " ".join(str(argomento) for argomento in argomenti))
        app = self._nuova_app()
        try:
            app.var_prove.set(str(solo_altri))
            app._riepiloga_cartella_prove(avvisa=True)
            self.assertIn("Nessuna prova supportata", app.lbl_stato.cget("text"))
            dettaglio = " ".join(avvisi)
            self.assertIn(".xlsx", dettaglio)
            self.assertIn("sottocartelle", dettaglio)
            app.var_prove.set(str(self.tmp / "prove"))
            app._riepiloga_cartella_prove(avvisa=False)
            self.assertIn("2 file trovati (2 .txt)", app.lbl_stato.cget("text"))
        finally:
            messagebox.showwarning = originale
            app.destroy()

    def test_apri_solo_cartelle_e_formati_noti(self):
        app = self._nuova_app()
        note = []
        originale_info = messagebox.showinfo
        messagebox.showinfo = lambda *argomenti, **_opzioni: note.append(
            " ".join(str(argomento) for argomento in argomenti))
        try:
            eseguibile = self.tmp / "pericoloso.exe"
            eseguibile.write_text("x", encoding="utf-8")
            nota_md = self.tmp / "nota.MD"
            nota_md.write_text("x", encoding="utf-8")
            with mock.patch.object(self.gui.os, "startfile", create=True) as avvia:
                app._apri(eseguibile)
                avvia.assert_not_called()
                app._apri(self.tmp / "prove")
                avvia.assert_called_once()
                avvia.reset_mock()
                app._apri(nota_md)
                avvia.assert_called_once()
        finally:
            messagebox.showinfo = originale_info
            app.destroy()
        self.assertIn("Apertura non consentita", " ".join(note))
        self.assertIn("pericoloso.exe", " ".join(note))


    def test_diff_e_filtro_accenti(self):
        cartella = self.tmp / "diff_accenti"
        prove = cartella / "prove"
        prove.mkdir(parents=True)
        (prove / "a.txt").write_text("Nome: Niccolò Verdi\nTema: prova.\n", encoding="utf-8")
        classe = cartella / "classe.txt"
        classe.write_text("Niccolò Verdi\n", encoding="utf-8")
        uscita = cartella / "uscita"
        app = self._nuova_app()
        try:
            app.var_prove.set(str(prove))
            app.var_classe.set(str(classe))
            app.var_uscita.set(str(uscita))
            app.var_consegna.set("")
            app.var_griglia.set("")
            app.var_istruzioni.set("")
            app.var_elenco.set("")
            app._passo1()
            self.assertEqual(len(app.tree.get_children()), 1)
            app.var_filtro.set("niccolo")
            app._aggiorna_tabella()
            self.assertEqual(len(app.tree.get_children()), 1)
            app.var_filtro.set("nessuno")
            app._aggiorna_tabella()
            self.assertEqual(len(app.tree.get_children()), 0)
            app.var_filtro.set("")
            app._mostra_diff()
            app.update()
            finestre = [w for w in app.winfo_children()
                        if isinstance(w, self.gui.FinestraDiff)]
            self.assertEqual(len(finestre), 1)
            self.assertIn("Niccolò Verdi",
                          finestre[0].testo_originale.get("1.0", "end-1c"))
            self.assertNotIn("Niccolò Verdi",
                             finestre[0].testo_anonimizzato.get("1.0", "end-1c"))
            finestre[0].destroy()
        finally:
            if app._timer_filtro is not None:
                app.after_cancel(app._timer_filtro)
                app._timer_filtro = None
            app.destroy()


    def test_importa_da_excel_gui(self):
        uscita = self.tmp / "uscita-excel"
        lotto.elabora_lotto(self.tmp / "prove", classe=self.tmp / "classe.txt",
                            uscita=uscita, log=lambda *_a: None)
        mappa = lotto.leggi_mappa(uscita / lotto.FILE_MAPPA)
        codice = next(r["codice"] for r in mappa.values() if r["studente"] == "Mario Rossi")
        risposta = self.tmp / "risposta_excel.txt"
        risposta.write_text(
            "codice;errori;omissioni;punti_di_forza;feedback_proposto;incertezza\n"
            f"{codice};nessuno;nessuna;tesi;feedback;bassa\n", encoding="utf-8")
        trascodifica.esegui_trascodifica(risposta, lotto=uscita)
        tabella = uscita / lotto.FILE_VALUTAZIONI
        excel_percorso = uscita / lotto.FILE_VALUTAZIONI_XLSX
        righe = [dict(riga) for riga in comuni.leggi_righe_csv(tabella)]
        for riga in righe:
            if riga["codice"] == codice:
                riga["voto_docente"] = "7,5"
                riga["decisione_docente"] = "Confermo"
        excel.scrivi_xlsx(excel_percorso, trascodifica.CAMPI_TABELLA, righe,
                          trascodifica.LARGHEZZE_COLONNE)
        stato = tabella.stat()
        os.utime(excel_percorso, ns=(stato.st_atime_ns, stato.st_mtime_ns + 60_000_000_000))
        app = self._nuova_app()
        try:
            app.var_uscita.set(str(uscita))
            app.var_classe.set(str(self.tmp / "classe.txt"))
            app._aggiorna_tutto()
            self.assertEqual(app.lbl_esito.cget("text"), self.gui.HINT_EXCEL)
            app._importa_da_excel()
            self.assertIn("Importate 2 modifiche", app.lbl_esito.cget("text"))
            self.assertNotEqual(app.lbl_esito.cget("text"), self.gui.HINT_EXCEL)
            voti = {app.tree.item(i, "values")[0]: app.tree.item(i, "values")[4]
                    for i in app.tree.get_children()}
            self.assertEqual(voti[codice], "7,5")
            riga = next(r for r in comuni.leggi_righe_csv(tabella) if r["codice"] == codice)
            self.assertEqual((riga["voto_docente"], riga["decisione_docente"]),
                             ("7,5", "Confermo"))
            self.assertEqual(len(list((uscita / comuni.CARTELLA_BACKUP)
                                      .glob("NON_CONDIVIDERE_valutazioni*.csv"))), 1)
        finally:
            app.destroy()


    def test_cerca_e_sostituisci_nelle_prove_gui(self):
        uscita = self.tmp / "uscita-cerca"
        app = self._nuova_app()
        try:
            app.var_prove.set(str(self.tmp / "prove"))
            app.var_classe.set(str(self.tmp / "classe.txt"))
            app.var_uscita.set(str(uscita))
            app.var_consegna.set("")
            app.var_griglia.set("")
            app.var_istruzioni.set("")
            app.var_elenco.set("")
            app._passo1()
            mappa = lotto.leggi_mappa(uscita / lotto.FILE_MAPPA)
            codice = mappa["a.txt"]["codice"]
            revisione = uscita / "revisione"
            (revisione / f"{codice}.txt").write_text("Segreto di prova\n", encoding="utf-8")
            app.var_conferma.set(True)
            finestra = self.gui.FinestraCercaRevisione(
                app, uscita, al_dopo=app._dopo_sostituzione_blocco)
            finestra.withdraw()
            finestra.update()
            try:
                finestra.var_trova.set("inesistente")
                self.assertEqual(finestra._cerca(), [])
                self.assertEqual(str(finestra.btn_sostituisci.cget("state")), "disabled")
                finestra.var_trova.set("segreto")
                risultati = finestra._cerca()
                self.assertEqual(len(risultati), 1)
                self.assertEqual(len(finestra.tree.get_children()), 1)
                self.assertEqual(str(finestra.btn_sostituisci.cget("state")), "normal")
                finestra.var_sostituisci.set("[X]")
                finestra._sostituisci()
                self.assertEqual((revisione / f"{codice}.txt").read_text(encoding="utf-8"),
                                 "[X] di prova\n")
                self.assertIn("Sostituite 1 occorrenze", finestra.lbl_esito.cget("text"))
                self.assertFalse(app.var_conferma.get())
                self.assertIn("revisione/", app.lbl_stato.cget("text"))
                copie = list((uscita / comuni.CARTELLA_BACKUP).glob("revisione_*.bak"))
                self.assertEqual(len(copie), 1)

                # Termine cambiato senza premere Cerca: la sostituzione ricalcola da sola
                # (i numeri del riepilogo e il testo sostituito restano coerenti).
                finestra.var_trova.set("prova")
                self.assertEqual(str(finestra.btn_sostituisci.cget("state")), "disabled")
                self.assertIn("premi Cerca", finestra.lbl_esito.cget("text"))
                finestra.var_sostituisci.set("[Y]")
                finestra._sostituisci()
                self.assertEqual((revisione / f"{codice}.txt").read_text(encoding="utf-8"),
                                 "[X] di [Y]\n")
                # "prova" compare anche nell'altra prova revisionata: il ricalcolo lo conta.
                self.assertIn("Sostituite 3 occorrenze in 2 file",
                              finestra.lbl_esito.cget("text"))

                # Opzione "ignora maiuscole" cambiata: i risultati mostrati non sono piu' validi
                # finche' non si preme Cerca (e la sostituzione ricalcola da sola).
                finestra.var_trova.set("Di")
                self.assertEqual(len(finestra._cerca()), 2)
                finestra.var_ignora.set(False)
                self.assertEqual(str(finestra.btn_sostituisci.cget("state")), "disabled")
                self.assertIn("premi Cerca", finestra.lbl_esito.cget("text"))
                self.assertEqual(finestra._cerca(), [])
                self.assertFalse(finestra._ignora_cercato)
                self.assertEqual(str(finestra.btn_sostituisci.cget("state")), "disabled")
                finestra.var_ignora.set(True)
                self.assertEqual(len(finestra._cerca()), 2)
                self.assertEqual(str(finestra.btn_sostituisci.cget("state")), "normal")

                # Testo da cercare uguale a quello di sostituzione: nessuna modifica.
                finestra.var_trova.set("[X]")
                self.assertEqual(len(finestra._cerca()), 1)
                finestra.var_sostituisci.set("[X]")
                finestra._sostituisci()
                self.assertEqual((revisione / f"{codice}.txt").read_text(encoding="utf-8"),
                                 "[X] di [Y]\n")
                self.assertEqual(len(list((uscita / comuni.CARTELLA_BACKUP)
                                          .glob("revisione_*.bak"))), 3)  # 1 + 2 file modificati
            finally:
                finestra.destroy()
        finally:
            app.destroy()

    def test_passo2_richiede_testi_di_revisione(self):
        uscita = self.tmp / "uscita-solo-originale"
        revisione = uscita / "revisione"
        revisione.mkdir(parents=True)
        # C'e' solo la trascrizione originale (usata dal Diff): non e' una prova da inviare.
        (revisione / "testo_originale.txt").write_text("originale\n", encoding="utf-8")
        app = self._nuova_app()
        try:
            app.var_prove.set(str(self.tmp / "prove"))
            app.var_classe.set(str(self.tmp / "classe.txt"))
            app.var_uscita.set(str(uscita))
            app.var_consegna.set(str(self.tmp / "consegna.txt"))
            app.var_griglia.set(str(self.tmp / "griglia.txt"))
            app.var_istruzioni.set("")
            app.var_elenco.set("")
            app.var_conferma.set(True)
            app._passo2()
            self.assertFalse((uscita / lotto.FILE_BUNDLE).exists())
        finally:
            app.destroy()

    def test_controllo_del_lotto(self):
        uscita = self.tmp / "uscita-controllo"
        app = self._nuova_app()
        try:
            app.var_prove.set(str(self.tmp / "prove"))
            app.var_classe.set(str(self.tmp / "classe.txt"))
            app.var_uscita.set(str(uscita))
            app.var_consegna.set(str(self.tmp / "consegna.txt"))
            app.var_griglia.set(str(self.tmp / "griglia.txt"))
            app.var_istruzioni.set("")
            app.var_elenco.set("")
            app._passo1()
            voci = {voce["titolo"]: voce for voce in self.gui.dati_controllo(
                uscita, classe=str(self.tmp / "classe.txt"), proponi_voto=True)}
            self.assertEqual(voci["Testi in revisione"]["livello"], "ok")
            self.assertEqual(voci["Nomi e dati nei testi"]["livello"], "ok")
            self.assertEqual(voci["Abbinamenti"]["livello"], "ok")
            self.assertEqual(voci["File per l'IA"]["livello"], "problema")
            self.assertEqual(voci["Tabella voti"]["livello"], "attenzione")
            # Un nome rimasto in un testo di revisione viene segnalato dal controllo.
            mappa = lotto.leggi_mappa(uscita / lotto.FILE_MAPPA)
            codice = mappa["a.txt"]["codice"]
            revisione = uscita / "revisione"
            (revisione / f"{codice}.txt").write_text("Ciao Mario Rossi\n", encoding="utf-8")
            voci = {voce["titolo"]: voce for voce in self.gui.dati_controllo(
                uscita, classe=str(self.tmp / "classe.txt"), proponi_voto=True)}
            self.assertEqual(voci["Nomi e dati nei testi"]["livello"], "problema")
            self.assertIn(codice, voci["Nomi e dati nei testi"]["dettaglio"])
            self.assertIn("1 elemento in 1 testo", voci["Nomi e dati nei testi"]["dettaglio"])
            (uscita / lotto.FILE_BUNDLE).write_text("Testo con Mario Rossi\n", encoding="utf-8")
            voci = {voce["titolo"]: voce for voce in self.gui.dati_controllo(
                uscita, classe=str(self.tmp / "classe.txt"), proponi_voto=True)}
            self.assertEqual(voci["Dati nel file per l'IA"]["livello"], "problema")
            self.assertIn("Mario Rossi", voci["Dati nel file per l'IA"]["dettaglio"])
            finestra = self.gui.FinestraControllo(
                app, uscita, classe=str(self.tmp / "classe.txt"), proponi_voto=True)
            finestra.withdraw()
            finestra.update()
            try:
                self.assertGreaterEqual(len(finestra.tree.get_children()), 5)
                self.assertIn("da sistemare", finestra.lbl_riepilogo.cget("text"))
            finally:
                finestra.destroy()
        finally:
            app.destroy()

    def test_accessibilita_tastiera_etichette(self):
        app = self._nuova_app()
        try:
            for widget in (app.chip_ocr, app.chip_pdf, app.lbl_stato_pronte,
                           app.lbl_stato_attenzione, app.lbl_stato_escluse,
                           app._lbl_stepper["passo1"]):
                self.assertTrue(widget.bind("<Return>"))
                self.assertTrue(widget.bind("<space>"))
                self.assertEqual(str(widget.cget("takefocus")), "1")
            app._aggiorna_tabella()
            # Su Windows la finestra va fuori schermo; su X11/Xvfb resta dentro il display
            # virtuale cosi' focus e consegna dell'evento di tastiera funzionano davvero.
            app.geometry("+6000+6000" if os.name == "nt" else "+20+20")
            app.deiconify()
            app._vai_al_passo("passo1")
            app.update()
            app.lbl_stato_pronte.focus_force()
            app.update()
            app.lbl_stato_pronte.event_generate("<Return>")
            app.update()
            self.assertEqual(app._filtro_stato, "pronta")
        finally:
            app.destroy()

    def test_tema_scuro_commutazione_e_persistenza(self):
        import gui_tema
        impostazioni = self.tmp / self.gui.FILE_IMPOSTAZIONI
        impostazioni.unlink(missing_ok=True)
        app = self._nuova_app()
        try:
            self.assertFalse(app._tema_scuro)
            app.txt_risposta.insert("1.0", "ABCDE;err;om;pf;fb;bassa")
            app._cambia_tema_scuro(True)
            app.update()
            self.assertTrue(app._tema_scuro)
            self.assertTrue(gui_tema.tema_scuro_attivo())
            self.assertEqual(app.cget("bg"), gui_tema.COLORI_SCURO["sfondo"])
            self.assertEqual(
                app.txt_risposta.get("1.0", "end-1c"),
                "ABCDE;err;om;pf;fb;bassa")
            dati = json.loads(impostazioni.read_text(encoding="utf-8"))
            self.assertTrue(dati.get("tema_scuro"))
            app._cambia_tema_scuro(False)
            self.assertFalse(app._tema_scuro)
            self.assertEqual(app.cget("bg"), gui_tema.COLORI_CHIARO["sfondo"])
        finally:
            gui_tema.applica_tema(False)
            impostazioni.unlink(missing_ok=True)
            app.destroy()

    def test_badge_finestre_secondarie_uniforme(self):
        uscita = self.tmp / "uscita-badge"
        uscita.mkdir(exist_ok=True)
        app = self._nuova_app()
        try:
            finestra = self.gui.FinestraStatistiche(app, uscita)
            finestra.withdraw()
            finestra.update()
            try:
                badge = None
                for figlio in finestra.winfo_children():
                    for sub in figlio.winfo_children():
                        for w in sub.winfo_children():
                            for g in w.winfo_children():
                                for k in g.winfo_children():
                                    if isinstance(k, tk.Label) and k.cget("text") == "Solo locale":
                                        badge = k
                self.assertIsNotNone(badge)
                self.assertEqual(badge.cget("bg"), self.gui.COLORI["testata_pillola"])
            finally:
                finestra.destroy()
        finally:
            app.destroy()

    def test_restyling_ardesia_cobalto_e_stepper(self):
        app = self._nuova_app()
        try:
            app.update()
            # Verifica coerenza tra paletta report unificata e tema GUI.
            for chiave, valore in comuni.PALETTA_REPORT.items():
                self.assertEqual(self.gui.COLORI[chiave], valore, chiave)
            # La scrollbar orizzontale e' stilata in modo coerente con quella verticale.
            stile = ttk.Style(app)
            self.assertEqual(
                stile.lookup("Horizontal.TScrollbar", "troughcolor"),
                self.gui.COLORI["sfondo"])
            # Lo stepper chiaro evidenzia la sezione attiva con testo bianco su cobalto.
            app._vai_al_passo("passo1")
            app.update()
            self.assertEqual(app._lbl_stepper["passo1"].cget("bg"), self.gui.COLORI["primario"])
            self.assertEqual(app._lbl_stepper["passo1"].cget("fg"), "#FFFFFF")
            self.assertEqual(app._lbl_stepper["percorsi"].cget("bg"), self.gui.COLORI["stepper"])
            self.assertEqual(
                app._lbl_stepper["percorsi"].cget("fg"),
                self.gui.COLORI["stepper_testo"])
            # Marchio condiviso disegnato correttamente su Canvas.
            canvas = tk.Canvas(app, width=40, height=40)
            self.gui.disegna_marchio(canvas, 40)
            self.assertTrue(canvas.find_withtag("marchio"))
            canvas.destroy()
        finally:
            app.destroy()

    def test_layout_compatto(self):
        app = self._nuova_app()
        try:
            app.update()
            self.assertFalse(app._testata_compatta)
            self.assertEqual(app.lbl_riservatezza.cget("text"), self.gui.TESTO_RISERVATEZZA)
            app._adatta_layout(mock.Mock(widget=app, width=740))
            self.assertTrue(app._testata_compatta)
            self.assertEqual(app.lbl_riservatezza.cget("text"), "Solo locale")
            chip = app.chip_ocr.cget("text")
            self.assertIn("OCR ok" if chip.startswith("\u25cf") else "OCR no", chip)
            self.assertEqual(app.lbl_sottotitolo_testata.winfo_manager(), "")
            # La barra orizzontale compare solo se le colonne non entrano nella finestra.
            app._adatta_scorrimento_elenco(mock.Mock(width=600))
            self.assertEqual(app.scorri_elenco_orizzontale.winfo_manager(), "grid")
            app._adatta_scorrimento_elenco(mock.Mock(width=1400))
            self.assertEqual(app.scorri_elenco_orizzontale.winfo_manager(), "")
            self.assertTrue(app._sottotitoli_card)
            self.assertTrue(all(lbl.winfo_manager() == "" for lbl in app._sottotitoli_card))
            app._adatta_layout(mock.Mock(widget=app, width=1120))
            self.assertFalse(app._testata_compatta)
            self.assertEqual(app.lbl_riservatezza.cget("text"), self.gui.TESTO_RISERVATEZZA)
            self.assertEqual(app.lbl_sottotitolo_testata.winfo_manager(), "pack")
            self.assertEqual(app.scorri_elenco_orizzontale.winfo_manager(), "")
            self.assertTrue(all(lbl.winfo_manager() == "grid" for lbl in app._sottotitoli_card))
        finally:
            app.destroy()


    def test_soglia_layout_da_impostazioni(self):
        impostazioni = self.tmp / self.gui.FILE_IMPOSTAZIONI
        impostazioni.write_text('{"larghezza_compatto": 1200}', encoding="utf-8")
        app = self._nuova_app()
        try:
            self.assertEqual(app._larghezza_compatto, 1200)
            app._adatta_layout(mock.Mock(widget=app, width=1100))
            self.assertTrue(app._testata_compatta)
            app._adatta_layout(mock.Mock(widget=app, width=1300))
            self.assertFalse(app._testata_compatta)
        finally:
            app.destroy()
            impostazioni.unlink(missing_ok=True)
        # Un valore assurdo viene ignorato: resta la soglia predefinita.
        impostazioni.write_text('{"larghezza_compatto": 50}', encoding="utf-8")
        app = self._nuova_app()
        try:
            self.assertEqual(app._larghezza_compatto, self.gui.LARGHEZZA_LAYOUT_COMPATTO)
        finally:
            app.destroy()
            impostazioni.unlink(missing_ok=True)

    def test_annulla_importazione_gui(self):
        uscita = self.tmp / "uscita-annulla"
        lotto.elabora_lotto(self.tmp / "prove", classe=self.tmp / "classe.txt",
                            uscita=uscita, log=lambda *_a: None)
        mappa = lotto.leggi_mappa(uscita / lotto.FILE_MAPPA)
        codice = next(r["codice"] for r in mappa.values() if r["studente"] == "Mario Rossi")
        risposta = self.tmp / "risposta_annulla.txt"
        risposta.write_text(
            "codice;errori;omissioni;punti_di_forza;feedback_proposto;incertezza\n"
            f"{codice};nessuno;nessuna;tesi;feedback;bassa\n", encoding="utf-8")
        trascodifica.esegui_trascodifica(risposta, lotto=uscita)
        tabella = uscita / lotto.FILE_VALUTAZIONI
        excel_percorso = uscita / lotto.FILE_VALUTAZIONI_XLSX
        prima = tabella.read_text(encoding="utf-8")
        righe = [dict(riga) for riga in comuni.leggi_righe_csv(tabella)]
        for riga in righe:
            if riga["codice"] == codice:
                riga["voto_docente"] = "8"
        excel.scrivi_xlsx(excel_percorso, trascodifica.CAMPI_TABELLA, righe,
                          trascodifica.LARGHEZZE_COLONNE)
        excel_prima = excel_percorso.read_bytes()
        app = self._nuova_app()
        try:
            app.var_uscita.set(str(uscita))
            app._importa_da_excel()
            self.assertIsNotNone(app._ultimo_backup_import)
            riga = next(r for r in comuni.leggi_righe_csv(tabella) if r["codice"] == codice)
            self.assertEqual(riga["voto_docente"], "8")
            app._annulla_importazione()
            self.assertIsNone(app._ultimo_backup_import)
            self.assertEqual(tabella.read_text(encoding="utf-8"), prima)
            self.assertEqual(excel_percorso.read_bytes(), excel_prima)
            self.assertIn("Importazione annullata", app.lbl_esito.cget("text"))
            # Secondo clic: non c'e' piu' nulla da annullare (avviso, nessuna eccezione).
            app._annulla_importazione()
        finally:
            app.destroy()


    def test_scansione_privacy_gui(self):
        uscita = self.tmp / "uscita-scan"
        app = self._nuova_app()
        try:
            app.var_prove.set(str(self.tmp / "prove"))
            app.var_classe.set(str(self.tmp / "classe.txt"))
            app.var_uscita.set(str(uscita))
            app.var_consegna.set("")
            app.var_griglia.set("")
            app.var_istruzioni.set("")
            app.var_elenco.set("")
            app._passo1()
            mappa = lotto.leggi_mappa(uscita / lotto.FILE_MAPPA)
            codice = mappa["a.txt"]["codice"]
            revisione = uscita / "revisione"
            (revisione / f"{codice}.txt").write_text(
                "Ciao Mario Rossi\ncontatto mario.rossi@esempio.it\n", encoding="utf-8")
            app._scansiona_revisione()
            app.update()
            finestre = [w for w in app.winfo_children()
                        if isinstance(w, self.gui.FinestraScansionePrivacy)]
            self.assertEqual(len(finestre), 1)
            finestra = finestre[0]
            finestra.withdraw()
            finestra.update()
            try:
                self.assertEqual(len(finestra.tree.get_children()), 2)
                valori = [finestra.tree.item(i, "values")
                          for i in finestra.tree.get_children()]
                self.assertEqual({voce[2] for voce in valori}, {"nome classe", "email"})
                self.assertEqual(str(finestra.btn_apri.cget("state")), "disabled")
                finestra.tree.selection_set(finestra.tree.get_children()[0])
                finestra._aggiorna_pulsanti()
                self.assertEqual(str(finestra.btn_apri.cget("state")), "normal")
                with mock.patch.object(finestra, "al_apri") as apri:
                    finestra._apri_selezionato()
                    apri.assert_called_once_with(codice)
                self.assertIn("2 elementi in 1 testo",
                              finestra.lbl_esito.cget("text"))
                # Il testo si apre nell'editor dalla finestra principale.
                app._apri_codice_revisione(codice)
                app.update()
                editori = [w for w in app.winfo_children()
                           if isinstance(w, self.gui.EditorTesto)]
                self.assertEqual(len(editori), 1)
                editori[0].destroy()
            finally:
                finestra.destroy()
        finally:
            app.destroy()

    def test_zoom_interfaccia(self):
        app = self._nuova_app()
        try:
            self.assertEqual(app._zoom_interfaccia, self.gui.ZOOM_INTERFACCIA_DEFAULT)
            base = float(app.tk.call("tk", "scaling"))
            self.assertEqual(int(app.tree.column("codice", "minwidth")), 80)
            app._cambia_zoom_interfaccia(self.gui.PASSO_ZOOM_INTERFACCIA)
            self.assertEqual(app._zoom_interfaccia, 110)
            self.assertAlmostEqual(float(app.tk.call("tk", "scaling")) / base, 1.1, places=2)
            self.assertEqual(int(app.tree.column("codice", "minwidth")), round(80 * 1.1))
            salvate = json.loads((self.tmp / self.gui.FILE_IMPOSTAZIONI)
                                 .read_text(encoding="utf-8"))
            self.assertEqual(salvate["zoom_interfaccia"], 110)
            app._cambia_zoom_interfaccia(0)
            self.assertEqual(app._zoom_interfaccia, 100)
            self.assertEqual(int(app.tree.column("codice", "minwidth")), 80)
            # Limite massimo: non va oltre e non riscrive nulla di incoerente.
            app._zoom_interfaccia = self.gui.ZOOM_INTERFACCIA_MAX
            app._applica_zoom_interfaccia()
            app._cambia_zoom_interfaccia(self.gui.PASSO_ZOOM_INTERFACCIA)
            self.assertEqual(app._zoom_interfaccia, self.gui.ZOOM_INTERFACCIA_MAX)
        finally:
            app.destroy()
        # Un valore assurdo nel file impostazioni viene ignorato.
        impostazioni = self.tmp / self.gui.FILE_IMPOSTAZIONI
        impostazioni.write_text('{"zoom_interfaccia": 500}', encoding="utf-8")
        app = self._nuova_app()
        try:
            self.assertEqual(app._zoom_interfaccia, self.gui.ZOOM_INTERFACCIA_DEFAULT)
        finally:
            app.destroy()
            impostazioni.unlink(missing_ok=True)

    @unittest.skipUnless(importlib.util.find_spec("cryptography") is not None,
                         "cryptography non installato")
    def test_cifra_decifra_aggiorna_elenco(self):
        uscita = self.tmp / "uscita-cifra-gui"
        lotto.elabora_lotto(self.tmp / "prove", classe=self.tmp / "classe.txt",
                            uscita=uscita, log=lambda *_a: None)
        app = self._nuova_app()
        try:
            app.var_uscita.set(str(uscita))
            app._aggiorna_tabella()
            self.assertGreater(len(app.tree.get_children()), 0)
            with mock.patch.object(self.gui.simpledialog, "askstring", return_value="segreta123"):
                app._cifra_mappa()
            self.assertEqual(len(app.tree.get_children()), 0)
            self.assertIn("cifrata", app.lbl_stato.cget("text").lower())
            with mock.patch.object(self.gui.simpledialog, "askstring", return_value="segreta123"):
                app._decifra_mappa()
            self.assertGreater(len(app.tree.get_children()), 0)
            self.assertIn("decifrata", app.lbl_stato.cget("text").lower())
        finally:
            app.destroy()

    def test_dati_controllo_segnala_nomi_e_residui_insieme(self):
        uscita = self.tmp / "uscita-controllo-combo"
        uscita.mkdir(parents=True, exist_ok=True)
        (uscita / lotto.FILE_BUNDLE).write_text(
            "Testo con Mario Rossi e contatto mario@scuola.it\n", encoding="utf-8")
        voci = self.gui.dati_controllo(uscita, classe=self.tmp / "classe.txt")
        voce = next(v for v in voci if v["titolo"] == "Dati nel file per l'IA")
        self.assertEqual(voce["livello"], "problema")
        self.assertIn("Mario Rossi", voce["dettaglio"])
        self.assertIn("mario@scuola.it", voce["dettaglio"])

    def test_statistiche_etichette_non_sovrappongono_barre(self):
        uscita = self.tmp / "uscita-stat-overlap"
        lotto.elabora_lotto(self.tmp / "prove", classe=self.tmp / "classe.txt",
                            uscita=uscita, log=lambda *_a: None)
        app = self._nuova_app()
        try:
            finestra = self.gui.FinestraStatistiche(app, uscita)
            finestra.withdraw()
            finestra.update()
            try:
                rettangoli = [
                    finestra.canvas_stati.bbox(elemento)
                    for elemento in finestra.canvas_stati.find_all()
                    if finestra.canvas_stati.type(elemento) == "rectangle"
                ]
                min_x_barra = min(r[0] for r in rettangoli if r is not None)
                for elemento in finestra.canvas_stati.find_all():
                    if finestra.canvas_stati.type(elemento) != "text":
                        continue
                    testo = finestra.canvas_stati.itemcget(elemento, "text")
                    if testo.isdigit():
                        continue
                    riquadro = finestra.canvas_stati.bbox(elemento)
                    self.assertIsNotNone(riquadro)
                    self.assertLessEqual(
                        riquadro[2], min_x_barra,
                        f"etichetta '{testo}' sovrapposta alla barra ({riquadro[2]} > {min_x_barra})")
            finally:
                finestra.destroy()
        finally:
            app.destroy()

    def test_barra_stato_e_sottotitolo_layout(self):
        app = self._nuova_app()
        try:
            app.update()
            self.assertEqual(app.lbl_sottotitolo_testata.cget("anchor"), "w")
            ordine = app.barra_stato.pack_slaves()
            riservatezza = app.lbl_riservatezza.master
            self.assertIn(riservatezza, ordine)
            self.assertIn(app.lbl_stato, ordine)
            self.assertLess(ordine.index(riservatezza), ordine.index(app.lbl_stato))
        finally:
            app.destroy()

    def test_statistiche_zoom_140_senza_sovrapposizioni(self):
        import gui_controllo
        import gui_diff
        import gui_statistiche
        import gui_tema

        self.assertIs(self.gui.FinestraDiff, gui_diff.FinestraDiff)
        self.assertIs(self.gui.FinestraStatistiche, gui_statistiche.FinestraStatistiche)
        self.assertIs(self.gui.FinestraControllo, gui_controllo.FinestraControllo)
        self.assertIs(self.gui.COLORI, gui_tema.COLORI)

        uscita = self.tmp / "uscita-stat-140"
        lotto.elabora_lotto(self.tmp / "prove", classe=self.tmp / "classe.txt",
                            uscita=uscita, log=lambda *_a: None)
        app = self._nuova_app()
        try:
            app._zoom_interfaccia = 140
            app._applica_zoom_interfaccia()
            app.update()
            finestra = self.gui.FinestraStatistiche(app, uscita)
            finestra.withdraw()
            finestra.update()
            try:
                for canvas in (finestra.canvas_stati, finestra.canvas_voti):
                    rettangoli = [
                        canvas.bbox(elemento)
                        for elemento in canvas.find_all()
                        if canvas.type(elemento) == "rectangle"
                    ]
                    min_x_barra = min(r[0] for r in rettangoli if r is not None)
                    for elemento in canvas.find_all():
                        if canvas.type(elemento) != "text":
                            continue
                        testo = canvas.itemcget(elemento, "text")
                        if testo.isdigit():
                            continue
                        riquadro = canvas.bbox(elemento)
                        self.assertIsNotNone(riquadro)
                        self.assertLessEqual(
                            riquadro[2], min_x_barra,
                            f"zoom 140%: etichetta '{testo}' sovrapposta alla barra")
            finally:
                finestra.destroy()
        finally:
            app.destroy()

    def test_moduli_estratti_riesportati(self):
        import gui_backup
        import gui_menu
        import gui_strumenti
        import gui_tabella

        self.assertIs(self.gui.FinestraBackup, gui_backup.FinestraBackup)
        self.assertIs(self.gui.FinestraBackupClasse, gui_backup.FinestraBackupClasse)
        self.assertIs(self.gui._dimensione_leggibile, gui_backup._dimensione_leggibile)
        self.assertIs(self.gui.FinestraTabella, gui_tabella.FinestraTabella)
        self.assertIs(self.gui.FinestraCercaRevisione, gui_strumenti.FinestraCercaRevisione)
        self.assertIs(self.gui.FinestraScansionePrivacy, gui_strumenti.FinestraScansionePrivacy)

        uscita = self.tmp / "uscita-controllo-140"
        lotto.elabora_lotto(self.tmp / "prove", classe=self.tmp / "classe.txt",
                            uscita=uscita, log=lambda *_a: None)
        app = self._nuova_app()
        try:
            self.assertTrue(app.bind("<Control-Shift-K>"))
            self.assertTrue(app.bind("<F5>"))
            nome_menu = app.cget("menu")
            self.assertTrue(nome_menu)
            barra = app.nametowidget(nome_menu)
            voci_menu = [barra.entrycget(i, "label") for i in range(barra.index("end") + 1)]
            self.assertEqual(voci_menu, ["File", "Vista", "Guida"])
            self.assertTrue(callable(gui_menu.crea_barra_menu))
            self.assertTrue(callable(gui_menu.collega_scorciatoie))
            app._zoom_interfaccia = 140
            app._applica_zoom_interfaccia()
            app.update()
            finestra = self.gui.FinestraControllo(
                app, uscita, classe=self.tmp / "classe.txt", proponi_voto=True)
            finestra.withdraw()
            finestra.update()
            try:
                self.assertGreaterEqual(len(finestra.tree.get_children()), 4)
            finally:
                finestra.destroy()
        finally:
            app.destroy()

    def test_moduli_editor_riesportati(self):
        import gui_editor

        self.assertIs(self.gui._FinestraTesto, gui_editor._FinestraTesto)
        self.assertIs(self.gui.EditorTesto, gui_editor.EditorTesto)
        self.assertIs(self.gui.AnteprimaTesto, gui_editor.AnteprimaTesto)
        self.assertIs(self.gui._FinestraConfermaImport, gui_editor._FinestraConfermaImport)
        self.assertIs(self.gui._Tooltip, gui_editor._Tooltip)
        self.assertEqual(self.gui.MAX_CORRISPONDENZE_CERCA, gui_editor.MAX_CORRISPONDENZE_CERCA)
        self.assertEqual(self.gui.MAX_SOSTITUZIONI_TUTTE, gui_editor.MAX_SOSTITUZIONI_TUTTE)

    def test_gestione_errori_dialoghi_estratti(self):
        import gui_backup
        import gui_strumenti
        import gui_tabella

        uscita = self.tmp / "uscita-errori-dialoghi"
        lotto.elabora_lotto(self.tmp / "prove", classe=self.tmp / "classe.txt",
                            uscita=uscita, log=lambda *_a: None)
        tabella = uscita / lotto.FILE_VALUTAZIONI
        comuni.scrivi_righe_csv(
            tabella, trascodifica.CAMPI_TABELLA,
            [{"codice": "ABCDE", "studente": "Mario Rossi", "voto_docente": "7"}])
        trascodifica._backup_tabella([tabella])
        classe = self.tmp / "classe-errori.txt"
        classe.write_text("Mario Rossi\n", encoding="utf-8")
        lotto.backup_classe(uscita, classe)

        app = self._nuova_app()
        try:
            # 1) FinestraBackup: errori in _confronta e _ripristina
            fb = gui_backup.FinestraBackup(app, uscita)
            fb.withdraw()
            fb.update()
            try:
                with (
                    mock.patch.object(gui_backup, "leggi_righe_csv", side_effect=OSError("boom")),
                    mock.patch.object(gui_backup.messagebox, "showerror") as err_c,
                ):
                    fb._confronta()
                    err_c.assert_called_once()
                    self.assertIn("boom", err_c.call_args.args[1])
                with (
                    mock.patch.object(gui_backup.trascodifica, "ripristina_backup_tabella",
                                      side_effect=RuntimeError("rotta")),
                    mock.patch.object(gui_backup.messagebox, "showerror") as err_r,
                ):
                    fb._ripristina()
                    err_r.assert_called_once()
                    self.assertIn("rotta", err_r.call_args.args[1])
            finally:
                fb.destroy()

            # 2) FinestraBackupClasse: errori in _confronta e _ripristina
            fbc = gui_backup.FinestraBackupClasse(app, uscita, classe)
            fbc.withdraw()
            fbc.update()
            try:
                with (
                    mock.patch.object(gui_backup, "leggi_testo_limitato",
                                      side_effect=OSError("illeggibile")),
                    mock.patch.object(gui_backup.messagebox, "showerror") as err_cc,
                ):
                    fbc._confronta()
                    err_cc.assert_called_once()
                    self.assertIn("illeggibile", err_cc.call_args.args[1])
                with (
                    mock.patch.object(gui_backup.lotto, "ripristina_classe",
                                      side_effect=RuntimeError("classe_err")),
                    mock.patch.object(gui_backup.messagebox, "showerror") as err_rc,
                ):
                    fbc._ripristina()
                    err_rc.assert_called_once()
                    self.assertIn("classe_err", err_rc.call_args.args[1])
            finally:
                fbc.destroy()

            # 3) FinestraTabella: errore in _leggi
            ft = gui_tabella.FinestraTabella(app, tabella, righe=[])
            ft.withdraw()
            ft.update()
            try:
                with mock.patch.object(gui_tabella, "leggi_righe_csv",
                                       side_effect=OSError("tab_err")):
                    self.assertEqual(ft._leggi(), [])
                self.assertIn("Lettura non riuscita", ft.lbl_riepilogo.cget("text"))
                self.assertIn("tab_err", ft.lbl_riepilogo.cget("text"))
            finally:
                ft.destroy()

            # 4) FinestraCercaRevisione: errore in _sostituisci (copre il typo str(errore))
            fc = gui_strumenti.FinestraCercaRevisione(app, uscita)
            fc.withdraw()
            fc.update()
            try:
                fc.var_trova.set("prova")
                fc.var_sostituisci.set("test")
                fc._cerca()
                with (
                    mock.patch.object(gui_strumenti.lotto, "sostituisci_in_revisione",
                                      side_effect=RuntimeError("sost_err")),
                    mock.patch.object(gui_strumenti.messagebox, "showerror") as err_s,
                ):
                    fc._sostituisci()
                    err_s.assert_called_once()
                    self.assertIn("sost_err", err_s.call_args.args[1])
            finally:
                fc.destroy()

            # 5) FinestraScansionePrivacy: errore in _scansiona
            fs = gui_strumenti.FinestraScansionePrivacy(app, uscita)
            fs.withdraw()
            fs.update()
            try:
                with mock.patch.object(gui_strumenti.lotto, "scansione_privacy",
                                       side_effect=RuntimeError("scan_err")):
                    fs._scansiona()
                self.assertIn("Scansione non riuscita", fs.lbl_riepilogo.cget("text"))
                self.assertIn("scan_err", fs.lbl_riepilogo.cget("text"))
            finally:
                fs.destroy()
        finally:
            app.destroy()

    def test_gestione_errori_editor_anteprima_statistiche(self):
        import gui_editor
        import gui_statistiche

        file_prova = self.tmp / "errore_editor.txt"
        file_prova.write_text("contenuto valido\n", encoding="utf-8")
        uscita = self.tmp / "uscita-err-stat"
        uscita.mkdir(parents=True, exist_ok=True)
        app = self._nuova_app()
        try:
            # 1) EditorTesto: errore in lettura e blocco salvataggio
            with mock.patch.object(gui_editor, "leggi_testo_limitato",
                                   side_effect=OSError("read_err")):
                editor_err = gui_editor.EditorTesto(app, file_prova)
            editor_err.withdraw()
            editor_err.update()
            try:
                self.assertIsNotNone(editor_err.errore_lettura)
                self.assertIn("Lettura non riuscita", editor_err.etichetta_stato.cget("text"))
                with mock.patch.object(gui_editor.messagebox, "showerror") as showerr:
                    editor_err.salva()
                    showerr.assert_called_once()
                    self.assertIn("Salvataggio non possibile", showerr.call_args.args[0])
            finally:
                editor_err.destroy()

            # 2) EditorTesto: errore in scrittura durante salva()
            editor_ok = gui_editor.EditorTesto(app, file_prova)
            editor_ok.withdraw()
            editor_ok.update()
            try:
                with (
                    mock.patch.object(gui_editor, "scrivi_testo_sicuro",
                                      side_effect=OSError("write_err")),
                    mock.patch.object(gui_editor.messagebox, "showerror") as showerr,
                ):
                    editor_ok.salva()
                    showerr.assert_called_once()
                    self.assertIn("Salvataggio non riuscito", showerr.call_args.args[0])
                    self.assertIn("write_err", showerr.call_args.args[1])
            finally:
                editor_ok.destroy()

            # 3) AnteprimaTesto: errore in apertura e in _ricarica()
            with mock.patch.object(gui_editor, "leggi_testo_limitato",
                                   side_effect=OSError("prev_err")):
                anteprima = gui_editor.AnteprimaTesto(app, file_prova)
            anteprima.withdraw()
            anteprima.update()
            try:
                self.assertIn("(lettura non riuscita: prev_err)",
                              anteprima.testo.get("1.0", "end-1c"))
                with mock.patch.object(gui_editor, "leggi_testo_limitato",
                                       side_effect=OSError("reload_err")):
                    anteprima._ricarica()
                self.assertIn("Lettura non riuscita: reload_err",
                              anteprima.etichetta_stato.cget("text"))
            finally:
                anteprima.destroy()

            # 4) FinestraStatistiche: errore in _esporta_html()
            stat = gui_statistiche.FinestraStatistiche(app, uscita)
            stat.withdraw()
            stat.update()
            try:
                with (
                    mock.patch.object(gui_statistiche, "esporta_statistiche_html",
                                      side_effect=OSError("html_err")),
                    mock.patch.object(gui_statistiche.messagebox, "showerror") as showerr,
                ):
                    stat._esporta_html()
                    showerr.assert_called_once()
                    self.assertIn("Esportazione non riuscita", showerr.call_args.args[0])
                    self.assertIn("html_err", showerr.call_args.args[1])
            finally:
                stat.destroy()
        finally:
            app.destroy()


if __name__ == "__main__":
    unittest.main(verbosity=2)
