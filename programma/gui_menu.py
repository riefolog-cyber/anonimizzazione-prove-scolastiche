#!/usr/bin/env python3
"""Barra dei menu e scorciatoie da tastiera della finestra principale."""

import tkinter as tk

import lotto
import profili
from comuni import CARTELLA_BACKUP, CARTELLA_FEEDBACK
from gui_tema import COLORI

CARTELLA_REVISIONE = lotto.CARTELLA_REVISIONE


def crea_barra_menu(app, base_fn, passo_zoom):
    """Costruisce i menu File, Vista e Guida e li aggancia alla finestra principale."""
    opzioni_menu = {"tearoff": 0, "bd": 0, "relief": "flat",
                    "bg": COLORI["superficie"], "fg": COLORI["testo"],
                    "activebackground": COLORI["primario_soft"],
                    "activeforeground": COLORI["primario_scuro"],
                    "selectcolor": COLORI["primario"]}
    barra = tk.Menu(app, **opzioni_menu)
    menu_file = tk.Menu(barra, **opzioni_menu)
    menu_file.add_command(label="Aggiorna elenco (F5)", command=app._aggiorna_tutto)
    menu_file.add_separator()
    menu_file.add_command(label="Apri cartella di uscita",
                          command=lambda: app._apri(app._uscita()))
    menu_file.add_command(label="Apri cartella revisione",
                          command=lambda: app._apri(app._uscita() / CARTELLA_REVISIONE))
    menu_file.add_command(label="Apri cartella feedback",
                          command=lambda: app._apri(app._uscita() / CARTELLA_FEEDBACK))
    menu_file.add_command(label="Apri cartella backup",
                          command=lambda: app._apri(app._uscita() / CARTELLA_BACKUP))
    menu_file.add_command(label="Ripristina da backup...",
                          command=app._ripristina_backup_tabella)
    menu_file.add_command(label="Importa modifiche da Excel...",
                          command=app._importa_da_excel)
    menu_file.add_command(label="Annulla ultima importazione da Excel",
                          command=app._annulla_importazione)
    menu_file.add_command(label="Riporta l'elenco studenti allo stato precedente",
                          command=app._ripristina_elenco_precedente)
    menu_file.add_command(label="Ripristina elenco studenti da backup...",
                          command=app._ripristina_backup_classe)
    menu_file.add_command(label="Incolla elenco studenti dagli appunti...",
                          command=app._incolla_elenco)
    menu_file.add_command(label="Cerca e sostituisci nelle prove...",
                          command=app._cerca_nelle_prove)
    menu_file.add_command(label="Scansiona i testi in revisione...",
                          command=app._scansiona_revisione)
    menu_file.add_command(label="Controllo del lotto...",
                          command=app._mostra_controllo)
    menu_file.add_command(label="Esporta registro voti...",
                          command=app._esporta_registro_voti)
    menu_file.add_command(label="Statistiche del lotto...",
                          command=app._mostra_statistiche)
    menu_file.add_command(label="Verifica file per l'IA...",
                          command=app._verifica_bundle)
    menu_file.add_command(label="Apri cartella profili",
                          command=lambda: app._apri(base_fn() / profili.CARTELLA_PROFILI))
    menu_file.add_separator()
    menu_file.add_command(label="Svuota lotto...", command=app._nuovo_lotto)
    menu_file.add_separator()
    menu_file.add_command(label="Esci", command=app._chiudi)
    barra.add_cascade(label="File", menu=menu_file)

    menu_vista = tk.Menu(barra, **opzioni_menu)
    menu_vista.add_command(
        label="Ingrandisci interfaccia (Ctrl++)",
        command=lambda: app._cambia_zoom_interfaccia(passo_zoom))
    menu_vista.add_command(
        label="Riduci interfaccia (Ctrl+-)",
        command=lambda: app._cambia_zoom_interfaccia(-passo_zoom))
    menu_vista.add_command(
        label="Dimensioni normali (Ctrl+Shift+0)",
        command=lambda: app._cambia_zoom_interfaccia(0))
    menu_vista.add_separator()
    menu_vista.add_checkbutton(
        label="Tema scuro (Ardesia notte)",
        variable=app.var_tema_scuro,
        command=app._cambia_tema_scuro)
    barra.add_cascade(label="Vista", menu=menu_vista)

    menu_guida = tk.Menu(barra, **opzioni_menu)
    menu_guida.add_command(label="Come si usa", command=app._mostra_aiuto)
    menu_guida.add_command(label="Guida rapida (file)",
                           command=lambda: app._apri(base_fn() / "GUIDA_RAPIDA.md"))
    menu_guida.add_command(label="Strumenti OCR e PDF", command=app._mostra_guida_strumenti)
    menu_guida.add_command(label="Diagnostica", command=app._mostra_diagnostica)
    menu_guida.add_command(label="Informazioni", command=app._mostra_informazioni)
    barra.add_cascade(label="Guida", menu=menu_guida)
    app.configure(menu=barra)


def collega_scorciatoie(app, passo_zoom):
    """Registra tutte le scorciatoie globali della finestra principale."""
    app.bind("<F5>", lambda _evento: app._aggiorna_tutto())
    app.bind("<F1>", lambda _evento: app._mostra_aiuto())
    app.bind("<Control-f>", app._vai_al_filtro)
    app.bind("<Control-Shift-T>", lambda _evento: app._mostra_statistiche())
    app.bind("<Control-Shift-B>", lambda _evento: app._ripristina_backup_tabella())
    app.bind("<Control-Shift-V>", lambda _evento: app._verifica_bundle())
    app.bind("<Control-Shift-K>", lambda _evento: app._mostra_controllo())
    app.bind("<Control-Shift-I>", lambda _evento: app._importa_da_excel())
    app.bind("<Control-plus>", lambda _evento: app._cambia_zoom_interfaccia(passo_zoom))
    app.bind("<Control-equal>", lambda _evento: app._cambia_zoom_interfaccia(passo_zoom))
    app.bind("<Control-minus>", lambda _evento: app._cambia_zoom_interfaccia(-passo_zoom))
    app.bind("<Control-Shift-0>", lambda _evento: app._cambia_zoom_interfaccia(0))
    app.bind("<Control-1>", lambda _evento: app._vai_al_passo("passo1"))
    app.bind("<Control-2>", lambda _evento: app._vai_al_passo("passo2"))
    app.bind("<Control-3>", lambda _evento: app._vai_al_passo("passo3"))
    app.bind("<Control-0>", lambda _evento: app._vai_al_passo("percorsi"))
