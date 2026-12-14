TRUNCATE TABLE bronze.Dim_Cancellation;
INSERT INTO bronze.Dim_Cancellation([code])
SELECT DISTINCT COALESCE(CANCELLATION_CODE, '') AS code FROM bronze.Flights;
