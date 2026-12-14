TRUNCATE TABLE bronze.Dim_Time;
INSERT INTO bronze.Dim_Time([hhmm])
SELECT CRS_DEP_TIME AS hhmm FROM bronze.Flights
UNION
SELECT CRS_ARR_TIME FROM bronze.Flights;
