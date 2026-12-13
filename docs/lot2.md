# Deuxième lot · 13 décembre 2026

Commande locale dans un répertoire de sortie neuf

```sh
python run.py --sites pap le_site_immo paruvendu entreparticuliers oralia guy_hoquet century_21_aars_immo iad at_home_immo lodgis morningcroissant --pages 2 --limit 3 --sqlite --replay --out out/lot2
```

Le test a lu 37 fiches sur dix sites. Deux pistes sont sorties de ce lot et zéro à la relecture. Le T3 à Orly apparaît aussi sur Bien’ici avec la même référence Century 21. Le second lien complète la fiche. Le T3 de Rungis reste à vérifier.

| Dossier | Source | Recherche et limites constatées |
|---|---|---|
| pap | PAP | Location appartement, trois recherches. Le chemin suivant de Chevilly-Larue est exclu par robots.txt. Le séparateur de milliers est un point. |
| le_site_immo | Le Site Immo | Deux recherches locales, 25 liens chacune. Vérifier la commune des voisins. |
| paruvendu | ParuVendu | 46 liens sur deux pages. Prix CC et référence de diffusion quand publiée. |
| entreparticuliers | Entreparticuliers | 28 liens sur deux pages. Prix mensuel sans détail des charges conservé comme montant publié. |
| oralia | Oralia | Un appartement repéré parmi des locations incluant aussi des parkings. |
| guy_hoquet | Guy Hoquet | Six liens. La ville de l’agence peut être différente de la commune du bien. |
| century_21_aars_immo | Century 21 AARS Immo | Neuf liens. La référence numérique précède le loyer. |
| iad | iad | Quatre liens dont des villes voisines. |
| at_home_immo | At Home Immo | Cinq liens, trois fiches explicitement indisponibles. L’extraction d’une offre active reste à valider. |
| lodgis | Lodgis | 30 liens. Durée de location à vérifier. Le nombre de chambres ne confirme pas le nombre de pièces. |
| morningcroissant | MorningCroissant | 48 liens sur deux pages. Vérifier la durée et les frais annexes. |

Les recherches sont en HTTP. Les liens de pagination détectés sont suivis sans construire de recherche privée. Les conditions consultées de FNAIM, Oqoro et Bienvéo contiennent des restrictions sur l’extraction ou les robots. Aucun adaptateur actif pour ces sites. Les portails sociaux dont la recherche exige un compte ou un formulaire restent à étudier. Une simple réponse HTTP ne suffit pas à valider une source.
