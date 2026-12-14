-- Inserer seulement les elements absents.
INSERT INTO gold.Dim_Airline([dot_code], [airline_code], [airline_name], [airline_dot])
SELECT s.[dot_code], s.[airline_code], s.[airline_name], s.[airline_dot]
FROM silver.Dim_Airline s
WHERE NOT EXISTS (
 SELECT 1 FROM gold.Dim_Airline g WHERE g.[dot_code] = s.[dot_code] AND g.[airline_code] = s.[airline_code]
);
