USE FlightsDW;

-- 1. La premiere ligne du fichier, conservee sans conversion.
SELECT * FROM bronze.Flights WHERE ligne_source=1;

-- 2. Le meme vol apres nettoyage : les retards sont numeriques.
SELECT * FROM silver.Flights WHERE ligne_source=1;

-- 3. Les dimensions auxquelles appartient ce vol.
SELECT * FROM gold.Dim_Date WHERE full_date='2019-01-09';
SELECT * FROM gold.Dim_Airline WHERE dot_code=19977 AND airline_code='UA';
SELECT * FROM gold.Dim_Airport WHERE airport_code IN ('FLL','EWR');

-- 4. Le fait : les cles des dimensions et les mesures du vol.
SELECT f.*, d.full_date, a.airline_name,
       o.airport_code AS origine, z.airport_code AS destination
FROM gold.Fact_Flights f
JOIN gold.Dim_Date d ON d.date_key=f.date_key
JOIN gold.Dim_Airline a ON a.airline_key=f.airline_key
JOIN gold.Dim_Airport o ON o.airport_key=f.origin_airport_key
JOIN gold.Dim_Airport z ON z.airport_key=f.dest_airport_key
WHERE d.full_date='2019-01-09' AND a.dot_code=19977 AND a.airline_code='UA'
  AND f.FL_NUMBER=1562 AND o.airport_code='FLL' AND z.airport_code='EWR'
  AND f.CRS_DEP_TIME=1155;
