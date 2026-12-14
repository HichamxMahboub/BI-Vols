-- Source du tableau de bord : uniquement les faits et dimensions Gold.
-- Les moyennes sont reconstituees a partir des sommes et effectifs connus,
-- jamais par moyenne de moyennes. Les retards negatifs sont conserves.
SELECT
 JSON_QUERY((SELECT COUNT_BIG(*) flights,
   SUM(CONVERT(bigint,f.CANCELLED)) cancelled,
   MIN(d.full_date) min_date,MAX(d.full_date) max_date,
   SUM(CASE WHEN f.CANCELLED=0 AND f.ARR_DELAY IS NOT NULL THEN CONVERT(bigint,1) ELSE 0 END) arr_n,
   SUM(CASE WHEN f.CANCELLED=0 THEN COALESCE(f.ARR_DELAY,0) ELSE 0 END) arr_sum
  FROM gold.Fact_Flights f JOIN gold.Dim_Date d ON d.date_key=f.date_key
  FOR JSON PATH,WITHOUT_ARRAY_WRAPPER)) meta,
 JSON_QUERY((SELECT airline_key [key],airline_code code,airline_name name,dot_code dot
  FROM gold.Dim_Airline ORDER BY airline_name FOR JSON PATH)) airlines,
 JSON_QUERY((SELECT airport_key [key],airport_code code,airport_city city
  FROM gold.Dim_Airport ORDER BY airport_code FOR JSON PATH)) airports,
 JSON_QUERY((SELECT d.[year] y,d.[month] m,f.airline_key a,
  COUNT_BIG(*) n,SUM(CONVERT(bigint,f.CANCELLED)) c,
  SUM(CASE WHEN f.CANCELLED=0 AND f.ARR_DELAY IS NOT NULL THEN CONVERT(bigint,1) ELSE 0 END) arr_n,
  SUM(CASE WHEN f.CANCELLED=0 THEN COALESCE(f.ARR_DELAY,0) ELSE 0 END) arr_sum,
  SUM(CASE WHEN f.CANCELLED=0 AND f.DEP_DELAY IS NOT NULL THEN CONVERT(bigint,1) ELSE 0 END) dep_n,
  SUM(CASE WHEN f.CANCELLED=0 THEN COALESCE(f.DEP_DELAY,0) ELSE 0 END) dep_sum,
  SUM(CASE WHEN f.CANCELLED=0 AND f.ARR_DELAY<0 THEN CONVERT(bigint,1) ELSE 0 END) advance,
  SUM(CONVERT(bigint,f.DIVERTED)) diverted,
  SUM(CASE WHEN f.CANCELLED=1 AND f.CANCELLATION_CODE='A' THEN CONVERT(bigint,1) ELSE 0 END) reason_a,
  SUM(CASE WHEN f.CANCELLED=1 AND f.CANCELLATION_CODE='B' THEN CONVERT(bigint,1) ELSE 0 END) reason_b,
  SUM(CASE WHEN f.CANCELLED=1 AND f.CANCELLATION_CODE='C' THEN CONVERT(bigint,1) ELSE 0 END) reason_c,
  SUM(CASE WHEN f.CANCELLED=1 AND f.CANCELLATION_CODE='D' THEN CONVERT(bigint,1) ELSE 0 END) reason_d,
  SUM(CASE WHEN f.CANCELLED=1 AND f.CANCELLATION_CODE='' THEN CONVERT(bigint,1) ELSE 0 END) reason_unknown
  FROM gold.Fact_Flights f JOIN gold.Dim_Date d ON d.date_key=f.date_key
  GROUP BY d.[year],d.[month],f.airline_key
  ORDER BY d.[year],d.[month],f.airline_key FOR JSON PATH)) monthly,
 JSON_QUERY((SELECT d.[year] y,f.airline_key a,f.origin_airport_key o,
  COUNT_BIG(*) n,SUM(CONVERT(bigint,f.CANCELLED)) c
  FROM gold.Fact_Flights f JOIN gold.Dim_Date d ON d.date_key=f.date_key
  GROUP BY d.[year],f.airline_key,f.origin_airport_key
  ORDER BY d.[year],f.airline_key,f.origin_airport_key FOR JSON PATH)) airport_stats
