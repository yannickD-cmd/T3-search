# Recette de la veille T3 · Europe/Paris

## Google Chrome sur les 15 sites sélectionnés le 14 décembre 2026

La veille quotidienne choisit désormais Google Chrome stable pour les 15 sites du tableau ci-dessous dès la lecture de leurs règles d’accès. Les 44 autres gardent leur configuration. Les recherches, les éventuelles pages suivantes et les fiches d’un site utilisent la même session. Aucun autre navigateur ne prend le relais après un refus.

Le contrôle local a démarré Google Chrome 158.0.8127.109 pour chacun des 15 sites. Sept arrêts ont eu lieu avant la recherche, sept recherches ont renvoyé un refus HTTP 403 et une a affiché une vérification anti-robot. Le tableau des blocages observés avec Chromium reste valable pour ce contrôle Chrome. Le code de sortie 2 du lot isolé indique qu’aucune fiche ni recherche vide confirmée n’a pu être exploitée.

Sur [GitHub Actions](https://github.com/yannickD-cmd/T3-search/actions/runs/49377966649), Google Chrome 158.0.8127.88 a démarré pour les 15 sites. Sept lectures se sont arrêtées avant la recherche. Sur les huit recherches tentées, une page a pu être affichée sans livrer de lien. Au total, 14 sites ont été classés en accès bloqué et aucune fiche n’a été lue sur les 15. Le bilan public ne permet pas d’identifier la page affichée. La disponibilité des logements reste inconnue sur ces sites. Les six fiches lues proviennent des trois sites témoins.

La commande de vérification locale utilise une base SQLite distincte. Le [workflow dédié](../.github/workflows/controle-chromium.yml) vérifie aussi la version du navigateur lancé et ajoute trois sites témoins dans leur mode habituel.

```sh
python run.py --sites leboncoin seloger logic_immo figaro_immobilier a_vendre_a_louer meilleurs_agents ouestfrance_immo gens_de_confiance imodirect petra_immobilier valma_immobilier action_logement_intermediaire_et_prive batigere vilogia acces_logement --pages 2 --limit 6 --sqlite --replay --out out/chrome-officiel15
```

## Comparaison Google Chrome stable et Chromium du 14 décembre 2026

Le [test GitHub Actions](https://github.com/yannickD-cmd/T3-search/actions/runs/49376435665) a ouvert les mêmes recherches publiques sur Bien’ici, in’li, CDC Habitat, Orpi, Citya et Sergic. Sur la première page, chaque navigateur a trouvé **154 liens**, dont **153 en commun**. Chaque navigateur a donc relevé un lien absent du passage de l’autre. Les consultations sont successives et le contenu peut changer entre deux passages.

Les deux navigateurs ont lu les **12 mêmes fiches** (deux par site). Aucun écart sur les champs comparés. Une information manquante des deux côtés reste inconnue. Ce contrôle n’évalue ni la disponibilité des logements ni l’accès aux 15 portails ayant déjà refusé la collecte. Les six sites de ce comparatif conservent leur mode habituel. Relance possible via le [workflow de comparaison](../.github/workflows/comparaison-chrome.yml) ou `python -m tests.compare_chrome` avec Google Chrome stable et le Chromium de Playwright installés.

## Contrôle Chromium du 14 décembre 2026

Lors de ce premier essai, la veille ouvrait les 15 sites directement dans Chromium. Les règles d’accès étaient consultées en premier.

| Étape du blocage local | Sites |
|---|---|
| Lecture de robots.txt, avant toute recherche | Logic-Immo, Figaro Immobilier, Petra Immobilier, Valma Immobilier, Action Logement, Batigère, Accès Logement |
| Recherche refusée | Leboncoin, SeLoger, À Vendre À Louer, Meilleurs Agents, Gens de Confiance, Imodirect, Vilogia |
| Page de vérification à la place des résultats | OuestFrance-Immo |

OuestFrance-Immo a renvoyé une page intitulée « Challenge Validation » sans lien. La réponse enregistrée a été reclassée après vérification du titre. Le collecteur reconnaît désormais cette page. La colonne `essais_recherche_navigateur` du [bilan](couverture.csv) indique les tentatives de navigation. Un zéro signale une recherche non ouverte et une cellule vide un ancien contrôle sans compteur. En cas de blocage, les autres recherches du même site sont suspendues pour le passage en cours.

Sur ces 15 sites, aucune fiche n’a été lue. Le nombre d’offres disponibles reste inconnu. Le [contrôle GitHub Actions](https://github.com/yannickD-cmd/T3-search/actions/runs/49373051700) a également constaté 15 blocages et a lu quatre fiches témoins. Ce contrôle utilisait SQLite sans secret et lisait au plus deux fiches par recherche principale.

En local, les trois témoins in’li, Bien’ici et CDC Habitat ont fourni neuf fiches au total et zéro nouvel événement à la relecture. Le passage limité aux 15 sites retourne un code d’échec quand aucune source n’est exploitable. Les commandes suivantes produisent des rapports séparés.

```sh
python run.py --chromium-only --sites leboncoin seloger logic_immo figaro_immobilier a_vendre_a_louer meilleurs_agents ouestfrance_immo gens_de_confiance imodirect petra_immobilier valma_immobilier action_logement_intermediaire_et_prive batigere vilogia acces_logement --pages 2 --limit 6 --sqlite --replay --out out/chromium15
python run.py --sites inli bienici cdc_habitat --chromium-only --main-only --pages 1 --limit 3 --sqlite --replay --out out/temoins14
```

Le workflow de veille est programmé à 7 h, heure de Paris, à compter du 15 décembre 2026. Les rapports du contrôle Chromium et les anciennes recettes ne modifient pas les annonces de production.

## Recette locale du 13 décembre 2026

## Extension aux 37 sources restantes

Les **59 sites** ont un dossier et une entrée dans le menu du workflow. Chaque ligne du [bilan par recherche](couverture.csv) indique l’URL d’origine, la page ciblée, le mode demandé, la date du contrôle, le nombre de pages, de liens et de lectures, les limites et les incidents. Le champ `limite` vaut 1 quand il reste des pages ou des fiches à traiter. Un blocage peut interrompre le test avant le démarrage de Chromium. Le [premier audit HTTP](audit.csv) est conservé pour comparaison.

| Résultat des essais | Sur les 37 ajouts | Sur les 59 sites |
|---|---:|---:|
| Au moins une fiche lue | 10 | 29 |
| Recherche explicitement vide | 2 | 3 |
| Accès HTTP ou règles robots bloquant la collecte | 15 | 15 |
| Conditions du site imposant un contrôle manuel | 3 | 3 |
| Compte ou authentification requis | 2 | 2 |
| Recherche en erreur ou sans lien exploitable | 5 | 6 |
| Fiche déjà louée | 0 | 1 |

Les deux premiers lots ont produit 31 lectures de fiches, recouvrements compris, sans piste retenue ni doublon à la relecture. Les dix sources concernées sont Immobilier.notaires.fr, LocService, Sergic, Manda, Century 21 L’Immobilière RN 20, Nestenn, Studapart, Erilia, Polylogis Immo et LogiRep. La recherche T3 chez Polylogis Immo et LogiRep utilise deux tris du même catalogue national. La référence commune permet de regrouper les publications. Une fiche lue peut concerner un autre département ou dépasser 1 300 €.

Arthurimmo.com a affiché zéro annonce dans chacune des huit villes et Montoit Immobilier a indiqué une liste vide à Thiais. Ces constats portent uniquement sur les pages consultées. Les contrôles de Leboncoin et SeLoger ont rencontré des restrictions. AL’in et LOC’annonces requièrent un accès personnel. L’extraction automatique est désactivée pour [FNAIM](https://www.fnaim.fr/4-mentions-legales.htm), [Oqoro](https://www.oqoro.com/pages/cgu) et [Bienvéo](https://www.bienveo.fr/article/cgu). Les liens publics restent accessibles dans Mon T3.

Les cinq autres contrôles incomplets concernent Superimmo (HTTP 503), Immobilière 3F (formulaire en erreur), Seqens et ICF Habitat (pages de demande sans fiches), et Valophis / Expansiel (redirection hors site). Les règles de lecture des portails bloqués ou vides restent à valider sur une fiche réelle. Une source en erreur ne permet pas de conclure à l’absence d’offres.

### Vérification des pistes

Polylogis Immo et LogiRep ont répondu HTTP 410 pendant l’essai élargi. Le contrôle suivant a lu quatre fiches sur chacun. Chez Erilia, les quatre premières pages ont permis de lire des annonces, puis la page suivante n’a pas donné de lien exploitable. Les fiches déjà lues sont conservées.

L’essai élargi a produit 196 lectures et les 17 recherches LocService et Nestenn ont produit 271 lectures, en comptant les recouvrements et les réutilisations du cache. Les deux essais ont dégagé huit pistes distinctes. Sur les huit fiches ouvertes dans Chromium, **cinq indiquaient déjà « Loué » ou « Occupé »**, dont les deux de Thiais. L’adaptateur détecte désormais ces mentions. L’offre de Rungis est aussi sur Le Site Immo, dont le lien de candidature reprend la référence LocService 2514602. Les deux liens sont regroupés.

Deux pistes supplémentaires ont été publiées dans Supabase après vérification, portant le total à **18 logements distincts**. [Villejuif](https://www.locservice.fr/val-de-marne-94/location-appartement-villejuif/p-cf-115929993592) affiche 66 m² et 1 199,72 € CC dans la description, avec un montant arrondi à 1 199 € dans l’en-tête et aucune photo exploitable. [Orly](https://www.locservice.fr/val-de-marne-94/location-appartement-orly/p-cf-116189853657) affiche 67 m² pour 1 209 € CC, avec 989 € de base, 100 € de stationnement et 120 € de charges. Les deux fiches mentionnent deux chambres. Les trajets, les disponibilités réelles et l’admissibilité restent à confirmer. Ce contrôle ciblé a utilisé le stockage durable sans relancer toute la collecte de production.

Pour rejouer les contrôles avec Chromium et des bases SQLite indépendantes, exécuter les commandes suivantes. Le premier échantillon précédait l’ajout des recherches communales chez LocService et Nestenn et la correction de la rubrique de location de Seqens. Les volumes peuvent varier.

```sh
python run.py --sites immobilier_notaires_fr locservice gens_de_confiance sergic imodirect manda century_21_limmobiliere_rn_20 nestenn arthurimmo_com montoit_immobilier studapart erilia --pages 2 --limit 3 --sqlite --replay --out out/lot37a
python run.py --sites leboncoin seloger logic_immo figaro_immobilier a_vendre_a_louer superimmo meilleurs_agents ouestfrance_immo fnaim oqoro petra_immobilier valma_immobilier action_logement_intermediaire_et_prive immobiliere_3f seqens valophis_expansiel icf_habitat batigere vilogia bienveo acces_logement alin locannonces polylogis_immo logirep --pages 2 --limit 3 --sqlite --replay --out out/lot37b
python run.py --sites locservice nestenn --pages 2 --limit 6 --sqlite --replay --out out/villes37
python run.py --sites locservice sergic manda century_21_limmobiliere_rn_20 nestenn studapart erilia polylogis_immo logirep --pages 5 --limit 40 --sqlite --replay --out out/lot37large
python run.py --sites locservice polylogis_immo logirep --pages 2 --limit 6 --sqlite --replay --out out/confirme37
```

Le dernier passage sur LocService, Polylogis Immo et LogiRep a donné 219 lectures pour 56 publications distinctes, les trois pistes LocService vérifiées et zéro nouvel événement à la relecture. Le bilan de 107 recherches reprend le contrôle le plus récent de chaque entrée du registre. Les chiffres ci-dessous décrivent les étapes antérieures du pilote. Les passages GitHub avec Supabase en fin de page portaient sur les 22 premiers sites.

## Contrôle du mode automatique Chromium

```sh
python run.py --sites inli bienici orpi cdc_habitat --pages 3 --limit 12 --sqlite --replay --out out/chromium-pilot
```

Le navigateur a rendu 18 pages de recherche. Les 67 lectures de fiches, recherches locales comprises, donnent 63 publications distinctes, 12 pistes et zéro nouvel événement à la relecture. Le passage était volontairement limité. Les résultats incluent les recherches de proximité dont les logements peuvent se situer en dehors des huit villes.

| Site | Pages rendues | Liens distincts | Fiches lues avec recouvrements |
|---|---:|---:|---:|
| Bien’ici | 4 | 78 | 17 |
| in’li | 4 | 70 | 13 |
| CDC Habitat | 5 | 49 | 24 |
| Orpi | 5 | 45 | 13 |

Le premier passage interrompait la pagination de Thiais après 16 liens. CDC Habitat revenait à la même adresse avec des résultats différents. La correction distingue les URL demandées des URL finales et contrôle les nouveaux liens. La commande `python run.py --sites cdc_habitat --pages 5 --limit 6 --sqlite --replay --out out/cdc-pages` a ensuite trouvé 56 liens sur quatre pages à Thiais et 43 liens sur trois pages pour le département. Les deux recherches ont produit 18 lectures avec recouvrements et zéro piste dans cet échantillon. La recherche locale inclut les communes voisines.

Le test hors ligne `python -m tests.chromium_smoke` sert deux pages à Chromium sans accès réseau. Un script ajoute le lien puis une autre page affiche le loyer de 1 300 € et la surface de 52 m² après chargement. Le contrôle vérifie que le collecteur retrouve les deux informations. Les tests unitaires couvrent la fusion des liens, la rotation des URL, le mode Chromium seul, les erreurs, les blocages et le délai maximal.

## Contrôle complémentaire du 13 décembre au soir

Le plafond est passé à 1 300 € CC et la surface minimale à 45 m². Le premier échantillon de trois fiches par recherche laissait de côté des T3, y compris chez in’li. Les commandes suivantes permettent de refaire les deux contrôles avec les critères actuels.

```sh
python run.py --sites inli cdc_habitat bienici orpi le_site_immo paruvendu credit_agricole --pages 2 --limit 10 --sqlite --replay --out out/communes45
python run.py --sites inli lodgis --pages 3 --limit 12 --sqlite --replay --out out/communes1300
```

Le premier passage a lu 99 fiches, le second 20, avec recouvrement. Les deux relectures ont produit zéro nouvel événement. Un contrôle dans Chrome a relevé 70 liens sur les trois pages départementales in’li. Neuf T3 ont été retenus sur ce site, six à Fresnes et trois à L’Haÿ-les-Roses. In’li indiquait un T4 à Villejuif. Les deux pistes à Villejuif proviennent de Lodgis et du Site Immo. La première a une durée limitée et la seconde date de 2024.

Après rapprochement des offres et mise à jour des fiches candidates dans Supabase, le site affichait 16 logements sur cinq communes. Une référence Century 21 à Orly présentait trois surfaces différentes. Elle conserve ses trois liens et un avertissement. Les données de ce contrôle ponctuel ne garantissent pas la disponibilité. Les résultats des passages précédents ci-dessous conservent leurs seuils historiques.

## Pilote initial

Le kit historique du 11 décembre reste inchangé dans `collecte.py`, `pilote.json`, `sources-t3-59.csv` et `test.txt`. Dans un répertoire propre, la commande `python collecte.py --test` a extrait **145 liens**, puis zéro nouveau lien à la relecture. Bien’ici a renvoyé zéro lien HTTP, ce qui déclenche le diagnostic attendu. Chromium isolé a affiché 28 liens distincts sur la première page.

## Validation des deux lots

Après le [deuxième lot](lot2.md), la commande `python run.py --pages 2 --limit 3 --sqlite --replay --out out/validation` a lu 80 fiches en comptant les recouvrements. Les 76 publications correspondent à 75 groupes de logements. L’offre à Orly conserve ses deux liens. Six pistes, zéro offre confirmée, zéro nouvelle entrée à la relecture. Le rapport reste local.

Sur 22 adaptateurs, 19 ont lu des fiches, Square Habitat annonce explicitement une recherche vide, At Home Immo affiche des biens déjà loués et l’Adresse n’a plus retourné de lien exploitable sur ce passage. Le journal CSV conserve cet état à côté du premier audit HTTP. La comparaison avec le premier lot montre pourquoi une panne ou un résultat manquant ne suffit pas à prouver un retrait.

## Premier lot

`python run.py --pages 2 --limit 3 --sqlite --replay --out out/recette`

Le test a lu 46 fiches en comptant les recouvrements, soit **42 publications distinctes, 6 pistes à vérifier et 0 nouvel événement à la relecture**. Aucune offre entièrement confirmée. Les six pistes se répartissent entre Fresnes (4), Orly (1) et Cachan (1). Les deux sens du trajet restent inconnus. Le rapport détaillé de ce test est local dans `out/recette/`. La veille courante écrit dans `out/veille/`.

| Site | Mode | Pages principales lues | Observation |
|---|---|---:|---|
| in’li | HTTP | 2 | 48 liens. Prix CC vérifié avec stationnement. |
| CDC Habitat | HTTP | 2 | 32 liens. La page suivante de la recherche locale de Thiais a renvoyé une page répétée ou générique. |
| Bien’ici | Chromium | 2 | 52 liens. Quartier et chambres visibles sur les exemples. |
| Orpi | HTTP | 2 | 30 liens. La recherche d’Orly indique zéro. |
| Lamy | HTTP | 2 | 15 liens. |
| Century 21 | HTTP | 2 | 40 liens. |
| Crédit Agricole Immobilier | HTTP | 1 | 13 liens. Villejuif indique zéro. |
| Citya | HTTP | 1 | 22 liens. |
| Laforêt | HTTP | 1 | 17 liens. |
| l’Adresse | HTTP | 1 | 40 liens. Résultats voisins hors secteur filtrés. |
| Square Habitat | HTTP | 1 | Deux recherches vides explicites. Aucune fiche validée. |

Le [journal par recherche](audit.csv) inclut les autres sites, les erreurs, les blocages et les liens vers les conditions repérées. Les 59 noms ont été inventoriés. L’audit d’accès HTTP ne valide ni les fiches ni les conditions d’usage de toutes les sources. Les pages sans pagination détectée n’ont pas été déclarées exhaustives. Les CGU de [Bien’ici](https://www.bienici.com/informations-legales), [Orpi](https://www.orpi.com/informations-legales/) et [in’li](https://www.inli.fr/cgu) font partie des documents consultés. Usage personnel uniquement. Revoir les conditions avant extension.

## Vérifications manuelles

- in’li, Fresnes, 57 m². 808 € hors charges, 263 € de provisions et 56 € de stationnement donnent 1 127 € CC. Le calcul ne rajoute pas les 56 € au total publié.
- l’Adresse, Fresnes, 66,49 m². La fiche donne 1 123 € CC, 115 € de charges et deux chambres. Les 1 008 € de dépôt sont exclus.
- CDC Habitat, L’Haÿ-les-Roses, 63 m². Les 1 521,52 € mensuels excluent le logement. Les annonces voisines de l’Essonne sont écartées indépendamment du prix.

Les 20 tests hors ligne vérifient notamment les seuils, la localisation, les deux trajets, les doublons, les modifications de prix, le retrait explicite, les incidents et la reprise de publication. Le [workflow de tests](https://github.com/yannickD-cmd/T3-search/actions/runs/49160545414) a aussi vérifié deux connexions au PostgreSQL 17 de CI avec les permissions du rôle de collecte.

## Deux passages avec Supabase

Même révision `9a839fb`, choix `tous`, trois fiches par recherche et deux pages maximum. Les deux rapports ont été publiés par le workflow. Aucun événement en attente après le second passage.

| Exécution GitHub du 13 décembre | Fiches lues | Sources avec fiches | Versions écrites | Événements publiés |
|---|---:|---:|---:|---:|
| [Premier passage](https://github.com/yannickD-cmd/T3-search/actions/runs/49160548611) | 71 | 18 | 66 | 6 |
| [Deuxième passage](https://github.com/yannickD-cmd/T3-search/actions/runs/49160777350) | 71 | 18 | 3 | 0 |

Après les deux passages, le schéma privé contenait 68 publications pour 67 groupes. L'échantillon a changé entre les deux collectes, distinctes du test de relecture identique. Les six pistes du premier passage correspondent aux six pistes de la validation locale par commune, prix et surface. Orly conserve ses deux liens. Aucun trajet n’a été mesuré.

PAP a renvoyé un HTTP 403 depuis le runner. Les deux requêtes locales suivantes de PAP ont été suspendues. Les neuf lectures PAP locales expliquent l’écart de volume. Square Habitat a indiqué zéro résultat. L’Adresse, At Home Immo et la pagination de CDC Habitat à Thiais ont les limites signalées plus haut. La cadence quotidienne reste désactivée.
