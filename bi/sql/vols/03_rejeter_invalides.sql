TRUNCATE TABLE silver.Rejets;
INSERT INTO silver.Rejets(ligne_source, motif, donnees_brutes)
SELECT c.ligne_source, c.erreur,
       (SELECT b.* FOR JSON PATH, WITHOUT_ARRAY_WRAPPER)
FROM silver.Candidats c
JOIN bronze.Flights b ON b.ligne_source = c.ligne_source
WHERE c.erreur IS NOT NULL;
