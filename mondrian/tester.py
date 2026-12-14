#!/usr/bin/env python3
from pathlib import Path
import os, subprocess, json, sys, shutil, math, tempfile
P=Path(__file__).resolve().parent
H=Path.home()
pdi=Path(os.getenv('PDI_HOME',str(H/'.local/opt/pentaho/9.4/data-integration')))
project=Path(os.getenv('BI_PROJECT_DIR',str(P.parent/'bi')))
secret=H/'.config/bi-vols/metabase-reader.json'
java=Path(os.getenv('PENTAHO_JAVA_HOME',str(H/'.local/opt/pentaho/java11')))/'bin/java'
if not java.is_file():java=shutil.which('java')
if not java:sys.exit('Java 11 introuvable.')
if not pdi.is_dir():sys.exit(f'PDI_HOME introuvable : {pdi}')
lib=sorted((pdi/'lib').glob('*.jar'))
extra=sorted(x for x in pdi.rglob('*.jar') if any(s in x.name.lower() for s in ('mondrian','olap4j','eigenbase','javacup','java-cup','retroweaver')) and x not in lib)
external=os.getenv('MONDRIAN_LIB')
if external:extra+=sorted(Path(external).glob('*.jar'))
if not any(x.name.lower().startswith('mondrian-') or x.name=='mondrian.jar' for x in lib+extra):
 sys.exit('Mondrian absent des bibliothèques PDI. Exécuter : find ~/.local/opt/pentaho -iname "*mondrian*.jar" -o -iname "*olap4j*.jar"')
jdbc=sorted((project/'vendor').glob('mssql-jdbc*.jar'))
if not jdbc:sys.exit('Pilote JDBC Microsoft absent du dossier vendor.')
if not secret.is_file():sys.exit('Compte de lecture Metabase introuvable. Ne pas utiliser sa.')
pwd=json.loads(secret.read_text())['password']
cp=os.pathsep.join(map(str,jdbc+lib+extra)); env=dict(os.environ,FLIGHTS_READER_PASSWORD=pwd)
queries=sorted((P/'mdx').glob('*.mdx')); expected=json.loads((P/'attendus.json').read_text())
# Source-file launcher Java 11+, using dependencies from existing PDI installation.
cmd=[str(java),'-Xmx1536m','-cp',cp,str(P/'ExecuterMDX.java'),str(P/'FlightsDW.xml'),*map(str,queries)]
print('Mondrian : lancement des 8 requêtes MDX en lecture seule.',flush=True)
current=''; observed={}; annual=None; durations={}; log=[]
with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=env) as proc:
 for line in proc.stdout:
  line=line.replace(pwd,'[masqué]').rstrip(); print(line,flush=True);log.append(line)
  parts=line.split('\t')
  if parts[0]=='MDX_QUERY' and len(parts)==3:current=parts[1];durations[current]=float(parts[2])
  if parts[0]=='MDX_CELL' and len(parts)==4:
   if current=='01_kpi.mdx':observed[parts[2]]=float(parts[3])
   if current=='03_slice_2022.mdx':annual=float(parts[3])
 rc=proc.wait()
(P/'execution.log').write_text('\n'.join(log)+'\n')
checks={n:{'attendu':v,'observe':observed.get(n),'ok':n in observed and math.isclose(v,observed[n],rel_tol=0,abs_tol=1e-6)} for n,v in expected.items()}
result={'mesures':checks,'annee_2022_ok':annual==687860,'temps_mdx_ms':durations,'exit_code':rc}
(P/'validation.json').write_text(json.dumps(result,indent=2))
print(f'Parité Mondrian : {sum(x["ok"] for x in checks.values())}/17 ; année 2022 : {annual} ; requêtes exécutées : {len(durations)}/8')
if rc or not all(x['ok'] for x in checks.values()) or annual!=687860 or len(durations)!=8:sys.exit(1)
