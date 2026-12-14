-- Lecture seule : rapprochement SQL Server / Power BI.
-- Executer sur FlightsDW lorsque aucun chargement ETL n'est en cours.
-- Reference : resultats DAX communiques le 14/12/2026, sans filtre.
SET NOCOUNT ON;
;WITH kpi AS (
 SELECT
 COUNT_BIG(*) AS n,
 COUNT_BIG(CASE WHEN CANCELLED=1 THEN 1 END) AS c,
 COUNT_BIG(CASE WHEN DIVERTED=1 THEN 1 END) AS d,
 COUNT_BIG(CASE WHEN CANCELLED=0 AND DIVERTED=0 AND ARR_DELAY IS NOT NULL THEN 1 END) AS e,
 COUNT_BIG(CASE WHEN CANCELLED=0 AND DIVERTED=0 AND ARR_DELAY<15 THEN 1 END) AS p,
 COUNT_BIG(CASE WHEN CANCELLED=0 AND DIVERTED=0 AND ARR_DELAY>=15 THEN 1 END) AS r,
 AVG(CASE WHEN CANCELLED=0 THEN CAST(DEP_DELAY AS decimal(28,10)) END) AS dep,
 AVG(CASE WHEN CANCELLED=0 AND DIVERTED=0 THEN CAST(ARR_DELAY AS decimal(28,10)) END) AS arr,
 AVG(CASE WHEN CANCELLED=0 AND DIVERTED=0 AND ARR_DELAY>=15 THEN CAST(ARR_DELAY AS decimal(28,10)) END) AS retard,
 AVG(CASE WHEN CANCELLED=0 AND DIVERTED=0 THEN CAST(DISTANCE AS decimal(28,10)) END) AS distance,
 AVG(CASE WHEN CANCELLED=0 AND DIVERTED=0 THEN CAST(ELAPSED_TIME AS decimal(28,10)) END) AS duree,
 AVG(CASE WHEN CANCELLED=0 AND DIVERTED=0 THEN CAST(AIR_TIME AS decimal(28,10)) END) AS air,
 COUNT_BIG(CASE WHEN CANCELLED=0 AND DIVERTED=0 AND ARR_DELAY IS NULL THEN 1 END) AS non_evaluables,
 COUNT_BIG(CASE WHEN CANCELLED=1 AND DIVERTED=1 THEN 1 END) AS chevauchement,
 COUNT_BIG(CASE WHEN CANCELLED IS NULL OR CANCELLED NOT IN (0,1) OR DIVERTED IS NULL OR DIVERTED NOT IN (0,1) THEN 1 END) AS flags_invalides
 FROM gold.Fact_Flights
)
SELECT v.indicateur,
 CAST(v.attendu AS decimal(28,8)) AS power_bi,
 CAST(v.observe AS decimal(28,8)) AS sql_server,
 CASE WHEN v.observe IS NOT NULL AND ABS(v.observe-v.attendu)<=v.tolerance THEN 'OK' ELSE 'ECART' END AS validation
FROM kpi
CROSS APPLY (VALUES
 (1, 'Nb Vols', 3000000.0, CAST(n AS decimal(28,10)), 0.0),
 (2, 'Nb Annulations', 79140.0, c, 0.0),
 (3, 'Nb Deroutements', 7056.0, d, 0.0),
 (4, 'Nb Non Annules', 2920860.0, n-c, 0.0),
 (5, 'Nb Vols Evaluables', 2913802.0, e, 0.0),
 (6, 'Nb Vols Ponctuels', 2379939.0, p, 0.0),
 (7, 'Nb Vols Retardes', 533863.0, r, 0.0),
 (8, 'Taux Annulation (%)', 2.638, 100.0*c/NULLIF(n,0), 0.000001),
 (9, 'Taux Deroutement (%)', 0.2352, 100.0*d/NULLIF(n,0), 0.000001),
 (10, 'Taux Ponctualite (%)', 81.6781304975, 100.0*p/NULLIF(e,0), 0.000001),
 (11, 'Taux Retard (%)', 18.3218695025, 100.0*r/NULLIF(e,0), 0.000001),
 (12, 'Ecart Moyen Depart', 10.0957313942, dep, 0.000001),
 (13, 'Ecart Moyen Arrivee', 4.2608581503, arr, 0.000001),
 (14, 'Retard Moyen Arrivee', 67.5262867065, retard, 0.000001),
 (15, 'Distance Moyenne', 810.7195943859, distance, 0.000001),
 (16, 'Duree Moyenne', 136.6205411349, duree, 0.000001),
 (17, 'Temps Moyen En Vol', 112.3108395835, air, 0.000001),
 (18, 'Flags invalides', 0.0, flags_invalides, 0.0)
) v(ordre,indicateur,attendu,observe,tolerance)
ORDER BY v.ordre;
-- Diagnostic exact des vols exclus. Le chevauchement peut expliquer une
-- partie de la difference ; ne pas supposer que les statuts sont disjoints.
SELECT COUNT_BIG(CASE WHEN CANCELLED=0 AND DIVERTED=0 AND ARR_DELAY IS NULL THEN 1 END) AS retard_arrivee_absent_hors_annules_deroutes,
 COUNT_BIG(CASE WHEN CANCELLED=1 AND DIVERTED=1 THEN 1 END) AS annules_et_deroutes
FROM gold.Fact_Flights;
-- Periode reelle des vols, utile pour les comparaisons annuelles.
SELECT d.[year], MIN(d.full_date) AS premiere_date, MAX(d.full_date) AS derniere_date, COUNT_BIG(*) AS vols
FROM gold.Fact_Flights f JOIN gold.Dim_Date d ON f.date_key=d.date_key
GROUP BY d.[year] ORDER BY d.[year];
