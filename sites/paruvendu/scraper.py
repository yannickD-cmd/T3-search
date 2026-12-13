from veille.extract import text, match, cents, parse

NAME = "ParuVendu"
PATTERN = r"^/immobilier/location/appartement/\d+\w+$"


def detail(soup, url):
    data = parse(soup, url, location=text(soup.h1), price=r'@\s*(?:CC|charges comprises)')
    body = text(soup.body)
    shared = match(r'ParuVendu (\d+_\d+_\d+)\b', body)
    if shared and 'CENTURY 21' in body.upper():
        data['shared_ref'] = 'century21:' + shared
    data['charges'] = cents(r'dont charges mensuelles : @', body)
    data['deposit'] = cents(r'Dépôt garantie : @', body)
    return data
