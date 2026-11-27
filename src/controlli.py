from .percorsi import SQL


def riconciliazione(connessione):
    with connessione.cursor() as cursor:
        cursor.execute((SQL / 'riconciliazione.sql').read_text(encoding='utf-8'))
        return dict(zip((c.name for c in cursor.description), cursor.fetchone()))


def verifica_view(risultato):
    attesi_reparti = risultato['dipendenti'] - risultato['senza_reparto_valido']
    if (
        risultato['dipendenti_nel_riepilogo'] != attesi_reparti
        or risultato['dipendenti_nel_dettaglio'] != attesi_reparti
        or risultato['assunzioni_nel_trend'] != risultato['con_data']
    ):
        raise ValueError('Le VIEW e le tabelle non coincidono: controlla sql/riconciliazione.sql.')


def stampa_controlli(risultato):
    for nome, valore in risultato.items():
        print(f'{nome.replace("_", " ").capitalize()}: {valore}')
