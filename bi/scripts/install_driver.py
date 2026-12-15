#!/usr/bin/env python3
"""Installer le pilote Microsoft JDBC vérifié dans Pentaho."""
import hashlib
from pathlib import Path
import urllib.request

from connexion_locale import pdi_home

VERSION = '12.6.5.jre11'
JAR = f'mssql-jdbc-{VERSION}.jar'
SHA256 = '6259728f8a3e485ae59db0959799d8dcdddb9512080fabe8a501047542ed00ff'
URL = f'https://repo.maven.apache.org/maven2/com/microsoft/sqlserver/mssql-jdbc/{VERSION}/{JAR}'


def main():
    dossier = pdi_home()/'lib'
    if not dossier.is_dir():
        raise SystemExit(f'Dossier Pentaho absent : {dossier}. Vérifier PDI_HOME.')
    dest = dossier/JAR
    autres = [p.name for p in dossier.glob('mssql-jdbc*.jar') if p != dest]
    if autres:
        raise SystemExit(f'Fermer Spoon et déplacer les anciens pilotes SQL Server hors de {dossier} : {", ".join(autres)}')
    if dest.is_file() and hashlib.sha256(dest.read_bytes()).hexdigest() == SHA256:
        print(f'Pilote JDBC prêt : {dest}')
        return
    local = Path(__file__).resolve().parents[1]/'vendor'/JAR
    if local.exists():
        data = local.read_bytes()
    else:
        with urllib.request.urlopen(URL, timeout=45) as fichier:
            data = fichier.read()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise SystemExit('Empreinte SHA-256 JDBC incorrecte. Utiliser le fichier de Maven Central.')
    temporaire = dest.with_suffix('.jar.part')
    temporaire.write_bytes(data)
    temporaire.replace(dest)
    print(f'Pilote JDBC installé : {dest}', flush=True)


if __name__ == '__main__':
    try:
        main()
    except OSError as e:
        raise SystemExit(f'Installation JDBC impossible : {e}') from None
