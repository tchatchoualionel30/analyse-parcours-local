# Parcours local et prise de contact

Sur le segment fictif **plomberie à Sèvres**, les 500 consultations mobiles donnent 15 contacts engagés (3 %). Sur ordinateur, les 400 consultations en donnent 20 (5 %). L'écart de **−2 points** justifie de vérifier l'instrumentation et de préparer une expérience. Il ne prouve aucun effet du bouton.

<!-- guide-start -->
[Guide de démonstration de deux pages](docs/guide.pdf) · [Vue détaillée en HD](docs/detail.png) · [Résultats des 4 tests](docs/verification.md)

[![Parcours de recherche locale](docs/synthese.png)](docs/synthese.png)
<!-- guide-end -->

## Démonstration en 90 secondes

1. Télécharger le dépôt, le décompresser et ouvrir `index.html`. La carte fonctionne hors ligne. Cliquer sur une commune pour conserver son périmètre d'une vue à l'autre.
2. Choisir **Voir le cas de Sèvres**. Vérifier les dénominateurs puis le canal. Le chiffre CRM disparaît quand on choisit une acquisition, faute de clé fiable.
3. Dans **Test produit**, consulter les anomalies. Revenir sur **Tout afficher** pour retrouver les trois clics exclus et le protocole proposé.

## Reproduire et contrôler

Avec Python 3.10+ et SQLite intégré, depuis le dépôt, exécuter `python run.py`. Cette commande reconstruit les CSV fictifs, les tables SQL, la démonstration et les sources Power BI. Elle exécute ensuite les tests et actualise [le compte rendu](docs/tests.txt). Pour tester seul, utiliser `python -m unittest discover -s tests -v`.

Le [SQL](tunnel.sql) agrège les couples fiche-session avant les regroupements. Le [dictionnaire](docs/dictionnaire.md) précise les grains, l'origine de la géographie et les hypothèses. Le [projet Power BI](powerbi/Parcours.pbip) comprend trois pages, le modèle tabulaire, les requêtes M et les mesures DAX. Le [guide Power BI](docs/powerbi.md) précise les contrôles réalisés. Le rendu HTML lit les agrégats SQL. Le projet a été ouvert et actualisé dans Power BI Desktop. À la première ouverture, choisir **Accueil → Actualiser** pour charger les données embarquées. Le contrôle retrouve 835 couples engagés, 5,1 % de contacts, 179 formulaires validés et trois clics écartés. Le détail SQL compte 16 392 vues.

Étude personnelle pour un poste d'analyse de données locales. Aucun trafic ou contact réel.
