TRUNCATE TABLE silver.Dim_Cancellation;
INSERT INTO silver.Dim_Cancellation([cancellation_key], [reason])
SELECT DISTINCT v.code,
 CASE v.code WHEN '' THEN N'Non renseigné / sans annulation'
 WHEN 'A' THEN N'Compagnie' WHEN 'B' THEN N'Météo'
 WHEN 'C' THEN N'Système aérien national' WHEN 'D' THEN N'Sécurité' END
FROM bronze.Dim_Cancellation b
CROSS APPLY (SELECT COALESCE(NULLIF(LTRIM(RTRIM(b.code)),''),'') AS code) v
WHERE v.code IN ('','A','B','C','D');
