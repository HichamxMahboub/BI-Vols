#!/usr/bin/env python3
"""Mise à jour du dashboard BI Vols existant. Python standard.
Nécessite configurer_metabase_v2.py dans le même dossier. Aucun SQL d'écriture.
"""
import argparse, copy, datetime, getpass, json, os, re, sys, uuid
from pathlib import Path
import configurer_metabase_v2 as mb

TITLE=mb.DASH_OPTIMISE
TABS=['Vue générale','Ponctualité et retards','Compagnies aériennes','Aéroports et itinéraires','Annulations et déroutements']
FILTERS=[
 ('annee','Année','number','number/=','EXISTS (SELECT 1 FROM gold.Dim_Date fd WHERE fd.date_key=f.date_key AND fd.[year] = {{annee}})'),
 ('compagnie','Compagnie (code)','text','string/=','EXISTS (SELECT 1 FROM gold.Dim_Airline fa WHERE fa.airline_key=f.airline_key AND fa.airline_code = {{compagnie}})'),
 ('depart','Aéroport de départ','text','string/=','EXISTS (SELECT 1 FROM gold.Dim_Airport fo WHERE fo.airport_key=f.origin_airport_key AND fo.airport_code = {{depart}})'),
 ('arrivee','Aéroport d’arrivée','text','string/=','EXISTS (SELECT 1 FROM gold.Dim_Airport fz WHERE fz.airport_key=f.dest_airport_key AND fz.airport_code = {{arrivee}})')]
DESCS=['Nombre total de vols.', 'Vols dont CANCELLED=1.', 'Vols dont DIVERTED=1.', 'Total moins annulations.', 'Vols non annulés, non déroutés et écart à l’arrivée renseigné.', 'Vols évaluables avec écart à l’arrivée inférieur à 15 min.', 'Vols évaluables avec écart à l’arrivée supérieur ou égal à 15 min.', 'Annulations / total des vols.', 'Déroutements / total des vols.', 'Vols ponctuels / vols évaluables.', 'Vols retardés / vols évaluables.', 'Écart moyen au départ des vols non annulés, avances incluses (min).', 'Écart moyen à l’arrivée des vols non annulés et non déroutés, avances incluses (min).', 'Écart moyen à l’arrivée des vols retardés (15 min ou plus).', 'Distance moyenne des vols non annulés et non déroutés, unité source (mi selon le dashboard existant).', 'Durée moyenne des vols non annulés et non déroutés (min).', 'Temps moyen en vol des vols non annulés et non déroutés (min).']
# Metric and chart indices from the already successfully executed v2 script.
GROUPS=[([0,9,7,6],[0]),([4,5,10,11,12,13],[1]),([],[2,3]),([14,15,16],[4,5]),([1,2,3,8],[6])]
COLORS=['#0369A1','#15803D','#0369A1','#15803D','#0369A1','#0369A1','#DC2626']

def filtered_sql(sql):
    # The original seven chart queries have simple top-level WHERE/GROUP BY clauses.
    # Split before inserting optional subqueries, so their WHEREs are not mistaken for top-level WHERE.
    split=re.search(r'\sGROUP BY\s|\sORDER BY\s',sql,re.I)
    base,tail=(sql[:split.start()],sql[split.start():]) if split else (sql,'')
    base+= ' ' if re.search(r'\sWHERE\s',base,re.I) else ' WHERE 1=1 '
    return base+' '.join('[[AND '+expr+']]' for *_,expr in FILTERS)+tail

def tags():
    return {key:{'id':str(uuid.uuid5(uuid.NAMESPACE_URL,'bi-vols/'+key)),'name':key,'display-name':label,'type':kind,'required':False} for key,label,kind,_,_ in FILTERS}

def query(db,sql):
    result=mb.dataset(db,filtered_sql(sql)); result['native']['template-tags']=tags(); return result

def execute(db,sql,values=None):
    payload=query(db,sql)
    if values:
        payload['parameters']=[{'type':typ,'target':['variable',['template-tag',key]],'value':values[key]} for key,_,_,typ,_ in FILTERS if key in values]
    res=mb.api('POST','/dataset',payload)
    if res.get('status')!='completed': raise RuntimeError('Requête de validation non terminée : '+str(res.get('error',''))[:300])
    return res['data']['rows']

def write_json(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd=os.open(path,os.O_CREAT|os.O_TRUNC|os.O_WRONLY,0o600)
    with os.fdopen(fd,'w',encoding='utf-8') as f: json.dump(obj,f,ensure_ascii=False,indent=2)

def card_body(card):
    return {k:card[k] for k in ('dataset_query','description','visualization_settings','parameters','parameter_mappings') if k in card}

def dash_body(d):
    keys=('id','card_id','row','col','size_x','size_y','dashboard_tab_id','parameter_mappings','visualization_settings','series')
    return {'name':d['name'],'description':d.get('description'),'parameters':d.get('parameters',[]),'tabs':[{'id':t['id'],'name':t['name']} for t in d.get('tabs',[])], 'dashcards':[{k:c[k] for k in keys if k in c} for c in d['dashcards']]}

def restore(backup):
    for c in backup['cards']:
        mb.api('PUT',f"/card/{c['id']}",card_body(c))
    mb.api('PUT',f"/dashboard/{backup['dashboard']['id']}",dash_body(backup['dashboard']))
    print('Restauration API effectuée. Vérifier le rendu.')

def layout(d,byname):
    oldtabs={t['name']:t['id'] for t in d.get('tabs',[])}
    if set(oldtabs)-set(TABS): raise RuntimeError('Onglet manuel détecté; aucune modification.')
    tabs=[{'id':oldtabs.get(name,-i-1),'name':name} for i,name in enumerate(TABS)]
    params=[{'id':key,'slug':key,'name':label,'type':typ,'isMultiSelect':False} for key,label,_,typ,_ in FILTERS]
    cards=[]
    def add(name,t,row,col,w,h):
        c=byname[name]; cid=c['card_id']
        cards.append({'id':c['id'],'card_id':cid,'dashboard_tab_id':tabs[t]['id'],'row':row,'col':col,'size_x':w,'size_y':h,'visualization_settings':c.get('visualization_settings',{}),'parameter_mappings':[{'parameter_id':p['id'],'card_id':cid,'target':['variable',['template-tag',p['id']]]} for p in params]})
    for t,(metrics,charts) in enumerate(GROUPS):
        cols=3 if len(metrics) in (3,6) else 4; width=24//cols
        for i,m in enumerate(metrics): add(mb.METRICS[m][0],t,(i//cols)*3,(i%cols)*width,width,3)
        row=((len(metrics)+cols-1)//cols)*3
        if t==3: # separate full-width table below airport ranking
            add(mb.CHARTS[4][0],t,row,0,24,7); add(mb.CHARTS[5][0],t,row+7,0,24,7)
        else:
            w=24 if len(charts)==1 else 12
            for i,ch in enumerate(charts): add(mb.CHARTS[ch][0],t,row+(i//2)*7,(i%2)*w,w,7)
    assert len(cards)==24 and len({c['card_id'] for c in cards})==24
    return {'name':TITLE,'description':'3 millions de vols, janvier 2019 à août 2023. Ponctualité : vols évaluables avec écart à l’arrivée inférieur à 15 minutes. Filtres : année et codes compagnies/aéroports (ex. ATL).','tabs':tabs,'parameters':params,'dashcards':cards}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--restore',type=Path)
    parser.add_argument('--dashboard-id',type=int,default=os.getenv('METABASE_DASHBOARD_ID','2'))
    args=parser.parse_args()
    if mb.api('GET','/health').get('status')!='ok': raise RuntimeError('Metabase non disponible.')
    email=input('Adresse e-mail administrateur Metabase : ').strip(); pwd=getpass.getpass('Mot de passe : '); mb.SENSITIVE.append(pwd)
    mb.SESSION=mb.api('POST','/session',{'username':email,'password':pwd})['id']
    if args.restore:
        backup=json.loads(args.restore.read_text(encoding='utf-8')); restore(backup); return
    optimiser(args.dashboard_id)


def optimiser(did):
    d=mb.api('GET',f'/dashboard/{did}')
    if d['name'] not in (mb.DASH,TITLE): raise RuntimeError('Dashboard inattendu; arrêt.')
    byname={}; originals=[]
    for dc in d['dashcards']:
        if not dc.get('card_id'): raise RuntimeError('Visuel manuel détecté; arrêt.')
        c=mb.api('GET',f"/card/{dc['card_id']}"); originals.append(c); byname[c['name']]=dc
    expected={m[0] for m in mb.METRICS}|{c[0] for c in mb.CHARTS}
    if set(byname)!=expected or len(originals)!=24: raise RuntimeError('Inventaire différent des 24 questions attendues; arrêt.')
    db=mb.unique(mb.items(mb.api('GET','/database')),mb.DBNAME)
    if not db: raise RuntimeError('Connexion Gold introuvable.')
    dbid=db['id']; print('Dashboard et 24 questions identifiés.')
    body=layout(d,byname)
    backup=mb.ROOT/'evidence'/'metabase'/('dashboard-backup-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.json')
    write_json(backup,{'dashboard':d,'cards':originals}); print('Sauvegarde :',backup)
    # Verify actual optional template substitution for each parameter on current API.
    count_sql='SELECT COUNT_BIG(*) AS valeur'+mb.FACT
    sample=execute(dbid,'SELECT TOP (1) d.[year], a.airline_code, o.airport_code, z.airport_code'+mb.FACT+mb.DATE+mb.AIR+mb.ORIG+mb.DEST+' ORDER BY f.flight_id')[0]
    checks=[]
    total=execute(dbid,count_sql)[0][0]
    if total!=3000000: raise RuntimeError(f'Total inattendu : {total}')
    for (key,label,_,_,expr),val in zip(FILTERS,sample):
        observed=execute(dbid,count_sql,{key:val})[0][0]
        # Independently compare with a literal SQL predicate, safely quoted from database values.
        literal=str(int(val)) if key=='annee' else "N'"+str(val).replace("'","''")+"'"
        reference=execute(dbid,count_sql+' WHERE '+expr.replace('{{'+key+'}}',literal))[0][0]
        if observed!=reference or not 0<observed<total: raise RuntimeError(f'Filtre {label} non validé: {observed}/{reference}. Aucune question modifiée.')
        checks.append({'filtre':key,'valeur':val,'observe':observed,'reference':reference}); print(f'Filtre {label} : {observed} vols, OK')
    # Verify all metric expressions still match after adding optional clauses.
    from decimal import Decimal
    sql='SELECT '+', '.join(f'{m[1]} AS k{i}' for i,m in enumerate(mb.METRICS))+mb.FACT
    row=execute(dbid,sql)[0]
    if len(row)!=17 or any(v is None or abs(Decimal(str(v))-Decimal(str(m[2])))>Decimal('0' if m[3]=='count' else '0.000001') for v,m in zip(row,mb.METRICS)):
        raise RuntimeError('Parité des KPI perdue; arrêt avant modification.')
    print('Parité sans filtre : 17/17.')
    lookup={c['name']:c for c in originals}; changed=[]; dashboard_attempted=False
    try:
        for i,(name,expr,_,_) in enumerate(mb.METRICS):
            c=lookup[name]; changed.append(c)
            mb.api('PUT',f"/card/{c['id']}",{'dataset_query':query(dbid,'SELECT '+expr+' AS valeur'+mb.FACT),'description':DESCS[i]})
            print('KPI :',name)
        for i,(name,display,sql,x,y) in enumerate(mb.CHARTS):
            # Run chart SQL with no filters before saving, to catch template/SQL problems.
            execute(dbid,sql)
            c=lookup[name]; settings=copy.deepcopy(c.get('visualization_settings',{}))
            if display in ('line','row'): settings['graph.colors']=[COLORS[i]]
            if display=='pie': settings['pie.colors']=['#DC2626','#D97706','#7C3AED','#0369A1']
            changed.append(c)
            mb.api('PUT',f"/card/{c['id']}",{'dataset_query':query(dbid,sql),'visualization_settings':settings,'description':'Analyse Gold filtrable : '+name})
            print('Graphique :',name)
        dashboard_attempted=True; mb.api('PUT',f'/dashboard/{did}',body)
        actual=mb.api('GET',f'/dashboard/{did}')
        if len(actual.get('tabs',[]))!=5 or len(actual.get('dashcards',[]))!=24 or len(actual.get('parameters',[]))!=4 or any(len(c.get('parameter_mappings',[]))!=4 for c in actual['dashcards']):
            raise RuntimeError('Relecture du dashboard non conforme.')
        if {c['card_id'] for c in actual['dashcards']}!={c['card_id'] for c in body['dashcards']}: raise RuntimeError('Identifiants de questions modifiés.')
        # Check actual saved-question endpoint with mapped dashboard filter, not only ad hoc query.
        dc=next(c for c in actual['dashcards'] if c['card_id']==lookup['Nb Vols']['id'])
        res=mb.api('POST',f"/dashboard/{did}/dashcard/{dc['id']}/card/{dc['card_id']}/query",{'parameters':[{'id':'annee','type':'number/=','value':sample[0]}]})
        val=res['data']['rows'][0][0]
        if res.get('status')!='completed' or val!=checks[0]['observe']: raise RuntimeError('Filtre année via dashboard non conforme.')
        print('Filtre Année via le dashboard : OK.')
    except Exception:
        print('Échec de mise à jour ou de validation. Tentative de restauration.',file=sys.stderr)
        for c in reversed(changed):
            try: mb.api('PUT',f"/card/{c['id']}",card_body(c))
            except Exception as ex: print('Restauration question incomplète :',c['id'],str(ex)[:200],file=sys.stderr)
        if dashboard_attempted:
            try: mb.api('PUT',f'/dashboard/{did}',dash_body(d))
            except Exception as ex: print('Restauration dashboard incomplète :',str(ex)[:200],file=sys.stderr)
        print(f'Sauvegarde disponible : {backup}',file=sys.stderr); raise
    write_json(mb.ROOT/'evidence'/'metabase'/'optimisation.json',{'dashboard_id':did,'tabs':5,'cards':24,'filters':checks,'parite':17,'dashboard_year_filter':val})
    print('Succès : 5 onglets, 24 visuels, 4 filtres, 96 liaisons.'); print(f'{mb.BASE}/dashboard/{did}')

if __name__=='__main__':
    try: main()
    except (RuntimeError,OSError,ValueError,KeyError,IndexError,TypeError) as e: print('ARRÊT :',e,file=sys.stderr); sys.exit(1)
