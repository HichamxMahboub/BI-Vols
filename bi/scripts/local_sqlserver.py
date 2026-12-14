#!/usr/bin/env python3
import pathlib,secrets,json,subprocess,os,time
R=pathlib.Path(__file__).resolve().parents[1];p=R/'config/local.json'
p.parent.mkdir(parents=True,exist_ok=True);p.parent.chmod(0o700)
if p.exists(): c=json.loads(p.read_text())
else:
 c=dict(SQL_HOST='127.0.0.1',SQL_PORT='1433',SQL_DB='FlightsDW',SQL_USER='sa',SQL_PASSWORD=secrets.token_urlsafe(28)+'aA1!',container='flights-bi-sqlserver');p.write_text(json.dumps(c,indent=2));p.chmod(0o600)
if subprocess.run(['docker','container','inspect',c['container']],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode:
 subprocess.run(['docker','run','-d','--name',c['container'],'--memory','6g','-p','127.0.0.1:1433:1433','-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer','-e','MSSQL_SA_PASSWORD','-v','flights-bi-sqlserver-data:/var/opt/mssql','mcr.microsoft.com/mssql/server:2022-CU16-ubuntu-22.04'],env=dict(os.environ,MSSQL_SA_PASSWORD=c['SQL_PASSWORD']),check=True)
else: subprocess.run(['docker','start',c['container']],check=True)

for attempt in range(40):
 p=subprocess.run(['docker','exec','-e','SQLCMDPASSWORD',c['container'],'/opt/mssql-tools18/bin/sqlcmd','-S','localhost','-U','sa','-C','-l','2','-Q','SELECT 1'],env=dict(os.environ,SQLCMDPASSWORD=c['SQL_PASSWORD']),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 if p.returncode==0: print('SQL Server ready on 127.0.0.1:1433');break
 time.sleep(1)
else: raise SystemExit('SQL Server not ready: inspect docker logs flights-bi-sqlserver')

p=subprocess.run(['docker','exec','-e','SQLCMDPASSWORD',c['container'],'/opt/mssql-tools18/bin/sqlcmd','-S','localhost','-U','sa','-C','-b','-Q',"EXEC sp_configure 'show advanced options',1; RECONFIGURE; EXEC sp_configure 'max server memory (MB)',2048; RECONFIGURE; IF DB_ID(N'FlightsDW') IS NULL BEGIN CREATE DATABASE FlightsDW; ALTER DATABASE FlightsDW SET RECOVERY SIMPLE; END;"],env=dict(os.environ,SQLCMDPASSWORD=c['SQL_PASSWORD']),stdout=subprocess.DEVNULL)
if p.returncode: raise SystemExit('SQL Server memory configuration failed')
