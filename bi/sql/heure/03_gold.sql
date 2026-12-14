-- Inserer seulement les elements absents.
INSERT INTO gold.Dim_Time([time_key], [hour], [minute], [time_label])
SELECT s.[time_key], s.[hour], s.[minute], s.[time_label]
FROM silver.Dim_Time s
WHERE NOT EXISTS (
 SELECT 1 FROM gold.Dim_Time g WHERE g.[time_key] = s.[time_key]
);
