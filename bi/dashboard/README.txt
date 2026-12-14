TABLEAU DE BORD BI DES VOLS - GUIDE DE PRESENTATION

OUVRIR
Double-cliquer index.html pour la version autonome : aucun serveur, acces
Internet ou identifiant SQL n'est necessaire. Le fichier contient un instantane
des agregats Gold, pas les 3 millions de lignes individuelles.
Sur la machine du projet, l'application « Tableau de bord des vols » actualise
les donnees depuis SQL Server avant d'ouvrir le tableau de bord.
Commande equivalente, depuis la racine du projet :
  python3 bi/scripts/ouvrir_dashboard.py
Si SQL Server est indisponible, le dernier instantane disponible est ouvert ;
sa date d'extraction reste affichee. Le lanceur ne recharge jamais l'ETL.
Pour actualiser uniquement les fichiers :
  python3 bi/scripts/actualiser_dashboard.py
Pour verifier les agregats contre Gold :
  python3 bi/scripts/verifier_dashboard.py

PARCOURS POUR LE PROFESSEUR (2 A 3 MINUTES)
1. Montrer la vue d'ensemble : 3000000 vols, 79140 annulations, 2,638 %.
   La source est la couche Gold de FlightsDW, issue de l'ETL Pentaho.
2. Choisir 2020 : les graphiques et indicateurs changent ensemble.
3. Ajouter United : 31584 vols et 2260 annulations pour cette selection.
   Montrer que le retard moyen peut etre negatif : il s'agit d'une avance.
4. Changer la courbe vers « Retard moyen a l'arrivee » pour voir les avances.
5. Reinitialiser. Comparer les compagnies et les aeroports de depart.
   Le seuil de volume des aeroports limite les classements sur de tres petits
   effectifs ; les volumes sont affiches pour contextualiser les taux.
6. Ouvrir le detail par compagnie, puis exporter le CSV dans Excel.
   Le bouton Imprimer / PDF utilise l'impression du navigateur.

CALCULS
Taux d'annulation = somme CANCELLED / nombre total de vols selectionnes.
Retard moyen = somme des retards connus / nombre de retards connus,
uniquement pour les vols non annules. Les NULL ne deviennent pas des zeros.
Les moyennes sont ponderees par les effectifs ; on ne moyenne pas des moyennes.
Les retards negatifs restent negatifs. La part des avances utilise les retards
ARR_DELAY < 0 parmi les arrivees connues de vols non annules.
Les motifs d'annulation proviennent de Dim_Cancellation et concernent uniquement
les vols annules. Un motif vide est affiche comme non renseigne.
Les aeroports sont groupes par ORIGINE, pas par destination : chaque vol compte
une fois dans ce classement, meme si la dimension Aeroport a deux roles.

PERIMETRE
Le CSV est un echantillon de vols americains, pas le trafic national exhaustif.
Periode observee : 01/01/2019 - 31/08/2023. L'annee 2023 est donc partielle.
Les chiffres sont un instantane : ils ne changent qu'apres actualisation SQL.
Les filtres fonctionnent localement, meme sans connexion au serveur.
Une selection vide affiche « aucune donnee » et aucun taux artificiel de 0 %.

FICHIERS
index.html : tableau de bord autonome pret a partager.
index.template.html : interface avec emplacement pour les donnees exportees.
donnees_gold.json : agregats Gold extraits dans une transaction de lecture.
../sql/94_dashboard.sql : requete des agregats et dimensions.
VERIFICATION.json : rapprochements SQL independants par annee/compagnie.
preuves/ : captures et controles d'interaction du navigateur.
vols.canvas.template.tsx : source de la version React Canvas pour IDE compatible.
Le fichier Canvas rendu est genere dans le repertoire Canvas gere de la machine
quand ce repertoire existe. La version navigateur est celle verifiee visuellement.
Le ZIP de partage ne contient ni config SQL privee, ni backup SQL, ni CSV complet.
