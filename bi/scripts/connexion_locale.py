"""Connexion privee PDI : proprietes de lancement, sans parametre de lot."""
from pathlib import Path
import os,re

def environnement(c,database,options):
 env=os.environ.copy();props=Path.home()/'.kettle/kettle.properties';props.parent.mkdir(exist_ok=True)
 text=props.read_text() if props.exists() else ''
 # Les variables PDI sont lues dans kettle.properties, pas dans l'environnement Unix.
 value=c['SQL_PASSWORD'].replace('\\','\\\\').replace('\n','\\n').replace('\r','\\r')
 text=re.sub(r'^\s*FLIGHTS_SQL_PASSWORD\s*=.*\n?', '', text,flags=re.M)
 props.write_text(text.rstrip()+'\nFLIGHTS_SQL_PASSWORD='+value+'\n');props.chmod(0o600)
 public={'SQL_HOST':c['SQL_HOST'],'SQL_PORT':str(c['SQL_PORT']),'SQL_DB':database,'SQL_USER':c['SQL_USER']}
 for v in public.values():
  if not re.fullmatch(r'[A-Za-z0-9_.:\\-]+',v):raise ValueError('Valeur de connexion non prise en charge : caracteres speciaux')
 env.update(PENTAHO_DI_JAVA_OPTIONS=options+' '+ ' '.join('-D'+k+'='+v for k,v in public.items()),GTK_THEME='Adwaita',SKIP_WEBKITGTK_CHECK='1')
 jhome=env.get('PENTAHO_JAVA_HOME',str(Path.home()/'.local/opt/pentaho/java11'));env.update(PENTAHO_JAVA_HOME=jhome,JAVA_HOME=jhome)
 return env
