# Prototipo locale di anonimizzazione delle prove — testo, PDF e immagini OCR

Programma Python che gira **solo sul computer**, senza rete. Prende le prove di una classe
(`.txt`, `.docx`, `.odt`, PDF con testo, PDF scansionati, immagini `.png/.jpg/.tif/.webp/.bmp` con OCR locale),
le **anonimizza**, le fa **rivedere al docente**, prepara **un unico file per l'agente IA**
(con segnalazioni e feedback, **mai il voto**) e infine **trascrive la risposta dell'IA in una
tabella Excel** con codice → studente e colonne vuote per il voto del docente.

Versione attuale: **0.36.0** (vedi `CHANGELOG.md`). Per iniziare in fretta: **`GUIDA_RAPIDA.md`**.

## Avvio facile con la finestra grafica (consigliato)

Doppio clic su **`avvia_gui.bat`** nella cartella del programma: si apre la finestra
"Prove anonimizzate", già impostata sulla cartella `demo/` per una prova immediata.

- **Percorsi**: in cima **Profilo di valutazione** (menu a tendina, **Carica**, **Nuovo…**):
  un clic collega consegna, griglia e istruzioni di un profilo. Sotto: prove, `classe.txt`,
  cartella di uscita, consegna, griglia, **istruzioni per l'IA** (opzionale), termini extra —
  con "Sfoglia…", pulsanti "Modifica…" (editor integrato con ricerca e conteggio parole),
  anche per `classe.txt` e per i termini extra, e "Ripristina percorsi demo". Con il tasto
  destro su un campo percorso puoi **copiare il percorso** o aprire la sua cartella.
  Scegliendo la cartella prove la barra di stato dice subito **quanti file supportati** contiene
  (`.txt`, `.docx`, `.odt`, `.pdf`, immagini) o perché non ne trova.
  I percorsi scelti (e il profilo selezionato) vengono **ricordati** (`impostazioni_gui.json`).
- **1 - Anonimizza e rivedi**: elenco delle prove con codice casuale, studente, file e stato;
  filtro di ricerca (**Ctrl+F** per raggiungerlo, **Esc** per svuotarlo) con conteggio
  ("3 di 25 prove") e righe alternate; **clic sugli indicatori Pronte / Da controllare /
  Escluse** filtra l'elenco per stato (secondo clic: filtro tolto); **clic sulle intestazioni
  ordina** (Codice, Studente, File, Stato; secondo clic: ordine inverso, freccia ▲▼); **doppio
  clic** apre il testo anonimizzato in un editor integrato (Ctrl+S per salvare, Ctrl+F per
  cercare con evidenziazione e contatore, **Ctrl+Z** annulla e **Ctrl+Y** ripete, conteggio
  parole/caratteri e posizione del cursore "Riga X, colonna Y"; segnala con `*` se si
  chiude senza salvare; se il file viene modificato da un altro programma dopo l'apertura,
  il salvataggio chiede conferma, con risposta predefinita no, prima di sovrascriverlo).
  Se riapri lo stesso file (anche con doppio clic ravvicinato), torna la finestra già aperta
  invece di crearne una seconda; la barra in basso con conteggio e pulsanti Salva/Chiudi
  resta visibile anche ridimensionando la finestra. I pulsanti
  **Modifica testo**, **Escludi dal lotto / Re includi** (esclusione reversibile, file `.escluso`)
  e **Studente…** per correggere l'abbinamento del codice selezionato (le righe `DA_ABBINARE`
  sono evidenziate e contate nel riquadro "da abbinare").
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
- **3 - Risposta dell'agente IA e tabella finale**: all'avvio la GUI ricarica l'ultima risposta
  da `risposta_agente.txt` se presente; incolla la risposta (o "Carica risposta
  da file…"), premi "Crea la tabella finale", poi "Apri tabella (Excel)" o **"Anteprima
  tabella"** (finestra in sola lettura con riepilogo righe/voti, dettagli per studente e
  pulsante **Ricarica**).
  **"Salva risposta"** conserva il testo in `risposta_agente.txt` senza creare la tabella;
  una risposta oltre 2 MB viene rifiutata al salvataggio e segnalata come troncata al
  caricamento. Vengono creati un
  `.csv` e un **`.xlsx` leggibile** (testo a capo automatico, colonne larghe, prima riga
  bloccata, filtro); "Apri tabella (Excel)" apre l'`.xlsx`. Se rifai il punto 3 (per esempio
  con una nuova risposta dell'IA), la tabella precedente viene **salvata in `backup/`** con
  data e ora e i valori già inseriti dal docente (`voto_docente`, `decisione_docente`,
  `note_docente`) vengono **conservati** per codice, insieme a un eventuale `feedback_finale`
  modificato a mano (se diverso da `feedback_proposto`). La tabella riporta,
  oltre alle segnalazioni, `voto_proposto_ia` e `motivazione_voto` dell'IA e le tre colonne
  vuote del docente: `voto_docente`, `decisione_docente`, `note_docente`. Il pulsante
  **Crea schede feedback** genera una scheda `.txt` per studente (dal `feedback_finale`, più
  il voto se compilato) nella cartella `NON_CONDIVIDERE_schede_feedback/`. Se il file per
  l'IA chiedeva la proposta di voto e la risposta non la contiene, la GUI mostra un avviso
  e prepara `richiesta_voto.txt` (istruzioni + file per l'IA) da copiare negli appunti con
  un clic per chiedere di nuovo le due colonne.
- **Grafica rinnovata**: palette azzurro/teal più luminosa, testata blu notte con marchio
  arrotondato, pillola versione e sottotitolo; subito sotto una **barra di avanzamento
  cliccabile** (Percorsi · 1 Anonimizza · 2 File per l'IA · 3 Tabella) mostra con ✓ quali file
  esistono e porta alla sezione scelta. Le card hanno un filo di accento in alto, testata
  tinta, badge numerati arrotondati con bordo bianco e ombra leggera; i pulsanti secondari
  sono bianchi con bordo e rispondono al passaggio del mouse; l'elenco prove ha righe più
  alte e intestazioni più nette, colori di stato (verde "pronta", grigio "esclusa", ambra
  "da controllare") e tre indicatori di riepilogo (Pronte, Da controllare, Escluse)
  aggiornati con filtro e ordinamento. La barra di stato è blu notte con indicatore
  "Solo locale". In alto due indicatori cliccabili mostrano se OCR immagini e PDF sono
  disponibili e aprono una guida con lo stato e i comandi di installazione; il pulsante **?**
  e **F1** aprono la guida rapida; la barra di stato riporta l'esito di ogni operazione (con
  **barra di avanzamento** durante i lavori); la sezione 3 mostra un riepilogo dell'ultima
  tabella creata. Editor e anteprima hanno testata, etichetta "Modifica"/"Sola lettura" e
  strumenti su fondo tenue. Gli avvisi importanti compaiono in una finestrella (es. impostazioni
  non più valide, prove senza testo, proposta di voto mancante, codici sconosciuti nella
  risposta).
- Il pulsante **Svuota lotto…** azzera solo cartelle create dal programma (con conferma).
- Il `.bat` aggiunge automaticamente Tesseract al PATH se è in `C:\Program Files\Tesseract-OCR`
  (e Poppler se presente in `C:\tools\poppler` o simili); anche avviando senza `.bat` il
  programma cerca Tesseract/Poppler nei percorsi comuni di Windows.
- La finestra si adatta allo schermo e il contenuto è **scorrevole** (barra a destra o rotella
  del mouse): se lo schermo è piccolo o il zoom di Windows è alto, le sezioni in basso non
  vengono tagliate ma si raggiungono scorrendo.
- Barra dei menu **File** (Aggiorna elenco con **F5**, apri cartelle uscita/revisione/feedback/
  backup/profili, svuota lotto, esci) e **Guida** (Come si usa, **Guida rapida (file)**,
  **Diagnostica**, Informazioni con versione e link al repository). Con **F5** la barra di
  stato riporta anche quante righe della tabella hanno già il voto del docente compilato.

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
- **Tesseract OCR** con italiano (per immagini e PDF scansionati).
- **Poppler** (`pdftotext`, `pdftoppm`) solo per i PDF.
  - Linux: `sudo apt install tesseract-ocr tesseract-ocr-ita poppler-utils`
  - macOS: `brew install tesseract tesseract-lang poppler`
  - Windows: installer Tesseract (UB Mannheim) e Poppler for Windows; `avvia_gui.bat` li
    cerca nelle posizioni più comuni, altrimenti aggiungili al PATH.

Senza Tesseract funzionano comunque i `.txt`; senza Poppler i PDF vengono segnalati come
errore nel rapporto **senza bloccare il lotto**.

## Demo pronta

Nella cartella `demo/` ci sono due studenti sintetici — `prova_1.png` (foto, letta con OCR)
e `prova_2.txt` (testo) — più `classe.txt`, `consegna.txt`, `griglia.txt`,
`risposta_agente.txt` (risposta di esempio di un agente IA) e l'uscita completa in
`demo/uscita/`. Per rifare la demo: cancella `demo/uscita` (o usa "Svuota lotto…") e ripeti
i tre passi.

Nella cartella `esempio/` c'è invece la stessa prova sintetica in quattro formati
(`.txt`, PDF con testo, PDF scansionato, PNG) con le uscite del vecchio flusso a file singolo.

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
#    aggiungi --esporta-feedback per creare anche le schede .txt per studente
```

Vale sempre la regola del prototipo: in fase di conferma il programma **non genera né
rigenera nulla**, invia solo ciò che il docente ha lasciato in `revisione/`; senza
`--conferma-revisione` il file per l'agente non viene creato.

`classe.txt`: un nome e cognome per riga (righe vuote e commenti `#` ignorati). I nomi interi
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
  viene accettato solo se è un numero 0–10 (anche `7,5` o `7/10`), altrimenti scartato.
- **Revisione obbligatoria**: il file per l'IA si crea solo con conferma esplicita
  (casella nella GUI, `--conferma-revisione` da terminale).
- **Controllo di fuga prima dell'invio**: aprendo o copiando il file per l'IA, il programma
  cerca i nomi di `classe.txt` nel contenuto e, se ne trova, chiede conferma (risposta
  predefinita: no) ricordando di controllare i testi in `revisione/` e rigenerare il file.
- **Modifiche esterne**: se un file aperto nell'editor cambia sul disco, il salvataggio chiede
  conferma (risposta predefinita: no) prima di sovrascriverlo.
- **Esclusione reversibile**: "Escludi dal lotto" rinomina il testo in `.escluso`; i rilanci
  mantengono l'esclusione e la prova resta fuori dal file per l'IA.
- **Protezione da formule Excel (CSV injection)**: la risposta dell'IA è testo esterno; tutte
  le celle vengono neutralizzate (`=`, `+`, `-`, `@` preceduti da `'`, anche dopo spazi
  iniziali), i caratteri di controllo rimossi e le celle troppo lunghe troncate prima di
  scrivere la tabella. Il nome del foglio Excel viene ripulito e limitato a 31 caratteri.
- **Scritture atomiche** di tutti i file prodotti (nessun file troncato se il programma
  viene chiuso a metà); CSV in UTF-8 con BOM, separati da `;`, pronti per Excel. In lettura i
  CSV tollerano BOM e file salvati in ANSI (es. modificati con il Blocco note).
- **Azzeramento sicuro**: "Svuota lotto…" agisce solo su cartelle riconosciute come lotto
  (marcatore `.lotto-docente` o soli file previsti), rimuove anche le schede feedback e non
  tocca altre cartelle.
- **Temporanei**: le pagine OCR create in locale stanno in una cartella temporanea e vengono
  eliminate al termine; gli originali non vengono modificati né copiati nell'uscita.
- **OCR robusto**: output di Tesseract e Poppler decodificato in UTF-8 esplicito (accenti
  corretti anche su Windows), pagine di PDF scansionati OCR-izzate in parallelo (fino a 4),
  lingua e disponibilità degli strumenti calcolate una sola volta.
- **Limiti difensivi**: la risposta dell'IA e i file di risposta letti dalla GUI vengono
  letti al massimo per 2 MB (oltre: troncati) senza caricare file enormi in memoria; ogni
  comando esterno (Tesseract/Poppler) ha un timeout di 300 secondi e `stdin` chiuso;
  i `.txt`, i CSV e il testo estratto dai PDF oltre 20 MB vengono rifiutati con un messaggio
  chiaro; gli XML interni di `.docx`/`.odt` oltre 20 MB vengono rifiutati e la lettura XML è
  limitata anche se l'intestazione zip dichiara una dimensione falsa; gli XML con DTD o
  entità vengono rifiutati; le immagini oltre 80 megapixel o non leggibili producono un
  errore chiaro; i file di configurazione (classe, elenchi, consegna, griglia, istruzioni)
  oltre 5 MB vengono rifiutati; editor e anteprima rifiutano testi oltre 20 MB e l'editor non
  sovrascrive un file se la lettura iniziale non è riuscita; i PDF oltre 100 pagine vengono
  rifiutati con un messaggio chiaro (Poppler renderizza al massimo 101 pagine); i nomi
  duplicati in `classe.txt` (anche per maiuscole/minuscole e spazi) vengono rimossi. Il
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
  delle schede feedback a 80.
- **Scritture atomiche con `fsync`**: i file vengono scritti in un temporaneo nella stessa
  cartella, sincronizzati su disco e poi sostituiti, per ridurre il rischio di file troncati.
- **Prestazioni**: i termini dell'elenco sono sostituiti con un'unica espressione regolare
  compilata una sola volta per lotto e riusata su tutte le prove (una scansione invece di una
  per termine), i termini più lunghi prima ("Mario Rossi" prima di "Mario"); CSV e XLSX
  della tabella vengono calcolati da un'unica passata; il filtro dell'elenco è ritardato
  (debounce 150 ms) per non ricostruire la tabella a ogni tasto premuto e la mappa locale
  viene riletta solo se il file cambia; l'estrazione (OCR/PDF) di più prove procede in
  parallelo (fino a 2 lavoratori) mantenendo l'ordine dei file nel rapporto e le pagine PDF
  vengono ordinate numericamente; lo stato di tutte le prove viene letto con una sola
  `scandir` della cartella `revisione/` e la tabella viene ricostruita con una cancellazione
  in blocco; il controllo dei duplicati in mappa è lineare e confronta senza maiuscole e
  accenti; lo stato della riga selezionata usa la cache dell'elenco (niente controlli
  ripetuti sul disco); F5 ricontrolla anche OCR/PDF installati dopo l'avvio;
  l'intestazione del file per l'IA viene letta solo per i primi 256 KB; la ricerca
  nell'editor evidenzia al massimo 3000 corrispondenze per non bloccare testi enormi; il
  conteggio di parole e caratteri si aggiorna al massimo ogni mezzo secondo mentre si digita;
  la risposta dell'IA viene letta con un byte in più per segnalare il troncamento senza
  caricare il file intero.

## Struttura del progetto

| File | Ruolo |
|---|---|
| `avvia_gui.bat` | avvio con doppio clic della finestra grafica |
| `avvia_test.bat` | doppio clic: esegue tutte le suite di test |
| `pubblica.bat` | doppio clic: esegue i test e pubblica su GitHub (commit, tag, push) |
| `GUIDA_RAPIDA.md` | foglio di una pagina per il docente (6 passi) |
| `gui_lotto.py` | interfaccia grafica (tkinter, nessuna dipendenza esterna) |
| `lotto.py` | flusso a lotti: codici, mappa identità, revisione, bundle, esclusione e azzeramento |
| `trascodifica.py` | risposta dell'agente → tabella del docente, con protezione CSV |
| `excel.py` | scrittura del file `.xlsx` leggibile (testo a capo, larghezze, prima riga fissa) |
| `profili.py` | profili di valutazione (cartelle con consegna/griglia/istruzioni) |
| `anonimizza.py` | regole di rilevamento: pattern strutturati + termini dell'elenco locale |
| `estrai_testo.py` | estrazione locale: TXT, PDF (Poppler), immagini e scansioni (Tesseract) |
| `comuni.py` | nomi file condivisi, scritture atomiche, CSV sicuri, protezione formule |
| `test_prototipo.py` | test automatici (solo libreria standard) |
| `test_gui.py` | test automatici dell'interfaccia grafica (finestra nascosta) |
| `demo/` | prova dimostrativa pronta: due studenti sintetici, uscita completa |
| `esempio/` | esempi del flusso a file singolo (4 formati) |
| `modelli/` | fac-simile di consegna, griglia (con fasce di voto) e istruzioni aggiuntive |
| `profili/` | profili di valutazione pronti (es. `Tema argomentativo/`) |
| `requirements.txt` | Pillow (opzionale, consigliato) |

File prodotti in una cartella di uscita: `revisione/CODICE.txt` (testi anonimizzati, più
eventuali `.txt.escluso`), `NON_CONDIVIDERE_mappa_identita.csv`,
`NON_CONDIVIDERE_rapporto_revisione.md`, `DA_CONDIVIDERE_con_agente.md`,
`risposta_agente.txt` (salvata dalla GUI), `richiesta_voto.txt` (se serve richiedere di nuovo
la proposta di voto all'IA), `NON_CONDIVIDERE_valutazioni_da_confermare.csv` e `.xlsx`,
`backup/` (copie con data/ora delle tabelle precedenti, se ricalcolate; restano le 20 più recenti),
`NON_CONDIVIDERE_schede_feedback/CODICE o Studente.txt` (se esportate), marcatore
`.lotto-docente`.

## Test automatici

```bash
python -m unittest test_prototipo -v    # 75 test di logica
python -m unittest test_gui -v          # 18 test dell'interfaccia (finestra nascosta)
```

Oppure doppio clic su `avvia_test.bat`: esegue entrambe le suite e mostra l'esito.

75 test di logica (durata < 1 secondo) + 18 test GUI (saltati se non c'è un desktop):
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
supportato, limite complessivo del file per l'IA.

I test GUI (`test_gui.py`) coprono il flusso completo in finestra nascosta (anonimizza →
bundle → tabella CSV/XLSX → schede feedback → svuota lotto), editor di revisione (apertura,
ricerca, modifica, salvataggio), editor unico per file (un secondo clic riusa la finestra
già aperta, che si può riaprire dopo la chiusura), profilo/preferenze, diagnostica,
controllo di fuga dei nomi nel file per l'IA, gestione dell'errore senza console (pythonw),
controllo della proposta di voto nel file per l'IA, riepilogo voti della tabella (F5),
riepilogo della cartella prove, impostazioni vecchie con percorsi spariti (scartate con
avviso), percorsi inesistenti che bloccano i passi, avviso di modifica esterna prima del
salvataggio nell'editor, guida agli strumenti OCR/PDF, filtro per stato, posizione del cursore,
anteprima tabella, salvataggio della risposta, annulla/ripeti nell'editor, blocco del
salvataggio se il file non è stato letto e ricarica dell'anteprima; barra di avanzamento
con ✓ dopo i passi; cartella di uscita dentro la cartella prove bloccata.

## Limiti

- L'OCR può sbagliare, soprattutto con scrittura a mano, foto inclinate o poco contrastate:
  un nome trascritto male può sfuggire all'anonimizzazione. Controllare `revisione/`.
- Non capisce il contesto: soprannomi ed episodi personali possono sfuggire; la revisione del
  docente non è facoltativa.
- La tabella finale è un supporto: le osservazioni dell'IA possono essere sbagliate e il voto
  resta sempre del docente.
- Da provare **solo con prove sintetiche**. L'uso con prove reali che concorrono alla
  valutazione richiede prima la procedura autorizzata dall'istituto (schema tecnico).
- La mappa identità non è ancora cifrata a riposo (resta in locale, con nome esplicito
  `NON_CONDIVIDERE_*`).

## Passi successivi possibili

Riconoscimento automatico dei nomi (NER italiano), agente IA locale integrato (es. Ollama),
cifratura della mappa identità, gestione di più classi/lotti con archivio dedicato.
