import os
from importlib import import_module

from openai import OpenAI, OpenAIError

MODELLO_PREDEFINITO = 'gpt-5-mini'


def configurazione_openai():
    try:
        locale = import_module('config_openai')
    except ModuleNotFoundError as errore:
        if errore.name != 'config_openai':
            raise
        locale = None

    chiave = (os.getenv('OPENAI_API_KEY') or getattr(locale, 'OPENAI_API_KEY', '')).strip()
    modello = (os.getenv('OPENAI_MODEL') or getattr(locale, 'OPENAI_MODEL', '')
               or MODELLO_PREDEFINITO).strip()
    if not chiave:
        raise ValueError('Inserisci la chiave OpenAI nel file locale config_openai.py.')
    return OpenAI(api_key=chiave, timeout=90.0, max_retries=2), modello


def risposta_strutturata(schema, istruzioni, testo):
    client, modello = configurazione_openai()
    try:
        with client:
            risposta = client.responses.parse(
                model=modello,
                instructions=istruzioni,
                input=testo,
                text_format=schema,
                store=False,
            )
    except OpenAIError as errore:
        stato = getattr(errore, 'status_code', None)
        dettaglio = f'HTTP {stato}' if stato else type(errore).__name__
        raise ValueError(f'Chiamata OpenAI non riuscita ({dettaglio}). '
                         'Verifica connessione, chiave, modello e disponibilità del progetto API.') from None
    if risposta.status != 'completed' or risposta.output_parsed is None:
        raise ValueError('OpenAI non ha restituito una risposta completa nel formato previsto.')
    return risposta.output_parsed
