-- Les noms d'aeroports/compagnies sont remplaces par leurs cles.
INSERT INTO gold.Fact_Flights(
 [date_key],
 [airline_key],
 [origin_airport_key],
 [dest_airport_key],
 [CRS_DEP_TIME],
 [CRS_ARR_TIME],
 [CANCELLATION_CODE],
 [FL_NUMBER],
 [DEP_TIME],
 [DEP_DELAY],
 [TAXI_OUT],
 [WHEELS_OFF],
 [WHEELS_ON],
 [TAXI_IN],
 [ARR_TIME],
 [ARR_DELAY],
 [CANCELLED],
 [DIVERTED],
 [CRS_ELAPSED_TIME],
 [ELAPSED_TIME],
 [AIR_TIME],
 [DISTANCE],
 [DELAY_DUE_CARRIER],
 [DELAY_DUE_WEATHER],
 [DELAY_DUE_NAS],
 [DELAY_DUE_SECURITY],
 [DELAY_DUE_LATE_AIRCRAFT])
SELECT
 d.date_key,
 a.airline_key,
 o.airport_key,
 z.airport_key,
 u.CRS_DEP_TIME,
 u.CRS_ARR_TIME,
 COALESCE(u.CANCELLATION_CODE,''),
 u.FL_NUMBER,
 u.[DEP_TIME],
 u.[DEP_DELAY],
 u.[TAXI_OUT],
 u.[WHEELS_OFF],
 u.[WHEELS_ON],
 u.[TAXI_IN],
 u.[ARR_TIME],
 u.[ARR_DELAY],
 u.[CANCELLED],
 u.[DIVERTED],
 u.[CRS_ELAPSED_TIME],
 u.[ELAPSED_TIME],
 u.[AIR_TIME],
 u.[DISTANCE],
 u.[DELAY_DUE_CARRIER],
 u.[DELAY_DUE_WEATHER],
 u.[DELAY_DUE_NAS],
 u.[DELAY_DUE_SECURITY],
 u.[DELAY_DUE_LATE_AIRCRAFT]
FROM silver.Flights u
JOIN gold.Dim_Date d ON d.full_date = u.FL_DATE
JOIN gold.Dim_Airline a ON a.dot_code = u.DOT_CODE AND a.airline_code = u.AIRLINE_CODE
JOIN gold.Dim_Airport o ON o.airport_code = u.ORIGIN
JOIN gold.Dim_Airport z ON z.airport_code = u.DEST
JOIN gold.Dim_Time hd ON hd.time_key = u.CRS_DEP_TIME
JOIN gold.Dim_Time ha ON ha.time_key = u.CRS_ARR_TIME
JOIN gold.Dim_Cancellation c ON c.cancellation_key = COALESCE(u.CANCELLATION_CODE,'')
WHERE NOT EXISTS (
 SELECT 1 FROM gold.Fact_Flights f WHERE f.date_key = d.date_key AND f.airline_key = a.airline_key
   AND f.FL_NUMBER = u.FL_NUMBER
   AND f.origin_airport_key = o.airport_key AND f.dest_airport_key = z.airport_key
   AND f.CRS_DEP_TIME = u.CRS_DEP_TIME
);
