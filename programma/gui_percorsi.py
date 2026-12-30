#!/usr/bin/env python3
"""Costruzione della card Percorsi, menu tasto destro e gestione profili per la GUI."""

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

import lotto
import profili
from comuni import MAX_FILE_CONFIGURAZIONE, leggi_testo_limitato
from gui_editor import _Tooltip
from gui_tema import COLORI, FONT_PICCOLO_BOLD, _esiste


def riga_percorso(app, card, riga, etichetta, variabile, modo, extra=None):
    """Una riga della card Percorsi: etichetta, campo, Sfoglia... ed eventuali azioni extra."""
    tk.Label(card, text=etichetta, bg=COLORI["superficie"], fg=COLORI["titolo_sezione"],
             font=FONT_PICCOLO_BOLD).grid(row=riga, column=0, sticky="w", padx=(2, 12), pady=4)
    voce = ttk.Entry(card, textvariable=variabile)
    voce.grid(row=riga, column=1, sticky="ew", pady=4)
    voce.bind("<Button-3>", lambda evento, v=variabile: menu_percorso(app, evento, v))
    if variabile is app.var_uscita:
        voce.bind("<Return>", lambda _evento: app._uscita_modificata())
        voce.bind("<FocusOut>", lambda _evento: app._uscita_modificata())
    if variabile is app.var_prove:
        voce.bind("<Return>", lambda _evento: app._prove_modificata())
        voce.bind("<FocusOut>", lambda _evento: app._prove_modificata())
    ttk.Button(card, text="Sfoglia...", style="Secondario.TButton",
               command=lambda: app._scegli_percorso(etichetta, variabile, modo)).grid(
        row=riga, column=2, padx=(10, 0), pady=4)
    if extra:
        # Un solo pulsante in piu' ("Modifica...") oppure un elenco di pulsanti.
        pulsanti = (extra,) if isinstance(extra[0], str) else tuple(extra)
        for indice, (testo, comando) in enumerate(pulsanti, start=3):
            stile = "Pericolo.TButton" if testo.startswith("Svuota") else "Strumento.TButton"
            ttk.Button(card, text=testo, style=stile, command=comando).grid(
                row=riga, column=indice, padx=(6, 0), pady=4)


def menu_percorso(app, evento, variabile):
    """Menu del tasto destro sui campi percorso: copia il percorso o apri la cartella."""
    testo = variabile.get().strip()
    menu = tk.Menu(app, tearoff=0)
    menu.add_command(label="Copia percorso", state="normal" if testo else "disabled",
                     command=lambda: (app._copia_testo(testo), app._stato("Percorso copiato.")))

    def apri_cartella():
        try:
            percorso = Path(testo)
        except (OSError, ValueError):
            return
        app._apri(percorso if percorso.is_dir() else percorso.parent)

    menu.add_command(label="Apri cartella", state="normal" if testo else "disabled",
                     command=apri_cartella)
    try:
        menu.tk_popup(evento.x_root, evento.y_root)
    finally:
        menu.grab_release()
        menu.destroy()


def riepiloga_cartella_prove(app, avvisa=False):
    """Dice subito quanti file supportati ci sono nella cartella prove scelta."""
    testo = app.var_prove.get().strip()
    if not testo:
        return
    try:
        percorso = Path(testo)
        esiste = _esiste(percorso)
    except (OSError, ValueError):
        percorso = None
        esiste = False
    if not esiste:
        app._stato(f"Cartella prove non trovata: {testo}")
        if avvisa:
            messagebox.showwarning("Cartella prove", f"Non esiste:\n{testo}")
        return
    try:
        prove = lotto.elenco_prove(percorso)
    except (OSError, RuntimeError) as errore:
        app._stato(f"Cartella prove non leggibile: {errore}")
        if avvisa:
            messagebox.showwarning("Cartella prove", str(errore))
        return
    if not prove:
        messaggio = ("Nessuna prova supportata in questa cartella (formati: .txt, .docx, .odt, "
                     ".pdf, immagini .png/.jpg/.jpeg/.tif/.tiff/.webp/.bmp).")
        if percorso.is_dir():
            try:
                voci = list(percorso.iterdir())
            except OSError:
                voci = []
            estensioni = sorted({f.suffix.lower() or "(senza estensione)"
                                 for f in voci if f.is_file()})
            if estensioni:
                messaggio += f" File presenti non supportati: {', '.join(estensioni)}."
            if any(f.is_dir() for f in voci):
                messaggio += " Le sottocartelle non vengono lette."
        app._stato("Nessuna prova supportata nella cartella indicata.")
        if avvisa:
            messagebox.showwarning("Nessuna prova trovata", messaggio)
        return
    estensioni = {}
    for file in prove:
        estensioni[file.suffix.lower()] = estensioni.get(file.suffix.lower(), 0) + 1
    dettaglio = ", ".join(f"{n} {ext}" for ext, n in sorted(estensioni.items()))
    app._stato(f"Cartella prove: {len(prove)} file trovati ({dettaglio}). "
               "Premi '1) Anonimizza le prove' per elaborarli.")


def scegli_percorso(app, etichetta, variabile, modo, base_fn):
    """Apre il selettore file/cartella per un campo percorso della card Percorsi."""
    base = base_fn()
    try:
        attuale = Path(variabile.get()) if variabile.get().strip() else base
        partenza = attuale if attuale.is_dir() else attuale.parent
        if not _esiste(partenza):
            partenza = base
    except (OSError, ValueError):
        partenza = base
    if modo == "dir":
        scelta = filedialog.askdirectory(title=etichetta, initialdir=str(partenza))
    else:
        scelta = filedialog.askopenfilename(
            title=etichetta, initialdir=str(partenza),
            filetypes=[("File di testo", "*.txt *.csv"), ("Tutti i file", "*.*")])
    if scelta:
        variabile.set(scelta)
        if variabile is app.var_uscita:
            app._aggiorna_tabella()
            app._aggiorna_stato_bundle()
        if variabile is app.var_prove:
            app._riepiloga_cartella_prove(avvisa=True)
        app._salva_impostazioni()


def costruisci_card_percorsi(app, contenitore):
    """Costruisce la card Percorsi e profili di valutazione."""
    testa, corpo = app._crea_card(
        contenitore, 0, "Percorsi", chiave="percorsi",
        sottotitolo="Scegli profilo, prove, uscita e file di contesto. I percorsi vengono ricordati.")
    ttk.Button(testa, text="Ripristina demo", style="Secondario.TButton",
               command=app._usa_demo).grid(row=0, column=2, sticky="e")
    ttk.Button(testa, text="Svuota lotto...", style="Pericolo.TButton",
               command=app._nuovo_lotto).grid(row=0, column=3, sticky="e", padx=(6, 0))
    corpo.columnconfigure(1, weight=1)
    # La colonna delle etichette resta alla larghezza naturale: cosi' i pulsanti a destra
    # (Sfoglia, Modifica, Importa) restano visibili anche nella finestra predefinita.
    corpo.columnconfigure(0, weight=0)
    ttk.Label(corpo, text="Profilo di valutazione:").grid(row=0, column=0, sticky="w", padx=(2, 8), pady=3)
    if not hasattr(app, "var_profilo"):
        app.var_profilo = tk.StringVar(value="")
    app.cmb_profilo = ttk.Combobox(corpo, textvariable=app.var_profilo, state="readonly", values=[])
    app.cmb_profilo.grid(row=0, column=1, sticky="ew", pady=3)
    ttk.Button(corpo, text="Carica", style="Secondario.TButton",
               command=app._carica_profilo).grid(row=0, column=2, padx=(8, 0), pady=3)
    ttk.Button(corpo, text="Nuovo...", style="Secondario.TButton",
               command=app._nuovo_profilo).grid(row=0, column=3, padx=(6, 0), pady=3)
    app._aggiorna_profili()
    tk.Frame(corpo, bg=COLORI["bordo"], height=1).grid(
        row=1, column=0, columnspan=4, sticky="ew", pady=(9, 5))
    app._riga_percorso(corpo, 2, "Cartella prove:", app.var_prove, "dir")
    app._riga_percorso(
        corpo, 3, "Elenco studenti (classe.txt):", app.var_classe, "file",
        extra=[("Modifica...",
                lambda: app._modifica_file_var(app.var_classe, "Elenco studenti")),
               ("Importa...", app._importa_elenco)])
    app._riga_percorso(corpo, 4, "Cartella di uscita:", app.var_uscita, "dir")
    app._riga_percorso(
        corpo, 5, "Consegna (opzionale):", app.var_consegna, "file",
        extra=("Modifica...", lambda: app._modifica_file_var(app.var_consegna, "Consegna")))
    app._riga_percorso(
        corpo, 6, "Griglia di valutazione (opzionale):", app.var_griglia, "file",
        extra=("Modifica...", lambda: app._modifica_file_var(app.var_griglia, "Griglia")))
    app._riga_percorso(
        corpo, 7, "Termini extra (opzionale):", app.var_elenco, "file",
        extra=("Modifica...",
               lambda: app._modifica_file_var(app.var_elenco, "Termini extra")))
    app._riga_percorso(
        corpo, 8, "Istruzioni per l'IA (opzionale):", app.var_istruzioni, "file",
        extra=("Modifica...",
               lambda: app._modifica_file_var(app.var_istruzioni, "Istruzioni per l'IA")))
    ttk.Label(corpo, text="I percorsi scelti e il profilo vengono ricordati per il prossimo avvio.",
              style="Tenue.TLabel").grid(row=9, column=0, columnspan=4, sticky="w", pady=(7, 0))
    btn_incolla = ttk.Button(corpo, text="Incolla...", style="Strumento.TButton",
                             command=app._incolla_elenco)
    btn_incolla.grid(row=9, column=4, padx=(6, 0), pady=(7, 0), sticky="e")
    _Tooltip(btn_incolla, "Incolla l'elenco studenti copiato negli appunti "
                          "(CSV/TSV o una riga per studente), come Importa...")


def usa_demo(app, demo_fn, base_fn, valore_iniziale_fn):
    """Ripristina i percorsi della cartella demo."""
    demo, base = demo_fn(), base_fn()
    app.var_prove.set(valore_iniziale_fn(demo / "prove", base / "prove"))
    app.var_classe.set(valore_iniziale_fn(demo / "classe.txt", base / "classe.txt"))
    app.var_uscita.set(valore_iniziale_fn(demo / "uscita", base / "uscita-classe"))
    app.var_consegna.set(valore_iniziale_fn(demo / "consegna.txt", base / "consegna.txt"))
    app.var_griglia.set(valore_iniziale_fn(demo / "griglia.txt", base / "griglia.txt"))
    app.var_istruzioni.set("")
    app.var_elenco.set("")
    app.var_conferma.set(False)
    app._aggiorna_tabella()
    app._aggiorna_stato_bundle()
    app._aggiorna_pulsanti()
    app._stato("Percorsi della demo ripristinati.")


def aggiorna_profili(app, base_fn):
    """Rilegge la cartella profili/ e aggiorna la tendina nella card Percorsi."""
    nomi = profili.elenco_profili(base_fn())
    app.cmb_profilo.configure(values=nomi)
    if app.var_profilo.get() in nomi:
        return
    iniziale = getattr(app, "_profilo_iniziale", "")
    if iniziale in nomi:
        app.var_profilo.set(iniziale)
    else:
        app.var_profilo.set(nomi[0] if nomi else "")


def carica_profilo(app, base_fn):
    """Carica consegna, griglia, istruzioni ed eventuali percorsi ricordati del profilo."""
    base = base_fn()
    nome = app.var_profilo.get().strip()
    if not nome:
        messagebox.showinfo("Profilo", "Nessun profilo disponibile: creane uno con 'Nuovo...'.")
        return
    try:
        percorsi = profili.percorsi_profilo(base, nome)
    except ValueError as errore:
        messagebox.showwarning("Profilo non valido", str(errore))
        app._aggiorna_profili()
        return
    if not percorsi["consegna"].exists():
        messagebox.showwarning("Profilo non trovato", f"Il profilo '{nome}' non ha i file attesi.")
        app._aggiorna_profili()
        return
    app.var_consegna.set(str(percorsi["consegna"]))
    app.var_griglia.set(str(percorsi["griglia"]))
    app.var_istruzioni.set(str(percorsi["istruzioni"]))
    if nome != getattr(app, "_profilo_attivo", ""):
        # Cambio di profilo: ricorda prove/uscita del profilo lasciato e riprendi
        # quelli gia' usati con il nuovo profilo (se esistono ancora).
        app._ricorda_percorsi_profilo(getattr(app, "_profilo_attivo", ""))
        app._ripristina_percorsi_profilo(nome)
        app._profilo_attivo = nome
        app._aggiorna_tabella()
    app._salva_impostazioni()
    app._profilo_iniziale = nome
    promemoria = " - premi 2) per rigenerare il file per l'IA" if app._bundle().exists() else ""
    app._aggiorna_stato_bundle()
    app._aggiorna_pulsanti()
    app._stato(f"Profilo '{nome}' caricato: consegna, griglia e istruzioni aggiornati"
               f"{promemoria}.")


def nuovo_profilo(app, base_fn):
    """Crea un nuovo profilo di valutazione partendo dai testi correnti o dai modelli."""
    base = base_fn()
    nome = simpledialog.askstring("Nuovo profilo",
                                  "Nome del profilo (es. Tema argomentativo):", parent=app)
    if not nome or not nome.strip():
        return
    pulito = profili.nome_profilo_sicuro(nome)
    if (base / profili.CARTELLA_PROFILI / pulito).exists():
        messagebox.showinfo("Profilo esistente", f"Esiste gia' un profilo chiamato '{pulito}'.")
        return
    modelli = {"consegna": "consegna_modello.txt", "griglia": "griglia_modello.txt",
               "istruzioni": "istruzioni_aggiuntive_modello.txt"}
    testi = {}
    for chiave, variabile in (("consegna", app.var_consegna), ("griglia", app.var_griglia),
                              ("istruzioni", app.var_istruzioni)):
        testo = ""
        try:
            percorso = Path(variabile.get().strip()) if variabile.get().strip() else None
        except (OSError, ValueError):
            percorso = None
        if percorso and _esiste(percorso):
            try:
                testo = leggi_testo_limitato(percorso, MAX_FILE_CONFIGURAZIONE,
                                             "file di profilo")
            except (OSError, RuntimeError):
                testo = ""
        if not testo.strip():
            modello = base / "modelli" / modelli[chiave]
            if modello.exists():
                try:
                    testo = leggi_testo_limitato(modello, MAX_FILE_CONFIGURAZIONE,
                                                 "modello di profilo")
                except (OSError, RuntimeError):
                    testo = ""
        testi[chiave] = testo
    try:
        esito = profili.crea_profilo(base, pulito, **testi)
    except (OSError, FileExistsError) as errore:
        messagebox.showerror("Profilo non creato", str(errore))
        return
    app._aggiorna_profili()
    app.var_profilo.set(esito["nome"])
    app._carica_profilo()
    app._stato(f"Creato il profilo '{esito['nome']}'.")
