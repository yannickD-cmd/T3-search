from veille.catalogue import public_detail as detail

NAME = "Logic-Immo"
BROWSER = True
BROWSER_CHANNEL = 'chrome'
STRIP_QUERY = False
PATTERN = r'^/(?:annonces?/(?:locations?|immobilier)/.+/[\w-]{8,}|detail-location-[^/]+\.htm)/?$'
