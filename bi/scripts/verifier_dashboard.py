#!/usr/bin/env python3
from pathlib import Path
import json,sys,math
from sqlutil import query
R=Path(__file__).resolve().parents[1];D=json.loads((R/'dashboard/donnees_gold.json').read_text());M=D['monthly'];A=D['airport_stats']
def totals(year=None,airline=None):
 rows=[r for r in M if (year is None or r[0]==year) and (airline is None or r[2]==airline)]
 return {'flights':sum(r[3] for r in rows),'cancelled':sum(r[4] for r in rows),'arr_n':sum(r[5] for r in rows),'arr_sum':sum(r[6] for r in rows),'advance':sum(r[9] for r in rows),'reasons':sum(sum(r[11:16]) for r in rows)}
# Comparaison independante : Gold agrege par annee/compagnie, pas par mois.
oracle=query("SELECT d.[year] y,f.airline_key a,COUNT_BIG(*) flights,SUM(CONVERT(bigint,f.CANCELLED)) cancelled,SUM(CASE WHEN f.CANCELLED=0 AND f.ARR_DELAY IS NOT NULL THEN CONVERT(bigint,1) ELSE 0 END) arr_n,SUM(CASE WHEN f.CANCELLED=0 THEN COALESCE(f.ARR_DELAY,0) ELSE 0 END) arr_sum,SUM(CASE WHEN f.CANCELLED=0 AND f.ARR_DELAY<0 THEN CONVERT(bigint,1) ELSE 0 END) advance FROM gold.Fact_Flights f JOIN gold.Dim_Date d ON d.date_key=f.date_key GROUP BY d.[year],f.airline_key ORDER BY d.[year],f.airline_key")
for x in oracle:
 t=totals(x['y'],x['a'])
 for k in ['flights','cancelled','arr_n','arr_sum','advance']:assert math.isclose(t[k],x[k],abs_tol=.01),(x,k,t)
 assert t['reasons']==t['cancelled']
 ap=[r for r in A if r[0]==x['y'] and r[1]==x['a']];assert sum(r[3] for r in ap)==t['flights'];assert sum(r[4] for r in ap)==t['cancelled']
whole=totals();assert whole['flights']==3000000 and whole['cancelled']==79140
ua=next(a['key'] for a in D['airlines'] if a['code']=='UA' and a['dot']==19977)
ev=next(a['key'] for a in D['airlines'] if a['code']=='EV')
assert totals(2020)['flights']==479350
assert totals(2020,ua)['flights']==31584 and totals(2020,ua)['cancelled']==2260
assert totals(2020,ua)['arr_sum']<0
assert totals(2023,ev)['flights']==0
assert D['meta']['max_date']=='2023-08-31'
html=(R/'dashboard/index.html').read_text();assert '__DONNEES_GOLD__' not in html
secret=json.loads((R/'config/local.json').read_text())['SQL_PASSWORD'];assert secret not in html and secret not in (R/'dashboard/donnees_gold.json').read_text()
report={'validation':'OK','vols':whole['flights'],'annulations':whole['cancelled'],'taux_pct':100*whole['cancelled']/whole['flights'],'retard_moyen_arrivee':whole['arr_sum']/whole['arr_n'],'groupes_annee_compagnie_verifies':len(oracle),'aeroports_rapproches':True,'filtre_2020':totals(2020),'filtre_2020_UA':totals(2020,ua),'cas_vide_2023_EV':totals(2023,ev),'annee_2023_partielle':True,'identifiants_prives_absents':True}
(R/'dashboard/VERIFICATION.json').write_text(json.dumps(report,indent=2,ensure_ascii=False));print(json.dumps(report,indent=2,ensure_ascii=False))
