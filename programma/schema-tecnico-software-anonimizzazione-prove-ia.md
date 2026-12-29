# Schema tecnico — Software locale di anonimizzazione e analisi assistita delle prove

> **Documento storico di progetto (dicembre 2026).** Descrive l'impianto iniziale del
> prototipo; per l'uso e lo stato attuale fanno fede `README.md`, `GUIDA_RAPIDA.md` e
> `CHANGELOG.md`.

## 1. Obiettivo

Realizzare un'applicazione che consenta al docente di:

1. importare una prova svolta da uno studente;
2. estrarne il testo in locale;
3. individuare e rimuovere o sostituire i dati identificativi;
4. sottoporre il risultato a controllo umano;
5. far analizzare il testo anonimizzato da un agente IA, preferibilmente locale;
6. ricevere segnalazioni e feedback, mantenendo al docente la decisione finale sul voto.

Il sistema non deve assegnare automaticamente il voto né trasmettere all'agente informazioni che permettano di identificare lo studente.

## 2. Principi di progettazione

- **Local-first:** acquisizione, OCR, anonimizzazione e archivio delle corrispondenze restano sul computer del docente o su un server controllato dalla scuola.
- **Separazione dei domini:** identità dello studente e contenuto inviato all'IA devono restare separati.
- **Minimizzazione:** all'agente viene inviato solo il testo necessario, senza scansione originale, metadati o informazioni di contesto non indispensabili.
- **Controllo umano obbligatorio:** nessun invio e nessuna valutazione senza revisione del docente.
- **Nessuna delega del voto:** l'agente segnala possibili errori e propone feedback; il voto è deciso dal docente.
- **Tracciabilità senza esposizione:** registrare le operazioni tecniche senza conservare nei log il contenuto integrale delle prove o l'identità degli studenti.
- **Cancellazione programmata:** copie temporanee, anteprime e risultati devono avere tempi di conservazione definiti.

## 3. Architettura generale

```text
Prova cartacea o digitale
        |
        v
[1. Acquisizione locale]
        |
        v
[2. OCR / estrazione testo]
        |
        v
[3. Pulizia metadati e normalizzazione]
        |
        v
[4. Rilevamento dati identificativi]
        |
        v
[5. Anonimizzazione e sostituzioni]
        |
        v
[6. Controllo qualità automatico]
        |
        v
[7. Revisione e conferma del docente]
        |
        +------------------------------+
        |                              |
        v                              v
[8A. Agente IA locale]       [8B. Agente IA esterno approvato]
        |                              |
        +--------------+---------------+
                       v
[9. Feedback strutturato]
                       |
                       v
[10. Verifica docente e decisione sul voto]
                       |
                       v
[11. Cancellazione o archiviazione controllata]
```

## 4. Componenti

### 4.1 Interfaccia docente

Funzioni principali:

- importazione di PDF, immagini o documenti di testo;
- visualizzazione affiancata di originale e testo anonimizzato;
- evidenziazione delle parti rimosse o sostituite;
- possibilità di correggere manualmente l'anonimizzazione;
- selezione della griglia di valutazione;
- pulsante esplicito di conferma prima dell'analisi IA;
- visualizzazione del feedback in forma strutturata;
- registrazione della decisione finale del docente, separata dal suggerimento dell'IA.

L'interfaccia deve impedire l'invio se restano avvisi critici non risolti.

### 4.2 Acquisizione e OCR

Ingressi supportati:

- scansioni PDF;
- fotografie di prove cartacee;
- documenti DOCX, ODT o TXT;
- risposte già digitali esportate da una piattaforma scolastica.

Elaborazioni locali:

- correzione dell'orientamento;
- miglioramento del contrasto;
- OCR in italiano;
- conservazione temporanea delle coordinate delle parole per permettere la revisione;
- segnalazione delle parti con bassa affidabilità OCR.

La scansione originale non deve essere inviata all'agente esterno. Se l'agente è locale, è comunque preferibile lavorare sul testo trascritto.

### 4.3 Pulizia dei metadati

Prima di qualsiasi esportazione devono essere rimossi:

- autore e ultimo modificatore;
- nome del file originale, se contiene dati personali;
- date e orari non necessari;
- posizione geografica;
- identificativi del dispositivo;
- revisioni, commenti e cronologia del documento;
- miniature e anteprime incorporate;
- eventuali allegati nascosti.

Il file temporaneo deve ricevere un nome casuale privo di riferimenti allo studente, alla classe o alla scuola.

### 4.4 Motore di rilevamento dei dati identificativi

Il rilevamento deve combinare più metodi, perché nessuno è sufficiente da solo.

#### Regole deterministiche

Ricerca di:

- codici fiscali;
- indirizzi e-mail;
- numeri di telefono;
- date di nascita;
- codici studente e matricole;
- indirizzi;
- URL personali;
- intestazioni ricorrenti delle prove;
- nomi di scuola, classe, sezione e docente, se non necessari.

#### Riconoscimento di entità

Un modello locale di Named Entity Recognition per l'italiano individua:

- persone;
- luoghi;
- organizzazioni;
- date;
- eventi potenzialmente identificativi.

#### Dizionario locale della classe

Il docente può caricare localmente un elenco di nomi e cognomi da cercare nel testo. L'elenco:

- resta esclusivamente nel dominio locale;
- non viene inviato all'agente;
- viene cifrato a riposo;
- viene cancellato secondo la procedura stabilita dalla scuola.

Il sistema deve riconoscere anche varianti, diminutivi, errori OCR e forme possessive.

#### Analisi semantica locale

Un modello linguistico locale può segnalare passaggi potenzialmente identificativi, per esempio:

- episodi familiari specifici;
- condizioni di salute;
- disabilità, DSA, BES, PEI o PDP;
- religione o convinzioni personali;
- situazioni economiche o familiari;
- esperienze uniche che rendono riconoscibile lo studente nel contesto della classe.

Il modello semantico deve soltanto segnalare i passaggi: la decisione sulla rimozione spetta al docente.

### 4.5 Anonimizzazione

Strategie disponibili:

- **rimozione:** eliminazione completa del dato;
- **generalizzazione:** sostituzione con una categoria generica, ad esempio `[FAMILIARE]`, `[LUOGO]`, `[DATA]`;
- **sostituzione coerente:** uso dello stesso segnaposto per riferimenti ripetuti alla stessa entità;
- **riscrittura controllata:** riformulazione di un passaggio personale quando la semplice rimozione renderebbe il testo incomprensibile.

Non devono essere usati pseudonimi derivati da nome, cognome, matricola, codice fiscale o altri dati personali.

Se è necessario collegare internamente prova e studente, la corrispondenza deve:

- usare un identificativo casuale generato localmente;
- restare fuori dal testo inviato all'agente;
- essere conservata in un archivio separato e cifrato;
- essere accessibile solo al docente autorizzato e, secondo le regole dell'istituto, al dirigente;
- non essere trasmessa al fornitore IA.

### 4.6 Controllo qualità

Prima della revisione docente, il sistema esegue controlli automatici:

- nuova scansione del testo anonimizzato;
- ricerca di nomi presenti nel dizionario locale;
- verifica di codici, e-mail, telefoni e date;
- controllo dei metadati del file temporaneo;
- segnalazione di passaggi semanticamente sensibili;
- calcolo di un livello di rischio: basso, medio, alto;
- blocco dell'invio in presenza di rischio alto non risolto.

Il punteggio di rischio è un supporto operativo, non una garanzia di anonimizzazione.

### 4.7 Revisione del docente

Il docente deve poter:

- confrontare originale e versione anonimizzata;
- accettare o modificare ogni sostituzione;
- rimuovere ulteriori passaggi;
- verificare che il significato didattico della risposta non sia stato alterato;
- confermare esplicitamente che il testo può essere analizzato.

La conferma deve essere registrata con data, ora e versione del testo approvato, senza includere nei log il contenuto della prova.

### 4.8 Agente IA

#### Modalità preferita: agente locale

- modello eseguito sul computer del docente o su server scolastico;
- nessuna trasmissione a fornitori esterni;
- rete disattivabile durante l'analisi;
- aggiornamenti del modello separati dai dati degli studenti;
- registro locale delle versioni di software e modello.

#### Modalità alternativa: agente esterno approvato

Consentita solo se l'istituto ha verificato:

- accordo sul trattamento dei dati;
- trattamento nello Spazio economico europeo, secondo le indicazioni applicabili;
- divieto di addestramento sui contenuti inviati;
- tempi di conservazione e cancellazione;
- sub-responsabili del trattamento;
- misure di sicurezza;
- impossibilità per il fornitore di reidentificare gli studenti;
- registrazione dell'iniziativa secondo le procedure scolastiche e del DM 215/2026.

L'applicazione deve mostrare chiaramente se l'analisi avverrà in locale o presso un servizio esterno.

### 4.9 Prompt e formato dell'analisi

All'agente vengono forniti soltanto:

- testo anonimizzato;
- consegna della prova, ripulita da riferimenti identificativi;
- griglia o criteri di valutazione;
- istruzioni sul formato della risposta.

Esempio di istruzione:

> Analizza le risposte esclusivamente rispetto alla griglia fornita. Segnala possibili errori, omissioni e passaggi da ricontrollare. Non attribuire un voto finale e non fare inferenze sull'identità, sulla personalità, sulle emozioni o sulle condizioni dello studente. Indica il livello di incertezza delle tue osservazioni.

Formato di uscita consigliato:

```json
{
  "osservazioni": [
    {
      "domanda": "1",
      "tipo": "possibile_errore",
      "evidenza_testuale": "...",
      "criterio_griglia": "...",
      "spiegazione": "...",
      "incertezza": "media",
      "richiede_controllo_docente": true
    }
  ],
  "punti_di_forza": [],
  "omissioni_possibili": [],
  "feedback_proposto": "...",
  "avvertenze": []
}
```

L'agente non deve ricevere PEI, PDP, diagnosi, voti precedenti o informazioni sul percorso dello studente, salvo una specifica procedura autorizzata e strettamente necessaria.

### 4.10 Revisione del feedback e voto

Il docente:

1. legge integralmente la prova;
2. confronta le osservazioni dell'agente con la griglia;
3. accetta, modifica o respinge ogni segnalazione;
4. corregge eventuali errori dell'IA;
5. assegna personalmente il voto;
6. approva il feedback da restituire allo studente.

Il sistema deve distinguere graficamente:

- osservazioni generate dall'IA;
- modifiche introdotte dal docente;
- valutazione finale del docente.

## 5. Sicurezza

- cifratura dei dati a riposo;
- autenticazione del docente;
- blocco automatico della sessione;
- separazione tra archivio identità, prove originali e testi anonimizzati;
- permessi minimi per ciascun utente;
- backup cifrati;
- cancellazione sicura dei file temporanei;
- log tecnici senza contenuti delle prove;
- aggiornamenti firmati e verificabili;
- disattivazione della telemetria contenente dati degli studenti;
- modalità offline per l'intera procedura locale.

## 6. Conservazione e cancellazione

Definire per ciascuna categoria:

| Categoria | Conservazione proposta |
|---|---|
| Prova originale | Secondo le regole scolastiche già vigenti |
| Copia OCR temporanea | Cancellazione al termine della sessione o entro un termine breve |
| Testo anonimizzato | Solo per il tempo necessario alla correzione |
| Corrispondenza studente-codice | Separata, cifrata e cancellata secondo la procedura dell'istituto |
| Feedback IA | Conservato solo se utile e approvato dal docente |
| Log tecnici | Limitati a operazioni, tempi, versioni ed errori |

La cancellazione deve comprendere copie temporanee, cache, anteprime e backup secondo tempi documentati.

## 7. Test e validazione

Prima dell'uso reale, il software deve essere provato con prove sintetiche contenenti:

- nomi e cognomi;
- diminutivi ed errori di ortografia;
- codici fiscali ed e-mail;
- riferimenti a familiari e luoghi;
- informazioni sanitarie o scolastiche sensibili;
- grafia difficile e OCR imperfetto;
- metadati nascosti;
- combinazioni di dettagli indirettamente identificativi.

Indicatori da misurare:

- percentuale di dati identificativi individuati;
- numero di falsi negativi;
- numero di rimozioni eccessive;
- accuratezza OCR;
- frequenza con cui l'agente segnala errori inesistenti;
- frequenza con cui trascura errori reali;
- differenze di prestazione tra tipi di prova e discipline.

Nessun test può dimostrare da solo che ogni futura prova sarà perfettamente anonimizzata: la revisione docente resta obbligatoria.

## 8. Possibile stack tecnico

Una prima versione potrebbe usare:

- **Interfaccia desktop o web locale:** applicazione installata sul computer del docente o accessibile solo nella rete scolastica.
- **OCR:** motore OCR locale con supporto italiano.
- **Estrazione documenti:** librerie locali per PDF e formati Office.
- **Rilevamento entità:** regole deterministiche più modello NER italiano eseguito in locale.
- **Analisi semantica:** modello linguistico locale di dimensioni contenute.
- **Agente di correzione:** modello locale più capace, oppure servizio esterno approvato.
- **Database:** archivio locale cifrato, con tabelle separate per identità, documenti e log.
- **Gestione segreti:** portachiavi del sistema operativo o archivio cifrato equivalente.

La scelta dei modelli deve dipendere da hardware disponibile, qualità in italiano, licenza, possibilità di funzionamento offline e verificabilità degli aggiornamenti.

## 9. Flusso operativo per il docente

1. Importa la prova.
2. Controlla la trascrizione OCR.
3. Esamina le parti segnalate come identificative.
4. Approva o corregge l'anonimizzazione.
5. Seleziona consegna e griglia.
6. Avvia l'analisi locale o esterna approvata.
7. Verifica ogni osservazione dell'agente.
8. Decide il voto e approva il feedback.
9. Chiude la sessione e avvia la cancellazione dei temporanei.

## 10. Condizioni organizzative

Prima dell'uso per prove che concorrono al voto, l'istituto dovrebbe definire:

- finalità e limiti della procedura;
- strumenti e modelli autorizzati;
- ruoli di dirigente, docente e DPO;
- valutazione d'impatto sulla protezione dei dati, se richiesta;
- informazione a studenti e famiglie secondo le regole applicabili;
- tempi di conservazione e cancellazione;
- gestione degli errori e delle contestazioni;
- formazione dei docenti;
- divieto di usare account personali non approvati per l'agente esterno;
- registrazione dell'iniziativa secondo le procedure previste dal DM 215/2026.

## 11. Limiti

- L'anonimizzazione automatica può produrre falsi negativi.
- Un testo privo di nome può restare riconoscibile per contenuto o contesto.
- L'agente può segnalare errori inesistenti o non vedere errori reali.
- La qualità del feedback dipende dalla griglia e dalla chiarezza della consegna.
- Il software riduce i rischi, ma non sostituisce la valutazione giuridica e organizzativa dell'istituto.
- La responsabilità della valutazione finale resta del docente.

## 12. Versione minima realizzabile

Per un primo prototipo:

1. importazione PDF o immagine;
2. OCR locale;
3. rimozione metadati;
4. rilevamento con regole, dizionario locale e NER italiano;
5. anteprima con evidenziazione e correzione manuale;
6. esportazione del solo testo anonimizzato;
7. analisi tramite modello locale;
8. feedback strutturato senza voto automatico;
9. cancellazione dei file temporanei;
10. test esclusivamente con prove sintetiche.

Solo dopo la validazione del prototipo e la definizione della procedura scolastica si dovrebbe valutare l'uso con prove reali.
