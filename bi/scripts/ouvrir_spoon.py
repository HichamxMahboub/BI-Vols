#!/usr/bin/env python3
from pathlib import Path
import json,os,sys
from connexion_locale import environnement
R=Path(__file__).resolve().parents[1];c=json.loads((R/'config/local.json').read_text());env=environnement(c,c['SQL_DB'],'-Xms512m -Xmx2048m')
pdi=Path(env.get('PDI_HOME',str(Path.home()/'.local/opt/pentaho/9.4/data-integration')));args=sys.argv[1:]
if not args:args=['-file='+str(R/'etl/Flights.kjb')]
elif len(args)==1 and args[0].endswith(('.kjb','.ktr')) and not args[0].startswith('-'):args=['-file='+str(Path(args[0]).resolve())]
os.execve(str(pdi/'spoon.sh'),[str(pdi/'spoon.sh'),*args],env)
