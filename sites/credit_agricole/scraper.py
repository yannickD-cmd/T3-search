from veille.extract import text, cents, parse

NAME = "Crédit Agricole Immobilier"
EMPTY = " : 0 appartements disponibles"
PATTERN = "^/biens/location/[^/]+/[^/]+/?$"


def detail(soup, url):
    data = parse(soup, url, location=text(soup.title), price=r'@ par mois charges comprises')
    data['charges'] = cents(r'dont @ de provisions', text(soup.body))
    return data
