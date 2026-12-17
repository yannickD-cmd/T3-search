# Contrôle local des agences du 17 décembre 2026

Essai SQLite indépendant des annonces affichées en production. La collecte a vérifié 25 recherches sur 31 pages en HTTP et Chromium. Le HTML a suffi pour les fiches. Les recherches qui se chevauchent donnent 596 lectures en comptant les réutilisations du cache. Les 227 URL de fiche distinctes repérées ont été lues. Les 13 publications candidates correspondent à 9 logements. La relecture des mêmes données a produit zéro nouvel événement.

| Catalogue | Recherches | URL distinctes lues | Publications candidates |
|---|---:|---:|---:|
| Century 21 national, Eureka, Les Arcades et K.B. Immobilier | 12 | 122 | 6 |
| Century 21 AARS Immo | 2 | 11 | 2 |
| Century 21 L’Immobilière RN 20 | 1 | 3 | 0 |
| l’Adresse | 9 | 67 | 3 |
| Lamy | 1 | 24 | 2 |

Century 21 et l’Adresse couvrent les huit recherches communales et le département. Lamy a fourni trois pages départementales. Les catalogues d’agence sont interrogés toutes communes confondues, avec la recherche Orly d’AARS en complément. La commune retenue provient de la fiche du logement. L’agence AARS à Thiais a fourni des fiches de Villejuif et d’Orly. Les Arcades à Cachan a indiqué un résultat vide. Les suggestions de villes voisines restent fréquentes. Ces résultats ne garantissent pas une couverture exhaustive du marché.

Sur l’Adresse, la [fiche de Thiais](https://www.ladresse.com/annonce/location/appartement/thiais-94320/13780116) est ressortie dans les recherches voisines et départementale alors que la recherche Thiais ne la listait pas pendant ce passage. À Fresnes, le [site national](https://www.century21.fr/trouver_logement/detail/17155958906/) et [Eureka](https://www.century21eureka.com/trouver_logement/detail/17155958906/) ont donné le même identifiant de bien pour 72,62 m² et 1 187 € CC. Les deux liens sont conservés.

La recette utilise la configuration du dépôt à 1 300 € CC et 45 m² minimum. La disponibilité, les conditions de dossier et les trajets restent à vérifier. Les dates de détection mesurent la première observation par le collecteur.

## Reproduire sur une base locale neuve

```sh
python run.py --sqlite --sites century21 century_21_aars_immo century_21_limmobiliere_rn_20 ladresse lamy --pages 5 --limit 100 --replay --out out/agences17-complet
```

Le [registre de contrôle](couverture.csv) contient les recherches testées aux lignes de registre 21 et 30 à 33. Les compteurs par commune sont dans la section Agences suivies de `rapport.md` et dans `agencies` de `rapport.json`. Le reste du registre conserve ses contrôles antérieurs.
