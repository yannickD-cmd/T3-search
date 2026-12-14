from veille.catalogue import public_detail as detail

NAME = "OuestFrance-Immo"
BROWSER = True
BROWSER_CHANNEL = 'chrome'
STRIP_QUERY = False
PATTERN = r'^/immobilier/locations?/appartement/.+\d{6,}[^/]*\.htm[l]?/?$'
