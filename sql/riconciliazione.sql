-- Fotografia della qualità: eseguire prima e dopo l'ETL.
-- Il trend conta i dipendenti presenti con data valorizzata, non uno storico HR.
SELECT
    (SELECT COUNT(*) FROM dipendente) AS dipendenti,
    (SELECT COUNT(*) FROM dipendente WHERE data_assunzione IS NOT NULL) AS con_data,
    (SELECT COUNT(*) FROM dipendente d
     LEFT JOIN dipartimento dep ON dep.id = d.id_dipartimento
     WHERE dep.id IS NULL) AS senza_reparto_valido,
    (SELECT COUNT(*) FROM (
        SELECT LOWER(TRIM(email))
        FROM dipendente
        WHERE NULLIF(TRIM(email), '') IS NOT NULL
        GROUP BY LOWER(TRIM(email))
        HAVING COUNT(*) > 1
    ) duplicati) AS gruppi_email_duplicate,
    (SELECT COALESCE(SUM(numero_dipendenti), 0)
     FROM vw_riepilogo_reparti) AS dipendenti_nel_riepilogo,
    (SELECT COUNT(*) FROM vw_dipendenti_reparti) AS dipendenti_nel_dettaglio,
    (SELECT COALESCE(SUM(numero_assunzioni), 0)
     FROM vw_trend_assunzioni) AS assunzioni_nel_trend;
