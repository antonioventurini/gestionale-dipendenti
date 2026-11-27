-- Consultazione delle VIEW
SELECT * FROM vw_riepilogo_reparti ORDER BY reparto;
SELECT * FROM vw_trend_assunzioni ORDER BY anno;
SELECT * FROM vw_dipendenti_reparti ORDER BY reparto, cognome, nome;

-- Subquery: dipendenti con stipendio superiore alla media aziendale.
SELECT nome, cognome, stipendio
FROM dipendente
WHERE stipendio > (SELECT AVG(stipendio) FROM dipendente)
ORDER BY stipendio DESC;

-- Subquery correlata: stipendio superiore alla media del proprio reparto.
SELECT d.nome, d.cognome, dep.reparto, d.stipendio
FROM dipendente d
JOIN dipartimento dep ON d.id_dipartimento = dep.id
WHERE d.stipendio > (
    SELECT AVG(d2.stipendio)
    FROM dipendente d2
    WHERE d2.id_dipartimento = d.id_dipartimento
)
ORDER BY dep.reparto, d.stipendio DESC;

-- Riutilizza le fasce definite nella VIEW.
SELECT fascia_stipendio, COUNT(*) AS numero_dipendenti
FROM vw_dipendenti_reparti
GROUP BY fascia_stipendio
ORDER BY numero_dipendenti DESC, fascia_stipendio;
