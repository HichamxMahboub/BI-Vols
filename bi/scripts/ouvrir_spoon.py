#!/usr/bin/env python3
import os
import subprocess
import sys
from pathlib import Path

from connexion_locale import environnement, lanceur, pdi_home
from sqlutil import ROOT, config_locale

config = config_locale()
env = environnement(config, config['SQL_DB'], '-Xms512m -Xmx2048m')
args = sys.argv[1:]
if not args:
    args = [str(ROOT/'etl/Flights.kjb')]
if len(args) == 1 and args[0].endswith(('.kjb', '.ktr')) and not args[0].startswith('-'):
    args = ['-file=' + Path(args[0]).resolve().as_posix()]
cmd = lanceur('Spoon', args, env)
if os.name == 'nt':
    sys.exit(subprocess.run(cmd, env=env, cwd=pdi_home()).returncode)
os.execve(cmd[0], cmd, env)
