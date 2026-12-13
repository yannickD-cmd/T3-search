from veille.catalogue import listing, town_of
from veille.extract import text, cents
from veille.http import Incident

NAME = "Manda"
SEARCHES = ('https://www.manda.fr/location-immobiliere',)
PATTERN = r'^/(?:flats|location-immobiliere)/location-[^/]+/?$'
BROWSER = True


def detail(soup, url):
    h = text(soup.h1)
    body = text(soup.body)
    if not h:
        raise ValueError('titre Manda absent')
    pos = body.index(h)
    body = body[max(0, pos-140):pos+2300]
    if 'déjà loué' in body[:260].lower():
        raise Incident('indisponible', 'Déjà loué sur Manda')
    data = listing(soup, url, location=town_of(h), body=body, price=r'@/mois Dont [\d ,\.]+ € de charges')
    data['charges'] = cents(r'Dont @ de charges', body)
    data['published'] = cents(r'@/mois', body)
    if 'chambre dans' in h.lower() or 'coliving' in h.lower():
        data['excluded'] = 'Chambre ou coliving'
    return data
