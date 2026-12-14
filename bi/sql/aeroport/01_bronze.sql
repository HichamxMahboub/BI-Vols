TRUNCATE TABLE bronze.Dim_Airport;
INSERT INTO bronze.Dim_Airport([airport_code], [airport_city])
SELECT ORIGIN AS airport_code, ORIGIN_CITY AS airport_city FROM bronze.Flights
UNION
SELECT DEST, DEST_CITY FROM bronze.Flights;
