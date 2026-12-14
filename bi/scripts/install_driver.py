#!/usr/bin/env python3
import os,pathlib,hashlib,shutil
r=pathlib.Path(__file__).resolve().parents[1];v=r/'vendor';digest,name=(v/'SHA256SUMS').read_text().split()
s=v/name;assert hashlib.file_digest(s.open('rb'),'sha256').hexdigest()==digest
pdi=pathlib.Path(os.environ.get('PDI_HOME',str(pathlib.Path.home()/'.local/opt/pentaho/9.4/data-integration')))
dest=pdi/'lib'/name
if s.resolve()!=dest.resolve():shutil.copy2(s,dest)
print('JDBC installed:',dest)
