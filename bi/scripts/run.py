#!/usr/bin/env python3
"""Exécuter le job Flights dans Kitchen avec les mêmes étapes que dans Spoon."""
import argparse
from contextlib import contextmanager
import csv
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET

from connexion_locale import environnement, lanceur, pdi_home
from sqlutil import CONFIG, ROOT, call, config_locale


@contextmanager
def verrou_base(database):
    # Un verrou du système est libéré même si le processus Python s'arrête.
    lock = CONFIG.parent/('simple.lock' if database == 'FlightsDW' else f'simple_{database}.lock')
    with lock.open('a+b') as fichier:
        fichier.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(fichier.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fichier, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise SystemExit(f'Un chargement est déjà en cours pour {database}.') from None
        yield


def valider_csv(source):
    if not source.is_file():
        raise SystemExit(f'CSV introuvable : {source}. Indiquer son chemin avec --csv.')
    attendu = json.loads((ROOT/'evidence/csv_header.json').read_text(encoding='utf-8'))
    with source.open(newline='', encoding='utf-8-sig') as fichier:
        reader = csv.reader(fichier, strict=True)
        if next(reader, None) != attendu:
            raise SystemExit('En-tête CSV incorrect : les 32 colonnes doivent être dans l’ordre attendu.')
        n = 0
        for n, row in enumerate(reader, 1):
            if len(row) != len(attendu) or any(len(cellule) > 255 for cellule in row):
                raise SystemExit(f'Enregistrement CSV invalide : {n}.')
    if not n:
        raise SystemExit('Le CSV ne contient aucun vol.')
    return n


def installer(database):
    present = call("SET NOCOUNT ON; SELECT IIF(OBJECT_ID(N'bronze.Flights', N'U') IS NULL, 0, 1);",
                   database=database).strip()
    if present == '0':
        ddl = (ROOT/'sql/00_creer_tables.sql').read_text(encoding='utf-8').replace('USE FlightsDW;', f'USE [{database}];')
        call('SET XACT_ABORT ON;\nBEGIN TRANSACTION;\nGO\n'+ddl+'\nGO\nCOMMIT;\n', database=database)
        print(f'Tables installées dans {database}.', flush=True)


def job_de_test(dossier):
    dossier = Path(dossier)/'etl'
    shutil.copytree(ROOT/'etl', dossier)
    fichier = dossier/'01_source_csv.kjb'
    arbre = ET.parse(fichier)
    arbre.find("entries/entry[name='Vérifier le fichier chargé']/sql").text += " THROW 52999, 'Panne volontaire apres Bronze', 1;"
    arbre.write(fichier, encoding='UTF-8', xml_declaration=True)
    return dossier/'Flights.kjb'


def charger(args, source, n, job, env):
    database = args.database
    prefixe = '/' if os.name == 'nt' else '-'
    options = [f'{prefixe}file:{job.as_posix()}', f'{prefixe}level:Basic',
               f'{prefixe}param:CSV_PATH={source.as_posix()}']
    commande = lanceur('Kitchen', options, env)
    installer(database)

    def lignes(table):
        return int(call(f'SET NOCOUNT ON; SELECT COUNT_BIG(*) FROM {table};', database=database).strip())

    avant = lignes('gold.Fact_Flights')
    dossier = CONFIG.parent/'validation'
    dossier.mkdir(exist_ok=True)
    stamp = time.strftime('%Y%m%d_%H%M%S')
    log = dossier/f'{args.mode}_{database}_{stamp}.log'
    print(f'CSV : {source.name} | {n} lignes | base : {database}\nJournal : {log}', flush=True)
    start = time.monotonic()
    with log.open('w', encoding='utf-8') as sortie:
        p = subprocess.run(commande, env=env, cwd=pdi_home(), stdout=sortie, stderr=subprocess.STDOUT)
    bronze = lignes('bronze.Flights')
    apres = lignes('gold.Fact_Flights')
    report = {'mode': args.mode, 'database': database, 'csv': source.name, 'csv_rows': n,
              'exit_code': p.returncode, 'seconds': round(time.monotonic()-start, 3),
              'facts_before': avant, 'facts_after': apres, 'facts_added': apres-avant,
              'log': log.name, 'panne_volontaire': args.fail_after_bronze, 'bronze_rows': bronze}
    if p.returncode == 0:
        rejets, candidats = lignes('silver.Rejets'), lignes('silver.Candidats')
        uniques = lignes('silver.Flights')
        doublons = bronze-rejets-uniques
        deja_presents = uniques-(apres-avant)
        report.update(silver_candidates=candidats, silver_unique=uniques, lignes_rejetees=rejets,
                      doublons_internes=doublons, vols_deja_presents=deja_presents,
                      doublons_ou_deja_presents=doublons+deja_presents)
        if not (n == bronze == candidats and doublons >= 0 and deja_presents >= 0 and apres >= avant):
            report.update(exit_code=2, erreur='Rapprochement CSV, Bronze, Silver et Gold incohérent')
    resultat = json.dumps(report, indent=2, ensure_ascii=False)
    log.with_suffix('.json').write_text(resultat+'\n', encoding='utf-8')
    print(resultat, flush=True)
    if p.returncode:
        print('Fin du journal :\n'+'\n'.join(log.read_text(encoding='utf-8', errors='replace').splitlines()[-25:]))
    return report['exit_code']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['install', 'sample', 'full', 'robustness'])
    parser.add_argument('--database', default='FlightsDW')
    parser.add_argument('--csv', type=Path)
    parser.add_argument('--fail-after-bronze', action='store_true')
    args = parser.parse_args()
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*', args.database):
        parser.error('Nom de base invalide.')
    if (args.mode == 'robustness' or args.fail_after_bronze) and args.database == 'FlightsDW':
        parser.error('Pour provoquer une panne ou tester des rejets, utiliser une base de test distincte.')
    config = config_locale()
    with verrou_base(args.database):
        if args.mode == 'install':
            installer(args.database)
            return 0
        source_par_defaut = {'full': ROOT.parent/'flights_sample_3m.csv',
                             'sample': ROOT/'evidence/sample_10000.csv',
                             'robustness': ROOT/'evidence/robustness.csv'}
        source = (args.csv or source_par_defaut[args.mode]).resolve()
        n = valider_csv(source)
        env = environnement(config, args.database, '-Xms256m -Xmx2048m')
        if args.fail_after_bronze:
            with tempfile.TemporaryDirectory(prefix='vols-test-panne-') as dossier:
                return charger(args, source, n, job_de_test(dossier), env)
        return charger(args, source, n, ROOT/'etl/Flights.kjb', env)


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, csv.Error, ValueError) as e:
        raise SystemExit(str(e)) from None
