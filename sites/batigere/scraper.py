from veille.catalogue import public_detail as detail

NAME = "Batigère"
BROWSER = True
BROWSER_CHANNEL = 'chrome'
STRIP_QUERY = False
PATTERN = r'^/(?:annonces?|offres?|locations?|bien|logements?)/[^/]+(?:/[^/]+)*/?$'
SEARCHES = ('https://offres.batigere.fr/',)
NO_LINKS = ('javascript_requis', 'Portail des offres Batigère sans lien individuel lisible')
