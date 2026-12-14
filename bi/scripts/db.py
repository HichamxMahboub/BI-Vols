#!/usr/bin/env python3
import json,pathlib,subprocess,sys,os
R=pathlib.Path(__file__).resolve().parents[1];c=json.loads((R/'config/local.json').read_text())
sql=pathlib.Path(sys.argv[1]).read_text() if len(sys.argv)>1 else sys.stdin.read()
p=subprocess.run(['docker','exec','-i','-e','SQLCMDPASSWORD',c['container'],'/opt/mssql-tools18/bin/sqlcmd','-S','localhost','-U',c['SQL_USER'],'-d',c.get('SQL_DB','FlightsDW'),'-C','-b','-r','1','-w','65535','-s','|'],env=dict(os.environ,SQLCMDPASSWORD=c['SQL_PASSWORD']),input=sql,text=True)
sys.exit(p.returncode)
