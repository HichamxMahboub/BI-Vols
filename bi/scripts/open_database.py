#!/usr/bin/env python3
"""Open FlightsDW in DBeaver without putting the password in command arguments."""
from pathlib import Path
import json,subprocess,os,sys
R=Path(__file__).resolve().parents[1]
c=json.loads((R/'config/local.json').read_text())
ws=Path.home()/'.local/share/DBeaverData/workspace-FlightsDW'
v=R/'config/dbeaver-vars.properties';v.write_text('flightsPassword='+c['SQL_PASSWORD']+'\n');v.chmod(0o600)
connection_id=None
for p in ws.glob('*/.dbeaver/data-sources.json'):
 for k,val in json.loads(p.read_text()).get('connections',{}).items():
  if val.get('name')=='FlightsDW - Flight punctuality':connection_id=k
params=['name=FlightsDW - Flight punctuality','driver=SQL Server','host='+c['SQL_HOST'],'port='+c['SQL_PORT'],'database='+c['SQL_DB'],
'url=jdbc:sqlserver://'+c['SQL_HOST']+':'+c['SQL_PORT']+';databaseName='+c['SQL_DB']+';encrypt=true;trustServerCertificate=true;applicationName=DBeaver-FlightsDW',
'user='+c['SQL_USER'],'password=${flightsPassword}','savePassword=true','openConsole=true','save=true','prop.encrypt=true','prop.trustServerCertificate=true']
params+=['create=false','id='+connection_id] if connection_id else ['create=true']
log=R/'config/dbeaver.log';f=log.open('a');log.chmod(0o600)
env=os.environ.copy();env['GTK_THEME']='Adwaita'
p=subprocess.Popen([str(Path.home()/'.local/opt/dbeaver/dbeaver'),'-nosplash','-data',str(ws),'-vars',str(v),'-con','|'.join(params),'-f',str(Path(next((v for v in sys.argv[1:] if v.endswith('.sql')),str(R/'sql/90_controles.sql'))).resolve()),'-bringToFront'],stdout=f,stderr=f,env=env,start_new_session=True)
print('DBeaver launched for FlightsDW. PID:',p.pid)

if '--wait' in sys.argv: sys.exit(p.wait())
