from veille.extract import text, parse

NAME = "Square Habitat"
PATTERN = "^/[^/]+/annonces/biens/location/appartement/[^/]+/[0-9a-f-]{36}/?$"
EMPTY = "Aucune annonce ne correspond à votre recherche"


def detail(soup, url):
    return parse(soup, url, location=text(soup.h1), price=r'@ (?:par mois )?charges comprises')
