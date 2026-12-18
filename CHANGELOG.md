# Changelog

Tutte le versioni importanti del prototipo. Formato: [Keep a Changelog](https://keepachangelog.com/it/1.1.0/).

## 0.19.0

- **Supporto `.docx` e `.odt`**: i documenti Word/OpenDocument entrano nel lotto come i `.txt`
  (estrazione solo con zip + XML, nessuna libreria esterna; file rotti segnalati nel rapporto
  come errore di estrazione).
- **Riepilogo immediato della cartella prove**: appena scegli (o digiti) la cartella, il
  registro dice quanti file supportati ci sono e di quali tipi; se non ne trova, elenca le
  estensioni presenti e ricorda che le sottocartelle non vengono lette. Riepilogo anche
  all'avvio; messaggi d'errore con l'elenco completo dei formati.
- Test: +4 di logica (docx, odt, docx non valido, docx nel lotto) e +1 GUI (riepilogo
  cartella). Totale 50 logica + 4 GUI (54).

## 0.18.0

- Excel: il filtro automatico viene scritto solo se c'è almeno una riga dato (un file con il
  solo header resta valido per Excel/LibreOffice).
- Test di robustezza: escape XML nel foglio (`& < >`), tutti gli XML interni del `.xlsx`
  verificati come ben formati, tabella vuota senza filtro, test diretto di `senza_accenti`.
  Totale: 46 test di logica + 3 GUI (49).

## 0.17.0

- **Tolleranza agli accenti persi dall'OCR**:
  - l'anonimizzazione sostituisce anche le varianti senza accenti dei termini dell'elenco e dei
    nomi della classe ("Niccolo" viene tolto come "Niccolò") — protezione più solida;
  - l'abbinamento studente cerca i nomi su testo normalizzato: "Niccolo Verdi" viene abbinato
    a "Niccolò Verdi".
- GUI: se consegna o griglia non sono indicate (o il file non esiste), prima di creare il file
  per l'IA compare una conferma ("il feedback dell'IA sarà generico: continuare?").

## 0.16.0

- **Correzione abbinamento studente dalla GUI**: pulsante **"Studente..."** in sezione 1 —
  con un dialogo si corregge il nome abbinato al codice selezionato (caso tipico:
  `DA_ABBINARE` per OCR incerto). Aggiorna solo la mappa locale, in modo atomico
  (`lotto.imposta_studente`).
- Le righe `DA_ABBINARE` sono evidenziate nel colore di attenzione e il conteggio mostra
  "N da abbinare".

## 0.15.0

- **Guida → Diagnostica**: finestra di sola lettura con versione del programma, Python/tkinter,
  sistema, Tesseract/Poppler con versione, percorsi correnti, stato della cartella di uscita
  e link al repository; pulsante "Copia testo" per incollarla in una segnalazione.
- AnteprimaTesto generalizzata (file o testo) con pulsante **Copia testo** e stato
  "Copiato negli appunti"; usata anche per la diagnostica.
- `estrai_testo.versioni_strumenti()` per leggere in sicurezza le versioni di Tesseract e Poppler.
- Nuova **`GUIDA_RAPIDA.md`** di una pagina per il docente (6 passi + promemoria).
- Test: +1 di logica (versioni strumenti), +1 GUI (diagnostica).

## 0.14.0

- **Test GUI versionati** (`test_gui.py`): flusso completo in finestra nascosta (anonimizza →
  bundle → tabella CSV/XLSX → schede feedback → svuota lotto) e profilo/preferenze; i test
  vengono saltati automaticamente se manca un desktop.
- **`avvia_test.bat`**: doppio clic esegue tutte le suite e mostra l'esito.
- Backup: copia con `copyfile` (data del backup = adesso), così la rotazione ordina
  correttamente per età reale dei salvataggi.

## 0.13.0

- GUI: pulsante **Anteprima** in sezione 2 — apre il file per l'IA in una finestra di sola
  lettura (centrata, Esc per chiudere) per controllarlo senza aprire editor esterni.
- `backup/` con **rotazione**: restano i 20 file più recenti; i più vecchi vengono rimossi
  automaticamente a ogni ricalcolo.
- Registro operazioni con limite di righe (taglio delle più vecchie) per sessioni lunghe.

## 0.12.0

- **Feedback personalizzato conservato**: se il docente aveva modificato `feedback_finale`
  (diverso da `feedback_proposto`), ricalcolando la tabella quel testo resta al suo posto;
  esito e registro indicano quanti feedback personalizzati sono stati conservati.
- GUI: titolo della finestra con la versione; lettura della risposta IA nel riquadro con
  limite a 2 MB (come da file); piccola pulizia: selezione riga gestita da un solo helper.
- Da terminale: `lotto.py --versione` e `trascodifica.py --versione`.

## 0.11.0

- **Protezione dei voti del docente**: rifacendo "3) Crea la tabella finale" la tabella
  precedente (CSV e XLSX) viene salvata in `backup/` con data e ora, e i valori già inseriti
  (`voto_docente`, `decisione_docente`, `note_docente`) vengono conservati per codice.
  Esito e registro indicano quanti valori sono stati conservati e dov'è il backup.
- Profilo di valutazione selezionato ricordato nelle preferenze; menu File → "Apri cartella
  profili".
- Sicurezza: `percorsi_profilo` rifiuta nomi non validi; l'azzeramento del lotto rimuove
  anche la cartella `backup/`.
- Pulizia: controllo automatico degli import (nessun import inutilizzato nei moduli).

## 0.10.0

- **Profili di valutazione**: in cima a Percorsi menu a tendina + "Carica" + "Nuovo...".
  Un profilo è una cartella in `profili/` con `consegna.txt`, `griglia.txt`, `istruzioni.txt`:
  "Carica" collega i tre percorsi in un clic, "Modifica..." aggiorna direttamente il profilo.
- Profilo d'esempio **"Tema argomentativo"** con fasce di voto nella griglia.
- "Nuovo..." precompila dai testi attuali o dai fac-simile di `modelli/` se i campi sono vuoti.
- Nomi dei profili sanificati (path traversal e nomi riservati di Windows); l'elenco dei nomi
  riservati è stato spostato in `comuni.py` e riusato da trascodifica e profili.

## 0.9.0

- Valutazione adattabile: nuovo campo facoltativo **"Istruzioni per l'IA"** (GUI) /
  `--istruzioni` (terminale), inserito nel file per l'IA come "ISTRUZIONI AGGIUNTIVE DEL
  DOCENTE"; se in contrasto con le regole universali prevalgono queste ultime.
- Nuova cartella `modelli/` con fac-simile di consegna, griglia (con fasce di voto
  facoltative) e istruzioni aggiuntive, pronti da copiare e adattare.
- README: sezione "Adattare la valutazione" che distingue regole universali e parti
  personalizzabili.

## 0.8.0

- Nuovo file Excel leggibile `NON_CONDIVIDERE_valutazioni_da_confermare.xlsx` (generato senza
  librerie esterne): intestazione in grassetto, prima riga bloccata, filtro, **colonne
  larghe e testo a capo automatico** con altezza riga calcolata. Il CSV gemello resta.
- "Apri tabella (Excel)" apre il file `.xlsx`.
- Se l'IA omette la proposta di voto, oltre all'avviso viene preparato `richiesta_voto.txt`
  (istruzioni + contenuto del file per l'IA), copiabile negli appunti con un clic.
- Azzeramento lotto aggiornato (rimuove anche `.xlsx` e `richiesta_voto.txt`).

## 0.7.2

- Eliminato il divieto "NON assegnare un voto" anche dal vecchio prompt (`anonimizza.py` e
  esempio): ora la proposta di voto non vincolante è ammessa in tutti i flussi.
- GUI: "Apri file per l'IA" e "Copia per la chat" bloccano un file non coerente con la
  casella "proposta di voto" e chiedono di premere "2) Crea il file per l'agente IA";
  l'etichetta di stato diventa arancione con "da rigenerare (premi 2)" se il file è vecchio.
- Demo: file per l'IA rigenerato con la richiesta di proposta di voto.
- Test: confermata l'assenza di "NON assegnare voti" quando la proposta è attiva.

## 0.7.1

- Richiesta della proposta di voto resa esplicita nel file per l'IA: "la tabella DEVE avere
  8 colonne, voto_proposto e motivazione_voto non vanno mai omesse" più una riga di esempio.
- Avviso automatico se il file per l'IA chiedeva la proposta di voto e la risposta dell'IA
  non contiene `voto_proposto`/`motivazione_voto` (in GUI e da terminale).
- GUI: riga di stato del file per l'IA ("pronto: include / SENZA proposta di voto") e
  promemoria di rigenerarlo quando si cambia la casella "Chiedi all'IA anche una proposta
  di voto".

## 0.7.0

- Editor dei testi: avviso se si chiude con modifiche non salvate, titolo con `*` e stato
  "Modifiche non salvate", finestra centrata sopra quella principale.
- Rotella del mouse: non scorre più la finestra principale quando il puntatore è sopra una
  finestra di modifica.
- Lettura dei file `.txt` con BOM UTF-8 tollerato.
- Igiene del repository: `.gitattributes` per i fine riga, questo changelog, tag di versione.

## 0.6.0

- Estrazione (OCR/PDF) di più prove in parallelo (fino a 2 lavoratori), ordine dei file
  preservato nel rapporto.
- Menu File: "Aggiorna elenco (F5)", "Apri cartella feedback"; scorciatoia F5.
- Rimossa una costante inutilizzata in `trascodifica.py`.

## 0.5.0

- "Svuota lotto" rimuove anche `NON_CONDIVIDERE_schede_feedback/`.
- Difesa da prompt injection: il testo delle prove è trattato solo come contenuto.
- Schede feedback: ripristinato l'apostrofo di protezione CSV (`'=`, `'+`, …).
- Errori di Tesseract/Poppler tradotti in messaggi leggibili.
- Barra dei menu File/Guida con "Informazioni" (versione e link al repository).

## 0.4.0

- Ordinamento dell'elenco al clic sulle intestazioni (freccia ▲▼).
- Lavoro in background su coda thread-safe; ricarica dell'ultima risposta all'avvio.
- Nomi file riservati di Windows gestiti; regex dei nomi compilate una volta per lotto.
- Versione del progetto mostrata nell'intestazione.

## 0.3.0

- Interfaccia grafica a pulsanti con avvio da `avvia_gui.bat`: revisione con editor
  integrato, esclusione reversibile, filtro con debounce, svuota lotto, preferenze salvate,
  barra di stato e registro operazioni.

## 0.2.0

- Flusso a lotti per la classe: codici casuali, mappa identità locale, file unico per
  l'agente IA, trascodifica della risposta nella tabella del docente, esclusione, test.

## 0.1.0

- Prototipo iniziale: anonimizzazione locale di testo/PDF/immagini con OCR, rapporto di
  revisione, prompt per l'agente senza voto automatico.
