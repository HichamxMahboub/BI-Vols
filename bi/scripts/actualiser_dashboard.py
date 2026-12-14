#!/usr/bin/env python3
from pathlib import Path
import sys,json,datetime,subprocess
from zoneinfo import ZoneInfo
from sqlutil import call
R=Path(__file__).resolve().parents[1]
sql=(R/'sql/94_dashboard.sql').read_text().strip()
# Une seule transaction de lecture pour garder toutes les vues coherentes.
out=call('SET NOCOUNT ON; SET XACT_ABORT ON; SET TRANSACTION ISOLATION LEVEL SERIALIZABLE; BEGIN TRAN;\n'+sql+' FOR JSON PATH; COMMIT;')
payload=json.loads(''.join(out[out.index('['):].splitlines()))[0]
assert payload['meta']['flights']>0,'Gold est vide : terminer le chargement avant actualisation'
keys=['y','m','a','n','c','arr_n','arr_sum','dep_n','dep_sum','advance','diverted','reason_a','reason_b','reason_c','reason_d','reason_unknown']
payload['monthly_columns']=keys;payload['monthly']=[[row[k] for k in keys] for row in payload['monthly']]
payload['airport_columns']=['y','a','o','n','c'];payload['airport_stats']=[[row[k] for k in payload['airport_columns']] for row in payload['airport_stats']]
payload['meta'].update(generated_at=datetime.datetime.now(ZoneInfo('Africa/Casablanca')).isoformat(timespec='seconds'),source='SQL Server / FlightsDW / Gold',period_note='2023 est une annee partielle : janvier a aout.')
rows=payload['monthly'];assert sum(r[3] for r in rows)==payload['meta']['flights'];assert sum(r[4] for r in rows)==payload['meta']['cancelled'];assert sum(r[5] for r in rows)==payload['meta']['arr_n'];assert round(sum(r[6] for r in rows),2)==round(payload['meta']['arr_sum'],2)
assert sum(sum(r[11:16]) for r in rows)==payload['meta']['cancelled']
assert sum(r[3] for r in payload['airport_stats'])==payload['meta']['flights']
assert sum(r[4] for r in payload['airport_stats'])==payload['meta']['cancelled']
D=R/'dashboard';D.mkdir(exist_ok=True);(D/'donnees_gold.json').write_text(json.dumps(payload,ensure_ascii=False,separators=(',',':')))
print(json.dumps({'vols':payload['meta']['flights'],'annulations':payload['meta']['cancelled'],'debut':payload['meta']['min_date'],'fin':payload['meta']['max_date'],'mensualites_compagnies':len(rows),'groupes_aeroports':len(payload['airport_stats'])},ensure_ascii=False),flush=True)
if (D/'index.template.html').exists():
 html=(D/'index.template.html').read_text().replace('__DONNEES_GOLD__',json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('</','<\\/'))
 (D/'index.html').write_text(html)
