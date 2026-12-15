#!/usr/bin/env python3
"""Provisionnement local BI Vols. Python 3 standard, sans dépendances.
Ne modifie aucune table métier; crée un login SQL en lecture seule et des objets Metabase.
"""
import getpass, json, os, secrets, subprocess, sys, urllib.request, urllib.error
from pathlib import Path
from decimal import Decimal

BASE='http://127.0.0.1:3000'
ROOT=Path(os.getenv('BI_PROJECT_DIR',str(Path(__file__).resolve().parents[1]/'bi')))
SECRET=Path.home()/'.config/bi-vols/metabase-reader.json'
LOGIN='flights_metabase_reader'
DBNAME='BI Vols - Gold (lecture seule)'
COLLECTION='BI Vols - Analyse Gold'
DASH='BI Vols - Performance aérienne (automatisation)'
DASH_OPTIMISE='BI Vols - Performance aérienne'
SESSION=None
SENSITIVE=[]

def api(method, path, payload=None):
    headers={'Content-Type':'application/json','Accept':'application/json'}
    if SESSION: headers['X-Metabase-Session']=SESSION
    req=urllib.request.Request(BASE+'/api'+path, data=None if payload is None else json.dumps(payload).encode(), headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            b=r.read(); return json.loads(b) if b else None
    except urllib.error.HTTPError as e:
        msg=e.read().decode(errors='replace')
        for s in SENSITIVE+[SESSION]:
            if s: msg=msg.replace(s,'[masqué]')
        raise RuntimeError(f'{method} {path}: HTTP {e.code}: {msg[:1400]}') from None

def items(x):
    return x if isinstance(x,list) else x.get('data',[])

def unique(rows,name):
    found=[r for r in rows if r.get('name')==name and not r.get('archived')]
    if len(found)>1: raise RuntimeError('Plusieurs objets portent le nom '+name+'; résolution manuelle nécessaire.')
    return found[0] if found else None

def sql_reader():
    c=json.loads((ROOT/'config/local.json').read_text(encoding='utf-8'))
    if c.get('SQL_DB','FlightsDW')!='FlightsDW' or c['container']!='flights-bi-sqlserver':
        raise RuntimeError('Configuration SQL inattendue; arrêt par sécurité.')
    SENSITIVE.append(c['SQL_PASSWORD'])
    env=dict(os.environ, SQLCMDPASSWORD=c['SQL_PASSWORD'])
    cmd=['docker','exec','-i','-e','SQLCMDPASSWORD',c['container'],'/opt/mssql-tools18/bin/sqlcmd','-S','localhost','-U',c['SQL_USER'],'-d','FlightsDW','-C','-b','-r','1','-h','-1','-W']
    def execute(sql):
        p=subprocess.run(cmd,input='SET NOCOUNT ON;\n'+sql,encoding='utf-8',capture_output=True,env=env)
        if p.returncode:
            msg=p.stderr+'\n'+p.stdout
            for s in SENSITIVE:
                if s: msg=msg.replace(s,'[masqué]')
            raise RuntimeError('SQL Server: '+msg[:1000])
        return p.stdout.strip()
    if SECRET.exists():
        SECRET.chmod(0o600)
        password=json.loads(SECRET.read_text(encoding='utf-8'))['password']
        SENSITIVE.append(password)
    else:
        if execute(f"SELECT CASE WHEN SUSER_ID(N'{LOGIN}') IS NULL THEN 0 ELSE 1 END;")!='0':
            raise RuntimeError('Le login SQL existe déjà sans fichier local de mot de passe. Aucun remplacement automatique.')
        password='Aa1!'+secrets.token_hex(24)
        SENSITIVE.append(password)
        SECRET.parent.mkdir(parents=True,exist_ok=True); SECRET.parent.chmod(0o700)
        fd=os.open(SECRET,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'w',encoding='utf-8') as f: json.dump({'password':password},f)
    if not password.startswith('Aa1!') or not all(ch in '0123456789abcdef' for ch in password[4:]) or len(password)!=52:
        raise RuntimeError('Format de secret inattendu.')
    execute(f"""IF SUSER_ID(N'{LOGIN}') IS NULL CREATE LOGIN [{LOGIN}] WITH PASSWORD=N'{password}', CHECK_POLICY=ON, CHECK_EXPIRATION=OFF;
IF USER_ID(N'{LOGIN}') IS NULL CREATE USER [{LOGIN}] FOR LOGIN [{LOGIN}];
GRANT SELECT ON SCHEMA::gold TO [{LOGIN}];
IF EXISTS (SELECT 1 FROM sys.server_principals WHERE name=N'{LOGIN}' AND default_database_name<>N'FlightsDW')
    ALTER LOGIN [{LOGIN}] WITH DEFAULT_DATABASE=[FlightsDW];
""")
    # Verify via independent login; never grant db_datareader or sysadmin.
    p=subprocess.run(['docker','exec','-i','-e','SQLCMDPASSWORD',c['container'],'/opt/mssql-tools18/bin/sqlcmd','-S','localhost','-U',LOGIN,'-d','FlightsDW','-C','-b','-h','-1','-W'],input="SET NOCOUNT ON; SELECT CONCAT(HAS_PERMS_BY_NAME('gold','SCHEMA','SELECT'),':',HAS_PERMS_BY_NAME('gold','SCHEMA','INSERT'),':',HAS_PERMS_BY_NAME('gold','SCHEMA','UPDATE'),':',HAS_PERMS_BY_NAME('gold','SCHEMA','DELETE'),':',IS_SRVROLEMEMBER('sysadmin'));",encoding='utf-8',capture_output=True,env=dict(os.environ,SQLCMDPASSWORD=password))
    if p.returncode or p.stdout.strip()!='1:0:0:0:0': raise RuntimeError('Le contrôle des droits de lecture seule a échoué.')
    # Explicitly verify the actual table with the reader in FlightsDW.
    check=subprocess.run(['docker','exec','-i','-e','SQLCMDPASSWORD',c['container'],'/opt/mssql-tools18/bin/sqlcmd','-S','localhost','-U',LOGIN,'-d','FlightsDW','-C','-b','-h','-1','-W'],input="SET NOCOUNT ON; SELECT CONCAT(DB_NAME(),':',CASE WHEN OBJECT_ID(N'gold.Fact_Flights',N'U') IS NOT NULL THEN 1 ELSE 0 END);",encoding='utf-8',capture_output=True,env=dict(os.environ,SQLCMDPASSWORD=password))
    if check.returncode or check.stdout.strip()!='FlightsDW:1': raise RuntimeError('Table gold.Fact_Flights non visible avec le compte dédié dans FlightsDW.')
    print('SQL Server : compte Gold en lecture seule et table Fact_Flights vérifiés.')
    return password

E='f.CANCELLED=0 AND f.DIVERTED=0'
C='COUNT_BIG(*)'
def count(cond): return f'COUNT_BIG(CASE WHEN {cond} THEN 1 END)'
def avg(cond,field): return f'AVG(CASE WHEN {cond} THEN CAST(f.{field} AS decimal(28,10)) END)'
N=count('f.CANCELLED=1'); D=count('f.DIVERTED=1'); V=count(E+' AND f.ARR_DELAY IS NOT NULL'); P=count(E+' AND f.ARR_DELAY<15'); R=count(E+' AND f.ARR_DELAY>=15')
def pct(num,den): return f'CAST({num} AS decimal(28,10))/NULLIF({den},0)'
METRICS=[
 ('Nb Vols',C,3000000,'count'),('Nb Annulations',N,79140,'count'),('Nb Déroutements',D,7056,'count'),('Nb Non Annulés',C+'-'+N,2920860,'count'),('Nb Vols Évaluables',V,2913802,'count'),('Nb Vols Ponctuels',P,2379939,'count'),('Nb Vols Retardés',R,533863,'count'),('Taux Annulation',pct(N,C),.02638,'pct'),('Taux Déroutement',pct(D,C),.002352,'pct'),('Taux Ponctualité',pct(P,V),.8167813049754238,'pct'),('Taux Retard',pct(R,V),.18321869502457613,'pct'),('Écart Moyen Départ',avg('f.CANCELLED=0','DEP_DELAY'),10.095731394178427,'min'),('Écart Moyen Arrivée',avg(E,'ARR_DELAY'),4.260858150279257,'min'),('Retard Moyen Arrivée',avg(E+' AND f.ARR_DELAY>=15','ARR_DELAY'),67.5262867065146,'min'),('Distance Moyenne',avg(E,'DISTANCE'),810.7195943858956,'miles'),('Durée Moyenne',avg(E,'ELAPSED_TIME'),136.6205411349158,'min'),('Temps Moyen En Vol',avg(E,'AIR_TIME'),112.31083958347205,'min')]
FACT=' FROM gold.Fact_Flights f'
DATE=' JOIN gold.Dim_Date d ON f.date_key=d.date_key'
AIR=' JOIN gold.Dim_Airline a ON f.airline_key=a.airline_key'
ORIG=' JOIN gold.Dim_Airport o ON f.origin_airport_key=o.airport_key'
DEST=' JOIN gold.Dim_Airport z ON f.dest_airport_key=z.airport_key'
MOT=' JOIN gold.Dim_Cancellation m ON f.CANCELLATION_CODE=m.cancellation_key'
MONTH='DATEFROMPARTS(d.[year],d.[month],1)'
CHARTS=[
 ('Volume mensuel','line',f'SELECT {MONTH} AS mois, {C} AS vols'+FACT+DATE+f' GROUP BY {MONTH} ORDER BY mois','mois',['vols']),
 ('Ponctualité mensuelle (%)','line',f'SELECT {MONTH} AS mois, 100.0*({pct(P,V)}) AS ponctualite'+FACT+DATE+f' GROUP BY {MONTH} ORDER BY mois','mois',['ponctualite']),
 ('Volumes par compagnie','row',f'SELECT a.airline_name AS compagnie, {C} AS vols'+FACT+AIR+' GROUP BY a.airline_name ORDER BY vols DESC','compagnie',['vols']),
 ('Ponctualité par compagnie (%)','row',f'SELECT a.airline_name AS compagnie, 100.0*({pct(P,V)}) AS ponctualite'+FACT+AIR+' GROUP BY a.airline_name ORDER BY ponctualite DESC','compagnie',['ponctualite']),
 ('Top 15 aéroports de départ','row',f'SELECT TOP (15) o.airport_code AS aeroport, {C} AS vols'+FACT+ORIG+' GROUP BY o.airport_code ORDER BY vols DESC','aeroport',['vols']),
 ('Top 15 itinéraires','table',f'SELECT TOP (15) o.airport_code AS depart, z.airport_code AS arrivee, {C} AS vols, 100.0*({pct(P,V)}) AS ponctualite_pct'+FACT+ORIG+DEST+' GROUP BY o.airport_code,z.airport_code ORDER BY vols DESC',None,[]),
 ('Motifs des annulations','pie',f'SELECT m.reason AS motif, {C} AS annulations'+FACT+MOT+' WHERE f.CANCELLED=1 GROUP BY m.reason ORDER BY annulations DESC','motif',['annulations'])]

def dataset(db,sql): return {'database':db,'type':'native','native':{'query':sql,'template-tags':{}}}
def connect_database(props,dbpass):
    db=unique(items(api('GET','/database')),DBNAME)
    # Both historical database-name keys are supplied if the driver schema
    # is unavailable. The SQL login also defaults to FlightsDW.
    fields=props.get('engines',{}).get('sqlserver',{}).get('details-fields',[])
    names={f.get('name') for f in fields}
    details={'host':'flights-bi-sqlserver','port':1433,'user':LOGIN,'password':dbpass,'ssl':True,'additional-options':'trustServerCertificate=true'}
    recognized=names.intersection({'db','dbname','db-name','database-name'})
    for key in recognized or {'db','dbname'}:
        details[key]='FlightsDW'
    def probe(dbid):
        result=api('POST','/dataset',dataset(dbid,"SELECT DB_NAME() AS base_active, CASE WHEN OBJECT_ID(N'gold.Fact_Flights', N'U') IS NULL THEN 0 ELSE 1 END AS table_visible"))
        if result.get('status')!='completed': raise RuntimeError('Diagnostic SQL non terminé.')
        row=result['data']['rows'][0]
        print(f'Metabase : base active = {row[0]}, table Gold visible = {row[1]}.')
        return str(row[0]).lower()=='flightsdw' and int(row[1])==1
    if db is None:
        db=api('POST','/database',{'name':DBNAME,'engine':'sqlserver','details':details,'is_full_sync':False})
    else:
        if db.get('engine') not in (None,'sqlserver'): raise RuntimeError('Connexion existante non SQL Server; arrêt.')
        if not probe(db['id']):
            print('Metabase : correction de la connexion existante.')
            api('PUT',f"/database/{db['id']}",{'name':DBNAME,'engine':'sqlserver','details':details,'is_full_sync':False})
    dbid=db['id']
    if not probe(dbid):
        raise RuntimeError('La connexion ne cible toujours pas FlightsDW. Redémarrer uniquement flights-bi-metabase puis relancer ce script; aucun fait modifié.')
    print(f'Metabase : connexion SQL #{dbid} validée sur FlightsDW.')
    return dbid

def main():
    global SESSION
    if api('GET','/health').get('status')!='ok': raise RuntimeError('Metabase non prêt.')
    props=api('GET','/session/properties')
    if props.get('setup-token'): SENSITIVE.append(props['setup-token'])
    print('Metabase : service disponible.')
    email=input('Adresse e-mail administrateur Metabase (locale) : ').strip()
    password=getpass.getpass('Mot de passe administrateur Metabase : '); SENSITIVE.append(password)
    if props.get('has-user-setup') or not props.get('setup-token'):
        auth=api('POST','/session',{'username':email,'password':password})
    else:
        if password!=getpass.getpass('Confirme le mot de passe : '): raise RuntimeError('Mots de passe différents.')
        auth=api('POST','/setup',{'token':props['setup-token'],'user':{'first_name':'BI','last_name':'Vols','email':email,'password':password},'prefs':{'site_name':'BI Vols','site_locale':'fr'}})
    SESSION=auth['id']; print('Metabase : authentification réussie.')
    dbpass=sql_reader()
    dbid=connect_database(props,dbpass)
    # One query, no repeated scans for parity validation.
    query='SELECT '+', '.join(f'{expr} AS k{i}' for i,(_,expr,_,_) in enumerate(METRICS))+FACT
    result=api('POST','/dataset',dataset(dbid,query))
    if result.get('status')!='completed': raise RuntimeError('Requête de parité échouée : '+str(result.get('error','statut non terminé')))
    row=result['data']['rows'][0]
    report=[]
    for (name,_,expected,kind),value in zip(METRICS,row):
        good=value is not None and abs(Decimal(str(value))-Decimal(str(expected)))<=Decimal('0' if kind=='count' else '0.000001')
        report.append({'indicateur':name,'attendu':expected,'observe':value,'ok':good})
        print(f'{name:25} {str(value):>18} {"OK" if good else "ECART"}')
    if len(report)!=17 or not all(x['ok'] for x in report): raise RuntimeError('Parité non validée; aucune question créée.')
    col=unique(items(api('GET','/collection')),COLLECTION)
    if col is None: col=api('POST','/collection',{'name':COLLECTION,'description':'Analyse reproductible des 3 millions de vols','color':'#509EE3'})
    cid=col['id']; existing=items(api('GET',f'/collection/{cid}/items'))
    dashboards=[x for x in existing if x.get('model')=='dashboard']
    optimise=unique(dashboards,DASH_OPTIMISE)
    dash=unique(dashboards,DASH)
    if optimise and dash:
        raise RuntimeError('Deux dashboards BI Vols existent. Garder la version à utiliser dans la collection avant de relancer.')
    if optimise:
        did=optimise['id']
        print(f'Parité : 17/17. Dashboard existant : {BASE}/dashboard/{did}')
        return did
    if dash is None: dash=api('POST','/dashboard',{'name':DASH,'description':'KPI alignés sur Power BI. Données 2019 à août 2023.','collection_id':cid})
    did=dash['id']; current=api('GET',f'/dashboard/{did}'); old={x.get('card_id'):x for x in current.get('dashcards',[]) if x.get('card_id')}
    existing=items(api('GET',f'/collection/{cid}/items'))
    cards=[]
    def ensure(name,sql,display,settings):
        x=unique([x for x in existing if x.get('model')=='card'],name)
        if x is None:
            x=api('POST','/card',{'name':name,'type':'question','description':'BI Vols - Gold SQL Server','display':display,'visualization_settings':settings,'dataset_query':dataset(dbid,sql),'collection_id':cid})
            existing.append({'model':'card','id':x['id'],'name':name})
        return x['id']
    for i,(name,expr,_,kind) in enumerate(METRICS):
        settings={'column_settings':{'["name","valeur"]':{'decimals':0 if kind=='count' else 2,**({'number_style':'percent'} if kind=='pct' else {'suffix':' min'} if kind=='min' else {'suffix':' mi'} if kind=='miles' else {})}}}
        card=ensure(name,f'SELECT {expr} AS valeur'+FACT,'scalar',settings)
        cards.append((card,(i//4)*3,(i%4)*6,6,3)); print('Question : '+name)
    for i,(name,display,sql,x,y) in enumerate(CHARTS):
        settings={} if not x else ({'pie.dimension':x,'pie.metric':y[0]} if display=='pie' else {'graph.dimensions':[x],'graph.metrics':y})
        card=ensure(name,sql,display,settings)
        cards.append((card,15+(i//2)*6,(i%2)*12,12,6)); print('Graphique : '+name)
    wanted={c[0] for c in cards}
    # Preserve unexpected cards rather than silently removing manual content.
    if any(x.get('card_id') not in wanted for x in current.get('dashcards',[])):
        raise RuntimeError('Le dashboard contient des visuels externes au script; disposition non remplacée.')
    dashcards=[]
    for i,(card,row,col,w,h) in enumerate(cards):
        obj=old.get(card,{})
        dashcards.append({'id':obj.get('id',-i-1),'card_id':card,'row':row,'col':col,'size_x':w,'size_y':h,'parameter_mappings':obj.get('parameter_mappings',[]),'visualization_settings':obj.get('visualization_settings',{})})
    api('PUT',f'/dashboard/{did}',{'dashcards':dashcards})
    actual=api('GET',f'/dashboard/{did}'); actualids={x.get('card_id') for x in actual.get('dashcards',[])}
    if actualids!=wanted: raise RuntimeError('Relecture dashboard : ensemble des questions inattendu.')
    output=ROOT/'evidence'/'metabase'; output.mkdir(parents=True,exist_ok=True)
    (output/'parite.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Parité : 17/17. Dashboard : {len(cards)} visuels confirmés par API.')
    print(f'Dashboard : {BASE}/dashboard/{did}')
    return did

if __name__=='__main__':
    try: main()
    except (RuntimeError, OSError, ValueError, KeyError) as e:
        print('ARRÊT :',e,file=sys.stderr); sys.exit(1)
