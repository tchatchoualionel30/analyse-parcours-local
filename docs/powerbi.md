# Actualiser le modèle

Le [projet Parcours](../powerbi/Parcours.pbip) comprend les pages Réseau, Appareils et Qualité et test. Conserver les dossiers Parcours.Report et Parcours.SemanticModel à côté du fichier. Ouvrir celui-ci dans Power BI Desktop et actualiser les données. Le modèle embarque une copie compressée des cinq CSV nécessaires. Aucun chemin d'utilisateur n'est requis.

Les contrôles statiques relisent les partitions compressées et les comparent aux CSV. Ils vérifient les clés des six relations, les références des 34 objets visuels et textes, les limites de page et l'absence de recouvrement. Le projet a été ouvert et actualisé dans Power BI Desktop. À la première ouverture, choisir **Accueil → Actualiser** pour charger les données embarquées. Le contrôle retrouve 835 couples engagés, 5,1 % de contacts, 179 formulaires validés et trois clics écartés. Le détail SQL compte 16 392 vues.

## Variante reliée aux fichiers locaux

Le fichier séparé `powerbi/model.bim` et les requêtes M permettent une intégration manuelle avec un paramètre de dossier. Les trois tables de faits partagent les dimensions Fiches et Semaines. Le projet autonome ci-dessus n'exige pas cette variante.

1. Après `python run.py`, ouvrir Power BI Desktop et créer un paramètre texte **Dossier** contenant le chemin du dépôt sans séparateur final. Créer une requête vide pour chaque fichier .pq. Utiliser exactement le nom sans extension puis coller le script dans l'éditeur avancé.
2. Relier Fiches[listing_id] en un vers plusieurs à Tunnel, Formulaires et Anomalies sur listing_id. Faire de même avec Semaines[semaine] sur semaine. Garder la direction unique. Définir les mesures de mesures.dax séparément.
3. Afficher les vues et taux par commune et appareil. Ajouter les segments depuis les deux dimensions, puis un deuxième tableau CRM à part. La page d'aide peut reprendre les règles du dictionnaire.
4. Filtrer Sèvres puis Plomberie. Les couples mobiles donnent 15 / 500. Sur ordinateur, vérifier 20 / 400. Pour contrôler le total général, comparer la somme de chaque champ à exports/mart.csv. Sur le même poste, `Actualiser` relit les CSV reconstruits.

Les tests Python comparent directement les événements aux chiffres des exports. Le moteur DAX et l'import graphique doivent encore être vérifiés dans Power BI.
