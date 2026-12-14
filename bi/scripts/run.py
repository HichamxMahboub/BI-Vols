#!/usr/bin/env python3
"""Lancer le meme job simple que dans Spoon, sans identifiant de lot."""
from pathlib import Path
import argparse,csv,json,os,subprocess,time,fcntl,re,sys,tempfile,shutil,xml.etree.ElementTree as E
from sqlutil import call,query
from connexion_locale import environnement
R=Path(__file__).resolve().parents[1]
a=argparse.ArgumentParser();a.add_argument('mode',choices=['install','sample','full','robustness']);a.add_argument('--database',default='FlightsDW');a.add_argument('--csv',type=Path);a.add_argument('--fail-after-bronze',action='store_true');args=a.parse_args()
if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*',args.database):raise SystemExit('Nom de base invalide')
(R/'config').mkdir(exist_ok=True)
lock=(R/'config'/('simple.lock' if args.database=='FlightsDW' else 'simple_'+args.database+'.lock')).open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
c=json.loads((R/'config/local.json').read_text());database=args.database
if args.mode=='robustness' and database=='FlightsDW':raise SystemExit('Test isole : utiliser python3 maintenance/tester_simple.py pour conserver les donnees reelles de FlightsDW.')
if not query("SELECT name FROM sys.databases WHERE name=N'"+database+"'"):raise SystemExit('Base absente : creer explicitement la base avant de charger')
if not call("SET NOCOUNT ON; SELECT COUNT(*) FROM sys.tables WHERE object_id=OBJECT_ID('bronze.Flights');",database=database).strip().endswith('1'):
 call((R/'sql/00_creer_tables.sql').read_text().replace('USE FlightsDW;','USE ['+database+'];'),database=database)
 print('Tables installees dans',database,flush=True)
if args.mode=='install':sys.exit(0)
source=(args.csv or (R.parent/'flights_sample_3m.csv' if args.mode=='full' else R/'evidence'/('robustness.csv' if args.mode=='robustness' else 'sample_10000.csv'))).resolve()
if not source.is_file():raise SystemExit('CSV absent : fournir --csv /chemin/fichier.csv')
with source.open(newline='',encoding='utf-8-sig') as f:
 reader=csv.reader(f,strict=True);header=next(reader)
 if header!=json.loads((R/'evidence/csv_header.json').read_text()):raise SystemExit('En-tete CSV incorrect')
 n=0
 for n,row in enumerate(reader,1):
  if len(row)!=32 or any(len(x)>255 for x in row):raise SystemExit('Enregistrement CSV invalide : '+str(n))
if not n:raise SystemExit('Fichier vide : aucun traitement envoyé à Pentaho.')
params={k:str(v) for k,v in c.items() if k.startswith('SQL_') and k!='SQL_PASSWORD'};params.update(SQL_DB=database,CSV_PATH=str(source))
env=environnement(c,database,'-Xms256m -Xmx2048m')
pdi=Path(os.environ.get('PDI_HOME',str(Path.home()/'.local/opt/pentaho/9.4/data-integration')))
before=int(call('SET NOCOUNT ON; SELECT COUNT_BIG(*) FROM gold.Fact_Flights;',database=database).strip())
stamp=time.strftime('%Y%m%d_%H%M%S');log=R/'evidence/validation_simple'/f'{args.mode}_{database}_{stamp}.log'
job=R/'etl/Flights.kjb';temporary=None
if args.fail_after_bronze:
 temporary=tempfile.TemporaryDirectory(prefix='vols-test-panne-');folder=Path(temporary.name)/'etl';shutil.copytree(R/'etl',folder);job=folder/'Flights.kjb'
 p=folder/'01_source_csv.kjb';t=E.parse(p);t.find("entries/entry[name='Vérifier le fichier chargé']/sql").text+=" THROW 52999, 'Panne volontaire apres Bronze', 1;";t.write(p,encoding='UTF-8',xml_declaration=True)
cmd=[str(pdi/'kitchen.sh'),'-file:'+str(job),'-level:Basic']+['-param:'+k+'='+v for k,v in params.items() if k=='CSV_PATH']
print('CSV :',source.name,';',n,'lignes ; base :',database,flush=True);start=time.monotonic()
with log.open('w') as out:p=subprocess.run(cmd,env=env,stdout=out,stderr=subprocess.STDOUT)
bronze_rows=int(call('SET NOCOUNT ON; SELECT COUNT_BIG(*) FROM bronze.Flights;',database=database).strip())

after=int(call('SET NOCOUNT ON; SELECT COUNT_BIG(*) FROM gold.Fact_Flights;',database=database).strip())
report={'mode':args.mode,'database':database,'csv':source.name,'csv_rows':n,'exit_code':p.returncode,'seconds':round(time.monotonic()-start,3),'facts_before':before,'facts_after':after,'facts_added':after-before,'log':log.name,'panne_volontaire':args.fail_after_bronze}
report['bronze_rows']=bronze_rows
if p.returncode==0:
 def count_rows(name):
  return int(call('SET NOCOUNT ON; SELECT COUNT_BIG(*) FROM silver.'+name+';',database=database).strip())
 rejected=count_rows('Rejets')
 candidates=count_rows('Candidats')
 unique=count_rows('Flights')
 internal=bronze_rows-rejected-unique
 existing=unique-(after-before)
 report.update(silver_candidates=candidates,silver_unique=unique,lignes_rejetees=rejected,
               doublons_internes=internal,vols_deja_presents=existing,
               doublons_ou_deja_presents=internal+existing)
 if not (n==bronze_rows==candidates and internal>=0 and existing>=0 and after>=before):
  report.update(exit_code=2,erreur='Rapprochement CSV, Bronze, Silver et Gold incohérent')
if temporary:temporary.cleanup()
log.with_suffix('.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
if p.returncode:print('Dernieres lignes du journal :\n'+'\n'.join(log.read_text().splitlines()[-25:]))
sys.exit(report['exit_code'])
