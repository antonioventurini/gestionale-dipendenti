"""Catalogo GPT, popolazione fittizia e piano dei budget per il laboratorio."""

from contextlib import closing
from datetime import date
from pathlib import Path
import math
from tempfile import NamedTemporaryFile

import numpy as np
import pandas as pd
import psycopg2
from pydantic import BaseModel, ConfigDict
from sqlalchemy import URL, create_engine

from config import db_config
from .etl_dipendenti import COLONNE
from .openai_client import risposta_strutturata
from .percorsi import CSV_SINTETICO, DATI
from .schema_db import COLONNE_DB, FK_REPARTO, leggi_colonne, verifica_colonne

DOMINIO = 'projectwork.example.invalid'
CATALOGO = DATI / 'catalogo_sintetico.json'
PREFISSO = 'Lab S3 - '
QUANTITA = 10_000


class Catalogo(BaseModel):
    model_config = ConfigDict(extra='forbid')
    reparti: list[str]
    nomi: list[str]
    cognomi: list[str]


def leggi_sql(query, params=None):
    parametri = dict(db_config)
    parametri['username'] = parametri.pop('user')
    parametri['port'] = int(parametri['port'])
    engine = create_engine(URL.create('postgresql+psycopg2', **parametri))
    try:
        with engine.connect() as connessione:
            return pd.read_sql(query, connessione, params=params)
    finally:
        engine.dispose()


def valida_catalogo(catalogo):
    for campo, minimo, massimo in [('reparti', 15, 15), ('nomi', 16, 40), ('cognomi', 16, 40)]:
        valori = getattr(catalogo, campo)
        if not minimo <= len(valori) <= massimo:
            raise ValueError(f'Numero di elementi non valido per {campo}.')
        for valore in valori:
            if valore != valore.strip() or not 1 <= len(valore) <= 35 or not all(
                c.isalpha() or c in " '-’" for c in valore
            ) or not any(c.isalpha() for c in valore):
                raise ValueError(f'Il catalogo contiene un valore non ammesso in {campo}.')
        if len({v.casefold() for v in valori}) != len(valori):
            raise ValueError(f'Il catalogo contiene doppioni in {campo}.')
    return catalogo


def carica_o_genera_catalogo(file=CATALOGO):
    file = Path(file)
    if file.exists():
        catalogo = valida_catalogo(Catalogo.model_validate_json(file.read_text(encoding='utf-8')))
        return catalogo, 'cache'
    catalogo = valida_catalogo(risposta_strutturata(
        Catalogo,
        'Crea valori fittizi per una simulazione con soli dati inventati. '
        'Restituisci 15 nomi di reparto distinti in italiano, 24 nomi e 24 cognomi italiani. '
        'Solo lettere, spazi, trattini e apostrofi. Ogni voce deve avere al massimo 35 caratteri.',
        'Crea il catalogo HR per il laboratorio Python.',
    ))
    file.parent.mkdir(parents=True, exist_ok=True)
    with file.open('x', encoding='utf-8') as stream:
        stream.write(catalogo.model_dump_json(indent=2))
    return catalogo, 'openai'


def controlla_schema():
    with closing(psycopg2.connect(**db_config)) as connessione:
        colonne = leggi_colonne(connessione)
    verifica_colonne(colonne, budget=True)
    return pd.DataFrame(colonne)


def leggi_reparti():
    reparti = leggi_sql("""
        SELECT dep.id AS id_dipartimento, dep.reparto, dep.budget,
               COUNT(d.id) FILTER (WHERE d.email IS NULL OR LOWER(TRIM(d.email)) NOT LIKE %(dominio)s)
                   AS dipendenti_esistenti,
               COALESCE(SUM(d.stipendio) FILTER (
                   WHERE d.stipendio > 0
                     AND (d.email IS NULL OR LOWER(TRIM(d.email)) NOT LIKE %(dominio)s)
               ), 0) AS stipendi_esistenti
        FROM dipartimento dep LEFT JOIN dipendente d ON dep.id = d.id_dipartimento
        GROUP BY dep.id, dep.reparto, dep.budget
        ORDER BY dep.reparto
    """, {'dominio': '%@' + DOMINIO})
    chiavi = chiavi_reparti(reparti['reparto'])
    if chiavi.duplicated().any():
        raise ValueError('Il database contiene nomi di reparto ambigui (stesso nome ignorando le maiuscole).')
    return reparti


def chiavi_reparti(reparti):
    if reparti.isna().any() or any(not r or r != r.strip() for r in reparti):
        raise ValueError('Controlla i nomi dei reparti vuoti o con spazi iniziali o finali.')
    return reparti.str.casefold()


def genera_dipendenti(reparti, catalogo, unit_stipendio, *, seed=42, oggi=None):
    if unit_stipendio not in {'annuale', 'mensile'}:
        raise ValueError('Imposta l’unità dello stipendio su annuale o mensile.')
    oggi = oggi or date.today()
    nomi_reparti = {r.casefold(): r for r in reparti['reparto']}
    for nome in catalogo.reparti:
        reparto = PREFISSO + nome
        nomi_reparti.setdefault(reparto.casefold(), reparto)
    tutti = sorted(nomi_reparti.values(), key=str.casefold)
    rng = np.random.default_rng(seed)
    assegnati = rng.choice(tutti, QUANTITA)
    # Ogni reparto ha una base salariale diversa e l'anzianità aggiunge un segnale.
    anzianita_giorni = rng.integers(30, 365 * 18, QUANTITA)
    date_assunzione = np.datetime64(oggi) - anzianita_giorni.astype('timedelta64[D]')
    base = dict(zip(tutti, rng.uniform(27_000, 42_000, len(tutti))))
    stipendio_annuo = (
        np.array([base[r] for r in assegnati]) + anzianita_giorni / 365.25 * 950
        + rng.normal(0, 5_000, QUANTITA)
    ).clip(21_000, 90_000)
    fattore = 12 if unit_stipendio == 'mensile' else 1
    return pd.DataFrame({
        'nome': rng.choice(catalogo.nomi, QUANTITA),
        'cognome': rng.choice(catalogo.cognomi, QUANTITA),
        'email': [f'lab-s3-{i:05d}@{DOMINIO}' for i in range(1, QUANTITA + 1)],
        'data_assunzione': date_assunzione.astype(str),
        'stipendio': np.round(stipendio_annuo / fattore, 2),
        'reparto': assegnati,
    })[COLONNE]


def piano_budget(reparti, catalogo, dipendenti, unit_stipendio):
    nuovi = {(PREFISSO + r).casefold(): PREFISSO + r for r in catalogo.reparti }
    attuali = reparti.set_index(chiavi_reparti(reparti['reparto']))
    gruppi = dipendenti.groupby(dipendenti['reparto'].str.casefold())['stipendio'].agg(['sum', 'size'])
    sconosciuti = set(gruppi.index) - (set(attuali.index) | nuovi.keys())
    if sconosciuti:
        raise ValueError('Il CSV cita reparti assenti dal database e dal catalogo: '
                         + ', '.join(sorted(sconosciuti)))
    fattore = 12 if unit_stipendio == 'mensile' else 1
    piano = []
    for chiave in sorted(set(attuali.index) | nuovi.keys()):
        esiste = chiave in attuali.index
        reparto = attuali.at[chiave, 'reparto'] if esiste else nuovi[chiave]
        budget = attuali.at[chiave, 'budget'] if esiste else None
        payroll = attuali.at[chiave, 'stipendi_esistenti'] if esiste else 0
        stipendi_simulati = gruppi.at[chiave, 'sum'] if chiave in gruppi.index else 0
        simulati = int(gruppi.at[chiave, 'size']) if chiave in gruppi.index else 0
        stimato = math.ceil((float(payroll) + float(stipendi_simulati)) * fattore * 1.25 / 1000) * 1000
        piano.append({
            'reparto': reparto, 'nuovo': not esiste, 'sintetici': simulati, 'budget_prima': budget,
            'budget_proposto': max(100_000, stimato, math.ceil(budget) if pd.notna(budget) else 0),
        })
    return pd.DataFrame(piano)


def applica_piano(piano):
    """Esegui tutti gli aggiornamenti di reparto in un'unica transazione."""
    with closing(psycopg2.connect(**db_config)) as connessione:
        with connessione, connessione.cursor() as cursore:
            cursore.execute("SET LOCAL lock_timeout = '5s'")
            cursore.execute('LOCK TABLE dipartimento IN SHARE ROW EXCLUSIVE MODE')
            verifica_colonne(leggi_colonne(connessione), budget=True,
                             nuovi_reparti=bool(piano['nuovo'].any()))
            for reparto, nuovo, _, _, budget in piano.itertuples(index=False, name=None):
                cursore.execute("""
                    UPDATE dipartimento
                    SET budget = GREATEST(COALESCE(budget, 0), %s)
                    WHERE LOWER(reparto) = LOWER(%s)
                """, (int(budget), reparto))
                if cursore.rowcount > 1:
                    raise ValueError(f'Reparto ambiguo: {reparto}. Operazione annullata.')
                if cursore.rowcount == 0:
                    if not nuovo:
                        raise ValueError(f'Reparto cambiato dopo l’anteprima: {reparto}. Ricalcola il piano.')
                    cursore.execute('INSERT INTO dipartimento (reparto, budget) VALUES (%s, %s)',
                                     (reparto, int(budget)))


def carica_lotto_esistente(file=CSV_SINTETICO):
    # Carica anche il CSV della prima versione, che aveva solo il nome del reparto.
    lotto = pd.read_csv(file, dtype=str, keep_default_na=False, encoding='utf-8-sig')
    if not set(COLONNE).issubset(lotto.columns):
        raise ValueError('Il CSV sintetico esistente non ha le colonne del laboratorio.')
    lotto = lotto[COLONNE].copy()
    email_attese = {f'lab-s3-{i:05d}@{DOMINIO}' for i in range(1, QUANTITA + 1)}
    if len(lotto) != QUANTITA or set(lotto['email']) != email_attese:
        raise ValueError('Il CSV esistente non corrisponde al lotto di 10.000 dipendenti sintetici.')
    lotto['stipendio'] = pd.to_numeric(lotto['stipendio'], errors='raise')
    return lotto


def salva_csv_importabile(dipendenti, file=CSV_SINTETICO):
    """Associa gli ID letti dopo il commit dei reparti e pubblica il lotto per l'ETL."""
    reparti = leggi_reparti()
    id_per_reparto = dict(zip(chiavi_reparti(reparti['reparto']), reparti[FK_REPARTO]))
    chiavi = chiavi_reparti(dipendenti['reparto'])
    mancanti = sorted(set(chiavi) - id_per_reparto.keys())
    if mancanti:
        raise ValueError('Prima applica il piano dei nuovi reparti sul database. '
                         f'Reparti ancora mancanti: {", ".join(mancanti)}.')
    gia_caricati = leggi_sql("""
        SELECT COUNT(*) AS totale FROM dipendente
        WHERE LOWER(TRIM(email)) LIKE %(dominio)s
    """, {'dominio': 'lab-s3-%@' + DOMINIO}).at[0, 'totale']
    if gia_caricati:
        raise ValueError('PostgreSQL contiene già record di questo lotto. Apri il notebook ML '
                         'oppure controlla quali email sono già state importate.')
    lotto = dipendenti.assign(**{FK_REPARTO: [id_per_reparto[k] for k in chiavi]})
    file = Path(file)
    file.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=file.parent, prefix='.lotto-', delete=False) as temp:
        provvisorio = Path(temp.name)
    try:
        lotto.to_csv(provvisorio, columns=[*COLONNE_DB, 'reparto'], index=False, encoding='utf-8')
        provvisorio.replace(file)
    finally:
        provvisorio.unlink(missing_ok=True)
    return file
