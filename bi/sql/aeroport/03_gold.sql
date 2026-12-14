-- Inserer seulement les elements absents.
INSERT INTO gold.Dim_Airport([airport_code], [airport_city], [city_name], [state])
SELECT s.[airport_code], s.[airport_city], s.[city_name], s.[state]
FROM silver.Dim_Airport s
WHERE NOT EXISTS (
 SELECT 1 FROM gold.Dim_Airport g WHERE g.[airport_code] = s.[airport_code]
);
