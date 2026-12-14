USE FlightsDW;
SELECT a.dot_code,a.airline_code,a.airline_name,
 COUNT_BIG(*) total_flights,
 SUM(CONVERT(bigint,f.CANCELLED)) cancelled_flights,
 CAST(100.0*SUM(CONVERT(bigint,f.CANCELLED))/COUNT_BIG(*) AS decimal(9,4)) cancellation_rate_pct
FROM gold.Fact_Flights f
JOIN gold.Dim_Airline a ON a.airline_key=f.airline_key
GROUP BY a.dot_code,a.airline_code,a.airline_name
ORDER BY a.dot_code,a.airline_code;
