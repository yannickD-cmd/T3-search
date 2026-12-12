from veille.extract import text, match, parse

NAME = "Orpi"
EMPTY = " 0 Découvrez tous nos appartements à louer"
PATTERN = "^/annonce-location-appartement-[^/]+/?$"


def detail(soup, url):
    return parse(soup, url, location=text(soup.title), price=r'@ par mois charges comprises',
                 ref=match(r'Réf. Orpi : ([\w-]+)', text(soup.body)))
