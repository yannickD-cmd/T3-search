from veille.catalogue import public_detail as detail

NAME = "Action Logement – intermédiaire et privé"
BROWSER = True
BROWSER_CHANNEL = 'chrome'
STRIP_QUERY = False
PATTERN = r'^/(?:offres?|details?|annonces?|logements?)/[A-Za-z0-9_-]+/?$'
NO_LINKS = ('javascript_requis', 'Formulaire de recherche sans lien public. Éligibilité sur compte Action Logement.')
