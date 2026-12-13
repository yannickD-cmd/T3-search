import re
from veille.catalogue import public_detail as detail, town_slug
from veille.extract import CONFIG, text

NAME = "Arthurimmo.com"
PATTERN = r'^/(?:annonces/location|immobilier/location/[^/]+/bien-appartement/[^/]*\d{6,})'
ZONES = {f'https://www.arthurimmo.com/immobilier/location/immo-{town_slug(town)}-94/bien-appartement': town
         for town in CONFIG['towns'].values()}
SEARCHES = tuple(ZONES)


def is_empty(soup):
    return bool(re.search(r'\b0 annonces Date de publication', text(soup.body)))
