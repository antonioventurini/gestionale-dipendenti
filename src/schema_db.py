"""Colonne PostgreSQL effettive usate dal CSV e dal notebook."""

from .percorsi import SQL

CAMPI_DIPENDENTE = ('nome', 'cognome', 'email', 'data_assunzione', 'stipendio')
FK_REPARTO = 'id_dipartimento'
COLONNE_DB = (*CAMPI_DIPENDENTE, FK_REPARTO)
INTERI = {'smallint', 'integer', 'bigint'}
NUMERICI = INTERI | {'numeric', 'real', 'double precision'}


def leggi_colonne(connessione):
    with connessione.cursor() as cursore:
        cursore.execute((SQL / 'colonne_progetto.sql').read_text(encoding='utf-8'))
        intestazioni = [colonna.name for colonna in cursore.description]
        return [dict(zip(intestazioni, riga)) for riga in cursore.fetchall()]


def verifica_colonne(colonne, *, budget=False, nuovi_reparti=False):
    attese = {
        'dipendente': (*COLONNE_DB, 'id'),
        'dipartimento': ('id', 'reparto', 'budget') if budget else ('id', 'reparto'),
    }
    per_nome = {(r['tabella'], r['colonna']): r for r in colonne}
    mancanti = [f'{t}.{c}' for t, campi in attese.items() for c in campi
                if (t, c) not in per_nome]
    if mancanti:
        raise ValueError(f'Colonne PostgreSQL mancanti: {", ".join(mancanti)}. '
                         'Esegui sql/colonne_progetto.sql sulla connessione del progetto.')

    tipi_attesi = {
        ('dipendente', FK_REPARTO): INTERI,
        ('dipartimento', 'id'): INTERI,
        ('dipendente', 'stipendio'): NUMERICI,
    }
    if budget:
        tipi_attesi['dipartimento', 'budget'] = NUMERICI
    for (tabella, colonna), tipi in tipi_attesi.items():
        riga = per_nome[tabella, colonna]
        if riga['tipo_base'] not in tipi:
            raise ValueError(f"{tabella}.{colonna}: tipo PostgreSQL non compatibile ({riga['tipo']}).")

    inserite = {'dipendente': set(COLONNE_DB)}
    if nuovi_reparti:
        inserite['dipartimento'] = {'reparto', 'budget'}
    senza_valore = [
        f"{r['tabella']}.{r['colonna']}" for r in colonne
        if r['tabella'] in inserite and r['colonna'] not in inserite[r['tabella']]
        and r['obbligatoria'] and not r['valore_automatico']
    ]
    if senza_valore:
        raise ValueError(f'Colonne obbligatorie senza valore automatico: {", ".join(senza_valore)}.')
