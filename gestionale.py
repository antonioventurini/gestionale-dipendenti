import csv
from datetime import date
from decimal import Decimal, InvalidOperation
import psycopg2
from psycopg2 import Error
from etl_dipendenti import db_config, CARTELLA, FILE_CSV, COLONNE, importa_csv

FILE_ANALISI = CARTELLA / 'dipendenti_analisi.csv'


def stampa_dipendenti(risultati):
    if not risultati:
        print('\nNessun dipendente trovato!\n')
        return
    print(f"\n{'Nome':<18} {'Cognome':<18} {'Reparto':<20} {'Stipendio':>12}")
    print('-' * 71)
    for nome, cognome, reparto, stipendio in risultati:
        importo = f'{stipendio:.2f} €' if stipendio is not None else 'N/D'
        print(f'{nome:<18} {cognome:<18} {reparto:<20} {importo:>12}')
    print()


def mostrare_dipendenti_ordinati_per_reparto(connessione):
    query = '''
        SELECT d.nome, d.cognome, dep.reparto, d.stipendio
        FROM dipendente d
        JOIN dipartimento dep ON d.id_dipartimento = dep.id
        ORDER BY dep.reparto, d.cognome, d.nome;
    '''
    with connessione.cursor() as cursor:
        cursor.execute(query)
        risultati = cursor.fetchall()
    stampa_dipendenti(risultati)


def ricerca_dipendente_per_cognome(connessione):
    cognome = input('Inserisci il cognome: \n>: ').strip()
    query = '''
        SELECT d.nome, d.cognome, dep.reparto, d.stipendio
        FROM dipendente d
        JOIN dipartimento dep ON d.id_dipartimento = dep.id
        WHERE LOWER(d.cognome) = LOWER(%s);
    '''
    with connessione.cursor() as cursor:
        cursor.execute(query, (cognome,))
        risultati = cursor.fetchall()
    stampa_dipendenti(risultati)


def cerca_dipendente_per_reparto(connessione):
    reparto = input('Inserisci il nome del reparto: \n>: ').strip()
    query = '''
        SELECT d.nome, d.cognome, dep.reparto, d.stipendio
        FROM dipendente d
        JOIN dipartimento dep ON d.id_dipartimento = dep.id
        WHERE LOWER(dep.reparto) = LOWER(%s)
        ORDER BY d.cognome, d.nome;
    '''
    with connessione.cursor() as cursor:
        cursor.execute(query, (reparto,))
        risultati = cursor.fetchall()
    stampa_dipendenti(risultati)


def media_stipendi_per_reparto(connessione):
    reparto = input('Inserisci il nome del reparto: \n>: ').strip()
    query = '''
        SELECT COUNT(*), AVG(d.stipendio)
        FROM dipendente d
        JOIN dipartimento dep ON d.id_dipartimento = dep.id
        WHERE LOWER(dep.reparto) = LOWER(%s);
    '''
    with connessione.cursor() as cursor:
        cursor.execute(query, (reparto,))
        numero, media = cursor.fetchone()
    print(f'Numero di dipendenti: {numero}')
    if media is not None:
        print(f'Stipendio medio: {media:.2f} €\n')
    else:
        print('Nessuno stipendio disponibile.\n')


def nuovo_dipendente():
    nome = input('Inserisci il nome: \n>: ').strip().title()
    cognome = input('Inserisci il cognome: \n>: ').strip().title()
    email = input('Inserisci la mail: \n>: ').strip()
    reparto = input('Inserisci il reparto: \n>: ').strip().title()
    stipendio = Decimal(input('Inserisci lo stipendio: \n>: ').strip().replace(',', '.'))
    data_assunzione = date.fromisoformat(input('Data di assunzione (AAAA-MM-GG): \n>: ').strip())
    if not nome or not cognome or not reparto:
        raise ValueError('Nome, cognome e reparto sono obbligatori!')
    if not stipendio.is_finite() or stipendio <= 0:
        raise ValueError('Lo stipendio deve essere positivo!')
    return {'nome': nome, 
            'cognome': cognome, 
            'email': email,
            'data_assunzione': data_assunzione, 
            'stipendio': stipendio, 
            'reparto': reparto}


def salva_dipendenti_csv():
    numero = int(input('Quanti dipendenti vuoi inserire? \n>: '))
    if numero <= 0:
        raise ValueError('Inserisci un numero positivo!')
    dipendenti = []
    for i in range(numero):
        print(f'\nDipendente {i + 1} di {numero}')
        dipendenti.append(nuovo_dipendente())
    with open(FILE_CSV, 'a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=COLONNE)
        if f.tell() == 0:
            writer.writeheader()
        writer.writerows(dipendenti)
    print(f'{numero} dipendenti salvati nel CSV, da importare nel database.')


def aggiorna_stipendi_2020(connessione):
    percentuale = Decimal(input('Variazione percentuale dello stipendio: \n>: ').strip().replace(',', '.'))
    if not percentuale.is_finite() or percentuale <= -100:
        raise ValueError('Percentuale non valida!')
    query = '''
        UPDATE dipendente
        SET stipendio = stipendio * (1 + %s / 100.0)
        WHERE data_assunzione >= '2020-01-01'
        AND data_assunzione < '2021-01-01';
    '''
    with connessione.cursor() as cursor:
        cursor.execute(query, (percentuale,))
        numero = cursor.rowcount
    return numero


def esporta_dati_analisi(connessione):
    query = '''
        SELECT d.id, d.nome, d.cognome, dep.reparto AS reparto,
               d.stipendio, d.data_assunzione
        FROM dipendente d
        JOIN dipartimento dep ON d.id_dipartimento = dep.id
        ORDER BY dep.reparto, d.cognome, d.nome;
    '''
    with connessione.cursor() as cursor:
        cursor.execute(query)
        risultati = cursor.fetchall()
        colonne = [colonna[0] for colonna in cursor.description]
    with open(FILE_ANALISI, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(colonne)
        writer.writerows(risultati)
    print(f'{len(risultati)} dipendenti esportati in {FILE_ANALISI.name}.')


def main():
    connessione = None
    try:
        connessione = psycopg2.connect(**db_config)
        print('Connessione al database riuscita!')
        print('Benvenuto nel Gestionale Dipendenti!')
        menu_acceso = True
        while menu_acceso:
            print('''
MENÙ
1) Mostrare dipendenti ordinati per reparto
2) Ricerca dipendenti per cognome
3) Ricerca dipendenti per reparto
4) Calcolare lo stipendio medio per reparto
5) Inserire nuovi dipendenti nel CSV
6) Aggiornare gli stipendi degli assunti nel 2020
7) Importare il CSV nel database (ETL)
8) Esportare i dati per l'analisi
9) Chiudere il gestionale
''')
            scelta = input('Inserisci la tua scelta: \n>: ').strip()
            try:
                if scelta == '9':
                    menu_acceso = False
                    print('Arrivederci!')
                elif scelta == '7':
                    numero = importa_csv(connessione)
                    print(f'Dipendenti importati: {numero}')
                elif scelta == '5':
                    salva_dipendenti_csv()
                else:
                    messaggio = None
                    if scelta == '1':
                        mostrare_dipendenti_ordinati_per_reparto(connessione)
                    elif scelta == '2':
                        ricerca_dipendente_per_cognome(connessione)
                    elif scelta == '3':
                        cerca_dipendente_per_reparto(connessione)
                    elif scelta == '4':
                        media_stipendi_per_reparto(connessione)
                    elif scelta == '6':
                        numero = aggiorna_stipendi_2020(connessione)
                        messaggio = f'Aggiornati {numero} stipendi!'
                    elif scelta == '8':
                        esporta_dati_analisi(connessione)
                    else:
                        print('Scelta non valida!')
                    connessione.commit()
                    if messaggio is not None:
                        print(messaggio)
            except (Error, ValueError, InvalidOperation, OSError) as errore:
                connessione.rollback()
                print(f'Operazione annullata: {errore}')
    except Error as errore:
        print(f'Errore di connessione: {errore}')
    finally:
        if connessione is not None:
            connessione.close()


if __name__ == '__main__':
    main()
