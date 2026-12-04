-- Segue il search_path, come le altre query del gestionale.
SELECT n.nspname AS schema, t.nome AS tabella, a.attname AS colonna,
       format_type(a.atttypid, a.atttypmod) AS tipo,
       format_type(COALESCE(NULLIF(tp.typbasetype, 0), tp.oid), NULL) AS tipo_base,
       a.attnotnull OR tp.typnotnull AS obbligatoria,
       a.atthasdef OR a.attidentity <> '' OR a.attgenerated <> ''
           OR tp.typdefault IS NOT NULL AS valore_automatico
FROM (VALUES ('dipendente', to_regclass('dipendente')),
             ('dipartimento', to_regclass('dipartimento'))) AS t(nome, relazione)
JOIN pg_attribute a ON a.attrelid = t.relazione
JOIN pg_type tp ON tp.oid = a.atttypid
JOIN pg_class c ON c.oid = a.attrelid
JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE a.attnum > 0 AND NOT a.attisdropped
ORDER BY t.nome, a.attnum;
