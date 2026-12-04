from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
DATI = RADICE / 'data'
OUTPUT = RADICE / 'output'
SQL = RADICE / 'sql'
FILE_CSV = DATI / 'nuovi_dipendenti.csv'
CSV_SINTETICO = DATI / 'dipendenti_sintetici_10000.csv'
FILE_ANALISI = DATI / 'dipendenti_analisi.csv'
