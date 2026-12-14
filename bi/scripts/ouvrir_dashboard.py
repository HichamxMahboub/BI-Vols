#!/usr/bin/env python3
"""Actualiser Gold et ouvrir le tableau de bord local, sans toucher a l'ETL."""
from pathlib import Path
import argparse,subprocess,sys,socket,urllib.request,json,os
R=Path(__file__).resolve().parents[1]
a=argparse.ArgumentParser();a.add_argument('--sans-actualiser',action='store_true');a.add_argument('--sans-ouvrir',action='store_true');args=a.parse_args()
if not args.sans_actualiser:
 p=subprocess.run([sys.executable,str(R/'scripts/actualiser_dashboard.py')],capture_output=True,text=True)
 if p.returncode:
  if not (R/'dashboard/index.html').exists():raise SystemExit('Gold ne peut pas etre lu. Demarrer SQL Server et terminer le chargement.')
  print('Actualisation indisponible : ouverture du dernier instantane date.',flush=True)
 else:print(p.stdout.strip(),flush=True)
assert (R/'dashboard/index.html').exists(),'Actualiser le tableau de bord une premiere fois'
port=None
for candidate in range(8873,8884):
 try:
  with urllib.request.urlopen(f'http://127.0.0.1:{candidate}/index.html',timeout=.4) as response:
   if b'FlightsDW-dashboard' in response.read(1500):port=candidate;break
 except Exception:pass
 try:
  with socket.socket() as s:s.bind(('127.0.0.1',candidate))
  log=(R/'config/dashboard-serveur.log').open('a')
  subprocess.Popen([sys.executable,'-m','http.server',str(candidate),'--bind','127.0.0.1','--directory',str(R/'dashboard')],stdout=log,stderr=log,start_new_session=True);port=candidate;break
 except OSError:continue
if port is None:raise SystemExit('Aucun port local disponible')
url=f'http://127.0.0.1:{port}/index.html';(R/'config/dashboard-url.txt').write_text(url+'\n');print(url,flush=True)
if not args.sans_ouvrir:subprocess.Popen(['xdg-open',url],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
