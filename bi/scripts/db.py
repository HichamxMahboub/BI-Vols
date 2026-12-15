#!/usr/bin/env python3
import subprocess
import sys
from pathlib import Path

from sqlutil import commandes_sql, config_locale

config = config_locale()
cmd, env = commandes_sql(config, config.get('SQL_DB', 'FlightsDW'))
sql = Path(sys.argv[1]).read_text(encoding='utf-8-sig') if len(sys.argv)>1 else sys.stdin.read()
sys.exit(subprocess.run([*cmd, '-w', '65535', '-s', '|'],
                        input=sql, encoding='utf-8', env=env).returncode)
