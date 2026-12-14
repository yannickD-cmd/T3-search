from veille.catalogue import public_detail as detail

NAME = "Meilleurs Agents"
BROWSER = True
BROWSER_CHANNEL = 'chrome'
STRIP_QUERY = False
PATTERN = r'^/annonces/location/[^/]+/(?:appartement/)?[\w-]*\d{6,}[^/]*/?$'
