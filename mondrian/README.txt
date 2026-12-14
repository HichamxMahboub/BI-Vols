Cube ROLAP Mondrian - FlightsDW

Pré-requis : SQL Server local actif, Pentaho PDI 9.4, Java 11 avec module de compilation, bibliothèques Mondrian et dépendances, pilote JDBC déjà utilisé par Pentaho. Réutilise le compte Gold en lecture seule créé pour Metabase. Aucun DDL ni chargement.

Lancer : python3 tester.py
Si Mondrian n'est pas présent dans PDI, le lanceur s'arrête sans installation. MONDRIAN_LIB peut désigner un dossier de dépendances compatibles supplémentaires. PDI_HOME et PENTAHO_JAVA_HOME peuvent être redéfinis.

Le XML décrit 7 dimensions et 17 mesures. Les moyennes excluent les NULL et les taux sont des rapports de sommes, pas des moyennes de taux. Les requêtes MDX vérifient les 17 KPI, la répartition annuelle, le slice 2022, le drill-down mois, les compagnies, les aéroports, les motifs et un croisement année/compagnie. Les fichiers validation.json et execution.log sont générés localement. Les durées ne constituent pas encore un benchmark contrôlé.

Le lanceur exécute Mondrian en Java, pas un serveur Pentaho BA ni une interface web OLAP. Le catalogue peut ensuite être ouvert dans Schema Workbench si disponible. Les mots de passe ne figurent pas dans le package. La connexion locale accepte le certificat SQL Server auto-signé ; ce réglage ne convient pas à une connexion distante en production.

Documentation : https://mondrian.pentaho.com/documentation/schema.html
