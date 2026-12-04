from pathlib import Path
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
import pandas as pd
import psycopg2
from psycopg2 import Error
from psycopg2.extras import execute_batch

from config import db_config
from .controlli import riconciliazione, verifica_view
from .percorsi import CSV_SINTETICO, FILE_CSV
from .schema_db import CAMPI_DIPENDENTE, FK_REPARTO, leggi_colonne, verifica_colonne

# L'opzione 5 usa ancora il formato a nomi.
COLONNE = [*CAMPI_DIPENDENTE, 'reparto']


def estrai_dati(file_csv):
    return pd.read_csv(file_csv, dtype=str, keep_default_na=False, encoding='utf-8-sig')


def trasforma_dati(df):
    df = df.copy()
    df.columns = df.columns.str.strip().str.lower().str.replace(r'\s+', '_', regex=True)
    reparti = [c for c in (FK_REPARTO, 'reparto') if c in df.columns]
    if not set(CAMPI_DIPENDENTE).issubset(df.columns) or df.columns.duplicated().any() or not reparti:
        raise ValueError('Intestazioni CSV non valide: servono nome, cognome, email, '
                         'data_assunzione, stipendio e id_dipartimento oppure reparto.')

    colonne = [*CAMPI_DIPENDENTE, *reparti]
    df = df[colonne].apply(lambda colonna: colonna.str.strip())
    df = df.loc[~df.eq('').all(axis=1)].copy()
    for colonna in ('stipendio', 'data_assunzione', *reparti):
        df[colonna] = df[colonna].astype(object)

    for indice, riga in df.iterrows():
        try:
            if any(not riga[c] for c in CAMPI_DIPENDENTE) or not any(riga[c] for c in reparti):
                raise ValueError('Campo mancante')
            if FK_REPARTO in reparti:
                codice = riga[FK_REPARTO]
                if not codice or not codice.isascii() or not codice.lstrip('-').isdigit():
                    raise ValueError('id_dipartimento deve essere un numero intero presente nel database')
                df.at[indice, FK_REPARTO] = int(codice)
            stipendio = Decimal(riga['stipendio'].replace(',', '.'))
            if not stipendio.is_finite() or stipendio <= 0:
                raise ValueError('Stipendio non valido')
            df.at[indice, 'stipendio'] = stipendio
            df.at[indice, 'data_assunzione'] = date.fromisoformat(riga['data_assunzione'])
        except (ValueError, InvalidOperation) as errore:
            raise ValueError(f'Record CSV {indice + 1}: {errore}') from errore

    return df.drop_duplicates().reset_index(drop=True)


def carica_dati(connessione, df):
    query_insert = """
        INSERT INTO dipendente
        (nome, cognome, email, data_assunzione, stipendio, id_dipartimento)
        VALUES (%s, %s, %s, %s, %s, %s)
    """
    with connessione.cursor() as cursor:
        cursor.execute('SELECT id, reparto FROM dipartimento')
        per_id = dict(cursor.fetchall())
        per_nome = {}
        for codice, reparto in per_id.items():
            if reparto:
                per_nome.setdefault(reparto.strip().casefold(), []).append(codice)

        righe = []
        email_in_ingresso = set()
        for riga in df.to_dict('records'):
            email = riga['email'].casefold()
            if email in email_in_ingresso:
                raise ValueError('Il CSV contiene più record distinti con la stessa email.')
            email_in_ingresso.add(email)

            reparto = riga.get('reparto', '')
            codice = riga.get(FK_REPARTO)
            if codice is None:
                abbinamenti = per_nome.get(reparto.casefold(), [])
                if len(abbinamenti) != 1:
                    raise ValueError(f'Reparto inesistente o ambiguo: {reparto}')
                codice = abbinamenti[0]
            elif codice not in per_id:
                raise ValueError(f'id_dipartimento {codice} inesistente sul database collegato.')
            elif reparto and (per_id[codice] or '').strip().casefold() != reparto.casefold():
                raise ValueError(f'L’ID {codice} non corrisponde al reparto {reparto} nel database collegato.')

            righe.append(tuple(riga[c] for c in CAMPI_DIPENDENTE) + (codice,))

        cursor.execute("""
            SELECT 1
            FROM dipendente d
            JOIN unnest(%s::text[]) AS nuovi(email)
              ON LOWER(TRIM(d.email)) = LOWER(nuovi.email)
            LIMIT 1
        """, ([riga[2] for riga in righe],))
        if cursor.fetchone():
            raise ValueError('Una delle email è già presente nel database. Controlla il CSV.')
        execute_batch(cursor, query_insert, righe, page_size=200)

    return len(righe)


def importa_csv(connessione, file_csv=None, *, controlla_view=False):
    if file_csv is None:
        if FILE_CSV.exists():
            file_csv = FILE_CSV
            if CSV_SINTETICO.exists():
                print(f'Importo prima {FILE_CSV.name}. Ripeti l’opzione 7 per il lotto sintetico.')
        else:
            file_csv = CSV_SINTETICO
    file_csv = Path(file_csv)
    if not file_csv.exists():
        print('Non ci sono nuovi dipendenti da importare.')
        return 0
    print(f'File da importare: {file_csv.name}')

    try:
        try:
            ingresso = estrai_dati(file_csv)
        except pd.errors.EmptyDataError as errore:
            raise ValueError('CSV privo di intestazione.') from errore
        df = trasforma_dati(ingresso)
        print(f'Righe lette: {len(ingresso)} | Valide: {len(df)} | '
              f'Vuote o duplicate identiche: {len(ingresso) - len(df)}')
        if df.empty:
            print('Il CSV non contiene dipendenti da importare.')
            return 0
        with connessione.cursor() as cursor:
            # Serializza gli inserimenti durante il controllo dei conteggi e delle email.
            cursor.execute('LOCK TABLE dipendente IN SHARE ROW EXCLUSIVE MODE;')
            cursor.execute('SELECT COUNT(*) FROM dipendente;')
            prima = cursor.fetchone()[0]
        verifica_colonne(leggi_colonne(connessione))
        if controlla_view:
            verifica_view(riconciliazione(connessione))
        numero = carica_dati(connessione, df)
        with connessione.cursor() as cursor:
            cursor.execute('SELECT COUNT(*) FROM dipendente;')
            dopo = cursor.fetchone()[0]
        if dopo - prima != numero:
            raise ValueError('La variazione del totale nel database non coincide con gli inserimenti.')
        if controlla_view:
            verifica_view(riconciliazione(connessione))
        connessione.commit()
        print(f'Dipendenti nel database: {prima} → {dopo} | Inseriti: {numero}')
    except Exception:
        connessione.rollback()
        raise

    archivio = file_csv.with_name(f'{file_csv.stem}_importati_{datetime.now():%Y%m%d_%H%M%S_%f}.csv')
    try:
        file_csv.rename(archivio)
        print(f'CSV archiviato: {archivio.name}')
    except OSError as errore:
        print(f'ATTENZIONE: database aggiornato, ma CSV non archiviato: {errore}. '
              'Non importare nuovamente questo file.')
    return numero


def main():
    connessione = None
    try:
        connessione = psycopg2.connect(**db_config)
        numero = importa_csv(connessione)
        print(f'Dipendenti importati: {numero}')
    except (Error, ValueError, OSError) as errore:
        raise SystemExit(f'Errore: {errore}') from errore
    finally:
        if connessione is not None:
            connessione.close()


if __name__ == '__main__':
    main()
