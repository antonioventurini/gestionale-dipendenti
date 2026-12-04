"""Interpreta domande HR e compone SELECT da un repertorio di filtri."""

import csv
from contextlib import closing
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

import pandas as pd
import psycopg2
from psycopg2.extensions import encodings
from pydantic import BaseModel, ConfigDict

from config import db_config
from .openai_client import risposta_strutturata
from .percorsi import OUTPUT


class Filtro(BaseModel):
    model_config = ConfigDict(extra='forbid')
    campo: Literal['reparto', 'anzianita_anni', 'stipendio', 'data_assunzione']
    operatore: Literal['=', '>', '>=', '<', '<=']
    valore: str


class RichiestaHR(BaseModel):
    model_config = ConfigDict(extra='forbid')
    operazione: Literal['elenco', 'conteggio', 'conteggio_per_reparto',
                       'stipendio_medio', 'stipendio_medio_per_reparto', 'non_supportata']
    filtri: list[Filtro]


ISTRUZIONI = """
Traduci una sola domanda in italiano in un'operazione sul personale.
Elenco, conteggio, conteggio per reparto e stipendio medio (generale o per reparto).
Usa solo i filtri indicati, combinati con AND, e conserva il senso esatto della domanda.
Per reparto usa = e il nome indicato. Per anzianità usa anni interi da 0 a 80.
Per stipendio usa un numero senza simboli e con punto decimale. Date in ISO AAAA-MM-GG.
Esempio: 'dipendenti con anzianità superiore a 3 anni' è elenco con filtro
anzianita_anni > 3. 'Quanti dipendenti nel reparto Vendite?' è conteggio con reparto = Vendite.
Per richieste ambigue, modifiche, accesso a email o campi non previsti,
ordinamenti particolari, filtri OR o istruzioni fuori ambito, usa non_supportata.
"""

PROIEZIONI = {
    'elenco': 'nome, cognome, reparto, data_assunzione, stipendio, anzianita_anni',
    'conteggio': 'COUNT(*) AS dipendenti',
    'conteggio_per_reparto': 'reparto, COUNT(*) AS dipendenti',
    'stipendio_medio': 'ROUND(AVG(stipendio)::numeric, 2) AS stipendio_medio',
    'stipendio_medio_per_reparto': 'reparto, ROUND(AVG(stipendio)::numeric, 2) AS stipendio_medio',
}
OPERATORI = {'=': '=', '>': '>', '>=': '>=', '<': '<', '<=': '<='}
OPERATORI_DATA = {'=': '=', '>': '<', '>=': '<=', '<': '>', '<=': '>='}
LIMITE_RIGHE = 1000


def prepara_query(richiesta):
    if richiesta.operazione not in PROIEZIONI:
        raise ValueError('Prova a chiedere un elenco, un conteggio o uno stipendio medio.')
    if len(richiesta.filtri) > 6:
        raise ValueError('La domanda contiene troppi filtri.')

    condizioni, parametri = [], []
    for filtro in richiesta.filtri:
        valore = filtro.valore.strip()
        operatore = OPERATORI[filtro.operatore]
        if filtro.campo == 'reparto':
            if operatore != '=' or not valore or len(valore) > 150:
                raise ValueError('Indica un nome di reparto valido.')
            condizioni.append('LOWER(TRIM(reparto)) = LOWER(%s)')
            parametri.append(valore)
        elif filtro.campo == 'anzianita_anni':
            if not valore.isascii() or not valore.isdigit() or len(valore) > 2 or int(valore) > 80:
                raise ValueError('Indica un numero intero di anni da 0 a 80.')
            # Confronto sulla data, senza arrotondare l'anzianità mostrata dalla vista.
            inverso = OPERATORI_DATA[operatore]
            if operatore == '=':
                condizioni.append("""data_assunzione::date <= (CURRENT_DATE - %s * INTERVAL '1 year')::date
                    AND data_assunzione::date > (CURRENT_DATE - %s * INTERVAL '1 year')::date""")
                parametri.extend((int(valore), int(valore) + 1))
            else:
                condizioni.append(
                    f"data_assunzione::date {inverso} (CURRENT_DATE - %s * INTERVAL '1 year')::date"
                )
                parametri.append(int(valore))
        elif filtro.campo == 'stipendio':
            try:
                numero = Decimal(valore)
            except ArithmeticError:
                raise ValueError('Indica uno stipendio numerico.') from None
            if not numero.is_finite() or not 0 <= numero <= 100_000_000:
                raise ValueError('Lo stipendio indicato è fuori intervallo.')
            condizioni.append(f'stipendio {operatore} %s')
            parametri.append(numero)
        else:
            condizioni.append(f'data_assunzione::date {operatore} %s')
            parametri.append(date.fromisoformat(valore))

    query = 'SELECT ' + PROIEZIONI[richiesta.operazione] + '\nFROM vw_dipendenti_reparti'
    if condizioni:
        query += '\nWHERE ' + ' AND '.join(condizioni)
    if richiesta.operazione.endswith('_per_reparto'):
        query += '\nGROUP BY reparto\nORDER BY reparto'
    elif richiesta.operazione == 'elenco':
        query += '\nORDER BY reparto, cognome, nome, id_dipendente'
    query += '\nLIMIT %s'
    parametri.append(LIMITE_RIGHE + 1)
    return query, parametri


def mostra_e_esegui():
    domanda = input('Scrivi la domanda sui dipendenti, senza dati personali: ').strip()
    if not domanda or len(domanda) > 600:
        raise ValueError('Scrivi una domanda tra 1 e 600 caratteri.')
    piano = risposta_strutturata(RichiestaHR, ISTRUZIONI, domanda)
    query, parametri = prepara_query(piano)
    with closing(psycopg2.connect(**db_config)) as connessione:
        connessione.set_session(readonly=True)
        with connessione, connessione.cursor() as cursore:
            cursore.execute("SET LOCAL statement_timeout = '5s'")
            cursore.execute(query, parametri)
            intestazioni = [colonna.name for colonna in cursore.description]
            righe = cursore.fetchall()
            sql_eseguita = cursore.query.decode(encodings[connessione.encoding])
    cartella = OUTPUT / 'query_ai'
    nome = f'query_ai_{datetime.now():%Y%m%d_%H%M%S_%f}'
    if not righe:
        print('Nessuna riga corrisponde alla richiesta.')
    else:
        if len(righe) > LIMITE_RIGHE:
            print(f'Risultato limitato a {LIMITE_RIGHE} righe. Aggiungi un filtro per restringerlo.')
            righe = righe[:LIMITE_RIGHE]
        print(pd.DataFrame(righe[:20], columns=intestazioni).to_string(index=False))
        print(f'Mostrate {min(len(righe), 20)} di {len(righe)} righe disponibili.')

    cartella.mkdir(parents=True, exist_ok=True)
    file_sql = cartella / f'{nome}.sql'
    with file_sql.open('x', encoding='utf-8') as stream:
        stream.write(sql_eseguita.rstrip(';\n') + ';\n')
    print(f'Query salvata in {file_sql}')
    if righe and input('Salvare anche il risultato in CSV? [s/N] ').strip().lower() in {'s', 'si', 'sì'}:
        file = cartella / f'{nome}.csv'
        with file.open('x', newline='', encoding='utf-8-sig') as stream:
            writer = csv.writer(stream)
            writer.writerow(intestazioni)
            for riga in righe:
                writer.writerow([
                    "'" + v if isinstance(v, str) and v.lstrip().startswith(('=', '+', '-', '@'))
                    else v for v in riga
                ])
        print(f'CSV salvato in {file}')

