IF EXISTS (
 SELECT 1
FROM silver.Flights u
JOIN gold.Dim_Date d ON d.full_date = u.FL_DATE
JOIN gold.Dim_Airline a ON a.dot_code = u.DOT_CODE AND a.airline_code = u.AIRLINE_CODE
JOIN gold.Dim_Airport o ON o.airport_code = u.ORIGIN
JOIN gold.Dim_Airport z ON z.airport_code = u.DEST
JOIN gold.Dim_Time hd ON hd.time_key = u.CRS_DEP_TIME
JOIN gold.Dim_Time ha ON ha.time_key = u.CRS_ARR_TIME
JOIN gold.Dim_Cancellation c ON c.cancellation_key = COALESCE(u.CANCELLATION_CODE,'')
 WHERE NOT EXISTS (SELECT 1 FROM gold.Fact_Flights f WHERE f.date_key = d.date_key AND f.airline_key = a.airline_key
   AND f.FL_NUMBER = u.FL_NUMBER
   AND f.origin_airport_key = o.airport_key AND f.dest_airport_key = z.airport_key
   AND f.CRS_DEP_TIME = u.CRS_DEP_TIME)
) THROW 52002, 'Un vol Silver est absent de Gold', 1;

DBCC CHECKCONSTRAINTS ('gold.Fact_Flights') WITH ALL_CONSTRAINTS;

-- Signaler un meme vol dont les mesures auraient change.
IF EXISTS (
 SELECT u.FL_DATE, u.DOT_CODE, u.AIRLINE_CODE, u.FL_NUMBER, u.ORIGIN, u.DEST, u.CRS_DEP_TIME, u.CRS_ARR_TIME, COALESCE(u.CANCELLATION_CODE,''), u.[DEP_TIME], u.[DEP_DELAY], u.[TAXI_OUT], u.[WHEELS_OFF], u.[WHEELS_ON], u.[TAXI_IN], u.[ARR_TIME], u.[ARR_DELAY], u.[CANCELLED], u.[DIVERTED], u.[CRS_ELAPSED_TIME], u.[ELAPSED_TIME], u.[AIR_TIME], u.[DISTANCE], u.[DELAY_DUE_CARRIER], u.[DELAY_DUE_WEATHER], u.[DELAY_DUE_NAS], u.[DELAY_DUE_SECURITY], u.[DELAY_DUE_LATE_AIRCRAFT]
 FROM silver.Flights u
 EXCEPT
 SELECT d.full_date, a.dot_code, a.airline_code, f.FL_NUMBER, o.airport_code, z.airport_code, f.CRS_DEP_TIME, f.CRS_ARR_TIME, f.CANCELLATION_CODE, f.[DEP_TIME], f.[DEP_DELAY], f.[TAXI_OUT], f.[WHEELS_OFF], f.[WHEELS_ON], f.[TAXI_IN], f.[ARR_TIME], f.[ARR_DELAY], f.[CANCELLED], f.[DIVERTED], f.[CRS_ELAPSED_TIME], f.[ELAPSED_TIME], f.[AIR_TIME], f.[DISTANCE], f.[DELAY_DUE_CARRIER], f.[DELAY_DUE_WEATHER], f.[DELAY_DUE_NAS], f.[DELAY_DUE_SECURITY], f.[DELAY_DUE_LATE_AIRCRAFT]
 FROM gold.Fact_Flights f
JOIN gold.Dim_Date d ON d.date_key=f.date_key
JOIN gold.Dim_Airline a ON a.airline_key=f.airline_key
JOIN gold.Dim_Airport o ON o.airport_key=f.origin_airport_key
JOIN gold.Dim_Airport z ON z.airport_key=f.dest_airport_key
) THROW 52003, 'Contenu Silver different du fait existant', 1;
