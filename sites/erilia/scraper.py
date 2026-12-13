from veille.catalogue import listing, section
from veille.extract import match

NAME = "Erilia"
PATTERN = r'^/louer/(?:logement-|appartement-|maison-|t[1-9]-)[^/]+/?$'


def next_page(anchor, url, number):
    # Drupal commence à zéro.
    return url.endswith('?page=' + str(number))


def detail(soup, url):
    body = section(soup)
    return listing(soup, url, location=match(r'\b(\d{5}) \d+(?:[.,]\d+)? m²', body[:500]),
                   body=body, price=r'@ / mois cc', kind=None)
