# Prototipo locale di anonimizzazione delle prove — testo, PDF e immagini OCR

[![Verifiche automatiche](https://github.com/riefolog-cyber/anonimizzazione-prove-scolastiche/actions/workflows/ci.yml/badge.svg)](https://github.com/riefolog-cyber/anonimizzazione-prove-scolastiche/actions/workflows/ci.yml)

Programma Python che gira **solo sul computer**, senza rete. Prende le prove di una classe
(`.txt`, `.docx`, `.odt`, PDF con testo, PDF scansionati, immagini `.png/.jpg/.tif/.webp/.bmp` con OCR locale),
le **anonimizza**, le fa **rivedere al docente**, prepara **un unico file per l'agente IA**
(con segnalazioni e feedback, **mai il voto**) e infine **trascrive la risposta dell'IA in una
tabella Excel** con codice → studente e colonne vuote per il voto del docente.

Versione attuale: **0.46.0** (vedi `CHANGELOG.md`). Per iniziare in fretta: **`GUIDA_RAPIDA.md`**.

## Indice

- [Avvio facile con la finestra grafica (consigliato)](#avvio-facile-con-la-finestra-grafica-consigliato)
- [Adattare la valutazione: com'è fatto il file per l'IA](#adattare-la-valutazione-comè-fatto-il-file-per-lia)
- [Requisiti](#requisiti)
- [Demo pronta](#demo-pronta)
- [Uso da terminale (stesse funzioni della GUI)](#uso-da-terminale-stesse-funzioni-della-gui)
- [Sicurezza, privacy e scelte tecniche](#sicurezza-privacy-e-scelte-tecniche)
- [Struttura del progetto](#struttura-del-progetto)
- [Test automatici](#test-automatici)
- [Limiti](#limiti)
- [Passi successivi possibili](#passi-successivi-possibili)

## Avvio facile con la finestra grafica (consigliato)

Doppio clic su **`avvia_gui.bat`** nella cartella principale: si apre la finestra
"Prove anonimizzate", già impostata sulla cartella `demo/` per una prova immediata.
Il `.bat` è l'unico file nella cartella principale: codice, guide, demo, profili e test
stanno nella sottocartella **`programma/`** accanto a lui (gli altri `.bat` sono lì).

- **Percorsi**: in cima **Profilo di valutazione** (menu a tendina, **Carica**, **Nuovo…**):
  un clic collega consegna, griglia e istruzioni di un profilo. Sotto: prove, `classe.txt`,
  cartella di uscita, consegna, griglia, **istruzioni per l'IA** (opzionale), termini extra —
  con "Sfoglia…", pulsanti "Modifica…" (editor integrato con ricerca e conteggio parole),
  anche per `classe.txt` e per i termini extra, e "Ripristina demo". Con il tasto
  destro su un campo percorso puoi **copiare il percorso** o aprire la sua cartella.
  Accanto a `classe.txt` il pulsante **Importa…** legge un elenco studenti da CSV o Excel
  (colonne "nome" e "cognome" riconosciute per intestazione, in qualunque ordine; senza
  intestazione valgono le prime due celle di ogni riga), salta l'intestazione, unisce i
  duplicati e propone una finestra di conferma con numero di nomi, percorso da sovrascrivere,
  anteprima dei primi nomi e pulsante **Anteprima elenco** (elenco completo in sola lettura).
  Se l'elenco non ha intestazione ed è a due colonne, la stessa finestra offre la casella
  **Le colonne sono cognome; nome (inverti l'ordine)**, che aggiorna subito anteprima e nomi
  da salvare.
  L'elenco precedente viene copiato in `backup/` della cartella di uscita; dal menu
  **File → Riporta l'elenco studenti allo stato precedente** si torna indietro (vale per
  l'ultimo import, incolla o salvataggio dall'editor, altrimenti per il backup più recente).
  Anche salvando
  `classe.txt` con **Modifica…** (editor integrato) la versione precedente viene copiata in
  `backup/` prima di sovrascrivere. Con **Incolla…**
  (accanto ai campi, sotto "Importa…", o dal menu **File → Incolla elenco studenti dagli
  appunti…**) lo stesso import parte dal testo copiato negli appunti (CSV/TSV o una riga per
  studente, es. dal registro elettronico); dal menu **File → Ripristina elenco studenti da
  backup…** si sceglie uno dei backup in `backup/` con data, dimensione e anteprima, e con
  **Confronta con l'attuale** si apre il Diff affiancato tra il backup scelto e l'elenco
  attuale (come per tabella e mappa).
  Scegliendo la cartella prove la barra di stato dice subito **quanti file supportati** contiene
  (`.txt`, `.docx`, `.odt`, `.pdf`, immagini) o perché non ne trova.
  I percorsi scelti (e il profilo selezionato) vengono **ricordati** (`impostazioni_gui.json`),
  insieme all'ultima cartella prove e di uscita usata con ciascun profilo
  (`profilo_percorsi`): ricaricando un profilo tornano i suoi percorsi, se esistono ancora;
  nella stessa cartella si può aggiungere `"larghezza_compatto": 1000` per cambiare la soglia
  (in pixel, predefinita 900) sotto la quale la finestra usa il layout compatto. Anche lo
  **zoom dell'interfaccia** (predefinito 100, intervallo 80–140) viene salvato lì
  (`zoom_interfaccia`).
- **1 - Anonimizza e rivedi**: elenco delle prove con codice casuale, studente, file, stato
  e **colonna con il voto del docente** (dalla tabella, se già compilato);
  filtro di ricerca (**Ctrl+F** per raggiungerlo, **Esc** per svuotarlo) con conteggio
  ("3 di 25 prove") e righe alternate; **clic sugli indicatori Pronte / Da controllare /
  Escluse** filtra l'elenco per stato (secondo clic: filtro tolto); **clic sulle intestazioni
  ordina** (Codice, Studente, File, Stato; secondo clic: ordine inverso, freccia ▲▼); **doppio
  clic** (o **Invio**) apre il testo anonimizzato in un editor integrato (Ctrl+S per salvare, Ctrl+F per
  cercare con evidenziazione e contatore, **Ctrl+Z** annulla e **Ctrl+Y** ripete, **trova e
  sostituisci** con "Sostituisci"/"Sostituisci tutti" annullabili, **Ctrl+più/meno o Ctrl+rotella**
  per lo zoom del testo, riga corrente evidenziata, **numeri di riga** (con capo automatico
  disattivato), conteggio
  parole/caratteri e posizione del cursore "Riga X, colonna Y"; segnala con `*` se si
  chiude senza salvare; se il file viene modificato da un altro programma dopo l'apertura,
  il salvataggio chiede conferma, con risposta predefinita no, prima di sovrascriverlo).
  Se riapri lo stesso file (anche con doppio clic ravvicinato), torna la finestra già aperta
  invece di crearne una seconda; la barra in basso con conteggio e pulsanti Salva/Chiudi
  resta visibile anche ridimensionando la finestra. I pulsanti
  **Modifica testo**, **Escludi dal lotto / Reincludi** (esclusione reversibile, file `.escluso`)
  e **Studente…** per correggere l'abbinamento del codice selezionato (le righe `DA_ABBINARE`
  sono evidenziate e contate nel riquadro "da abbinare").
  Dallo strumento **Cerca nelle prove** si apre una finestra che cerca un testo in tutti i
  file di `revisione/` (le prove escluse restano fuori) mostrando codice, occorrenze e prima
  riga trovata, e lo **sostituisce in blocco**: prima di sostituire i testi attuali vengono
  copiati in `backup/` (`revisione_*.txt.bak`), `testo_originale.txt` non viene toccato e la
  conferma di revisione si azzera (il file per l'IA va rigenerato). Se il termine cambia, il
  pulsante di sostituzione si disattiva finché non si preme **Cerca** (la sostituzione
  ricalcola comunque i risultati per il termine attuale); cercare e sostituire lo stesso
  testo viene rifiutato con un messaggio.
  Con **Scansiona privacy** (menu File → "Scansiona i testi in revisione…") una finestra
  controlla tutte le prove attive e mostra, con codice e numero di riga, i **nomi di
  `classe.txt`**, i **dati personali** (email, telefoni, codici fiscali) e i **termini
  extra** ancora presenti; doppio clic (o pulsante) apre il testo nell'editor. Le prove
  escluse e `testo_originale.txt` non vengono esaminati e nulla viene modificato.
- **2 - Crea il file da dare all'agente IA**: si abilita solo dopo aver spuntato
  "Ho letto e corretto i testi in revisione/" (la conferma si azzera quando rilanci il
  punto 1 o cambi cartella prove/uscita); se consegna o griglia mancano (o il file non
  esiste) chiede conferma, perché il feedback sarebbe generico; crea
  `DA_CONDIVIDERE_con_agente.md`
  con "Apri file per l'IA", "Copia per la chat" (negli appunti) e **Anteprima** (finestra in
  sola lettura per controllarlo prima dell'invio, con barra in basso sempre visibile per
  conteggio e pulsanti Copia testo/**Ricarica**/Chiudi). Accanto c'è la casella
  **"Chiedi all'IA anche una proposta di voto"** (attiva di default, non vincolante).
  Sotto i pulsanti una riga dice se il file per l'IA esiste e se **include o no la proposta
  di voto**; cambiando la casella dopo aver creato il file, il programma ricorda di
  rigenerarlo (l'etichetta diventa arancione con "da rigenerare") e **"Apri file per l'IA" /
  "Copia per la chat" bloccano un file non aggiornato**. La richiesta è esplicita ("la
  tabella DEVE avere 8 colonne") e include una riga di esempio.
  **"Apri file per l'IA" e "Copia per la chat" eseguono anche un controllo di fuga**: se nel
  file compaiono nomi della classe (da `classe.txt`) chiedono conferma prima di procedere.
  Dal menu **File → Verifica file per l'IA…** gli stessi controlli (nomi, email, telefoni,
  codici fiscali residui) si eseguono su richiesta e si leggono in un rapporto.
- **3 - Risposta dell'agente IA e tabella finale**: all'avvio la GUI ricarica l'ultima risposta
  da `risposta_agente.txt` se presente; incolla la risposta (o "Carica risposta
  da file…"), premi "Crea la tabella finale", poi "Apri tabella (Excel)" o **"Anteprima
  tabella"** (finestra strutturata: filtro di ricerca, righe con codice, studente, voti,
  decisione e stato di compilazione, dettaglio per studente e pulsante **Ricarica**).
  **"Salva risposta"** conserva il testo in `risposta_agente.txt` senza creare la tabella;
  una risposta oltre 2 MB viene rifiutata al salvataggio e segnalata come troncata al
  caricamento. Vengono creati un
  `.csv` e un **`.xlsx` leggibile** (testo a capo automatico, colonne larghe, prima riga
  bloccata, filtro); "Apri tabella (Excel)" apre l'`.xlsx`. Se rifai il punto 3 (per esempio
  con una nuova risposta dell'IA), la tabella precedente viene **salvata in `backup/`** con
  data e ora e i valori già inseriti dal docente (`voto_docente`, `decisione_docente`,
  `note_docente`) vengono **conservati** per codice, insieme a un eventuale `feedback_finale`
  modificato a mano (se diverso da `feedback_proposto`). Dal menu **File → Ripristina tabella
  da backup…** si apre l'elenco dei backup (tabella e mappa) con data, dimensione e anteprima:
  il ripristino (doppio clic o pulsante) controlla che il file sia davvero nella cartella
  `backup/` del lotto, salva prima la tabella attuale e ripristina CSV e `.xlsx` abbinato
  (se il backup non contiene l'Excel, quello attuale viene rimosso per evitare
  disallineamenti). Il pulsante **Confronta con l'attuale** apre il Diff affiancato tra il
  backup scelto e la tabella corrente, per decidere prima di ripristinare.
  Se compili il file **`.xlsx`** con Excel (voti, decisioni, note, `feedback_finale`),
  **Importa da Excel** (pulsante al punto 3 o menu File) riporta quei valori nella tabella
  CSV letta dal programma; una cella vuota in Excel non cancella un valore già presente, i
  numeri scritti da Excel (`6.5`) tornano in formato italiano (`6,5`), i codici sconosciuti
  vengono segnalati e prima di scrivere la tabella CSV viene salvata in `backup/`. Quando
  l'Excel è stato salvato dopo il CSV, la card 3 lo ricorda con un avviso. La scorciatoia
  **Ctrl+Shift+I** esegue lo stesso import; dal menu **File → Annulla ultima importazione da
  Excel** si torna allo stato precedente (l'Excel compilato non viene toccato).
  La tabella riporta,
  oltre alle segnalazioni, `voto_proposto_ia` e `motivazione_voto` dell'IA e le tre colonne
  vuote del docente: `voto_docente`, `decisione_docente`, `note_docente`. Il pulsante
  **Crea schede feedback** genera per ogni studente una scheda `.txt` e una **scheda HTML
  stampabile** (dal `feedback_finale`, più il voto se compilato) nella cartella
  `NON_CONDIVIDERE_schede_feedback/`, insieme a un **`indice.html`** con i collegamenti; le
  schede rimaste da studenti non più presenti in tabella vengono rimosse (testo e HTML
  generati dal programma, senza toccare altri file). Se il file per
  l'IA chiedeva la proposta di voto e la risposta non la contiene, la GUI mostra un avviso
  e prepara `richiesta_voto.txt` (istruzioni + file per l'IA) da copiare negli appunti con
  un clic per chiedere di nuovo le due colonne. Dal menu **File → Esporta registro voti…**
  salvi un registro compatto (CSV, XLSX e HTML) delle sole righe compilate dal docente, ordinato per
  studente: con i nomi oppure anonimo (soli codici). I registri restano in locale e vengono
  rimossi da "Svuota lotto".
- **Grafica rinnovata**: tema **"Ardesia e cobalto"**, con fondo alabastro-ardesia fresco,
  superfici bianche, **testata blu notte** con marchio geometrico arrotondato cobalto "PA"
  (con punto-accento corallo), pillola versione e sottotitolo; subito sotto una **striscia
  gradiente** cobalto → indaco → corallo e la **barra di avanzamento chiara rialzata**
  (Percorsi · 1 Anonimizza · 2 File per l'IA · 3 Tabella) che mostra con ✓ quali file
  esistono e porta alla sezione scelta.
  Le card hanno bordo netto, filo di accento in alto (cobalto per i passi 1–3, corallo per
  Percorsi), fascia intestazione tinteggiata con badge numerato su Canvas (o rombo per
  Percorsi) e ombra leggera; i pulsanti secondari e le pillole in testata rispondono al
  passaggio del mouse; la barra di scorrimento orizzontale è coordinata con quella verticale;
  l'elenco prove ha righe più alte e intestazioni più nette, colori
  di stato (verde "pronta", grigio "esclusa", ambra "da controllare") e tre indicatori
  di riepilogo (Pronte, Da controllare, Escluse) aggiornati con filtro e ordinamento.
  La barra di stato è blu notte con filo sinistro cobalto e pillola "Solo locale", riporta
  l'esito di ogni operazione e ospita **barra di avanzamento e pulsante Annulla** durante i
  lavori (i pulsanti secondari sono disattivati finché l'operazione non finisce). I report
  HTML (`rapporto_revisione.html`, `rapporto_statistiche.html`, schede di feedback e
  registro voti) e l'intestazione Excel condividono la stessa paletta unificata. In alto due
  indicatori cliccabili mostrano se OCR immagini e PDF sono disponibili e aprono una guida
  con lo stato e i comandi di installazione; il pulsante **?** e **F1** aprono la guida
  rapida; la sezione 3 mostra un riepilogo dell'ultima tabella creata. Editor, anteprime e
  finestra **Diff** condividono la stessa testata con etichetta "Modifica"/"Sola lettura"/
  "Solo locale"; gli strumenti del punto 1 (Apri revisione/rapporto, Esporta HTML,
  Sostituzioni, Cifra/Decifra mappa, Diff, Cerca nelle prove, Scansiona privacy) sono in una
  griglia ordinata di 9 pulsanti (3×3). Gli
  avvisi importanti compaiono in una finestrella (es. impostazioni non più valide, prove
  senza testo, proposta di voto mancante, codici sconosciuti nella risposta).
- **Diff affiancato**: il pulsante **Diff** apre una finestra con testo originale e testo
  anonimizzato uno accanto all'altro, evidenziazione dei blocchi modificati e riepilogo;
  lettura protetta con limite di 20 MB e messaggio chiaro se i testi sono troppo grandi.
- **Cifratura della mappa**: dai pulsanti **Cifra mappa** / **Decifra mappa** puoi
  proteggere `NON_CONDIVIDERE_mappa_identita.csv` con una password (Fernet + PBKDF2-SHA256,
  600.000 iterazioni; i file creati dalle versioni precedenti con 100.000 iterazioni restano
  decifrabili). Serve la libreria opzionale `cryptography`; se manca il programma spiega
  come installarla. Dopo la cifratura la mappa in chiaro viene rimossa; se esiste già una
  mappa in chiaro al momento della decifratura viene salvata in `backup/` prima di
  ripristinarla.
- Il pulsante **Svuota lotto…** azzera solo cartelle create dal programma (con conferma).
- Il `.bat` aggiunge automaticamente Tesseract al PATH se è in `C:\Program Files\Tesseract-OCR`
  (e Poppler se presente in `C:\tools\poppler` o simili); anche avviando senza `.bat` il
  programma cerca Tesseract/Poppler nei percorsi comuni di Windows.
- La finestra si adatta allo schermo e il contenuto è **scorrevole** (barra a destra o rotella
  del mouse): se lo schermo è piccolo o il zoom di Windows è alto, le sezioni in basso non
  vengono tagliate ma si raggiungono scorrendo.
- Barra dei menu **File** (Aggiorna elenco con **F5**, apri cartelle uscita/revisione/feedback/
  backup/profili, **Ripristina da backup…**, **Importa modifiche da Excel…** (Ctrl+Shift+I),
  **Annulla ultima importazione da Excel**, **Riporta l'elenco studenti allo stato precedente**,
  **Ripristina elenco studenti da backup…**, **Incolla elenco studenti dagli appunti…**,
  **Cerca e
  sostituisci nelle prove…**, **Controllo del lotto…**, **Esporta registro voti…**, **Statistiche
  del lotto…**, **Verifica file per l'IA…**, svuota lotto, esci) e **Guida** (Come si usa, **Guida rapida (file)**,
  **Diagnostica**, Informazioni con versione e link al repository). Con **F5** la barra di
  stato riporta anche righe con voto del docente, decisioni, note, feedback, voti non
  numerici e righe incomplete (decisione senza voto o voto senza decisione).
- **Controllo del lotto** (menu File o **Ctrl+Shift+K**): finestra con i controlli prima di
  condividere il file per l'IA o chiudere il lotto (testi mancanti, codici da abbinare, file
  per l'IA assente o non allineato alla casella voto, nomi o dati personali residui, **elenco
  studenti** con numero di nomi, data dell'ultima modifica e backup in `backup/`, righe
  senza esito o incomplete, Excel più recente del CSV, mappa in chiaro o cifrata), con esito,
  situazione e "cosa fare". Doppio clic (o **Invio**) su una riga la apre, e il cursore
  diventa una mano sulle righe con un'azione: **Elenco studenti** apre l'editor dell'elenco
  (o, se l'elenco manca o è vuoto, la finestra "Ripristina elenco studenti da backup" se ci
  sono backup, altrimenti l'import da CSV/Excel), **Testi in revisione** apre la cartella
  `revisione/`, **Nomi e dati nei testi** apre "Scansiona privacy", **File per l'IA** apre
  l'anteprima del file per l'IA, **Dati nel file per l'IA** apre "Verifica file per l'IA…",
  **Tabella voti** apre l'anteprima della tabella, **Mappa dei nomi** apre la cartella della
  mappa (o `backup/` se la mappa manca), **Abbinamenti** seleziona la prima prova
  `DA_ABBINARE`. Un doppio clic sull'area vuota della tabella non fa nulla. Sopra la tabella:
  campo **Cerca nei controlli** (testo, senza badare a maiuscole e accenti; **Esc** pulisce),
  casella **Solo problemi e attenzioni** e conteggio "mostrati X di Y controlli"; cliccando
  l'intestazione **Esito** i problemi vanno in cima (secondo clic: ordine originale).
- **Tastiera e schermi piccoli**: gli indicatori OCR/PDF, la barra di avanzamento e gli
  indicatori Pronte/Da controllare/Escluse si raggiungono con **Tab** e si attivano con
  **Invio/Spazio** (anello di focus visibile). Sotto i 900 px di larghezza la finestra usa un
  layout compatto: testata ridotta, sottotitoli delle card nascosti, barra di stato breve e
  scorrimento orizzontale dell'elenco prove.
- **Statistiche del lotto**: finestra con riepilogo numerico (prove in mappa, file per l'IA,
  tabella, medie dei voti e delle proposte IA, conferme/modifiche) e grafici a barre
  disegnati su Canvas per lo stato delle prove, gli studenti da abbinare e la distribuzione
  dei voti del docente; pulsante **Aggiorna** per rileggere i file e **Esporta HTML** per un
  rapporto stampabile (`rapporto_statistiche.html`, solo conteggi, senza nomi).
- **Zoom del testo** in editor e anteprime: **Ctrl+più / Ctrl+meno**, **Ctrl+rotella** del
  mouse e **Ctrl+0** per ripristinare la dimensione. Il **capo automatico** si può
  disattivare dalla barra di ricerca (compare la barra orizzontale per le righe lunghe).
- **Zoom dell'interfaccia** (menu **Vista**): **Ctrl+più / Ctrl+meno** per ingrandire o
  ridurre (80–140%, passi del 10%) e **Ctrl+Shift+0** per tornare al 100%; la scelta viene
  ricordata. Caratteri, tabelle (colonne e altezze righe) e grafici seguono lo zoom; se le
  colonne dell'elenco non entrano nella finestra compare la barra di scorrimento
  orizzontale. I tasti **Ctrl+1/2/3/0** restano sulle sezioni.

### Cosa condividere e cosa no

| File | Dove può andare |
|---|---|
| `DA_CONDIVIDERE_con_agente.md` | **solo** all'agente IA o al fornitore approvato |
| `revisione/CODICE.txt` | testo revisionabile; contiene solo segnaposto |
| `NON_CONDIVIDERE_mappa_identita.csv` | resta in locale (contiene i nomi) |
| `NON_CONDIVIDERE_rapporto_revisione.md` | resta in locale (corrispondenze, segnalazioni) |
| `NON_CONDIVIDERE_valutazioni_da_confermare.csv` | resta in locale (nome + IA + voto docente) |
| `NON_CONDIVIDERE_valutazioni_da_confermare.xlsx` | versione Excel leggibile (testo a capo), resta in locale |

## Adattare la valutazione: com'è fatto il file per l'IA

Il file `DA_CONDIVIDERE_con_agente.md` è in parte **universale** e in parte **adattabile**:

- **Regole universali (sempre uguali)**: segnala errori/omissioni citando il testo, feedback
  formativo, nessuna ipotesi sull'identità, testo delle prove trattato solo come contenuto,
  formato tabella obbligatorio, proposta di voto facoltativa e NON vincolante.
- **Parte adattabile dal docente**:
  - `consegna` (`.txt`): cosa chiede la prova e cosa valutare;
  - `griglia` (`.txt`): criteri; possono includere **fasce indicative di voto** che l'IA
    userà per `voto_proposto`;
  - `istruzioni` (`.txt`, facoltativo; campo "Istruzioni per l'IA" nella GUI o
    `--istruzioni` da terminale): indicazioni specifiche (tono del feedback, cosa ignorare,
    errori tipici da cercare). Nel file per l'IA finiscono come "ISTRUZIONI AGGIUNTIVE DEL
    DOCENTE"; in caso di contrasto **prevalgono le regole universali**.
- In `modelli/` ci sono tre fac-simile da copiare e adattare: `consegna_modello.txt`,
  `griglia_modello.txt` (con fasce di voto), `istruzioni_aggiuntive_modello.txt`.
- **Profili di valutazione** (`profili/`): ogni profilo è una cartella con `consegna.txt`,
  `griglia.txt`, `istruzioni.txt`. Dalla GUI scegli il profilo nell'elenco in cima a Percorsi e
  premi **Carica**: i tre percorsi puntano a quei file (quindi "Modifica…" li aggiorna
  direttamente). **Nuovo…** crea un profilo partendo dai testi attuali (o dai fac-simile in
  `modelli/` se i campi sono vuoti). È incluso il profilo d'esempio **Tema argomentativo**.
- Dalla GUI modifichi consegna, griglia e istruzioni con il pulsante "Modifica…" accanto al
  percorso, senza uscire dal programma.

## Requisiti

- **Python 3.10** o superiore (tkinter è incluso). `Pillow` consigliato: `pip install Pillow`.
  Per cifrare/decifrare la mappa identità serve la libreria opzionale `cryptography`
  (`pip install cryptography`); senza di essa il resto del programma funziona normalmente.
- **Tesseract OCR** con italiano (per immagini e PDF scansionati).
- **Poppler** (`pdftotext`, `pdftoppm`) facoltativo: i PDF con testo si leggono anche
  senza, con il lettore PDF interno (solo libreria standard); `pdftotext` migliora
  l'estrazione e `pdftoppm` serve per l'OCR dei PDF scansionati.
  - Linux: `sudo apt install tesseract-ocr tesseract-ocr-ita poppler-utils`
  - macOS: `brew install tesseract tesseract-lang poppler`
  - Windows: installer Tesseract (UB Mannheim) e Poppler for Windows; `avvia_gui.bat` li
    cerca nelle posizioni più comuni, altrimenti aggiungili al PATH.

Senza Tesseract funzionano comunque i `.txt`, i `.docx`, gli `.odt` e i PDF con testo;
senza Poppler i PDF scansionati vengono segnalati come errore nel rapporto **senza
bloccare il lotto**.

## Demo pronta

Nella cartella `demo/` ci sono due studenti sintetici — `prova_1.png` (foto, letta con OCR)
e `prova_2.txt` (testo) — più `classe.txt`, `consegna.txt`, `griglia.txt` e
`risposta_agente.txt` (risposta di esempio di un agente IA). L'uscita non è conservata nel
repository: si crea in `demo/uscita/` al primo passo. Per rifare la demo: cancella
`demo/uscita` (o usa "Svuota lotto…") e ripeti i tre passi.

Nella cartella `esempio/` c'è invece la stessa prova sintetica in tre formati
(`.txt`, PDF con testo, PDF scansionato) con `consegna.txt`, `griglia.txt` e
`elenco_locale.txt` per il vecchio flusso a file singolo; la foto PNG è la stessa immagine
di `demo/prove/prova_1.png` (una sola copia nel progetto). Anche qui le uscite non sono
conservate nel repository e si rigenerano con:

```bash
python anonimizza.py esempio/prova_sintetica.txt --elenco esempio/elenco_locale.txt \
    --consegna esempio/consegna.txt --griglia esempio/griglia.txt --uscita esempio/uscita
```

## Uso da terminale (stesse funzioni della GUI)

```bash
# 1) Anonimizza il lotto di prove in una cartella
python lotto.py prove --classe classe.txt --uscita uscita-classe

# 2) Dopo aver letto e corretto i testi in uscita-classe/revisione/ (per escludere una prova:
#    cancella il file oppure rinominalo in CODICE.txt.escluso), crea il file per l'agente
python lotto.py prove --classe classe.txt --uscita uscita-classe \
    --consegna consegna.txt --griglia griglia.txt --conferma-revisione

#    aggiungi --proponi-voto per chiedere all'IA anche una proposta di voto non vincolante
#    aggiungi --istruzioni istruzioni_ia.txt per istruzioni aggiuntive del docente (facoltativo)

# 3) Salva la risposta dell'agente in un file di testo e trascodificala nella tabella docente
python trascodifica.py risposta_agente.txt --lotto uscita-classe
#    aggiungi --esporta-feedback per creare anche le schede .txt/.html per studente
#    aggiungi --esporta-registro nomi|anonimo per esportare anche il registro voti (CSV, XLSX, HTML)

# 0) Importa l'elenco studenti da CSV o Excel in classe.txt (la versione precedente va in
#    uscita-classe/backup/); accetta anche --classe elenco.csv oppure --classe elenco.xlsx
python lotto.py --importa-elenco elenco.xlsx --classe classe.txt --uscita uscita-classe
```

Vale sempre la regola del prototipo: in fase di conferma il programma **non genera né
rigenera nulla**, invia solo ciò che il docente ha lasciato in `revisione/`; senza
`--conferma-revisione` il file per l'agente non viene creato.

`classe.txt`: un nome e cognome per riga (righe vuote e commenti `#` ignorati); in alternativa
si può indicare un `.csv` o un `.xlsx` con le colonne "nome" e "cognome" (riconosciute per
intestazione, in qualunque ordine; senza intestazione valgono le prime due celle di ogni
riga). I nomi interi
e le singole parti (almeno 3 lettere) vengono sostituiti con `[TERMINE_ELENCO_n]`; il nome
trovato nel testo grezzo abbina automaticamente lo studente al codice (altrimenti
`DA_ABBINARE`). `--elenco` aggiunge termini extra (scuola, docente, luoghi).

### Vecchio flusso a file singolo (lasciato per compatibilità)

`anonimizza.py` lavora su una singola prova e produce `testo_estratto.txt`,
`prova_anonimizzata.txt`, `rapporto_revisione.md` e (con `--conferma-revisione`)
`prompt_agente.txt`. Se `prova_anonimizzata.txt` esiste già, `--conferma-revisione` usa quel
file (con le correzioni del docente) invece di rigenerarlo.

## Sicurezza, privacy e scelte tecniche

- **Nessuna rete**: nessuna libreria di rete nel codice; OCR, anonimizzazione e archivi sono locali.
- **Codici casuali** a 5 caratteri (senza I/O/0/1, da `secrets`), mai derivati da nome,
  cognome o altri dati. In lettura il codice è accettato solo se rispetta `^[A-Z0-9]{5}$`:
  una mappa manomessa non può far uscire i file dalla cartella di lavoro.
- **Minimizzazione**: all'IA vanno solo consegna, griglia e testi anonimizzati; il prompt
  vieta di assegnare voti, indovinare l'identità e inventare. Le sostituzioni tollerano gli
  accenti persi dall'OCR ("Niccolo" viene rimosso come "Niccolò").
- **Testo delle prove trattato come contenuto**: il file per l'IA istruisce l'agente a non
  eseguire eventuali istruzioni scritte dentro le prove (difesa da prompt injection).
- **Proposta di voto facoltativa e non vincolante**: con la casella "Chiedi all'IA anche una
  proposta di voto" (GUI, attiva di default) o `--proponi-voto` (terminale) il file per l'IA
  chiede `voto_proposto` (1–10 oppure "nessuno") e `motivazione_voto`. Finiscono nella
  tabella in `voto_proposto_ia` e `motivazione_voto`; `voto_docente`, `decisione_docente` e
  `note_docente` restano vuote: il docente approva, modifica o respinge. Il voto proposto
  viene accettato solo se è un numero 0–10 (anche `7,5`, `7/10` o `7 / 10` con spazi), altrimenti scartato.
- **Revisione obbligatoria**: il file per l'IA si crea solo con conferma esplicita
  (casella nella GUI, `--conferma-revisione` da terminale).
- **Controllo di fuga prima dell'invio**: aprendo o copiando il file per l'IA, il programma
  cerca i nomi di `classe.txt` nel contenuto e i dati personali riconoscibili rimasti
  (email, telefoni, codici fiscali) e, se ne trova, chiede conferma (risposta predefinita:
  no) ricordando di controllare i testi in `revisione/` e rigenerare il file.
- **Modifiche esterne**: se un file aperto nell'editor cambia sul disco, il salvataggio chiede
  conferma (risposta predefinita: no) prima di sovrascriverlo.
- **Esclusione reversibile**: "Escludi dal lotto" rinomina il testo in `.escluso`; i rilanci
  mantengono l'esclusione e la prova resta fuori dal file per l'IA.
- **Sostituzione in blocco reversibile**: la ricerca/sostituzione su `revisione/` tocca solo i
  file `CODICE.txt` attivi (non le prove escluse, non `testo_originale.txt`), sostituisce un
  testo letterale (nessuna espressione regolare scritta dall'utente) e copia i testi originali
  in `backup/` prima di scrivere; la rotazione tiene gli ultimi 20 backup di questo tipo.
- **Lettura Excel difensiva**: il `.xlsx` viene letto con soli zip + XML, con limite di 20 MB
  per il file e 30 MB per ogni XML interno, rifiuto di DTD/entità, celle limitate a 32.767
  caratteri; durante l'importazione i valori vengono ripuliti dai caratteri di controllo,
  neutralizzati per Excel come il resto della tabella e il file Excel non viene mai
  sovrascritto dal programma.
- **Protezione da formule Excel (CSV injection)**: la risposta dell'IA è testo esterno; tutte
  le celle vengono neutralizzate (`=`, `+`, `-`, `@` preceduti da `'`, anche dopo spazi
  iniziali), i caratteri di controllo, invisibili e bidirezionali rimossi e le celle troppo
  lunghe troncate prima di scrivere la tabella. Anche il file `.xlsx` elimina caratteri di
  controllo, bidirezionali, BOM e surrogati non validi per XML. Il nome del foglio Excel
  viene ripulito e limitato a 31 caratteri.
- **Apertura sicura**: il programma apre solo cartelle e file di tipo noto (`.md`, `.txt`,
  `.csv`, `.xlsx`, `.html`, `.pdf`); eseguibili e formati sconosciuti vengono bloccati con
  un messaggio.
- **Cifratura opzionale della mappa**: `NON_CONDIVIDERE_mappa_identita.csv` può essere
  cifrata con password (Fernet + PBKDF2-HMAC-SHA256 a 600.000 iterazioni; decifratura
  compatibile con i file a 100.000 iterazioni delle versioni precedenti). Password vuota
  rifiutata, messaggio chiaro se `cryptography` manca, backup della mappa in chiaro
  preesistente prima di ripristinarla e rimozione del file `.enc` dopo la decifratura.
- **Scritture atomiche** di tutti i file prodotti (nessun file troncato se il programma
  viene chiuso a metà); CSV in UTF-8 con BOM, separati da `;`, pronti per Excel. In lettura i
  CSV tollerano BOM e file salvati in ANSI (es. modificati con il Blocco note).
- **Azzeramento sicuro**: "Svuota lotto…" agisce solo su cartelle riconosciute come lotto
  (marcatore `.lotto-docente` o soli file previsti, incluso `rapporto_revisione.html` e
  `NON_CONDIVIDERE_mappa_identita.csv.enc`), rimuove anche la mappa cifrata, le schede
  feedback e non tocca altre cartelle; eventuali collegamenti simbolici non vengono seguiti.
- **Temporanei**: le pagine OCR create in locale stanno in una cartella temporanea e vengono
  eliminate al termine; gli originali non vengono modificati né copiati nell'uscita.
- **OCR robusto**: output di Tesseract e Poppler decodificato in UTF-8 esplicito (accenti
  corretti anche su Windows), pagine di PDF scansionati OCR-izzate in parallelo (fino a 4),
  lingua e disponibilità degli strumenti calcolate una sola volta.
- **Limiti difensivi**: la risposta dell'IA e i file di risposta letti dalla GUI vengono
  letti al massimo per 2 MB (oltre: troncati) senza caricare file enormi in memoria; ogni
  comando esterno (Tesseract/Poppler) ha un timeout di 300 secondi e `stdin` chiuso;
  i `.txt`, i CSV, il PDF letto dal lettore interno e il testo estratto dai PDF oltre 20 MB
  vengono rifiutati con un messaggio
  chiaro; gli XML interni di `.docx`/`.odt` oltre 20 MB vengono rifiutati e la lettura XML è
  limitata anche se l'intestazione zip dichiara una dimensione falsa; gli XML con DTD o
  entità vengono rifiutati; le immagini oltre 80 megapixel o non leggibili producono un
  errore chiaro; i file di configurazione (classe, elenchi, consegna, griglia, istruzioni)
  oltre 5 MB vengono rifiutati; editor e anteprima rifiutano testi oltre 20 MB e l'editor non
  sovrascrive un file se la lettura iniziale non è riuscita; i PDF oltre 100 pagine vengono
  rifiutati con un messaggio chiaro (se `pdfinfo` è disponibile il controllo avviene prima di
  renderizzare le pagine; Poppler renderizza al massimo 101 pagine); i nomi
  duplicati in `classe.txt` (anche per maiuscole/minuscole e spazi) vengono rimossi e gli
  elenchi importati da CSV/Excel usano gli stessi limiti (5 MB per il testo, difese del
  lettore `.xlsx`). Il
  controllo DTD/entità XML copre tutto il documento (non solo i primi 64 KB); i nomi file
  delle schede feedback usano un codice sanificato; il nome del foglio Excel è escapato anche
  per le virgolette; le impostazioni salvate controllano il tipo dei valori e vengono lette
  con il limite di 5 MB. Il file per l'IA non può superare 40 MB complessivi (molte prove
  troppo grandi vengono rifiutate con un messaggio chiaro); i profili nuovi leggono i file
  con il limite di 5 MB; la cartella di uscita non può stare dentro la cartella delle prove
  (controllo anche al punto 3); un percorso salvato non valido non blocca l'avvio e una
  cartella profili non leggibile restituisce un elenco vuoto.
  I caratteri bidirezionali sono rimossi da celle, Excel e schede. I file di testo sono letti
  anche se salvati in ANSI/cp1252; il nome del profilo è limitato a 60 caratteri, i nomi
  delle schede feedback a 80. Le righe CSV malformate (colonne in più o in meno) vengono
  normalizzate senza chiavi o valori `None`; un profilo non viene lasciato a metà se una
  scrittura fallisce; le schede feedback di studenti non più in tabella vengono rimosse.
  I backup ruotano separatamente per tipo (mappa, tabelle, testi di revisione ed elenco studenti, ultimi 20 ciascuno, senza toccare
  altri file); il ripristino della tabella accetta solo file col prefisso previsto dentro
  `backup/`, non segue collegamenti simbolici e salva la tabella corrente prima di
  sovrascriverla; il file `revisione/testo_originale.txt` accoda le nuove estrazioni a quelle
  precedenti senza sovrascrivere un file illeggibile o troppo grande; il limite del file per
  l'IA è calcolato sul testo realmente codificato in UTF-8; `leggi_righe_csv` ignora le
  colonne in eccesso; gli output OCR oltre 20 MB vengono rifiutati. Su Windows i comandi
  esterni non aprono finestre console (`CREATE_NO_WINDOW`). I backup della mappa e delle
  tabelle usano nomi univoci anche nello stesso istante; l'azzeramento del lotto continua
  anche se un singolo file non è rimovibile; una cella CSV molto lunga (ma entro il limite
  del file) viene letta correttamente.
- **Scritture atomiche con `fsync`**: i file vengono scritti in un temporaneo nella stessa
  cartella, sincronizzati su disco e poi sostituiti, per ridurre il rischio di file troncati.
- **Prestazioni**: i termini dell'elenco sono sostituiti con un'unica espressione regolare
  compilata una sola volta per lotto e riusata su tutte le prove (una scansione invece di una
  per termine), i termini più lunghi prima ("Mario Rossi" prima di "Mario"); CSV e XLSX
  della tabella vengono calcolati da un'unica passata; il filtro dell'elenco e la ricerca
  nell'editor sono ritardati
  (debounce 150 ms) per non ricostruire la tabella o ri-scansionare il testo a ogni tasto
  premuto e la mappa locale
  viene riletta solo se il file cambia; l'estrazione (OCR/PDF) di più prove procede in
  parallelo (fino a 4 lavoratori) mantenendo l'ordine dei file nel rapporto e le pagine PDF
  vengono ordinate numericamente; lo stato di tutte le prove viene letto con una sola
  `scandir` della cartella `revisione/` e la tabella viene ricostruita con una cancellazione
  in blocco; il controllo dei duplicati in mappa è lineare e confronta senza maiuscole e
  accenti; lo stato della riga selezionata usa la cache dell'elenco (niente controlli
  ripetuti sul disco); F5 ricontrolla anche OCR/PDF installati dopo l'avvio;
  l'intestazione del file per l'IA viene letta solo per i primi 256 KB; la ricerca
  nell'editor evidenzia al massimo 3000 corrispondenze per non bloccare testi enormi; il
  conteggio di parole e caratteri si aggiorna al massimo ogni mezzo secondo mentre si digita;
  la risposta dell'IA viene letta con un byte in più per segnalare il troncamento senza
  caricare il file intero; il gradiente della GUI viene ridisegnato solo quando cambiano
  dimensione o colori; l'hover sullo stepper usa una cache (nessuna lettura dal disco);
  filtro e ordinamento precalcolano una sola volta le chiavi senza accenti; la finestra
  Diff inserisce il testo a blocchi; l'Excel ripulisce ogni cella una sola volta per XML e
  altezza riga; la scansione DTD XML lavora sui byte (meno memoria); la lingua OCR viene
  interrogata solo quando serve (immagini o PDF scansionati) e non per TXT, DOCX, ODT o PDF
  con testo incorporato; i pulsanti secondari della GUI sono individuati una sola volta e
  filtrati se distrutti; gli indicatori OCR/PDF non vengono riconfigurati se lo stato non
  cambia; il bundle non fa una `stat()` ridondante prima di leggere ogni testo revisionato;
  la lettura dei CSV e del testo estratto dai PDF passa dall'helper condiviso
  `leggi_bytes_limitato` (un solo punto per il limite di dimensione) e il riepilogo della
  tabella calcola in un'unica passata medie, distribuzione e confronto con le proposte IA,
  ripristinando ogni cella una sola volta.

## Struttura del progetto

Nella cartella principale c'è solo `avvia_gui.bat`; tutti gli altri file stanno in `programma/`
(gli altri `.bat`, i test e i comandi da terminale si lanciano da lì).

| File | Ruolo |
|---|---|
| `avvia_gui.bat` (cartella principale) | avvio con doppio clic della finestra grafica |
| `crea_archivio.bat` | doppio clic: crea in `archivi/` uno zip datato del progetto (con `avvia_gui.bat` e `programma/`, senza cache né `impostazioni_gui.json`); restano gli ultimi 5 zip più uno per ogni mese più vecchio |
| `avvia_test.bat` | doppio clic: esegue tutte le suite di test e mostra gli strumenti opzionali presenti |
| `verifiche_sviluppo.bat` | doppio clic: strumenti di sviluppo mancanti, installazione guidata, test, `ruff check .` e smoke test della finestra reale |
| `pubblica.bat` | doppio clic: esegue i test, crea la copia zip in `archivi/` e pubblica su GitHub (commit, tag, push); se non ci sono modifiche da salvare salta il commit e crea il tag solo se manca, così ripetere la pubblicazione non fallisce; alla fine mostra versione, tag e percorso dello zip |
| `GUIDA_RAPIDA.md` | foglio di una pagina per il docente (6 passi) |
| `README.md` | guida completa: finestra grafica, uso da terminale, sicurezza, struttura del progetto e test |
| `CHANGELOG.md` | storia delle versioni (formato Keep a Changelog) |
| `schema-tecnico-software-anonimizzazione-prove-ia.md` | documento storico di progetto (dicembre 2026): impianto iniziale del prototipo |
| `gui_lotto.py` | interfaccia grafica principale (tkinter, nessuna dipendenza esterna); riesporta i moduli di supporto qui sotto |
| `gui_tema.py` | palette, font, scaling/zoom, testate coordinate e utilità grafiche condivise tra i moduli GUI |
| `gui_diff.py` | finestra di confronto affiancato (`FinestraDiff`) per testi originali/anonimizzati e backup |
| `gui_statistiche.py` | calcolo statistiche del lotto, esportazione HTML e finestra con grafici a barre (`FinestraStatistiche`) |
| `gui_controllo.py` | controlli pre-condivisione (`dati_controllo`) e finestra navigabile `FinestraControllo` |
| `gui_backup.py` | finestre di gestione backup di tabella/mappa (`FinestraBackup`) ed elenco studenti (`FinestraBackupClasse`) |
| `gui_tabella.py` | vista strutturata della tabella valutazioni (`FinestraTabella`) con filtro e dettaglio |
| `gui_strumenti.py` | ricerca/sostituzione in blocco (`FinestraCercaRevisione`) e scansione privacy (`FinestraScansionePrivacy`) |
| `gui_editor.py` | editor e anteprima testi (`EditorTesto`, `AnteprimaTesto`), conferma import elenco (`_FinestraConfermaImport`) e tooltip |
| `gui_menu.py` | barra dei menu (`File`, `Vista`, `Guida`, incluso il toggle tema scuro) e scorciatoie globali da tastiera |
| `gui_percorsi.py` | costruzione della card Percorsi, menu tasto destro sui percorsi, riepilogo cartella prove e gestione profili |
| `lotto.py` | flusso a lotti: codici, mappa identità, revisione, bundle, esclusione e azzeramento |
| `trascodifica.py` | risposta dell'agente → tabella del docente, con protezione CSV |
| `excel.py` | scrittura del file `.xlsx` leggibile (testo a capo, larghezze, prima riga fissa) e lettura dello stesso formato per riportare in tabella le modifiche fatte in Excel |
| `profili.py` | profili di valutazione (cartelle con consegna/griglia/istruzioni) |
| `anonimizza.py` | regole di rilevamento: pattern strutturati + termini dell'elenco locale |
| `estrai_testo.py` | estrazione locale: TXT, DOCX, ODT, PDF (Poppler o lettore interno), immagini e scansioni (Tesseract) |
| `comuni.py` | nomi file condivisi, scritture atomiche, CSV sicuri, protezione formule, rotazione backup |
| `crea_archivio.py` | copia di sicurezza zip del progetto in `programma/archivi/`: contiene `avvia_gui.bat` e `programma/` (estratto, il progetto riparte dal `.bat`) ed esclude cache, preferenze locali, temporanei e la cartella stessa |
| `test_prototipo.py` | test automatici (solo libreria standard) |
| `test_gui.py` | test automatici dell'interfaccia grafica (finestra nascosta) |
| `test_smoke_gui.py` | smoke test della finestra reale con nove screenshot in TEMP (inclusi zoom 140% di Percorsi, Controllo del lotto, Statistiche e vista in tema scuro) e pulizia dei vecchi (lo esegue anche `verifiche_sviluppo.bat`) |
| `demo/` | prova dimostrativa pronta: due studenti sintetici (l'uscita si crea al primo passo) |
| `esempio/` | esempi del flusso a file singolo (testo e due PDF, senza uscite; la foto PNG è in `demo/prove/`) |
| `modelli/` | fac-simile di consegna, griglia (con fasce di voto) e istruzioni aggiuntive |
| `profili/` | profili di valutazione pronti (es. `Tema argomentativo/`) |
| `requirements.txt` | Pillow e cryptography (opzionali, consigliati) |
| `requirements-dev.txt` | strumenti per sviluppo e verifiche (ruff, cryptography, Pillow) |
| `pyproject.toml` | configurazione di ruff (analisi statica) con regole estese |

File prodotti in una cartella di uscita: `revisione/CODICE.txt` (testi anonimizzati, più
eventuali `.txt.escluso`), `revisione/testo_originale.txt` (trascrizioni originali per il
confronto Diff), `NON_CONDIVIDERE_mappa_identita.csv`,
`NON_CONDIVIDERE_rapporto_revisione.md`, `rapporto_revisione.html` (se esportato),
`DA_CONDIVIDERE_con_agente.md`, `risposta_agente.txt` (salvata dalla GUI),
`richiesta_voto.txt` (se serve richiedere di nuovo la proposta di voto all'IA),
`rapporto_statistiche.html` (statistiche esportate, solo conteggi),
`NON_CONDIVIDERE_registro_voti.csv`/`.xlsx`/`.html` (registro esportato, anche nella versione anonima),
`NON_CONDIVIDERE_valutazioni_da_confermare.csv` e `.xlsx`, `backup/` (copie con data/ora
della mappa, delle tabelle e dell'elenco studenti precedenti, se sostituiti, e dei testi di `revisione/`
sostituiti in blocco; restano le 20 più recenti per ciascun tipo),
`NON_CONDIVIDERE_schede_feedback/CODICE o Studente.txt` (se esportate),
marcatore `.lotto-docente`.

## Test automatici

Tutti i comandi si lanciano dalla cartella `programma/` (es. `cd programma`).

```bash
python -m unittest test_prototipo -v    # 179 test di logica
python -m unittest test_gui -v          # 68 test dell'interfaccia (finestra nascosta)
python -m unittest test_smoke_gui -v    # smoke test della finestra vera (a parte, vede il desktop)
```

Oppure doppio clic su `avvia_test.bat`: esegue entrambe le suite, mostra l'esito (e quali
strumenti opzionali sono presenti) e, se `ruff` è installato, esegue anche `ruff check .`.
Con `cryptography` e `Pillow` installati nessun test di logica viene saltato, salvo quelli
opzionali con LibreOffice (se `soffice` non è nel PATH) e con `ruff` (se non è installato).

`test_smoke_gui.py` è a parte perché mostra per meno di un secondo la **finestra vera** su
dati temporanei (nessun file del programma o dell'utente viene toccato): verifica che sia
visibile, che i pulsanti **Importa…** e **Incolla…** restino dentro la finestra, esegue un
passo 1 reale e salva **cinque screenshot** nella cartella temporanea del sistema (vista
Percorsi, elenco prove popolato, finestra di conferma dell'import con la casella per
invertire cognome;nome, finestra "Ripristina elenco studenti da backup" con un backup di
esempio, finestra "Statistiche del lotto" con i grafici da una tabella di esempio),
stampandone i percorsi; su Windows la cattura usa `PrintWindow`
per singola finestra (funziona anche con altre applicazioni in primo piano). In TEMP restano
solo i 5 screenshot più recenti dello smoke test (gli altri vengono rimossi). Senza desktop
o senza un modo di catturare lo schermo viene saltato. Lo esegue anche
`verifiche_sviluppo.bat`, dopo test e ruff, con un avviso: la finestra compare per circa un
secondo.

### Ambiente di sviluppo (verifiche riproducibili)

```bash
python -m pip install -r requirements-dev.txt   # ruff, cryptography, Pillow
python -m ruff check .                          # analisi statica (configurazione in pyproject.toml)
python -m unittest test_prototipo test_gui
```

In alternativa doppio clic su `verifiche_sviluppo.bat`: elenca gli strumenti mancanti,
propone l'installazione, esegue i test, poi `ruff check .` e infine lo smoke test della
finestra reale (`test_smoke_gui`, con avviso). La configurazione di ruff in
`pyproject.toml` usa regole estese (E, F, W, B, UP, SIM, C4, PIE, RET, ARG, PERF),
escludendo solo E501 (stringhe HTML/CSS e modelli di prompt). Ad ogni push e pull request
su `main`, il workflow GitHub Actions `.github/workflows/ci.yml` esegue automaticamente
`test_prototipo`, `test_gui` (con `xvfb-run` su Linux) e `ruff check --no-cache .` su
Linux (`ubuntu-latest`, Python 3.11 e 3.13, con `libreoffice-calc`, `tesseract-ocr` e
`poppler-utils` per eseguire anche i test reali di lettura `.xlsx`, OCR e PDF scansionati) e su Windows (`windows-latest`, Python 3.13).

179 test di logica (pochi secondi) + 68 test GUI (saltati se non c'è un desktop):
sostituzioni e segnaposto, varianti senza accenti (OCR), email rimossa prima dei termini,
CSV sicuro, nomi file condivisi, scrittura atomica, validazione dei codici, profili di
valutazione (nomi sicuri, creazione, elenco, percorsi; nome non valido rifiutato), mappa e
bundle, esclusione reversibile e rilancio, azzeramento sicuro (cartelle estranee rifiutate,
schede feedback, xlsx, richiesta voto e backup rimossi), codici anomali ignorati, consegna
mancante, schemi nomi precompilati, abbinamento senza accenti, correzione abbinamento
studente a mano, tre prove estratte in parallelo (ordine del rapporto
preservato), difesa da istruzioni scritte nelle prove, istruzioni aggiuntive del docente nel
bundle (sezione, precedenza alle regole obbligatorie, file mancante), formati di risposta
dell'IA (CSV, tabella markdown, celle tra virgolette, codici sconosciuti/mancanti),
protezione da formule Excel (anche con spazi iniziali), proposta di voto nel bundle (istruzione a 8 colonne, esempio,
assenza del divieto) e in tabella (normalizzazione e colonne docente vuote), avviso quando
l'IA omette la proposta di voto, struttura del file `.xlsx` (testo a capo, larghezze, prima
riga fissa, filtro, escape XML, tabella vuota, nome del foglio ripulito), ricalcolo che conserva voti/decisione/note del docente e feedback
personalizzati, crea il backup e ruota i backup più vecchi, risposta enorme troncata,
schede feedback per studente (nomi file riservati di Windows e
ripristino dell'apostrofo di protezione compresi), prompt del vecchio flusso senza divieto
di voto, estrazione TXT (anche con BOM), DOCX e ODT (anche file non valido), docx nel lotto,
versioni degli strumenti per la diagnostica, lettura CSV in ANSI, limite di dimensione dei
file di configurazione, espressione regolare dei termini precompilata e riusata, prompt con consegna
mancante (errore chiaro, nessun file scritto), lettura di classe ed elenchi in ANSI,
limite di dimensione dei CSV, profili con nomi lunghi o cartelle non valide ignorate,
stato delle prove in revisione, DTD/entità rifiutati nei DOCX, ordine numerico delle pagine
PDF, limite di 100 pagine PDF, elenco classe senza duplicati (anche con accenti diversi),
anteprima della tabella
(riepilogo, apostrofo ripristinato, troncamento), lettura testo limitata, foglio Excel con
virgolette, stati prove in blocco, duplicati senza maiuscole con avviso ricalcolato, scheda
feedback con codice insicuro, DTD dopo un commento lungo, TXT in ANSI, formato non
supportato, limite complessivo del file per l'IA, stringhe non valide per XML (surrogati,
`\ufffe`/`\uffff`), input non-stringa nei profili e pulizia su creazione fallita, righe CSV
malformate, filtro backup mappa vs tabelle, rimozione schede feedback orfane, cifratura e
decifratura mappa (formato legacy, password errata/vuota, backup del chiaro, libreria
`cryptography` mancante), risposta troncata, conservazione di `testo_originale.txt` e
estrazione OCR da TSV, azzeramento che continua con un file bloccato, backup della mappa e
della tabella con nomi univoci nello stesso istante, cella CSV molto lunga e codice
sconosciuto con lettera accentata, lingua OCR non interrogata per TXT e PDF con testo
incorporato, azzeramento con mappa cifrata, limite del file cifrato, palette del rapporto
HTML, cache degli indicatori OCR/PDF, statistiche del riepilogo tabella (medie,
distribuzione, voti non validi, conferme/modifiche) e ripristino della tabella da backup
(con o senza `.xlsx`, rifiuto di file estranei), dati personali residui nel testo e
registro voti (CSV/XLSX/HTML con nomi e anonimo), lettore PDF interno (flussi compressi e non,
immagini escluse, escape e stringhe esadecimali, PDF non valido, fallback senza Poppler e
lettura del PDF di esempio), importazione delle modifiche da Excel (round-trip del lettore
`.xlsx`, testi condivisi e celle sparse, celle vuote che non cancellano, codici sconosciuti,
colonna `codice` obbligatoria, Excel più recente del CSV), ricerca e sostituzione in blocco
nei testi di `revisione/` (solo prove non escluse, copia di backup, `testo_originale.txt`
intatto, termine vuoto rifiutato), annullamento di un'importazione (CSV ripristinato, Excel
non toccato, tabella attuale salvata in backup), lettore `.xlsx` con più fogli, target non
standard, testo condiviso con frammenti, celle senza riferimento, numeri e testo calcolato.

I test GUI (`test_gui.py`) coprono il flusso completo in finestra nascosta (anonimizza →
bundle → tabella CSV/XLSX → schede feedback → svuota lotto), editor di revisione (apertura,
ricerca, modifica, salvataggio), editor unico per file (un secondo clic riusa la finestra
già aperta, che si può riaprire dopo la chiusura), profilo/preferenze, diagnostica,
controllo di fuga dei nomi nel file per l'IA, verifica su richiesta del file per l'IA (nomi e
dati personali residui), colonna del voto nell'elenco prove, gestione dell'errore senza console (pythonw),
controllo della proposta di voto nel file per l'IA, riepilogo voti della tabella (F5),
riepilogo dettagliato con decisioni/note/feedback e voti non numerici, ripristino della
tabella da backup dal menu File, ripristino della mappa da backup, esportazione del registro voti,
conferma con dati
personali residui nel file per l'IA, zoom del testo nell'editor, capo automatico on/off,
numeri di riga nell'editor,
finestra Statistiche del
lotto (grafici su Canvas), riepilogo della cartella prove, impostazioni vecchie con percorsi spariti (scartate con
avviso), percorsi inesistenti che bloccano i passi, avviso di modifica esterna prima del
salvataggio nell'editor, guida agli strumenti OCR/PDF, filtro per stato, posizione del cursore,
vista tabella strutturata con filtro e dettaglio, confronto backup/tabella attuale,
salvataggio della risposta, annulla/ripeti nell'editor, blocco del
salvataggio se il file non è stato letto e ricarica dell'anteprima; barra di avanzamento
con ✓ dopo i passi; cartella di uscita dentro la cartella prove bloccata; filtro senza
accenti e finestra Diff con originale/anonimizzato; apertura consentita solo per cartelle
e formati noti (eseguibili bloccati); cache dei pulsanti secondari con filtro dei widget
distrutti e degli indicatori OCR/PDF; importazione da Excel con avviso nella card 3;
ricerca e sostituzione nelle prove con backup e azzeramento della conferma; finestra
Controllo del lotto (esiti e riepilogo); accessibilità da tastiera delle etichette
cliccabili (Tab, Invio, Spazio); annullamento dell'importazione da Excel; soglia del layout
compatto letta da `impostazioni_gui.json`; percorsi prove/uscita ricordati per profilo
(`profilo_percorsi`, con scarto di profili e percorsi spariti); import dell'elenco studenti da
CSV/Excel con finestra di conferma (numero di nomi, percorso, anteprima), copia in `backup/`,
"Riporta l'elenco studenti allo stato precedente", finestra "Ripristina elenco studenti da backup"
(anteprima e ripristino), "Incolla elenco studenti" dagli appunti e casella "Le colonne sono
cognome; nome (inverti l'ordine)" per gli elenchi senza intestazione; voce "Elenco studenti"
nel Controllo del lotto (nomi, ultima modifica, backup) e azioni sulle righe del Controllo
(doppio clic/Invio: elenco, revisione, Scansiona privacy, anteprima del file per l'IA,
verifica file per l'IA, anteprima tabella, cartella della mappa o backup, prima prova da
abbinare; cursore a mano sulle righe con azione; doppio clic sull'area vuota ignorato).

I test di logica includono anche: termini con punteggiatura (`Prof.`, `(MI)`) e termini vuoti
ignorati nell'anonimizzazione, elenco studenti da `.txt`/`.csv`/`.xlsx` con colonne
"nome"/"cognome" in qualunque ordine (`lotto.nomi_da_elenco`, `lotto.carica_classe`,
`lotto.importa_classe`), analisi con intestazione/colonne doppie e inversione
nome-cognome (`lotto.analizza_elenco`, `lotto.analizza_testo_appunti`, `scambia=True`),
nomi da testo negli appunti (`lotto.nomi_da_testo_appunti`), backup
e ripristino dell'elenco in `backup/` (cartella creata
riconosciuta come lotto e azzerabile), import da riga di comando (`--importa-elenco`) con
errori di parametri, celle CSV con `|` nella risposta dell'IA,
un test **golden** del bundle generato dalla `demo/` (intestazione, sezioni, esempio, assenza
dei nomi della classe) con la tabella ricavata dalla risposta della demo, la pulizia degli
screenshot vecchi dello smoke test (tiene solo i 5 più recenti, non tocca altri file), e i
test di igiene
del codice (eccezioni generiche e silenziamenti sempre motivati; `ruff check .` eseguito se
`ruff` è installato), il backup automatico dell'elenco quando lo si salva dall'editor
integrato, l'apertura dell'elenco (o dei suoi backup) e delle altre righe dal Controllo del
lotto, il ripristino unificato dell'elenco (dal backup di sessione o dal più recente in
`backup/`), i voti con spazi come `7 / 10` e un test end-to-end **da riga di comando** che
esegue in sottoprocesso i tre passi (`lotto.py` due volte, con `--conferma-revisione` e
`--proponi-voto`, e `trascodifica.py`) su una copia temporanea della `demo/`, verificando
exit code, file prodotti e riga della tabella; lo stesso test copre `--esporta-feedback`
(schede .txt/.html e indice) e `--esporta-registro nomi|anonimo` (CSV, XLSX, HTML). Altri
test coprono il filtro del Controllo del lotto (ricerca testuale, "solo problemi e
attenzioni", ordinamento per esito) e la copia di sicurezza zip (`crea_archivio`: include
`avvia_gui.bat` e `programma/` nella struttura normale; esclude
cache, `impostazioni_gui.json`, `*.autosave`, temporanei e `archivi/`; verificata anche da
riga di comando; rotazione degli archivi in `archivi/` con gli ultimi 5 zip più uno per ogni
mese più vecchio; con
`--percorso` stampa solo il percorso dello zip creato, usato da `pubblica.bat`), e test di
guardia sulla struttura e sull'igiene del repository (radice con il solo `avvia_gui.bat`
più i file git, `avvia_gui.bat` che entra in `programma/` e avvia `gui_lotto.py`, `.bat` e
file richiamati presenti in `programma/`, `pubblica.bat` che crea l'archivio e non si ferma
senza modifiche da committare o con il tag già presente, `demo/` ed `esempio/` senza uscite
generate, `impostazioni_gui.json` in `.gitignore` e mai tracciato da git, versione allineata
tra `comuni.VERSIONE`, `README.md` e `CHANGELOG.md`, ogni voce della tabella «Struttura del
progetto» presente nella cartella, ogni link dell'indice del README con un titolo reale della
pagina, ogni link dell'indice del `CHANGELOG.md` con la versione corrispondente, le etichette
della finestra citate in `GUIDA_RAPIDA.md`/`README.md` presenti in `gui_lotto.py`, i file e le
cartelle citati nella guida rapida esistenti davvero).

## Limiti

- L'OCR può sbagliare, soprattutto con scrittura a mano, foto inclinate o poco contrastate:
  un nome trascritto male può sfuggire all'anonimizzazione. Controllare `revisione/`.
- Non capisce il contesto: soprannomi ed episodi personali possono sfuggire; la revisione del
  docente non è facoltativa.
- La tabella finale è un supporto: le osservazioni dell'IA possono essere sbagliate e il voto
  resta sempre del docente.
- Da provare **solo con prove sintetiche**. L'uso con prove reali che concorrono alla
  valutazione richiede prima la procedura autorizzata dall'istituto (schema tecnico).
- La cifratura della mappa è opzionale e manuale (pulsanti **Cifra mappa** / **Decifra
  mappa**): senza password o senza `cryptography` la mappa resta in chiaro nella cartella
  locale con nome esplicito `NON_CONDIVIDERE_*`. Una password dimenticata non è recuperabile.

## Passi successivi possibili

Riconoscimento automatico dei nomi (NER italiano), agente IA locale integrato (es. Ollama),
cifratura automatica della mappa alla creazione, gestione di più classi/lotti con archivio dedicato.
