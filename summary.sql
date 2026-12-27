-- Only consented customers have debit records in this in-memory database.
-- A LEFT JOIN preserves zero-match customers. No spend is reported for opt-outs.
SELECT c.*,
       CASE WHEN c.consent = 1 THEN COUNT(d.id) END AS matches,
       CASE WHEN c.consent = 1 THEN COALESCE(SUM(d.vnd), 0) END AS spend
FROM customers AS c
LEFT JOIN debits AS d
  ON c.id = d.id AND c.consent = 1 AND d.probability >= :cutoff
GROUP BY c.id
ORDER BY c.id;
