-- Ne rien effacer si la source est vide ou si une dimension manque.
IF NOT EXISTS (SELECT 1 FROM silver.Flights)
 THROW 52010, 'Silver est vide : charger les vols avant les faits', 1;

-- Toutes les lignes Silver doivent retrouver leurs sept references.
IF (SELECT COUNT_BIG(*) FROM silver.Flights) <> (SELECT COUNT_BIG(*)
FROM silver.Flights u
JOIN gold.Dim_Date d ON d.full_date = u.FL_DATE
JOIN gold.Dim_Airline a ON a.dot_code = u.DOT_CODE AND a.airline_code = u.AIRLINE_CODE
JOIN gold.Dim_Airport o ON o.airport_code = u.ORIGIN
JOIN gold.Dim_Airport z ON z.airport_code = u.DEST
JOIN gold.Dim_Time hd ON hd.time_key = u.CRS_DEP_TIME
JOIN gold.Dim_Time ha ON ha.time_key = u.CRS_ARR_TIME
JOIN gold.Dim_Cancellation c ON c.cancellation_key = COALESCE(u.CANCELLATION_CODE,''))
 THROW 52001, 'Dimension manquante : charger les dimensions avant les faits', 1;
