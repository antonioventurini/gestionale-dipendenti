-- Eseguire in DBeaver sullo stesso database di config.py.
SELECT current_database(), current_schema();

SELECT table_name, column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_schema = current_schema()
  AND table_name IN ('dipendente', 'dipartimento')
ORDER BY table_name, ordinal_position;

SELECT MIN(stipendio) AS minimo, MAX(stipendio) AS massimo,
       COUNT(*) FILTER (WHERE stipendio IS NULL OR stipendio <= 0) AS mancanti_o_non_validi
FROM dipendente;
