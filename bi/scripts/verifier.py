#!/usr/bin/env python3
"""Mesurer les trois couches et verifier l'etoile sans table de lots."""
from pathlib import Path
import json,sys,argparse,re
from sqlutil import CONFIG, query as requete
R=Path(__file__).resolve().parents[1]
a=argparse.ArgumentParser();a.add_argument('name',nargs='?',default='courant');a.add_argument('--database',default='FlightsDW');args=a.parse_args();db=args.database
if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*',db) or not re.fullmatch(r'[A-Za-z0-9_-]+',args.name):
 a.error('Nom de base ou de rapport invalide.')
def query(sql):
 return requete(sql,database=db)
m=query("""SELECT
 (SELECT COUNT_BIG(*) FROM bronze.Flights) lignes_csv,
 (SELECT COUNT_BIG(*) FROM silver.Candidats) candidats,
 (SELECT COUNT_BIG(*) FROM silver.Rejets) rejets,
 (SELECT COUNT_BIG(*) FROM silver.Flights) vols_uniques_silver,
 (SELECT COUNT_BIG(*) FROM gold.Fact_Flights) faits_gold,
 (SELECT SUM(CONVERT(bigint,CANCELLED)) FROM gold.Fact_Flights) annulations,
 (SELECT CAST(100.0*SUM(CONVERT(bigint,CANCELLED))/NULLIF(COUNT_BIG(*),0) AS decimal(9,4)) FROM gold.Fact_Flights) taux_annulation,
 (SELECT COUNT_BIG(*) FROM gold.Fact_Flights WHERE DEP_DELAY IS NULL) null_dep,
 (SELECT COUNT_BIG(*) FROM gold.Fact_Flights WHERE ARR_DELAY IS NULL) null_arr,
 (SELECT COUNT_BIG(*) FROM gold.Fact_Flights WHERE DEP_DELAY<0) negative_dep,
 (SELECT COUNT_BIG(*) FROM gold.Fact_Flights WHERE ARR_DELAY<0) negative_arr,
 (SELECT COUNT(*) FROM sys.foreign_keys WHERE parent_object_id=OBJECT_ID('gold.Fact_Flights') AND is_disabled=0 AND is_not_trusted=0) cles_etrangeres_actives,
 (SELECT COUNT_BIG(*) FROM gold.Fact_Flights f
 LEFT JOIN gold.Dim_Date d ON d.date_key=f.date_key
 LEFT JOIN gold.Dim_Airline a ON a.airline_key=f.airline_key
 LEFT JOIN gold.Dim_Airport o ON o.airport_key=f.origin_airport_key
 LEFT JOIN gold.Dim_Airport z ON z.airport_key=f.dest_airport_key
 LEFT JOIN gold.Dim_Time hd ON hd.time_key=f.CRS_DEP_TIME
 LEFT JOIN gold.Dim_Time ha ON ha.time_key=f.CRS_ARR_TIME
 LEFT JOIN gold.Dim_Cancellation c ON c.cancellation_key=f.CANCELLATION_CODE
 WHERE d.date_key IS NULL OR a.airline_key IS NULL OR o.airport_key IS NULL
    OR z.airport_key IS NULL OR hd.time_key IS NULL OR ha.time_key IS NULL
    OR c.cancellation_key IS NULL) orphelins""")[0]
m['doublons_dans_fichier']=m['lignes_csv']-m['rejets']-m['vols_uniques_silver']
m['dimensions']=query("SELECT 'Date' dimension,(SELECT COUNT_BIG(*) FROM bronze.Dim_Date) bronze,(SELECT COUNT_BIG(*) FROM silver.Dim_Date) silver,(SELECT COUNT_BIG(*) FROM gold.Dim_Date) gold UNION ALL SELECT 'Compagnie',(SELECT COUNT_BIG(*) FROM bronze.Dim_Airline),(SELECT COUNT_BIG(*) FROM silver.Dim_Airline),(SELECT COUNT_BIG(*) FROM gold.Dim_Airline) UNION ALL SELECT 'Aeroport',(SELECT COUNT_BIG(*) FROM bronze.Dim_Airport),(SELECT COUNT_BIG(*) FROM silver.Dim_Airport),(SELECT COUNT_BIG(*) FROM gold.Dim_Airport) UNION ALL SELECT 'Heure',(SELECT COUNT_BIG(*) FROM bronze.Dim_Time),(SELECT COUNT_BIG(*) FROM silver.Dim_Time),(SELECT COUNT_BIG(*) FROM gold.Dim_Time) UNION ALL SELECT 'Annulation',(SELECT COUNT_BIG(*) FROM bronze.Dim_Cancellation),(SELECT COUNT_BIG(*) FROM silver.Dim_Cancellation),(SELECT COUNT_BIG(*) FROM gold.Dim_Cancellation)")
m['motifs_rejets']=query('SELECT motif,COUNT_BIG(*) nombre FROM silver.Rejets GROUP BY motif')
rates_sql=(R/'sql/91_taux_compagnie.sql').read_text(encoding='utf-8').replace('USE FlightsDW;','').strip().rstrip(';');m['taux_compagnies']=query(rates_sql)
m['vol_exemple']=query("""SELECT b.ligne_source,b.FL_DATE date_brute,b.DEP_DELAY retard_brut,
 s.FL_DATE date_silver,s.DEP_DELAY retard_silver,s.ARR_DELAY arrivee_silver,
 g.flight_id,g.DEP_DELAY retard_gold,g.ARR_DELAY arrivee_gold,a.airline_code,o.airport_code origine,z.airport_code destination
 FROM bronze.Flights b JOIN silver.Flights s ON s.ligne_source=b.ligne_source
 JOIN gold.Dim_Date d ON d.full_date=s.FL_DATE
 JOIN gold.Dim_Airline a ON a.dot_code=s.DOT_CODE AND a.airline_code=s.AIRLINE_CODE
 JOIN gold.Dim_Airport o ON o.airport_code=s.ORIGIN
 JOIN gold.Dim_Airport z ON z.airport_code=s.DEST
 JOIN gold.Fact_Flights g ON g.date_key=d.date_key AND g.airline_key=a.airline_key
 AND g.origin_airport_key=o.airport_key AND g.dest_airport_key=z.airport_key
 AND g.FL_NUMBER=s.FL_NUMBER AND g.CRS_DEP_TIME=s.CRS_DEP_TIME
 WHERE b.ligne_source=1""")
assert m['cles_etrangeres_actives']==7 and m['orphelins']==0,m
assert m['lignes_csv']==m['candidats']==m['vols_uniques_silver']+m['rejets']+m['doublons_dans_fichier']
if args.name in ['complet','relance','final']:
 assert m['lignes_csv']==m['vols_uniques_silver']==m['faits_gold']==3000000
 assert m['annulations']==79140 and m['taux_annulation']==2.638
 source=json.loads((R/'evidence/source_profile.json').read_text(encoding='utf-8'))
 for k in ['null_dep','null_arr','negative_dep','negative_arr']:assert m[k]==source[k],(k,m[k],source[k])
 assert m['taux_compagnies']==json.loads((R/'evidence/validation_simple/reference_compagnies.json').read_text(encoding='utf-8'))
 assert len(m['vol_exemple'])==1 and m['vol_exemple'][0]['retard_gold']==-4 and m['vol_exemple'][0]['arrivee_gold']==-14
if args.name=='extrait':assert m['lignes_csv']==m['vols_uniques_silver']==m['faits_gold']==10000 and m['rejets']==0
if args.name=='robustesse':assert m['lignes_csv']==5 and m['rejets']==3 and m['vols_uniques_silver']==1 and m['doublons_dans_fichier']==1
m['database']=db;m['validation']='OK';dest=CONFIG.parent/'validation'/(args.name+'.json');dest.parent.mkdir(exist_ok=True);dest.write_text(json.dumps(m,indent=2,ensure_ascii=False),encoding='utf-8');print(json.dumps(m,indent=2,ensure_ascii=False))
