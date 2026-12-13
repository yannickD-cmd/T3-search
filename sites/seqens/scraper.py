from veille.catalogue import public_detail as detail

NAME = "Seqens"
PATTERN = r'^/(?:annonces?|locations?|biens?|offres?)/[^/]+(?:/[^/]+)*/?$'
SEARCHES = ('https://www.seqens.fr/louer/je-souhaite-louer-un-logement-social/',)
NO_LINKS = ('erreur', 'Page de demande de logement social sans fiche individuelle')
