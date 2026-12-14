TRUNCATE TABLE bronze.Dim_Date;
INSERT INTO bronze.Dim_Date([FL_DATE])
SELECT DISTINCT FL_DATE FROM bronze.Flights;
