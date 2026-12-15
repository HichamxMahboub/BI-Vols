import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
CONFIG = Path(os.getenv('BI_PROJECT_DIR', str(ROOT))).expanduser()/'config/local.json'
SQLCMD = '/opt/mssql-tools18/bin/sqlcmd'


def config_locale():
    try:
        return json.loads(CONFIG.read_text(encoding='utf-8'))
    except FileNotFoundError:
        raise SystemExit(f'Configuration absente : {CONFIG}. Exécuter d’abord le setup local.') from None


def commandes_sql(config, database):
    cmd = ['docker', 'exec', '-i', '-e', 'SQLCMDPASSWORD', config['container'],
           SQLCMD, '-S', 'localhost', '-U', config['SQL_USER'], '-d', database,
           '-C', '-b', '-r', '1', '-f', '65001']
    return cmd, dict(os.environ, SQLCMDPASSWORD=config['SQL_PASSWORD'])


def call(sql, database='FlightsDW'):
    cmd, env = commandes_sql(config_locale(), database)
    p = subprocess.run([*cmd, '-y', '0', '-w', '65535'], env=env,
                       input=sql, encoding='utf-8', capture_output=True)
    if p.returncode:
        raise RuntimeError(p.stdout+'\n'+p.stderr)
    return p.stdout


def query(sql, database='FlightsDW'):
    out = call('SET NOCOUNT ON; '+sql+' FOR JSON PATH;', database=database)
    if not out.strip():
        return []
    start = out.index('[')
    return json.loads(''.join(out[start:].splitlines()).strip())


if __name__ == '__main__':
    import sys
    print(call(Path(sys.argv[1]).read_text(encoding='utf-8') if len(sys.argv)>1 else sys.stdin.read()))
