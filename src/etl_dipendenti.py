from pathlib import Path
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
import pandas as pd
import psycopg2
from psycopg2 import Error

from config import db_config
from .controlli import riconciliazione, verifica_view
from .percorsi import FILE_CSV

COLONNE = ['nome', 'cognome', 'email', 'data_assunzione', 'stipendio', 'reparto']


def estrai_dati(file_csv):
    return pd.read_csv(file_csv, dtype=str, keep_default_na=False, encoding='utf-8-sig')

def trasforma_dati(df):
    df = df.copy()
    df.columns = df.columns.str.strip().str.lower().str.replace(r'\s+', '_', regex=True)
    if not set(COLONNE).issubset(df.columns) or df.columns.duplicated().any():
        raise ValueError('Intestazioni CSV non valide!')

    df = df[COLONNE].copy()
    for colonna in COLONNE:
        df[colonna] = df[colonna].str.strip()

    df = df.loc[~df.eq('').all(axis=1)].copy()
    df["stipendio"] = df["stipendio"].astype(object)
    df["data_assunzione"] = df["data_assunzione"].astype(object)

    for indice, riga in df.iterrows():
        try:
            if any(not riga[c] for c in COLONNE):
                raise ValueError('Campo mancante')
            stipendio = Decimal(riga['stipendio'].replace(',', '.'))
            if not stipendio.is_finite() or stipendio <= 0:
                raise ValueError('Stipendio non valido')
            data = date.fromisoformat(riga['data_assunzione'])
            df.at[indice, 'stipendio'] = stipendio
            df.at[indice, 'data_assunzione'] = data
        except (ValueError, InvalidOperation) as errore:
            raise ValueError(f'Record CSV {indice + 1}: {errore}') from errore

    return df.drop_duplicates().reset_index(drop=True)


def carica_dati(connessione, df):
    query_reparto = '''
        SELECT id 
        FROM dipartimento 
        WHERE LOWER(reparto) = LOWER(%s);
    '''
    query_insert = '''
        INSERT INTO dipendente
        (nome, cognome, email, data_assunzione, stipendio, id_dipartimento)
        VALUES (%s, %s, %s, %s, %s, %s);
    '''
    with connessione.cursor() as cursor:
        email_in_ingresso = set()
        for nome, cognome, email, data, stipendio, reparto in df[COLONNE].itertuples(index=False, name=None):
            chiave_email = email.lower()
            if chiave_email in email_in_ingresso:
                raise ValueError('Il CSV contiene più record distinti con la stessa email.')
            email_in_ingresso.add(chiave_email)
            cursor.execute(
                "SELECT 1 FROM dipendente WHERE LOWER(TRIM(email)) = LOWER(%s) LIMIT 1;",
                (email,),
            )
            if cursor.fetchone():
                raise ValueError('Una delle email è già presente nel database. Controlla il CSV.')
            cursor.execute(query_reparto, (reparto,))
            risultati = cursor.fetchall()
            if len(risultati) != 1:
                raise ValueError(f'Reparto inesistente o ambiguo: {reparto}')
            id_dipartimento = risultati[0][0]
            cursor.execute(query_insert, (nome, cognome, email, data, stipendio, id_dipartimento))

    return len(df)


def importa_csv(connessione, file_csv=None, *, controlla_view=False):
    if file_csv is None:
        file_csv = FILE_CSV
    file_csv = Path(file_csv)
    if not file_csv.exists():
        print('Non ci sono nuovi dipendenti da importare.')
        return 0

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
