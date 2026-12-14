from veille.catalogue import public_detail as detail

NAME = "SeLoger"
BROWSER = True
BROWSER_CHANNEL = 'chrome'
STRIP_QUERY = False
PATTERN = r'^/(?:annonces?/locations?/[^?]+/(?:[A-Za-z0-9-]{8,}|\d+\.htm)|annonces/locations/appartement/.+/\d+\.htm)/?$'
