# BI Vols | Package de travail du groupe

Projet ESI : Pentaho PDI 9.4, Java 11, SQL Server 2022, Metabase et Power BI. Période : 2019-01-01 à 2023-08-31 (2023 partielle).

## Consultation
- Power BI : https://app.powerbi.com/groups/f1ef1e0b-31e9-4123-9de4-8f38be1674eb/reports/921a28e6-acbc-4919-ba6b-4c71837e62f4 (accès ESI selon autorisation et licence ; utiliser le lien de partage fourni par le propriétaire).
- HTML hors ligne : ouvrir `bi/dashboard/index.html`. Les définitions de certains indicateurs du HTML historique diffèrent de Power BI (déroutements notamment). Power BI/SQL 95 constituent la référence.
- Sources ETL : `bi/etl/Flights.kjb`, à ouvrir dans Spoon. SQL embarqué dans les jobs ; fichiers SQL correspondants pour lecture.
- `powerbi/` : instantané PBIR corrigé, lié au modèle sémantique existant. Ce dossier ne contient ni les données importées ni un modèle autonome ; une republication ailleurs nécessite une nouvelle liaison et un modèle compatible. Ne pas écraser le rapport partagé.

## Reproduire la démonstration

Le même flux tourne sur Windows et Ubuntu. Pentaho charge le CSV brut dans **Bronze**, les jobs nettoient et typent les lignes dans **Silver**, puis construisent les dimensions et les faits dans **Gold**. Les trois couches sont dans la base **FlightsDW** de SQL Server. Metabase lit Gold pour produire le tableau de bord.

Préparer un poste x86-64 avec [Python 3.11+](https://www.python.org/downloads/), [Java 11](https://adoptium.net/temurin/releases/?version=11), Pentaho PDI 9.4 décompressé et Docker. Sous Windows, lancer [Docker Desktop avec WSL 2](https://docs.docker.com/desktop/features/wsl/) et utiliser les conteneurs Linux. Viser 12 à 16 Go de RAM et au moins 20 Go de disque libre pour le CSV complet, les images et la base. Le setup télécharge et vérifie le pilote Microsoft JDBC pour Java 11. Il utilise les ports locaux 1433 et 3000 pour la démonstration.

Récupérer auprès de l’équipe le CSV original `flights_sample_3m.csv` (3 millions de vols, environ 614 Mo) et le placer à la racine du dépôt. GitHub contient le code. Le dashboard complet se construit sur l’extrait d’origine.

### Windows (PowerShell)

Adapter les deux chemins à ton installation. Le premier doit contenir `Spoon.bat`. Le second doit contenir `bin\java.exe`.

```powershell
$env:PDI_HOME = 'C:\Pentaho\data-integration'
$env:PENTAHO_JAVA_HOME = 'C:\Java\jdk-11'
py -3 bi/scripts/demo.py setup
py -3 bi/scripts/run.py full --csv ".\flights_sample_3m.csv"
py -3 bi/scripts/verifier.py complet
py -3 bi/scripts/demo.py metabase
```

### Ubuntu

```bash
export PDI_HOME=/chemin/vers/data-integration
export PENTAHO_JAVA_HOME=/chemin/vers/java11
python3 bi/scripts/demo.py setup
python3 bi/scripts/run.py full --csv "./flights_sample_3m.csv"
python3 bi/scripts/verifier.py complet
python3 bi/scripts/demo.py metabase
```

Le dernier script demande les identifiants administrateur **locaux** de Metabase. Au premier démarrage, il crée le compte avec l'adresse choisie, une connexion SQL en lecture seule sur Gold, puis le dashboard à **24 visuels, 5 onglets et 4 filtres**. Ouvrir l'adresse affichée par le script. Au prochain démarrage de la machine, utiliser `docker start flights-bi-sqlserver flights-bi-metabase` pour reprendre la démo avec les données enregistrées.

Sur le poste Ubuntu où la démonstration existe déjà, utiliser le dossier `bi` qui contient la configuration privée. Cette vérification lit le nombre de faits et vérifie que Metabase répond.

```bash
export BI_PROJECT_DIR="$HOME/Desktop/S5/abourezq/bi"
python3 bi/scripts/demo.py status
```

Pour afficher le graphe Pentaho, lancer `py -3 bi/scripts/ouvrir_spoon.py` sous Windows ou `python3 bi/scripts/ouvrir_spoon.py` sous Ubuntu. Le lanceur ouvre `Flights.kjb` avec la connexion du projet. Pour exécuter ce job depuis Spoon sur une instance de test, ouvrir **Run → Parameters** et saisir le chemin absolu du CSV dans `CSV_PATH`. Le mode Kitchen en ligne de commande exécute le même job et valide le CSV avant le chargement. Le flux normal reconstruit Bronze et Silver et insère uniquement les faits Gold absents. Relancer le même CSV doit ajouter zéro fait. Les journaux de relance et de contrôle sont sous `bi/config/validation/`, en dehors des preuves historiques versionnées.

Si le setup détecte un ancien pilote JDBC dans le dossier Pentaho, fermer Spoon et déplacer ce JAR hors de `lib/` avant de relancer. Pour préparer le pilote hors ligne, placer le JAR indiqué dans `bi/vendor/`. Si un SQL Server différent occupe le port 1433, libérer ce port sur le poste de test. Les conteneurs existants du projet se réutilisent avec leur configuration SQL privée.

### À montrer au professeur

Ouvrir `Flights.kjb` dans Spoon et montrer la lecture du CSV vers Bronze. Expliquer ensuite que Silver convertit les types et isole les anomalies. Dans Gold, chaque fait représente un vol planifié et ses dimensions permettent de filtrer par date, compagnie ou aéroport. Dans Metabase, afficher **3 000 000 de vols** et **81,68 % de ponctualité**, puis sélectionner l’année **2022** pour montrer le résultat de **687 860 vols**. La ponctualité se calcule sur les vols non annulés, non déroutés et dont l’écart d’arrivée est connu. Le seuil est inférieur à 15 minutes.

## Validation et limites
Dernière relance complète : 3 000 000 lignes Bronze, Silver et Gold, aucun rejet, aucun doublon interne, aucun fait ajouté, 688,645 s. Contrôle SQL/Power BI du 14 décembre 2026 : 17 mesures concordantes (résultats globaux non filtrés), 79 140 annulations, 7 056 déroutements, 2 913 802 vols évaluables, ponctualité 81,67813050 %. Deux vols non annulés/non déroutés n'ont pas de retard à l'arrivée renseigné. Sept FK sans orphelin selon preuves existantes.

Les résultats ci-dessus viennent de la démonstration Ubuntu d'origine. Le portage Windows demande encore un essai sur un poste équipé avec le CSV original. Les fichiers de données, secrets, sauvegardes et journaux locaux sont exclus.

## Metabase, Mondrian et benchmark (14 décembre 2026)
Sur la machine de démonstration : Metabase v0.65.8, 24 visuels, 5 onglets, 4 filtres, parité globale 17/17 et filtre 2022 vérifié (687 860 vols). Mondrian : 7 axes, 17/17 mesures et 8/8 requêtes MDX. Benchmark : 36 exécutions validées dont 30 mesures retenues. Voir `benchmark/resultats_observes.json` pour les médianes. Les temps HTTP et JVM ne sont pas directement comparables comme mesures intrinsèques de moteur.

### Cube et benchmark
Placer également le JAR JDBC vérifié dans `bi/vendor/` et lancer `python3 mondrian/tester.py` (Java 11, PDI 9.4 et compte de lecture Metabase requis). Pour le benchmark, se connecter à Azure CLI avec un compte autorisé à interroger le modèle Power BI. `python3 benchmark/benchmark_bi.py` écrit les résultats dans `~/BI-Vols-Benchmark/`. L'identifiant du modèle Power BI peut être remplacé via `POWERBI_DATASET_ID` ; il doit contenir les mêmes mesures. Les scripts Metabase, Mondrian et benchmark acceptent `BI_PROJECT_DIR` pour pointer vers le projet SQL existant. Sur la machine du propriétaire, utiliser `export BI_PROJECT_DIR="$HOME/Desktop/S5/abourezq/bi"` pour réutiliser la configuration locale. Ne pas réinstaller la base ou le dashboard déjà opérationnels.

Le benchmark original et ses résultats sont conservés sur le PC du propriétaire.
