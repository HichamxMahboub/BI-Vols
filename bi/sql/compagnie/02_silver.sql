TRUNCATE TABLE silver.Dim_Airline;
INSERT INTO silver.Dim_Airline([dot_code], [airline_code], [airline_name], [airline_dot])
SELECT CONVERT(int,v.dot_code), LTRIM(RTRIM(b.AIRLINE_CODE)),
 MIN(NULLIF(LTRIM(RTRIM(b.AIRLINE)),'')),
 MIN(NULLIF(LTRIM(RTRIM(b.AIRLINE_DOT)),''))
FROM bronze.Dim_Airline b
CROSS APPLY (SELECT TRY_CONVERT(decimal(18,2),b.DOT_CODE) AS dot_code) v
WHERE v.dot_code = FLOOR(v.dot_code)
  AND v.dot_code BETWEEN -2147483648 AND 2147483647
  AND NULLIF(LTRIM(RTRIM(b.AIRLINE_CODE)),'') IS NOT NULL
  AND LEN(LTRIM(RTRIM(b.AIRLINE_CODE))) <= 10
GROUP BY CONVERT(int,v.dot_code), LTRIM(RTRIM(b.AIRLINE_CODE));
