USE FlightsDW;

-- Meme dimension, trois couches : valeurs brutes, propres, puis cle technique.
SELECT * FROM bronze.Dim_Airline ORDER BY DOT_CODE,AIRLINE_CODE;
SELECT * FROM silver.Dim_Airline ORDER BY dot_code,airline_code;
SELECT * FROM gold.Dim_Airline ORDER BY dot_code,airline_code;

-- United n'existe qu'une fois dans Gold, mais sa cle est reutilisee par ses vols.
SELECT a.airline_key,a.airline_code,a.airline_name,COUNT_BIG(*) AS nombre_vols
FROM gold.Dim_Airline a
JOIN gold.Fact_Flights f ON f.airline_key=a.airline_key
GROUP BY a.airline_key,a.airline_code,a.airline_name
ORDER BY nombre_vols DESC;
