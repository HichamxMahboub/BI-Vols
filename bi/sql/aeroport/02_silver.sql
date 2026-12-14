TRUNCATE TABLE silver.Dim_Airport;
INSERT INTO silver.Dim_Airport([airport_code], [airport_city], [city_name], [state])
SELECT v.code, MIN(v.city),
 CASE WHEN CHARINDEX(',',MIN(v.city))>0
      THEN LEFT(MIN(v.city),CHARINDEX(',',MIN(v.city))-1)
      ELSE MIN(v.city) END AS city_name,
 CASE WHEN CHARINDEX(',',MIN(v.city))>0
      THEN LTRIM(SUBSTRING(MIN(v.city),CHARINDEX(',',MIN(v.city))+1,10))
      END AS state
FROM bronze.Dim_Airport b
CROSS APPLY (SELECT NULLIF(LTRIM(RTRIM(b.airport_code)),'') AS code,
                    NULLIF(LTRIM(RTRIM(b.airport_city)),'') AS city) v
WHERE v.code IS NOT NULL AND LEN(v.code) <= 10
GROUP BY v.code;
