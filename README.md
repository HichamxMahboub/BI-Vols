# BI Vols | Package de travail du groupe

Projet ESI : Pentaho PDI 9.4, Java 11, SQL Server 2022 et Power BI. Période : 2019-01-01 à 2023-08-31 (2023 partielle).

## Consultation
- Power BI : https://app.powerbi.com/groups/f1ef1e0b-31e9-4123-9de4-8f38be1674eb/reports/921a28e6-acbc-4919-ba6b-4c71837e62f4 (accès ESI selon autorisation et licence ; utiliser le lien de partage fourni par le propriétaire).
- HTML hors ligne : ouvrir `bi/dashboard/index.html`. Les définitions de certains indicateurs du HTML historique diffèrent de Power BI (déroutements notamment). Power BI/SQL 95 constituent la référence.
- Sources ETL : `bi/etl/Flights.kjb`, à ouvrir dans Spoon. SQL embarqué dans les jobs ; fichiers SQL correspondants pour lecture.
- `powerbi/` : instantané PBIR corrigé, lié au modèle sémantique existant. Ce dossier ne contient ni les données importées ni un modèle autonome ; une republication ailleurs nécessite une nouvelle liaison et un modèle compatible. Ne pas écraser le rapport partagé.

## Reproduction sur une machine Linux de test
Prérequis : Docker fonctionnel, Python 3.11+, Java 11, Pentaho PDI 9.4, pilote JDBC Microsoft 12.6.4 jre11, espace disque suffisant. Le script original prévoit un conteneur SQL Server doté de 6 Go et une JVM PDI de 2 Go. Utiliser une machine de test avec suffisamment de RAM.

Obtenir le CSV source original `flights_sample_3m.csv` auprès du propriétaire. Le placer à côté du dossier `bi/`, sans le commiter. Les échantillons et le JAR ne sont pas distribués ici. Télécharger le pilote depuis la distribution officielle Microsoft ou récupérer le JAR et son fichier SHA256SUMS auprès du propriétaire.

Depuis la racine du ZIP extrait :
```sh
export PDI_HOME=/chemin/vers/data-integration
export PENTAHO_JAVA_HOME=/chemin/vers/java11
# Copier le JAR vérifié dans $PDI_HOME/lib/ avant de lancer Pentaho.
python3 bi/scripts/local_sqlserver.py
python3 bi/scripts/run.py install
python3 bi/scripts/run.py full --csv "$PWD/flights_sample_3m.csv"
python3 bi/scripts/verifier.py complet
python3 bi/scripts/db.py bi/sql/95_controle_parite_powerbi.sql
```
Le script SQL local crée un mot de passe unique et le stocke dans `bi/config/local.json` (privé). Le lanceur PDI écrit ce mot de passe dans `~/.kettle/kettle.properties` (privé). Ne pas exécuter le script d'installation sur une instance partagée ou de production. Il peut modifier la configuration mémoire de SQL Server. Si un conteneur/volume de même nom existe déjà sans la configuration associée, utiliser une machine isolée. Le job 09 est un rechargement destructif des faits et ne fait pas partie du parcours normal.

Pour actualiser le HTML historique : `python3 bi/scripts/actualiser_dashboard.py`. Pour les modes sample et robustness, fournir les fichiers correspondants avec `--csv` et employer une base de test isolée. Les anciennes notes `bi/README.txt` sont conservées à titre de contexte ; suivre ce README pour ce package.

## Validation et limites
Dernière relance complète : 3 000 000 lignes Bronze, Silver et Gold, aucun rejet, aucun doublon interne, aucun fait ajouté, 688,645 s. Contrôle SQL/Power BI du 14 décembre 2026 : 17 mesures concordantes (résultats globaux non filtrés), 79 140 annulations, 7 056 déroutements, 2 913 802 vols évaluables, ponctualité 81,67813050 %. Deux vols non annulés/non déroutés n'ont pas de retard à l'arrivée renseigné. Sept FK sans orphelin selon preuves existantes.

Le package a été contrôlé statiquement. Le lanceur a été adapté pour valider l'en-tête CSV sans dépendre de l'échantillon absent, et le chemin local Cursor a été retiré. La reproduction sur une nouvelle instance n'a pas été testée. Actualisation Power BI, tests exhaustifs des filtres et parité du HTML historique restent à vérifier. Metabase, Mondrian et benchmark ont depuis été exécutés avec succès sur la machine du propriétaire (voir ci-dessous). Les fichiers de données, secrets, sauvegardes et journaux locaux sont exclus.

## Metabase, Mondrian et benchmark (14 décembre 2026)
Sur la machine de démonstration : Metabase v0.65.8, 24 visuels, 5 onglets, 4 filtres, parité globale 17/17 et filtre 2022 vérifié (687 860 vols). Mondrian : 7 axes, 17/17 mesures et 8/8 requêtes MDX. Benchmark : 36 exécutions validées dont 30 mesures retenues. Voir `benchmark/resultats_observes.json` pour les médianes. Les temps HTTP et JVM ne sont pas directement comparables comme mesures intrinsèques de moteur.

### Déploiement Metabase sur une machine de test
Après création et chargement du DW selon les instructions précédentes :
```sh
docker network create flights-bi-network
docker network connect flights-bi-network flights-bi-sqlserver
docker volume create flights-metabase-data
docker run -d --name flights-bi-metabase --network flights-bi-network --restart unless-stopped -p 127.0.0.1:3000:3000 -v flights-metabase-data:/metabase-data -e MB_DB_FILE=/metabase-data/metabase.db metabase/metabase:v0.65.8
curl -i http://localhost:3000/api/health
```
Une fois le service prêt, lancer `python3 metabase/configurer_metabase_v2.py` (installation neuve uniquement ; crée les questions et un compte SQL Gold en lecture seule). Noter l’identifiant du dashboard affiché, puis `METABASE_DASHBOARD_ID=2 python3 metabase/optimiser_metabase.py` en remplaçant 2 par cet identifiant. Ne pas relancer le provisionnement initial sur le dashboard déjà optimisé. Le service reste local et H2 convient à la démonstration, pas à un hébergement de production. Les mots de passe restent dans les fichiers privés locaux ou sont saisis au terminal.

### Cube et benchmark
Placer également le JAR JDBC vérifié dans `bi/vendor/` et lancer `python3 mondrian/tester.py` (Java 11, PDI 9.4 et compte de lecture Metabase requis). Pour le benchmark, se connecter à Azure CLI avec un compte autorisé à interroger le modèle Power BI. `python3 benchmark/benchmark_bi.py` écrit les résultats dans `~/BI-Vols-Benchmark/`. L'identifiant du modèle Power BI peut être remplacé via `POWERBI_DATASET_ID` ; il doit contenir les mêmes mesures. Les scripts Metabase, Mondrian et benchmark acceptent `BI_PROJECT_DIR` pour pointer vers le projet SQL existant. Sur la machine du propriétaire, utiliser `export BI_PROJECT_DIR="$HOME/Desktop/S5/abourezq/bi"` pour réutiliser la configuration locale. Ne pas réinstaller la base ou le dashboard déjà opérationnels.

Les scripts regroupés ont été adaptés aux chemins de ce dépôt et contrôlés statiquement, mais cette version regroupée n'a pas encore été exécutée de bout en bout. Le benchmark original et ses résultats sont conservés sur le PC du propriétaire.
