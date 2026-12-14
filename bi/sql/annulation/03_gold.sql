-- Inserer seulement les elements absents.
INSERT INTO gold.Dim_Cancellation([cancellation_key], [reason])
SELECT s.[cancellation_key], s.[reason]
FROM silver.Dim_Cancellation s
WHERE NOT EXISTS (
 SELECT 1 FROM gold.Dim_Cancellation g WHERE g.[cancellation_key] = s.[cancellation_key]
);
