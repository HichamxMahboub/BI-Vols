TRUNCATE TABLE silver.Dim_Date;
INSERT INTO silver.Dim_Date([date_key], [full_date], [year], [quarter], [month], [day], [day_of_week], [is_weekend])
SELECT DISTINCT
 CONVERT(int,CONVERT(char(8),v.full_date,112)) AS date_key,
 v.full_date, YEAR(v.full_date), DATEPART(quarter,v.full_date),
 MONTH(v.full_date), DAY(v.full_date),
 DATEDIFF(day,'19000101',v.full_date)%7+1 AS day_of_week,
 CASE WHEN DATEDIFF(day,'19000101',v.full_date)%7 >= 5 THEN 1 ELSE 0 END
FROM bronze.Dim_Date b
CROSS APPLY (SELECT TRY_CONVERT(date,b.FL_DATE,23) AS full_date) v
WHERE YEAR(v.full_date) BETWEEN 2019 AND 2023;
