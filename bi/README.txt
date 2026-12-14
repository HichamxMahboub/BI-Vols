VOLS - WORKFLOWS PENTAHO SIMPLES PAR DIMENSION
Version du 08/12/2026 - PDI 9.4, Java 11, SQL Server 2022 local.

CE QUI A CHANGE
Les anciennes procedures Silver/Gold et les tables de lots ont ete retirees.
Le traitement est maintenant decoupe en blocs SQL visibles dans Spoon.
Les schemas SQL restent communs : bronze, silver, gold.
Aucun batch_id, run_id ou hash n'est utilise dans le nouveau chargement.

OU COMMENCER DANS SPOON
Tous les jobs sont dans le meme dossier bi/etl/. Ils peuvent etre ouverts
dans une seule fenetre Spoon, chacun dans son onglet. Le dossier Jobs a
gauche affiche tous les flux (Only show active file desactive).
Ouvrir bi/etl/Flights.kjb. Le job principal enchaine :
  1. Importer le CSV dans Bronze
  2. Typer, controler et dedoublonner les vols dans Silver
  3. Dimension Date
  4. Dimension Compagnie
  5. Dimension Aeroport
  6. Dimension Heure
  7. Dimension Annulation
  8. Remplir la table de faits
Cliquer droit sur un sous-job puis ouvrir le job, ou File > Open son fichier.
Double-cliquer un bloc SQL : sa requete est directement visible dans l'editeur.
Les memes requetes sont classees dans bi/sql/ par dimension.
Le SQL execute est celui du bloc enregistre dans le .kjb. Les fichiers .sql
sont des copies lisibles : si un bloc est modifie dans Spoon, actualiser aussi
sa copie SQL pour garder la documentation coherente.

POUR COMPRENDRE UNE DIMENSION
Exemple : etl/04_dimension_compagnie.kjb
  Bloc 1 : extraire les compagnies distinctes de bronze.Flights vers
           bronze.Dim_Airline (codes et noms bruts).
  Bloc 2 : convertir le DOT, nettoyer les textes et regrouper par compagnie
           vers silver.Dim_Airline.
  Bloc 3 : inserer les compagnies absentes dans gold.Dim_Airline.
SQL Server genere airline_key pour une nouvelle compagnie.
Si la compagnie existe deja, sa cle est conservee. Les libelles existants ne
sont pas historises ni remplaces automatiquement (SCD0).
Chaque autre dimension a le meme graphe de trois blocs.
Le CSV est importe UNE fois ; les dimensions lisent la source Bronze commune.

FAITS
Le fichier etl/08_faits.kjb verifie les dimensions, insere les vols absents,
puis controle leur presence, leurs mesures et les contraintes.
Les requetes sont dans sql/faits/.
Les dimensions se remplissent AVANT les faits.
Une seule Dim_Airport sert pour origine et destination ; Dim_Time sert pour
les deux heures prevues. Cinq dimensions physiques, sept cles etrangeres.
Le grain reste une occurrence de vol planifie. Sa cle de dedoublonnage est :
  date + DOT + code compagnie + numero de vol + origine + destination
  + heure de depart prevue.
Dans Gold, les codes sont remplaces par les cles des dimensions. Une contrainte
UNIQUE sur les references correspondantes empeche de repeter le meme vol.
flight_id est une cle technique automatique, pas un identifiant de lot.

NETTOYAGE DES VOLS
etl/02_nettoyer_vols.kjb expose cinq blocs :
  1. Convertir les 32 colonnes dans silver.Candidats
  2. Controler types, champs obligatoires, dates, horaires, indicateurs et codes
  3. Ecrire les erreurs dans silver.Rejets
  4. Rejeter les versions contradictoires d'une meme cle de vol
  5. Garder une seule occurrence des lignes identiques dans silver.Flights
Les controles acceptent les retards negatifs et gardent les retards absents
NULL. Les vols annules restent presents. Les donnees brutes des rejets et
leur ligne source restent consultables. Les doublons se comparent ici sur
les valeurs TYPEES ; les anciens hashes des valeurs brutes ont ete retires.

EXECUTION
Depuis la racine du projet contenant bi/ :
  python3 bi/scripts/local_sqlserver.py
  python3 bi/scripts/run.py install
  python3 bi/scripts/run.py sample
  python3 bi/scripts/verifier.py extrait
  python3 bi/scripts/run.py full
  python3 bi/scripts/verifier.py complet
  python3 bi/scripts/run.py full
  python3 bi/scripts/verifier.py relance
Le CSV complet attendu est flights_sample_3m.csv a cote de bi/.
Pour un autre chemin : run.py full --csv /chemin/fichier.csv.
PDI_HOME et PENTAHO_JAVA_HOME peuvent indiquer une autre installation.
La configuration de connexion est dans config/local.json, fichier prive.
Le lanceur renseigne aussi le mot de passe dans la variable FLIGHTS_SQL_PASSWORD
du profil ~/.kettle/kettle.properties (permissions 600), jamais dans les jobs.
Les autres valeurs de connexion sont passees comme proprietes JVM publiques.
Ne pas diffuser config/. Le pilote JDBC reste dans vendor/ et PDI/lib.
Spoon : utiliser le lanceur habituel pentaho-spoon ou ouvrir_spoon.py.
Le seul parametre du fichier est CSV_PATH. La connexion SQL est fournie
par le lanceur prive ; ne pas modifier le plafond memoire valide.

MODE SIMPLE ET RELANCE
Un seul chargement a la fois : Bronze et Silver representent le fichier
courant et sont reconstruits a chaque execution. Il n'y a plus d'historique
multi-lots en base. Gold conserve les dimensions et les faits deja presents.
Relancer le meme fichier ne doit pas ajouter de fait. La procedure ne met
pas automatiquement a jour un fait existant dont les mesures ont change :
le controle final le signale comme erreur.
Chaque bloc SQL a sa propre transaction ; une erreur arrete l'enchainement.
Il n'y a pas de transaction globale couvrant tous les graphes. Apres une
panne, relancer LE JOB PRINCIPAL depuis le debut : Bronze/Silver sont
reconstruits et Gold n'insere que les elements absents. Ne pas lancer les
sous-jobs suivants sur une source incompletement chargee.
Les journaux horodates et les mesures JSON sont dans evidence/validation_simple/.
Ils remplacent le suivi Batch/Run en base dans cette version pedagogique.

MEMOIRE
Kitchen : -Xms256m -Xmx2048m ; Spoon : -Xms512m -Xmx2048m.
Moteur SQL Server : 2048 Mo ; conteneur : limite de 6 Go.
La base locale utilise le mode SIMPLE. Les ressources du projet sont conservees.

CONSULTER
DBeaver : connexion FlightsDW, schemas bronze, silver, gold, Tables.
SQL 90_controles.sql : volumes, rejets et contraintes.
SQL 91_taux_compagnie.sql : annulation par compagnie.
SQL 92_montrer_un_vol.sql : exemple CSV -> Silver -> dimensions et fait.
EXPLICATION_PROF.txt propose un parcours de presentation tres simple.
Les nouvelles mesures n'heritent PAS du statut valide de l'ancienne version.
Voir evidence/validation_simple/ pour les executions effectivement terminees.

RETOUR ARRIERE
Avant la suppression, le code, les preuves et les anciennes livraisons ont
ete archives dans retours_arriere/avant_workflows_separes_20261208_152022/.
Ce dossier contient la sauvegarde SQL complete, le ZIP de code et SHA256SUMS.
La sauvegarde a passe RESTORE VERIFYONLY WITH CHECKSUM avant la suppression.
La configuration privee et le CSV n'ont pas ete effaces.
Le script maintenance/restaurer_avant_refonte.py verifie les empreintes ;
--restore restaure explicitement TOUTE FlightsDW et le code precedent.
Arreter les ETL et fermer Spoon/DBeaver avant cette restauration.
Ne pas utiliser la restauration comme etape normale du nouveau chargement.

VIDER ET REMPLIR LES FAITS AVEC UN SEUL RUN
Ouvrir etl/09_vider_remplir_faits.kjb, puis Run / Pentaho local.
Aucun parametre a renseigner. Les identifiants viennent du lanceur prive.
Ordre : verifier Silver et dimensions -> vider les faits -> remplir -> controler.
Le contenu actuel de silver.Flights est la source du rechargement.
Les dimensions sont conservees. TRUNCATE remet la numerotation flight_id a zero.
Le job principal utilise toujours 08_faits.kjb pour inserer seulement les absents.
Le job 09 a ete teste dans une base isolee : source vide et dimension manquante
arretent le job AVANT effacement ; vidage/rechargement et repetition passent.
La base de production n'a pas ete videe pendant la configuration.
Preuves : evidence/validation_simple/rechargement_faits/RESULTATS.json.

TABLEAU DE BORD BI
Le dossier dashboard/ contient le tableau de bord interactif des vols.
Ouvrir dashboard/index.html, ou lancer python3 bi/scripts/ouvrir_dashboard.py
pour actualiser depuis Gold et ouvrir le navigateur. Voir dashboard/README.txt.
