"""Configuration JDBC et lanceurs natifs de Pentaho."""
import os
import re
from pathlib import Path


def pdi_home():
    return Path(os.getenv('PDI_HOME', str(Path.home()/'.local/opt/pentaho/9.4/data-integration'))).expanduser().resolve()


def lanceur(outil, options, env):
    dossier = pdi_home()
    if os.name == 'nt' and outil == 'Kitchen':
        # Kitchen.bat termine par POPD. Lancer la même classe Java directement
        # permet de récupérer le code de Kitchen et de garder chaque argument intact.
        jar = dossier/'launcher/launcher.jar'
        if not jar.is_file():
            raise SystemExit(f'Lanceur Pentaho absent : {jar}. Vérifier PDI_HOME.')
        java = Path(env['PENTAHO_JAVA_HOME'])/'bin/java.exe'
        swt = dossier/'libswt/win64'
        options_java = env['PENTAHO_DI_JAVA_OPTIONS'].split()
        options_java.extend(['--add-opens=java.base/java.net=ALL-UNNAMED',
                             '--add-opens=java.base/java.lang=ALL-UNNAMED',
                             '--add-opens=java.base/sun.net.www.protocol.jar=ALL-UNNAMED',
                             '-Djava.locale.providers=COMPAT,SPI',
                             f'-Djava.library.path={swt}'])
        if env.get('KETTLE_HOME'):
            options_java.append('-DKETTLE_HOME='+env['KETTLE_HOME'])
        return [str(java), *options_java, '-jar', str(jar), '-lib', '../libswt/win64',
                '-main', 'org.pentaho.di.kitchen.Kitchen', '-initialDir', str(dossier), *options]
    if os.name == 'nt':
        script = dossier/(outil + '.bat')
        # cmd.exe lit le chemin et chaque argument entre guillemets. Passer les
        # valeurs par l'environnement évite une seconde interprétation des chemins.
        valeurs = [str(script), *options]
        variables = [f'FLIGHTS_PDI_ARG_{i}' for i in range(len(valeurs))]
        env.update(zip(variables, valeurs))
        arguments = ' '.join(f'"%{nom}%"' for nom in variables)
        commande = f'"{env.get("ComSpec", "cmd.exe")}" /d /s /v:off /c "{arguments}"'
    else:
        script = dossier/(outil.lower() + '.sh')
        commande = [str(script), *options]
    if not script.is_file():
        raise SystemExit(f'Lanceur Pentaho absent : {script}. Vérifier PDI_HOME.')
    return commande


def environnement(config, database, options):
    env = os.environ.copy()
    public = {'SQL_HOST': config['SQL_HOST'], 'SQL_PORT': str(config['SQL_PORT']),
              'SQL_DB': database, 'SQL_USER': config['SQL_USER']}
    if any(not re.fullmatch(r'[A-Za-z0-9_.:\-]+', v) for v in public.values()):
        raise ValueError('Valeur de connexion non prise en charge.')
    jhome = Path(env.get('PENTAHO_JAVA_HOME') or env.get('JAVA_HOME') or
                 str(Path.home()/'.local/opt/pentaho/java11')).expanduser().resolve()
    java = jhome/'bin'/('java.exe' if os.name == 'nt' else 'java')
    if not java.is_file():
        raise SystemExit(f'Java absent : {java}. Définir PENTAHO_JAVA_HOME vers le dossier Java 11.')

    home = Path(env.get('KETTLE_HOME', str(Path.home())))
    props = home/'.kettle/kettle.properties'
    props.parent.mkdir(parents=True, exist_ok=True)
    text = props.read_text(encoding='latin-1') if props.exists() else ''
    value = config['SQL_PASSWORD'].replace('\\', '\\\\').replace('\n', '\\n').replace('\r', '\\r')
    sans_secret = re.sub(r'^[ \t]*FLIGHTS_SQL_PASSWORD[ \t]*=.*\n?', '', text, flags=re.M)
    nouveau = sans_secret.rstrip() + '\nFLIGHTS_SQL_PASSWORD=' + value + '\n'
    if nouveau != text:
        fd = os.open(props, os.O_WRONLY | os.O_TRUNC | os.O_CREAT, 0o600)
        with os.fdopen(fd, 'w', encoding='latin-1', newline='\n') as fichier:
            fichier.write(nouveau)
    if os.name != 'nt':
        props.chmod(0o600)
        env.update(GTK_THEME='Adwaita', SKIP_WEBKITGTK_CHECK='1')
    options_sql = ' '.join(f'-D{cle}={valeur}' for cle, valeur in public.items())
    env.update(PENTAHO_DI_JAVA_OPTIONS=f'{options} -Dfile.encoding=UTF-8 {options_sql}',
               PENTAHO_JAVA_HOME=str(jhome), JAVA_HOME=str(jhome))
    return env
