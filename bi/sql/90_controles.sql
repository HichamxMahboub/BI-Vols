USE FlightsDW;
SELECT COUNT_BIG(*) lignes_csv FROM bronze.Flights;
SELECT COUNT_BIG(*) candidats FROM silver.Candidats;
SELECT COUNT_BIG(*) rejets FROM silver.Rejets;
SELECT COUNT_BIG(*) vols_uniques FROM silver.Flights;
SELECT COUNT_BIG(*) faits FROM gold.Fact_Flights;
SELECT motif,COUNT_BIG(*) nombre FROM silver.Rejets GROUP BY motif;
SELECT COUNT_BIG(*) annulations,
       CAST(100.0*COUNT_BIG(*)/(SELECT COUNT_BIG(*) FROM gold.Fact_Flights) AS decimal(9,4)) taux
FROM gold.Fact_Flights WHERE CANCELLED=1;
SELECT name,is_disabled,is_not_trusted FROM sys.foreign_keys
WHERE parent_object_id=OBJECT_ID('gold.Fact_Flights');
DBCC CHECKCONSTRAINTS ('gold.Fact_Flights') WITH ALL_CONSTRAINTS;
