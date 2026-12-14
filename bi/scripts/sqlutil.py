from pathlib import Path
import subprocess,json,os
ROOT=Path(__file__).resolve().parents[1]
def call(sql,database='FlightsDW'):
 c=json.loads((ROOT/'config/local.json').read_text())
 p=subprocess.run(['docker','exec','-i','-e','SQLCMDPASSWORD',c['container'],'/opt/mssql-tools18/bin/sqlcmd','-S','localhost','-U',c['SQL_USER'],'-d',database,'-C','-b','-r','1','-y','0','-w','65535'],env=dict(os.environ,SQLCMDPASSWORD=c['SQL_PASSWORD']),input=sql,text=True,capture_output=True)
 if p.returncode:raise RuntimeError(p.stdout+'\n'+p.stderr)
 return p.stdout

def query(sql):
 out=call('SET NOCOUNT ON; '+sql+' FOR JSON PATH;')
 if not out.strip(): return []
 positions=[i for i in [out.find('['),out.find('{')] if i>=0];return json.loads(''.join(out[min(positions):].splitlines()).strip())
if __name__=='__main__':
 import sys
 print(call(Path(sys.argv[1]).read_text()) if len(sys.argv)>1 else call(sys.stdin.read()))
