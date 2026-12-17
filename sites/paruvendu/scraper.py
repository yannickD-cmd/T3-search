from veille.extract import text, match, cents, parse

NAME = "ParuVendu"
PATTERN = r"^/immobilier/location/appartement/\d+\w+$"


def detail(soup, url):
    data = parse(soup, url, location=text(soup.h1), price=r'@\s*(?:CC|charges comprises)')
    body = text(soup.body)
    shared = match(r'ParuVendu (\d+_\d+_\d+)\b', body)
    if shared and 'CENTURY 21' in body.upper():
        data['shared_ref'] = 'century21:' + shared
    adj = match(r'ParuVendu (\d+)_5128\b', body)
    mandate = match(r'Numéro de mandat\s*:\s*(\d+)\b', body)
    if adj and mandate and 'ADJ GESTION' in body.upper():
        data['shared_ref'] = f'ladresse:adj:{adj}:{mandate}'
    data['charges'] = cents(r'dont charges(?: mensuelles|/mois)\s*:\s*@', body)
    data['deposit'] = cents(r'Dépôt garantie : @', body)
    return data
