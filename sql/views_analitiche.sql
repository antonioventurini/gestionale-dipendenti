-- Fasce didattiche: le soglie usano la stessa unità di dipendente.stipendio.
CREATE OR REPLACE VIEW vw_riepilogo_reparti AS
SELECT dep.id AS id_dipartimento,
       dep.reparto,
       COUNT(d.id) AS numero_dipendenti,
       ROUND(AVG(d.stipendio)::numeric, 2) AS stipendio_medio,
       ROUND(AVG((CURRENT_DATE - d.data_assunzione::date) / 365.25), 2)
           AS anzianita_media_anni
FROM dipartimento dep
LEFT JOIN dipendente d ON d.id_dipartimento = dep.id
GROUP BY dep.id, dep.reparto;

CREATE OR REPLACE VIEW vw_trend_assunzioni AS
SELECT EXTRACT(YEAR FROM data_assunzione::date)::integer AS anno,
       COUNT(*) AS numero_assunzioni
FROM dipendente
WHERE data_assunzione IS NOT NULL
GROUP BY EXTRACT(YEAR FROM data_assunzione::date)::integer;


CREATE OR REPLACE VIEW vw_dipendenti_reparti AS
SELECT d.id AS id_dipendente, d.nome, d.cognome,
       dep.id AS id_dipartimento, dep.reparto,
       d.data_assunzione, d.stipendio,
       ROUND((CURRENT_DATE - d.data_assunzione::date) / 365.25, 2)
           AS anzianita_anni,
       CASE
           WHEN d.stipendio IS NULL OR d.stipendio <= 0 THEN 'Non disponibile'
           WHEN d.stipendio < 30000 THEN 'Bassa'
           WHEN d.stipendio < 35000 THEN 'Media'
           ELSE 'Alta'
       END AS fascia_stipendio
FROM dipendente d
JOIN dipartimento dep ON d.id_dipartimento = dep.id;
