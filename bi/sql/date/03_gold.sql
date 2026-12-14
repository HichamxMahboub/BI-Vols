-- Inserer seulement les elements absents.
INSERT INTO gold.Dim_Date([date_key], [full_date], [year], [quarter], [month], [day], [day_of_week], [is_weekend])
SELECT s.[date_key], s.[full_date], s.[year], s.[quarter], s.[month], s.[day], s.[day_of_week], s.[is_weekend]
FROM silver.Dim_Date s
WHERE NOT EXISTS (
 SELECT 1 FROM gold.Dim_Date g WHERE g.[date_key] = s.[date_key]
);
