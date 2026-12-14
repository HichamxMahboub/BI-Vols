#!/usr/bin/env python3
"""Benchmark de lecture seule, 3 moteurs, Python standard. Ne vide aucun cache."""
import csv, getpass, json, math, os, re, shutil, statistics, subprocess, sys, time, urllib.request, urllib.error, importlib.util
from pathlib import Path
H=Path.home(); ROOT=Path(__file__).resolve().parents[1]; M=ROOT/'mondrian'; OUT=H/'BI-Vols-Benchmark'; OUT.mkdir(exist_ok=True)
N=5; tests=['KPI globaux','Vols 2022']; records=[]; failures={}; secrets=[]
expected=json.loads((M/'attendus.json').read_text()); names=list(expected)
values={tests[0]:list(expected.values()),tests[1]:[687860]}

def redact(s):
 for secret in secrets:
  if secret: s=s.replace(secret,'[masqué]')
 return s

def req(url,payload,headers={}):
 r=urllib.request.Request(url,data=json.dumps(payload).encode(),headers={'Content-Type':'application/json',**headers},method='POST')
 try:
  with urllib.request.urlopen(r,timeout=180) as f: return json.load(f)
 except urllib.error.HTTPError as e: raise RuntimeError(f'HTTP {e.code}: '+redact(e.read().decode(errors='replace')[:500])) from None

def validate(test,observed):
 exp=values[test]
 if len(observed)!=len(exp) or any(v is None or not math.isclose(float(v),float(e),abs_tol=1e-6,rel_tol=0) for v,e in zip(observed,exp)):
  raise RuntimeError(f'Parité échouée : {test}, valeurs {observed}')

def record(engine,test,i,ms,scope):
 records.append({'moteur':engine,'requete':test,'iteration':i,'phase':'echauffement' if i==0 else 'mesure','ms':round(ms,3),'perimetre':scope})
 print(f'{engine:10} | {test:15} | {i} | {ms:9.2f} ms | OK',flush=True)

def http_bench(engine,query):
 for i in range(N+1):
  for test in tests:
   t=time.perf_counter(); result=query(test); ms=(time.perf_counter()-t)*1000
   validate(test,result); record(engine,test,i,ms,'HTTP aller-retour + résultat JSON')

def metabase():
 # Reuse only SQL definitions from the prior provisioning script; no main() call.
 spec=importlib.util.spec_from_file_location('metabase_config',ROOT/'metabase/configurer_metabase_v2.py'); mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 email=input('E-mail Metabase : ').strip(); password=getpass.getpass('Mot de passe Metabase : ');secrets.append(password)
 base='http://127.0.0.1:3000/api'; token=req(base+'/session',{'username':email,'password':password})['id'];secrets.append(token)
 headers={'X-Metabase-Session':token}
 with urllib.request.urlopen(urllib.request.Request(base+'/database',headers=headers),timeout=30) as f: dbs=json.load(f)
 dbs=dbs if isinstance(dbs,list) else dbs['data']; dbid=next(x['id'] for x in dbs if x['name']==mod.DBNAME)
 sql={tests[0]:'SELECT '+', '.join(f'{expr} AS k{i}' for i,(_,expr,_,_) in enumerate(mod.METRICS))+mod.FACT,tests[1]:'SELECT COUNT_BIG(*) AS k0'+mod.FACT+mod.DATE+' WHERE d.[year]=2022'}
 def query(test):
  data=req(base+'/dataset',mod.dataset(dbid,sql[test]),headers)
  if data.get('status')!='completed': raise RuntimeError('Requête Metabase non terminée')
  return data['data']['rows'][0]
 http_bench('Metabase',query)

def powerbi():
 token=subprocess.check_output(['az','account','get-access-token','--resource','https://analysis.windows.net/powerbi/api','--query','accessToken','-o','tsv'],text=True,timeout=90).strip();secrets.append(token)
 url='https://api.powerbi.com/v1.0/myorg/datasets/'+os.getenv('POWERBI_DATASET_ID','dfb2c1fa-b79e-44d5-9784-504fff74ee1b')+'/executeQueries'
 dax={tests[0]:'EVALUATE ROW('+', '.join(f'"k{i}", [{n}]' for i,n in enumerate(names))+')',tests[1]:'EVALUATE ROW("k0", CALCULATE([Nb Vols], Calendrier[Annee] = 2022))'}
 def query(test):
  data=req(url,{'queries':[{'query':dax[test]}],'serializerSettings':{'includeNulls':True}},{'Authorization':'Bearer '+token})
  if data.get('error') or data['results'][0].get('error'): raise RuntimeError('Erreur DAX : '+str(data.get('error') or data['results'][0]['error']))
  table=data['results'][0]['tables'][0]
  if table.get('error'): raise RuntimeError('Erreur DAX : '+str(table['error']))
  row=table['rows'][0];return [row[f'[k{i}]'] for i in range(len(values[test]))]
 http_bench('Power BI',query)

def mondrian():
 # Same JVM, same connection, same sequence; the Java timing is engine-side, not HTTP.
 pdi=Path(os.getenv('PDI_HOME',str(H/'.local/opt/pentaho/9.4/data-integration')))
 java=Path(os.getenv('PENTAHO_JAVA_HOME',str(H/'.local/opt/pentaho/java11')))/'bin/java'
 if not java.is_file():java=shutil.which('java')
 lib=sorted((pdi/'lib').glob('*.jar'));extra=sorted(x for x in pdi.rglob('*.jar') if any(s in x.name.lower() for s in ('mondrian','olap4j','eigenbase','javacup','java-cup','retroweaver')) and x not in lib)
 if os.getenv('MONDRIAN_LIB'):extra+=sorted(Path(os.environ['MONDRIAN_LIB']).glob('*.jar'))
 jdbc=sorted((Path(os.getenv('BI_PROJECT_DIR',str(ROOT/'bi')))/'vendor').glob('mssql-jdbc*.jar'));cp=os.pathsep.join(map(str,jdbc+lib+extra))
 pwd=json.loads((H/'.config/bi-vols/metabase-reader.json').read_text())['password'];secrets.append(pwd)
 paths=[M/'mdx/01_kpi.mdx',M/'mdx/03_slice_2022.mdx']
 cmd=[str(java),'-Xmx1536m','-cp',cp,str(M/'ExecuterMDX.java'),str(M/'FlightsDW.xml'),*map(str,paths*(N+1))]
 p=subprocess.run(cmd,capture_output=True,text=True,env=dict(os.environ,FLIGHTS_READER_PASSWORD=pwd),timeout=600)
 if p.returncode:raise RuntimeError(redact(p.stderr[-700:]))
 groups=[]
 for line in p.stdout.splitlines():
  parts=line.split('\t')
  if parts[0]=='MDX_QUERY' and len(parts)==3:groups.append([parts[1],float(parts[2]),{}])
  elif parts[0]=='MDX_CELL' and len(parts)==4 and groups:groups[-1][2][parts[2]]=float(parts[3])
 if len(groups)!=2*(N+1):raise RuntimeError('Nombre de requêtes MDX inattendu')
 for j,(filename,ms,cells) in enumerate(groups):
  test=tests[j%2]; expectedfile=paths[j%2].name
  if filename!=expectedfile:raise RuntimeError('Ordre MDX inattendu')
  validate(test,[cells[n] for n in (names if j%2==0 else ['Nb Vols'])]);record('Mondrian',test,j//2,ms,'parseQuery + execute JVM, hors HTTP et lecture des cellules')

def main():
 for engine,fn in [('Metabase',metabase),('Power BI',powerbi),('Mondrian',mondrian)]:
  try:fn()
  except Exception as e:failures[engine]=redact(str(e));print(f'{engine}: NON MESURÉ / incomplet : {failures[engine]}',flush=True)
 summary=[]
 for engine in ('Metabase','Power BI','Mondrian'):
  for test in tests:
   rows=[r['ms'] for r in records if r['moteur']==engine and r['requete']==test and r['iteration']>0]
   if len(rows)==N and engine not in failures:
    summary.append({'moteur':engine,'requete':test,'n':N,'mediane_ms':round(statistics.median(rows),3),'min_ms':min(rows),'max_ms':max(rows)})
 with (OUT/'mesures.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=['moteur','requete','iteration','phase','ms','perimetre']);w.writeheader();w.writerows(records)
 result={'repetitions':N,'cache':'non purgé; première exécution exclue; cache potentiellement actif','resume':summary,'erreurs':failures,'mesures':records,'limite':'Power BI cloud et Metabase HTTP local; Mondrian temps interne JVM; aucun classement moteur pur.'}
 (OUT/'resultats.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
 print('\nMédianes (ms) :');print(json.dumps(summary,ensure_ascii=False,indent=2));print('Résultats :',OUT/'resultats.json')
 if failures:sys.exit(1)
if __name__=='__main__':main()
