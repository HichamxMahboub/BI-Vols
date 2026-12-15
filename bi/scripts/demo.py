#!/usr/bin/env python3
"""Préparer, vérifier ou présenter BI Vols sur Ubuntu et Windows."""
import argparse
import subprocess
import sys
import time
import json
import urllib.request

from local_sqlserver import CONTAINER, docker, existe
from sqlutil import ROOT, call

METABASE = 'flights-bi-metabase'
NETWORK = 'flights-bi-network'
URL = 'http://127.0.0.1:3000'


def mettre_en_route_metabase():
    if not existe('network', NETWORK):
        docker('network', 'create', NETWORK)
    for conteneur in (CONTAINER, METABASE):
        if conteneur == METABASE and not existe('container', METABASE):
            docker('run', '-d', '--name', METABASE, '--network', NETWORK, '--restart', 'unless-stopped',
                   '-p', '127.0.0.1:3000:3000', '-v', 'flights-metabase-data:/metabase-data',
                   '-e', 'MB_DB_FILE=/metabase-data/metabase.db', '-e', 'MB_ANON_TRACKING_ENABLED=false',
                   'metabase/metabase:v0.65.8')
        reseaux = docker('inspect', '--format', '{{json .NetworkSettings.Networks}}', conteneur,
                         text=True, capture_output=True).stdout
        if NETWORK not in (json.loads(reseaux) or {}):
            docker('network', 'connect', NETWORK, conteneur)
    docker('start', METABASE, stdout=subprocess.DEVNULL)
    print('Démarrage de Metabase…', flush=True)
    limite = time.monotonic()+180
    while time.monotonic() < limite:
        try:
            verifier_http()
            return
        except OSError:
            time.sleep(2)
    raise SystemExit(f'Metabase indisponible. Diagnostic : docker logs {METABASE}')


def verifier_http():
    with urllib.request.urlopen(URL+'/api/health', timeout=3) as reponse:
        if reponse.status != 200 or json.load(reponse).get('status') != 'ok':
            raise OSError(f'Metabase a répondu HTTP {reponse.status}.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['setup', 'metabase', 'status'])
    action = parser.parse_args().action
    if action == 'setup':
        for script, args in (('install_driver.py', []), ('local_sqlserver.py', []), ('run.py', ['install'])):
            subprocess.run([sys.executable, str(ROOT/'scripts'/script), *args], check=True)
        return

    sql = "SET NOCOUNT ON; SELECT COUNT_BIG(*) FROM gold.Fact_Flights;"
    vols = int(call(sql).strip())
    print(f'SQL Server | FlightsDW | {vols:,} faits'.replace(',', ' '), flush=True)
    if action == 'status':
        verifier_http()
        print(f'Metabase est disponible : {URL}')
        return
    if vols != 3000000:
        raise SystemExit('La démonstration complète demande le CSV original et 3 000 000 de faits Gold.')
    mettre_en_route_metabase()
    sys.path.insert(0, str(ROOT.parent/'metabase'))
    import configurer_metabase_v2 as configurer
    import optimiser_metabase as optimisation

    did = configurer.main()
    dashboard = configurer.api('GET', f'/dashboard/{did}')
    if (dashboard['name'] != optimisation.TITLE or len(dashboard.get('tabs', [])) != 5
            or len(dashboard.get('dashcards', [])) != 24 or len(dashboard.get('parameters', [])) != 4
            or any(len(c.get('parameter_mappings', [])) != 4 for c in dashboard['dashcards'])):
        optimisation.optimiser(did)
    print(f'Ouvrir le tableau de bord : {URL}/dashboard/{did}')


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, ValueError, KeyError, subprocess.CalledProcessError) as e:
        raise SystemExit(str(e)) from None
