#!/usr/bin/env python3
import json
import os
import secrets
import subprocess
import time

from sqlutil import CONFIG, commandes_sql, config_locale

CONTAINER = 'flights-bi-sqlserver'
VOLUME = 'flights-bi-sqlserver-data'
IMAGE = 'mcr.microsoft.com/mssql/server:2022-CU16-ubuntu-22.04'


def docker(*args, **kwargs):
    return subprocess.run(['docker', *args], check=True, **kwargs)


def existe(type_objet, nom):
    return subprocess.run(['docker', type_objet, 'inspect', nom], stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL).returncode == 0


def main():
    info = docker('info', '--format', '{{.OSType}}/{{.Architecture}}', capture_output=True, text=True)
    if info.stdout.strip() not in ('linux/x86_64', 'linux/amd64'):
        raise SystemExit('Docker doit utiliser des conteneurs Linux x86-64 (mode WSL 2 sous Windows).')

    if CONFIG.is_file():
        config = config_locale()
    else:
        if existe('container', CONTAINER) or existe('volume', VOLUME):
            raise SystemExit('SQL Server existe déjà. Utiliser BI_PROJECT_DIR pour indiquer le dossier bi qui contient sa configuration privée.')
        config = dict(SQL_HOST='127.0.0.1', SQL_PORT='1433', SQL_DB='FlightsDW', SQL_USER='sa',
                      SQL_PASSWORD=secrets.token_urlsafe(28)+'aA1!', container=CONTAINER)
        CONFIG.parent.mkdir(parents=True, exist_ok=True)
        if os.name != 'nt':
            CONFIG.parent.chmod(0o700)
        fd = os.open(CONFIG, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8') as fichier:
            json.dump(config, fichier, indent=2)

    if any(config[k] != v for k, v in {'SQL_HOST': '127.0.0.1', 'SQL_DB': 'FlightsDW',
                                       'SQL_USER': 'sa', 'container': CONTAINER}.items()) or str(config['SQL_PORT']) != '1433':
        raise SystemExit('La commande setup utilise uniquement le conteneur SQL local du projet sur le port 1433.')
    if not existe('container', CONTAINER):
        docker('run', '-d', '--name', CONTAINER, '--memory', '6g', '-p', '127.0.0.1:1433:1433',
               '-e', 'ACCEPT_EULA=Y', '-e', 'MSSQL_PID=Developer', '-e', 'MSSQL_SA_PASSWORD',
               '-v', f'{VOLUME}:/var/opt/mssql', IMAGE, env=dict(os.environ, MSSQL_SA_PASSWORD=config['SQL_PASSWORD']))
    else:
        docker('start', CONTAINER, stdout=subprocess.DEVNULL)

    cmd, env = commandes_sql(config, 'master')
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        result = subprocess.run([*cmd, '-l', '2', '-Q', 'SELECT 1'], env=env,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if result.returncode == 0:
            break
        time.sleep(1)
    else:
        raise SystemExit(f'SQL Server indisponible. Diagnostic : docker logs {CONTAINER}')

    sql = """SET NOCOUNT ON;
IF DB_ID(N'FlightsDW') IS NULL
BEGIN
    EXEC sp_configure 'show advanced options', 1;
    RECONFIGURE;
    EXEC sp_configure 'max server memory (MB)', 2048;
    RECONFIGURE;
    EXEC(N'CREATE DATABASE FlightsDW');
    ALTER DATABASE FlightsDW SET RECOVERY SIMPLE;
END;
"""
    subprocess.run(cmd, env=env, input=sql, encoding='utf-8', check=True)
    print('SQL Server prêt : FlightsDW sur 127.0.0.1:1433', flush=True)


if __name__ == '__main__':
    try:
        main()
    except FileNotFoundError:
        raise SystemExit('Docker introuvable. Démarrer Docker Desktop sous Windows ou Docker Engine sous Ubuntu.') from None
    except subprocess.CalledProcessError as e:
        raise SystemExit(f'Le démarrage de SQL Server a échoué (code {e.returncode}).') from None
