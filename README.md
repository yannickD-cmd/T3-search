# Veille T3 · Val-de-Marne

**59 sources sélectionnables** dans [GitHub Actions](.github/workflows/veille.yml). La collecte quotidienne est programmée à **7 h, heure de Paris**. Les essais locaux des 13 et 14 décembre 2026 ont lu des fiches sur **29 sites**. Trois autres ont affiché un résultat vide explicite. Pour les 27 restants, la disponibilité reste inconnue. Le [bilan de recette](docs/recette.md) et le [détail des contrôles](docs/couverture.csv) conservent les 82 entrées du registre, les recherches complémentaires et les incidents. Aucune candidature ni notification externe automatique.

## [Consulter les annonces sur Mon T3](https://mon-t3-94.vercel.app)

La veille retient les T3 de **45 m² minimum**, jusqu’à **1 300 € charges comprises**, suppléments mensuels obligatoires inclus. Les logements de surface inconnue restent visibles avec la mention « Surface à vérifier ». Le menu affiche les huit communes et le nombre de logements retenus dans chacune. Un zéro concerne seulement les fiches consultées. Les seuils sont définis par `min_area_m2` et `budget` dans `config.json` et affichés dans `frontend/index.html`.

Les fiches publiques présentent les logements repérés, y compris les pistes à vérifier. Cliquez sur la photo pour parcourir la galerie et sur **Conditions & pièces** pour consulter les informations du bailleur et ouvrir les annonces d’origine. Les indications générales proviennent des guides [in’li](https://www.inli.fr/___aide-conseils) et [DossierFacile](https://aide.dossierfacile.logement.gouv.fr/fr/article/liste-des-documents-a-fournir-scnv25/). Les favoris et les cases de **Mon dossier** restent dans le navigateur. Aucun justificatif n’est envoyé.

La [migration du flux](supabase/migrations/20261213205805_t3_listing_feed.sql) s’applique après les deux migrations de la veille. À chaque collecte PostgreSQL validée, elle actualise une ligne publique dans `public.t3_listing_feed`. Seuls les champs sélectionnés y figurent. Le rôle anonyme peut la lire. L’historique reste dans le schéma privé. Les photos proviennent des sites d’origine et peuvent expirer. La date de dernière observation figure sur chaque fiche.

Vercel héberge uniquement `frontend/`. La fonction `/api/listings` utilise la variable de production `SUPABASE_PUBLISHABLE_KEY` du projet Supabase indiqué dans `frontend/api/listings.js`. Ne pas configurer de clé de service ou de mot de passe PostgreSQL sur Vercel. Le cache partagé dure une minute et peut servir une ancienne version pendant deux minutes supplémentaires. Les nouvelles collectes ne nécessitent aucun déploiement.

Pour tester l’interface hors ligne après installation de Chromium, lancer `python -m tests.frontend_smoke`. Pour publier une nouvelle version du code depuis la racine du dépôt avec le compte Vercel autorisé, lancer `npx vercel link --cwd frontend --project mon-t3-94 --scope yannick-fe33` une fois, puis `npx vercel deploy --cwd frontend --prod --scope yannick-fe33`. Le déploiement du code reste manuel.

Le bouton **Voir les 59 sources** ouvre les recherches par site et les motifs des éventuels blocages. Ce bilan daté est généré à partir des rapports locaux. Pour le mettre à jour à partir d’un passage complet, lancer `python -m veille.coverage out/veille/rapport.json`, vérifier les deux fichiers générés, puis redéployer le frontend. On peut aussi passer plusieurs rapports de lots en arguments. Le script garde le dernier contrôle de chaque entrée et refuse un inventaire incomplet.

## Installation

Python 3.13 dans un environnement virtuel. À la racine du dépôt sous Windows PowerShell, exécuter les commandes suivantes.

```powershell
python -m venv .venv
.venv/Scripts/Activate.ps1
python -m pip install -r requirements.txt
python -m playwright install chromium --only-shell
```

Sous Linux, utiliser `python3 -m venv .venv`, puis `source .venv/bin/activate`. Pour Chromium sur le runner, ajouter `--with-deps` à la commande d'installation. Le mode `--http-only` permet un essai sans navigateur. Bien’ici signale alors le besoin de JavaScript si aucun lien n’est visible.

## Commandes

| Usage | Commande |
|---|---|
| Tests hors ligne | `python -m unittest -v` |
| Extraction JavaScript hors ligne | `python -m tests.chromium_smoke` |
| Comparaison en ligne avec Google Chrome stable installé | `python -m tests.compare_chrome` |
| Deux bailleurs, une page chacun, relecture identique | `python run.py --sites inli cdc_habitat --main-only --pages 1 --limit 3 --sqlite --replay --out out/pilote` |
| Un site et ses recherches locales | `python run.py --sites orpi --sqlite --out out/orpi` |
| Recette réelle en mode automatique | `python run.py --sites inli bienici orpi cdc_habitat --pages 3 --limit 12 --sqlite --replay --out out/chromium-pilot` |
| Tout lire avec Chromium sur un seul site | `python run.py --sites inli --chromium-only --pages 3 --limit 12 --sqlite --out out/navigateur` |
| Veille de tous les adaptateurs intégrés | `python run.py` |
| Audit des recherches d’un lot | `python audit.py --sites bienici orpi seloger` |
| Audit d’accès du registre | `python audit.py` |

Le pilote initial `python collecte.py --test` reste disponible. Lancer dans un répertoire vierge avec le chemin vers le script si nécessaire. Il écrit `t3.sqlite` et `nouveaux.json` et renvoie 2 si une source n’est pas exploitable. Il teste uniquement des liens.

`run.py` écrit `rapport.md` et `rapport.json` dans `out/veille/` par défaut. Sans `DATABASE_URL`, l’historique se trouve dans `history.sqlite` du même dossier. Un dossier de recette différent garde une base distincte. Un second passage ne signale que les changements, même si le premier rapport a été remplacé. Pour conserver un premier rapport, archiver ses deux fichiers avant une autre collecte. La relecture intégrée réutilise les objets en mémoire et conserve le premier rapport.

## Vérifier la couverture

Le [comparatif Chrome et Chromium](.github/workflows/comparaison-chrome.yml) peut être relancé dans GitHub Actions. Il utilise Google Chrome stable du serveur, puis Chromium, avec une session vierge par site et par navigateur. La comparaison porte sur la première page et au plus deux fiches par navigateur sur six sources publiques. En cas de refus, le test s’arrête pour le site. Les totaux ne comptent que les recherches lisibles des deux côtés. Les fiches sont rapprochées par URL et les écarts de prix, de pièces, de chambres, de surface et de code postal sont détaillés dans le JSON. Les résultats se trouvent dans `out/comparaison/` ou dans l’artefact GitHub pendant sept jours. Cette vérification se déroule sans accès à Supabase.

Dans **Actions → Veille T3 → Run workflow**, choisir les sites, le mode et les plafonds pour un passage ponctuel. La collecte quotidienne utilise le mode `auto` pour tous les sites, avec cinq pages et quarante fiches maximum par recherche. Chromium est installé sur le serveur pour les modes `auto` et `chromium`. Le PC personnel peut rester éteint.

- **auto** ouvre directement dans Chromium les recherches et fiches des adaptateurs marqués `BROWSER`, dont Bien’ici et les 15 sites contrôlés le 14 décembre. Le navigateur commence par consulter les règles d’accès et garde une session isolée par site pendant le passage. Il s’arrête en cas de refus. Les autres adaptateurs combinent les liens HTTP et Chromium et relisent les fiches incomplètes dans le navigateur. Trois défilements permettent de relever des liens chargés après l’ouverture. Les écarts de valeurs sont signalés dans le rapport.
- **chromium** rend toutes les pages et fiches du lot dans le navigateur. Ce mode est plus lent. Choisir un site ou un petit lot pour une vérification ciblée.
- **http** utilise uniquement le HTML initial. Ce mode peut omettre des annonces chargées en JavaScript.

Le rapport indique les recherches partielles, les liens repérés et le nombre de fiches lues. Dans `rapport.json`, voir `mode`, `attempted`, `browser_pages`, `browser_details`, `more` et `incidents`. Si un plafond est atteint, augmenter les paramètres pour la recherche concernée. À base identique, la veille traite en priorité les URL absentes des 30 derniers passages, puis les moins récemment tentées. Les fiches communes à plusieurs recherches du même site ne consomment qu’une fois le quota. Cette rotation concerne les liens encore présents sur les pages consultées. Une annonce éphémère, une pagination non détectée ou un site inaccessible peuvent toujours laisser des offres hors du rapport.

## Organisation

- Chaque dossier `sites/<nom>/` associe dans `source.json` le nom, les hôtes autorisés et les lignes du CSV, numérotées à partir de 1. `url_pilote` est prioritaire si renseignée. La liste `SEARCHES` d’un adaptateur peut préciser les pages utiles pour la recherche principale. Les branches et les recherches locales du CSV restent distinctes. Les sites avec une règle `ACCESS` sont signalés sans requête réseau.
- Pour ajouter un adaptateur, créer `scraper.py` dans ce dossier avec `NAME`, `PATTERN`, `detail(soup, url)` et éventuellement `EMPTY` ou `BROWSER`. Voir [Orpi](sites/orpi/scraper.py) et [Bien’ici](sites/bienici/scraper.py). Ajouter son nom aux choix du workflow, un test et une ligne de recette. Les sites sans adaptateur ne produisent aucune alerte.
- Trois sites simultanés maximum, une navigation à la fois par site, intervalle minimal 1,2 s, une reprise HTTP transitoire, arrêt sur contrôle d’accès. Les requêtes consultent robots.txt. Les recherches sont plafonnées à cinq pages et quarante fiches par URL par défaut. Les paramètres `--pages` et `--limit` changent ces plafonds. Sur GitHub Actions, la collecte cesse d’engager de nouvelles lectures après 45 minutes pour laisser le temps de sauvegarder les résultats et le rapport.
- `config.json` définit le budget en centimes, les communes, l’école, les horaires locaux provisoires et la pondération. La grille est partiellement alimentée. Une donnée absente reste à vérifier. Les observations sont des mentions de l’annonce. Aucun trajet routier, examen visuel, contrôle externe de quartier ou rapprochement avec un dossier privé n’est encore automatisé.
- `veille/history.py` conserve publications, versions, passages et événements. Référence partagée identifiable ou adresse, étage, surface, pièces et photo concordants permettent un rapprochement. Les cas moins sûrs restent séparés. Une disparition de la recherche ne désactive aucune fiche. Un retrait explicite ou HTTP 410 désactive uniquement la publication concernée, si elle est revisitée.

## Supabase et GitHub Actions

Les migrations [veille_t3](supabase/migrations/20261212230714_veille_t3.sql) et [t3_collector](supabase/migrations/20261213114519_t3_collector.sql) ont été appliquées au projet désigné. Pour une base Supabase vierge, les exécuter dans l’ordre dans une transaction avec le SQL Editor ou les migrations Supabase. Le schéma privé utilise RLS sans accès client. Le rôle dédié peut lire et insérer, actualiser les fiches et acquitter le rapport. Il ne peut pas supprimer l’historique. Sur une nouvelle installation, activer sa connexion et définir son mot de passe séparément, hors migration. Les tables SQLite se créent automatiquement.

Le secret [Actions](https://github.com/yannickD-cmd/T3-search/settings/secrets/actions) `DATABASE_URL` contient l’URI PostgreSQL du **Session pooler**, avec le rôle `t3_collector` et le mot de passe encodé pour une URL. En cas de rotation, mettre à jour le rôle et le secret ensemble. Voir le [guide des connexions](https://supabase.com/docs/guides/database/connecting-to-postgres). La vérification TLS du pooler utilise le [certificat public Supabase](https://supabase-downloads.s3-ap-southeast-1.amazonaws.com/prod/ssl/prod-ca-2021.crt) du dépôt. Ne jamais mettre le mot de passe dans le code, les entrées manuelles ou les logs.

1. Lancer **Actions → Veille T3 → Run workflow** deux fois avec les mêmes paramètres. Vérifier la mention Supabase, les nombres de fiches et les événements. Sans secret, le test manuel utilise une base SQLite éphémère. Le workflow Tests vérifie aussi la migration et deux connexions à PostgreSQL 17 jetable.
2. Le résumé affiche le rapport et les artefacts conservent les deux sorties sept jours. **Sur un dépôt public, considérer le résumé et les artefacts comme publics**. Ne jamais y intégrer les données du dossier. Les annonces sont issues des fiches publiques.
3. En cas d’échec avant publication, relancer avec la même base. Les événements sans date de publication sont repris. En cas d’échec après transfert mais avant acquittement, le rapport peut réapparaître. La colonne `notified` reste vide. Un échec total retourne 2 et les diagnostics disponibles sont conservés.
4. Le bloc `schedule` de [veille.yml](.github/workflows/veille.yml) fixe la cible à 07 h Europe/Paris, soit 06 h UTC en hiver et 05 h UTC en été. GitHub peut retarder le démarrage. Les lancements sont sérialisés. Un passage planifié échoue sans secret. Voir la [syntaxe de planification GitHub](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#onschedule).
