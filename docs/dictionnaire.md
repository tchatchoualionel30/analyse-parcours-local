# Sources et décisions de mesure

Les noms, codes INSEE et centres en longitude et latitude des 12 communes proviennent de [l’API Géo du département 92](https://geo.api.gouv.fr/departements/92/communes?fields=nom,code,centre&format=json). L'extrait est conservé dans `data/communes.json` pour la reproductibilité. La carte place ces points sur une grille locale simplifiée sans frontières administratives. La [fiche publique](https://www.data.gouv.fr/dataservices/api-decoupage-administratif-api-geo) décrit le service.

Le reste est simulé en Python avec la graine 42, du lundi 7 septembre au dimanche 1er novembre 2026 en heure locale. Les taux du cas de Sèvres sont construits pour tester la chaîne de calcul. Ils ne décrivent aucune entreprise.

| Fichier | Grain et sens des colonnes |
|---|---|
| listings.csv | Une fiche par listing_id. Commune et code_insee situent l'activité. Le secteur, la formule et la complétude en pourcentage sont fictifs. |
| events.csv | Un événement par ligne, horodatage ISO ts. La paire session_id et listing_id porte un appareil et une acquisition stables. Une impression peut ne produire aucune vue. Appel, site et devis sont des clics. |
| crm_leads.csv | Un formulaire par lead_id, type devis, fiche et ts de réception. valide vaut 1 pour un formulaire accepté. Le CRM n'identifie aucun appareil ni canal. |
| tunnel.csv | Une fiche, une semaine du lundi, un appareil et une acquisition. Impressions brutes, couples ayant consulté, couples ayant cliqué strictement après la première vue. |
| formulaires.csv | Une fiche par semaine de réception, reçus et valides. |
| mart.csv | Une fiche par semaine du premier événement de session. Les agrégats CRM sont joints après regroupement du web à ce grain. |
| cohortes.csv | Commune, secteur et appareil. Taux de contact calculé sur les sommes. |
| rejets.csv | Événements cliqués sans vue préalable avec motif et semaine. |
| semaines.csv | Huit lundis de départ pour le modèle. |

Une même session peut compter pour deux fiches. Les intervalles de Wilson à 95 % sont indicatifs si les observations sont corrélées. En dessous de 50 vues, l'interface masque le taux ou la comparaison. L'onglet Test produit précise l'hypothèse A/B, la durée et les conditions de décision.
