import argparse

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator, StrMethodFormatter
import pandas as pd
from sqlalchemy import URL, create_engine
from sqlalchemy.exc import SQLAlchemyError

from config import db_config
from .percorsi import OUTPUT


def leggi_view(extra=False):
    # URL.create accetta le credenziali anche se contengono caratteri speciali.
    parametri = dict(db_config)
    parametri['username'] = parametri.pop('user')
    parametri['port'] = int(parametri['port'])
    engine = create_engine(URL.create('postgresql+psycopg2', **parametri))
    try:
        with engine.connect().execution_options(isolation_level='REPEATABLE READ') as connessione:
            reparti = pd.read_sql(
                'SELECT reparto, numero_dipendenti, stipendio_medio '
                'FROM vw_riepilogo_reparti ORDER BY reparto, id_dipartimento',
                connessione,
            )
            anni = pd.read_sql(
                'SELECT anno, numero_assunzioni FROM vw_trend_assunzioni ORDER BY anno',
                connessione,
            )
            dettaglio = None
            if extra:
                dettaglio = pd.read_sql(
                    'SELECT reparto, stipendio, anzianita_anni '
                    'FROM vw_dipendenti_reparti WHERE stipendio > 0',
                    connessione,
                )
        return reparti, anni, dettaglio
    finally:
        engine.dispose()


def salva_grafico(figura, nome, cartella):
    cartella.mkdir(parents=True, exist_ok=True)
    file = cartella / nome
    try:
        figura.savefig(file, dpi=160, bbox_inches='tight', facecolor='white')
    finally:
        plt.close(figura)
    return file


def senza_dati(asse, messaggio):
    asse.text(0.5, 0.5, messaggio, ha='center', va='center', transform=asse.transAxes)
    asse.set_xticks([])
    asse.set_yticks([])


def grafici_base(reparti, anni, cartella):
    files = []

    stipendi = reparti.dropna(subset=['stipendio_medio']).sort_values('stipendio_medio')
    fig, ax = plt.subplots(figsize=(9, max(4, 0.45 * len(stipendi) + 1.6)))
    ax.set_title('Stipendio medio per reparto')
    if stipendi.empty:
        senza_dati(ax, 'Nessuno stipendio disponibile')
    else:
        posizioni = range(len(stipendi))
        ax.barh(posizioni, stipendi['stipendio_medio'], color='#167D79')
        ax.set_yticks(posizioni, labels=stipendi['reparto'])
        ax.set_xlabel('Stipendio medio (€)')
        ax.xaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'))
        ax.axvline(0, color='#52606D', linewidth=0.8)
    files.append(salva_grafico(fig, 'stipendio_medio_reparto.png', cartella))

    distribuzione = reparti.loc[reparti['numero_dipendenti'] > 0].sort_values(
        'numero_dipendenti', ascending=False
    )
    fig, ax = plt.subplots(figsize=(9, 6))
    ax.set_title('Distribuzione dei dipendenti per reparto')
    if distribuzione.empty:
        senza_dati(ax, 'Nessun dipendente assegnato a un reparto')
    else:
        conteggi = distribuzione['numero_dipendenti']
        spicchi, _ = ax.pie(conteggi, startangle=90,
                            wedgeprops={'edgecolor': 'white', 'linewidth': 1})
        totale = conteggi.sum()
        legenda = [f'{nome} · {n} ({n / totale:.1%})'
                   for nome, n in zip(distribuzione['reparto'], conteggi)]
        ax.legend(spicchi, legenda, loc='center left', bbox_to_anchor=(1, 0.5))
    files.append(salva_grafico(fig, 'distribuzione_reparti.png', cartella))

    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.set_title('Assunzioni per anno dei dipendenti presenti')
    if anni.empty:
        senza_dati(ax, 'Nessuna data di assunzione disponibile')
    else:
        serie = anni.set_index('anno')['numero_assunzioni'].sort_index()
        # Gli anni intermedi assenti dalla VIEW hanno conteggio zero.
        serie = serie.reindex(range(int(serie.index.min()), int(serie.index.max()) + 1),
                              fill_value=0)
        ax.plot(serie.index, serie, marker='o', color='#1858A8')
        ax.set(xlabel='Anno', ylabel='Numero di assunzioni', ylim=(0, None))
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        ax.grid(axis='y', alpha=0.22)
    files.append(salva_grafico(fig, 'assunzioni_per_anno.png', cartella))
    return files


def grafici_extra(reparti, dettaglio, cartella):
    import seaborn as sns

    files = []
    box = dettaglio.dropna(subset=['stipendio'])
    fig, ax = plt.subplots(figsize=(9, max(4, 0.45 * box['reparto'].nunique() + 1.6)))
    ax.set_title('Distribuzione degli stipendi per reparto')
    if box.empty:
        senza_dati(ax, 'Nessuno stipendio positivo disponibile')
    else:
        sns.boxplot(data=box, x='stipendio', y='reparto', color='#71BDAD', ax=ax)
        ax.set(xlabel='Stipendio (€)', ylabel='Reparto')
    files.append(salva_grafico(fig, 'boxplot_stipendi.png', cartella))

    coppie = dettaglio[['stipendio', 'anzianita_anni']].dropna()
    fig, ax = plt.subplots(figsize=(6, 4.5))
    ax.set_title('Correlazione tra stipendio e anzianità')
    if len(coppie) < 2 or (coppie.nunique() < 2).any():
        senza_dati(ax, 'Servono almeno due coppie e valori variabili')
    else:
        coppie.columns = ['Stipendio', 'Anzianità']
        sns.heatmap(coppie.corr(), annot=True, fmt='.2f', vmin=-1, vmax=1,
                    cmap='vlag', center=0, ax=ax)
    files.append(salva_grafico(fig, 'heatmap_correlazione.png', cartella))

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.set_title('Dipendenti e stipendio medio per reparto')
    if reparti.empty:
        senza_dati(ax, 'Nessun reparto disponibile')
    else:
        secondo = ax.twinx()
        posizioni = range(len(reparti))
        ax.bar(posizioni, reparti['numero_dipendenti'], color='#1858A8', alpha=0.8)
        secondo.plot(posizioni, reparti['stipendio_medio'], 'o-', color='#A34016')
        ax.set_xticks(posizioni, labels=reparti['reparto'], rotation=35, ha='right')
        ax.set_ylabel('Dipendenti', color='#1858A8')
        secondo.set_ylabel('Stipendio medio (€)', color='#A34016')
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        secondo.axhline(0, color='#A34016', linewidth=0.6, alpha=0.5)
    files.append(salva_grafico(fig, 'combinato_reparti.png', cartella))
    return files


def genera_grafici(extra=False, cartella=OUTPUT):
    reparti, anni, dettaglio = leggi_view(extra)
    files = grafici_base(reparti, anni, cartella)
    if extra:
        files.extend(grafici_extra(reparti, dettaglio, cartella))
    for file in files:
        print(f'Grafico salvato: {file}')
    return files


def main():
    parser = argparse.ArgumentParser(description='Genera i grafici dalle VIEW PostgreSQL.')
    parser.add_argument('--extra', action='store_true', help='Aggiunge tre grafici di rinforzo.')
    argomenti = parser.parse_args()
    try:
        genera_grafici(extra=argomenti.extra)
    except (SQLAlchemyError, OSError, ValueError) as errore:
        raise SystemExit(f'Impossibile generare i grafici: {errore}') from errore


if __name__ == '__main__':
    main()
