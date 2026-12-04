# Gestionale dipendenti

**Project work di Antonio Venturini · Corso Data & AI di PRONEXUS**

Un gestionale da terminale per consultare, aggiornare e analizzare i dati dei dipendenti. Il progetto nasce durante le tre settimane del corso e segue lo stesso dato lungo un percorso completo: dall’inserimento in un CSV al caricamento in PostgreSQL, fino alla produzione di grafici e alla verifica dei risultati.

La finalità è didattica. La parte già sviluppata integra Python, SQL, Pandas e strumenti di visualizzazione. I laboratori della terza settimana aggiungono un dataset sintetico per il machine learning e un’interfaccia in italiano per interrogare le viste con l’aiuto di GPT.

## Come funziona

Il gestionale è il punto di ingresso. I dati operativi risiedono in PostgreSQL. Le **viste SQL** alimentano i grafici e le interrogazioni guidate da GPT. Il **notebook Jupyter** consente di esplorare i dati e valutare i modelli di machine learning.

```mermaid
flowchart LR
    A["Gestionale o CSV preparato a mano"] --> B["CSV di ingresso"]
    B --> C["ETL: estrazione, pulizia e caricamento"]
    C --> D[("PostgreSQL")]
    D --> E["Viste SQL"]
    E -->|"pandas.read_sql()"| F["Grafici PNG in output/"]
    D -->|"Esportazione dal menu"| G["CSV di analisi"]
    G --> H["Notebook di analisi"]
    E --> I["Menu 14 · Domande in italiano"]
    D --> L["Notebook di machine learning"]
```

## Installazione e avvio

Servono **Python 3.14** (versione di riferimento del progetto), un server **PostgreSQL** raggiungibile e un database che contenga già le tabelle `dipendente` e `dipartimento`. I file SQL del repository definiscono le viste e le query di analisi a partire da queste tabelle. Il progetto è stato sviluppato in Visual Studio Code.

1. Scarica o clona il repository e apri un terminale nella cartella del progetto. Su Windows, da PowerShell, crea un ambiente virtuale e installa le dipendenze.

   ```powershell
   py -3.14 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

   Su macOS usa `python3 -m venv .venv` e sostituisci `.\.venv\Scripts\python.exe` con `.venv/bin/python` nei comandi successivi.

2. Duplica [config.exemple.py](config.exemple.py) con il nome `config.py` nella cartella principale. Inserisci i parametri della tua connessione.

   ```python
   db_config = {
       "host": "localhost",
       "database": "nome_database",
       "user": "nome_utente",
       "password": "password_locale",
       "port": "5432",
   }
   ```

   Il repository include il modello. Il file `config.py` con le credenziali effettive è escluso tramite `.gitignore`.

3. In DBeaver, collegati allo stesso database indicato in `config.py`. Esegui [verifica_schema.sql](sql/verifica_schema.sql) per controllare tabelle e tipi di dato, poi [views_analitiche.sql](sql/views_analitiche.sql) per creare o aggiornare le tre viste.

4. Avvia il gestionale. Se la connessione riesce, il menu compare nel terminale.

   ```powershell
   .\.venv\Scripts\python.exe gestionale.py
   ```

## Il menu

| Opzione | Funzione |
| :---: | --- |
| **1** | Elenca i dipendenti in ordine di reparto. |
| **2** | Cerca un dipendente per cognome. |
| **3** | Cerca i dipendenti di un reparto. |
| **4** | Calcola lo stipendio medio del reparto selezionato. |
| **5** | Registra nuovi dipendenti nel CSV locale. |
| **6** | Applica una variazione percentuale agli stipendi dei dipendenti assunti nel 2020. |
| **7** | Importa in PostgreSQL il CSV manuale oppure il lotto sintetico. |
| **8** | Esporta i dati in CSV per l’analisi nel notebook. |
| **9** | Chiude il gestionale. |
| **10** | Mostra i risultati delle viste analitiche nel terminale. |
| **11** | Genera i tre grafici del laboratorio e li salva in `output/`. |
| **12** | Confronta i dati delle tabelle con i risultati delle viste. |
| **13** | Esegue in sequenza importazione, controlli e generazione dei grafici. |
| **14** | Interpreta domande in italiano e interroga le viste con una query in sola lettura. |

### Importare nuovi dipendenti

Puoi inserire i dati dal menu con l’opzione **5** oppure preparare un file `data/nuovi_dipendenti.csv`. In entrambi i casi, l’opzione **7** avvia il caricamento in PostgreSQL.

Per il CSV manuale puoi usare queste intestazioni, con la virgola come separatore e le date in formato `AAAA-MM-GG`:

```csv
nome,cognome,email,data_assunzione,stipendio,reparto
Ada,Rossi,ada.rossi@example.invalid,2024-03-15,32000,IT
```

L’ETL accetta anche il campo `id_dipartimento`. Se il CSV contiene sia l’ID sia il nome del reparto, verifica che corrispondano in PostgreSQL.

La riga è illustrativa. Sostituisci `IT` con un reparto esistente nel tuo database.

L’ETL rimuove le righe vuote e i duplicati identici, verifica i campi, risolve il reparto e controlla le email. Un reparto inesistente o ambiguo, un campo obbligatorio mancante o un’email già presente interrompe il caricamento. Dopo un’importazione riuscita, il CSV viene rinominato con data e ora, per esempio `nuovi_dipendenti_importati_20261127_093000_123456.csv`.

### Analizzare i dati

**Nel notebook.** Usa l’opzione **8** per creare `data/dipendenti_analisi.csv`, poi apri [analisi_dipendenti.ipynb](notebooks/analisi_dipendenti.ipynb). Il notebook mostra come ispezionare il dataset, normalizzare colonne e valori, convertire date e stipendi, rimuovere duplicati identici e segnalare anomalie. L’analisi include la distribuzione degli stipendi, un boxplot per individuare possibili valori anomali, i conteggi per reparto e le assunzioni per anno.

**Dalle viste SQL.** L’opzione **11** legge gli aggregati da PostgreSQL con `pandas.read_sql()` tramite SQLAlchemy e psycopg2. Matplotlib salva i risultati in `output/`.

| Grafico | Domanda a cui risponde | Vista SQL |
| --- | --- | --- |
| Barre orizzontali | Quali reparti hanno lo stipendio medio più alto? | `vw_riepilogo_reparti` |
| Torta | Quale quota dei dipendenti assegnati appartiene a ciascun reparto? | `vw_riepilogo_reparti` |
| Linea | In quali anni sono stati assunti i dipendenti presenti in tabella? | `vw_trend_assunzioni` |

Per generare anche gli esercizi di approfondimento, usa:

```powershell
.\.venv\Scripts\python.exe -m src.visualizzazione --extra
```

Il comando aggiunge un boxplot degli stipendi per reparto, una heatmap della correlazione tra stipendio e anzianità e un grafico a doppio asse per confrontare numero di dipendenti e stipendio medio. In una lezione di visualizzazione, gli stessi riepiloghi possono servire come base per mostrare in Power BI come si filtra ed esplora un report interattivo.

### Verificare i dati ed eseguire la pipeline

L’opzione **12** esegue i [controlli di riconciliazione](sql/riconciliazione.sql). Verifica che il totale del riepilogo per reparto e il numero di righe nella vista di dettaglio coincidano con i dipendenti associati a un reparto valido. Controlla anche che la somma delle assunzioni per anno corrisponda al numero di dipendenti con una data di assunzione valorizzata. Il resoconto mostra quanti dipendenti sono senza reparto valido e quanti gruppi di email duplicate sono presenti. Questi ultimi due conteggi servono a individuare anomalie da esaminare.

L’opzione **13** riunisce il flusso. Verifica le viste, importa il prossimo CSV disponibile, controlla che l’aumento delle righe nel database corrisponda agli inserimenti, poi ripete la riconciliazione e genera i tre PNG. Se il CSV manca, può comunque controllare i dati già presenti e aggiornare i grafici. Se i grafici falliscono dopo la conferma dell’importazione, usa l’opzione **11** per ripetere soltanto la visualizzazione.

## Laboratori della settimana 3

### Configurare OpenAI e Jupyter

Dalla radice del progetto installa le dipendenze aggiornate e avvia Jupyter usando l’interprete dell’ambiente virtuale. Su Windows, da PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m notebook
```

Copia [config_openai.exemple.py](config_openai.exemple.py) come `config_openai.py` e inserisci la tua chiave in `OPENAI_API_KEY`. Il modello predefinito è `gpt-5-mini`. Puoi cambiarlo con un modello disponibile nel tuo progetto API che supporti le risposte strutturate. Il file con la chiave è escluso da Git. In alternativa puoi usare le variabili d’ambiente `OPENAI_API_KEY` e `OPENAI_MODEL`.

Per la prima connessione vedi il [quickstart OpenAI](https://developers.openai.com/api/docs/quickstart). L’API interpreta le richieste usando il formato descritto nella [guida alle risposte strutturate](https://developers.openai.com/api/docs/guides/structured-outputs).

### 1. Generare e importare 10.000 dipendenti sintetici

1. Apri [01_generazione_dipendenti_gpt.ipynb](notebooks/01_generazione_dipendenti_gpt.ipynb). La prima parte mostra le [colonne effettive di PostgreSQL](sql/colonne_progetto.sql) e gli ID correnti dei reparti. Verifica `UNITA_STIPENDIO` e usa il database di laboratorio. Il notebook si aspetta un `dipartimento.budget` numerico e un `dipartimento.id` automatico per i nuovi record.
2. GPT genera un catalogo fittizio al primo avvio. Il notebook indica se ha usato l’API o se ha riutilizzato `data/catalogo_sintetico.json`. Python prepara le 10.000 righe. Se avevi già generato il CSV della prima versione, mantiene le righe già create.
3. Controlla l’anteprima. Il budget proposto copre gli stipendi annualizzati con un margine del 25% e un minimo di 100.000 euro. Per creare i 15 reparti mancanti e aggiornare i budget imposta `APPLICA_REPARTI_E_BUDGET = True` nella cella finale. Il notebook rilegge gli ID effettivi e salva `data/dipendenti_sintetici_10000.csv` con `id_dipartimento` e il nome `reparto`, usato dall’ETL per verificare la corrispondenza.
4. Avvia il gestionale e scegli **7** o **13**. Il lotto sintetico è riconosciuto dal nome. Se è presente anche `data/nuovi_dipendenti.csv`, viene importato prima quello e puoi selezionare di nuovo **7** per il lotto sintetico. Dopo un’importazione riuscita, il file caricato viene archiviato con data e ora. Se hai già una vecchia copia dello stesso lotto in `nuovi_dipendenti.csv`, tieni un solo file in attesa.

### 2. Addestrare e valutare i modelli

Dopo l’importazione apri [02_machine_learning_dipendenti.ipynb](notebooks/02_machine_learning_dipendenti.ipynb). Il notebook legge da PostgreSQL le tabelle `dipendente` e `dipartimento`, collegate tramite `dipendente.id_dipartimento = dipartimento.id`. Controlla che il lotto sintetico importato abbia 10.000 record associati a un reparto.

L’esercizio confronta una baseline, la regressione logistica, un albero decisionale e una Random Forest sulla classificazione **stipendio sopra la mediana**. Mostra accuracy, precision, recall e F1 e salva la matrice di confusione della Random Forest in `output/matrice_confusione_random_forest.png`.

Per provare anche la **regressione**, imposta `ESEGUI_REGRESSIONE = True`. In questo caso il modello stima l’importo dello stipendio e il notebook riporta MAE, RMSE e R². La relazione salariale è simulata e serve per imparare a preparare e valutare un modello.

### 3. Interrogare il gestionale in italiano

Scegli **14** e prova una domanda come «Mostrami i dipendenti con anzianità superiore a 3 anni» oppure «Quanti dipendenti ci sono nel reparto Vendite?».

Il modello riceve la domanda e la interpreta come operazione e filtri. Python costruisce una `SELECT` parametrizzata sulle viste, la esegue in sola lettura e mostra subito il risultato. Il gestionale salva in automatico il file SQL in `output/query_ai/`. Da lì puoi salvare anche il CSV dei risultati, fino a 1.000 righe. Per le domande puoi usare reparto, anzianità in anni interi, stipendio o data di assunzione.

### Pubblicare l’aggiornamento

Copia il contenuto del pacchetto nella radice del repository Windows. I file di avvio, `src/gestionale.py`, `requirements.txt`, `.gitignore` e README possono avere modifiche locali da unire. La chiave OpenAI e le credenziali PostgreSQL vanno nei rispettivi file locali. Controlla che il commit contenga il modello `config_openai.exemple.py` e i due notebook, insieme agli altri file di progetto aggiornati.


## Struttura del repository

| Percorso | Contenuto |
| --- | --- |
| [gestionale.py](gestionale.py) | Avvio del menu da terminale. |
| [src/](src/) | Codice del gestionale, ETL, controlli e grafici. |
| [sql/](sql/) | Definizioni delle viste e query di verifica e analisi. |
| [notebooks/](notebooks/) | Notebook di analisi esplorativa, generazione sintetica e machine learning. |
| `data/` | CSV locali di ingresso, esportazione e archivio. |
| `output/` | Grafici PNG generati dal programma. |
| [requirements.txt](requirements.txt) | Dipendenze Python. |

## Diario di sviluppo

Il diario parte dal primo aggiornamento documentato. Le prossime giornate verranno aggiunte in alto, con una sintesi del lavoro e del risultato ottenuto.

| Data | Attività | Risultato |
| --- | --- | --- |
| **3 dicembre 2026** | Dati sintetici, machine learning e interrogazioni in italiano. | Collegati CSV e reparti tramite gli ID PostgreSQL. Il modello ML legge il lotto importato e il gestionale salva le query dell’opzione 14. |
| **27 novembre 2026** | Visualizzazione dalle viste e consolidamento del flusso Python–SQL. | Corrette le viste di analisi, aggiunti i grafici e i controlli di riconciliazione. Verificati su dati di prova l’importazione, il blocco delle email duplicate e la generazione dei sei PNG. |

<!-- Per ogni nuova giornata, aggiungi una riga sopra la voce più recente:
| **GG mese AAAA** | Argomento o attività svolta | Risultato ottenuto o verifica eseguita |
-->
