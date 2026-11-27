# Gestionale dipendenti

**Project work di Antonio Venturini · Corso Data & AI di PRONEXUS**

Un gestionale da terminale per consultare, aggiornare e analizzare i dati dei dipendenti. Il progetto nasce durante le tre settimane del corso e segue lo stesso dato lungo un percorso completo: dall’inserimento in un CSV al caricamento in PostgreSQL, fino alla produzione di grafici e alla verifica dei risultati.

La finalità è didattica. La parte già sviluppata integra Python, SQL, Pandas e strumenti di visualizzazione. Il machine learning e l’uso di API per modelli linguistici (LLM) sono direzioni di sviluppo previste per il percorso.

## Come funziona

Il gestionale è il punto di ingresso. I dati operativi risiedono in PostgreSQL. Da lì partono due percorsi: i grafici generati direttamente dalle **viste SQL** e l’analisi esplorativa nel **notebook Jupyter**.

```mermaid
flowchart LR
    A["Gestionale o CSV preparato a mano"] --> B["CSV di ingresso"]
    B --> C["ETL: estrazione, pulizia e caricamento"]
    C --> D[("PostgreSQL")]
    D --> E["Viste SQL"]
    E -->|"pandas.read_sql()"| F["Grafici PNG in output/"]
    D -->|"Esportazione dal menu"| G["CSV di analisi"]
    G --> H["Notebook Jupyter"]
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
| **7** | Pulisce e importa il CSV in PostgreSQL tramite l’ETL. |
| **8** | Esporta i dati in CSV per l’analisi nel notebook. |
| **9** | Chiude il gestionale. |
| **10** | Mostra i risultati delle viste analitiche nel terminale. |
| **11** | Genera i tre grafici del laboratorio e li salva in `output/`. |
| **12** | Confronta i dati delle tabelle con i risultati delle viste. |
| **13** | Esegue in sequenza importazione, controlli e generazione dei grafici. |

### Importare nuovi dipendenti

Puoi inserire i dati dal menu con l’opzione **5** oppure preparare un file `data/nuovi_dipendenti.csv`. In entrambi i casi, l’opzione **7** avvia il caricamento in PostgreSQL.

Il CSV usa queste intestazioni, con la virgola come separatore e le date in formato `AAAA-MM-GG`:

```csv
nome,cognome,email,data_assunzione,stipendio,reparto
Ada,Rossi,ada.rossi@example.invalid,2024-03-15,32000,IT
```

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

L’opzione **13** riunisce il flusso. Verifica le viste, importa `data/nuovi_dipendenti.csv` se presente, controlla che l’aumento delle righe nel database corrisponda agli inserimenti, poi ripete la riconciliazione e genera i tre PNG. Se il CSV manca, può comunque controllare i dati già presenti e aggiornare i grafici. Se i grafici falliscono dopo la conferma dell’importazione, usa l’opzione **11** per ripetere soltanto la visualizzazione.

## Struttura del repository

| Percorso | Contenuto |
| --- | --- |
| [gestionale.py](gestionale.py) | Avvio del menu da terminale. |
| [src/](src/) | Codice del gestionale, ETL, controlli e grafici. |
| [sql/](sql/) | Definizioni delle viste e query di verifica e analisi. |
| [notebooks/](notebooks/) | Notebook di analisi esplorativa. |
| `data/` | CSV locali di ingresso, esportazione e archivio. |
| `output/` | Grafici PNG generati dal programma. |
| [requirements.txt](requirements.txt) | Dipendenze Python. |

## Diario di sviluppo

Il diario parte dal primo aggiornamento documentato. Le prossime giornate verranno aggiunte in alto, con una sintesi del lavoro e del risultato ottenuto.

| Data | Attività | Risultato |
| --- | --- | --- |
| **27 novembre 2026** | Visualizzazione dalle viste e consolidamento del flusso Python–SQL. | Corrette le viste di analisi, aggiunti i grafici e i controlli di riconciliazione. Verificati su dati di prova l’importazione, il blocco delle email duplicate e la generazione dei sei PNG. |

<!-- Per ogni nuova giornata, aggiungi una riga sopra la voce più recente:
| **GG mese AAAA** | Argomento o attività svolta | Risultato ottenuto o verifica eseguita |
-->
