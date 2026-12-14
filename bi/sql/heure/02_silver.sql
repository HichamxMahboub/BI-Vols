TRUNCATE TABLE silver.Dim_Time;
INSERT INTO silver.Dim_Time([time_key], [hour], [minute], [time_label])
SELECT DISTINCT CONVERT(int,v.hhmm),
 CONVERT(int,v.hhmm)/100 AS hour,
 CONVERT(int,v.hhmm)%100 AS minute,
 RIGHT('0000'+CONVERT(varchar(4),CONVERT(int,v.hhmm)),4)
FROM bronze.Dim_Time b
CROSS APPLY (SELECT TRY_CONVERT(decimal(18,2),b.hhmm) AS hhmm) v
WHERE v.hhmm = FLOOR(v.hhmm) AND v.hhmm BETWEEN 0 AND 2400
  AND (v.hhmm = 2400 OR CONVERT(int,v.hhmm)%100 < 60);
