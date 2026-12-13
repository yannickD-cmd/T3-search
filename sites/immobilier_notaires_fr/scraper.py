from veille.catalogue import listing, section, town_of
from veille.extract import cents, match

NAME = "Immobilier.notaires.fr"
SEARCHES = ('https://www.immobilier.notaires.fr/fr/annonces-immobilieres-liste?departement=94&page=1&parPage=12&typeTransaction=LOCATION',)
PATTERN = r'^/fr/annonce-immo/location/appartement/[^/]+/\d+/?$'
BROWSER = True


def detail(soup, url):
    body = section(soup).split('Pour plus de précisions')[0]
    city = match(r'Retour > (.{2,48}?) >', body)
    code = town_of(city or '')
    path_code = town_of(url.rstrip('/').split('/')[-2])
    if code and path_code and code != path_code:
        raise ValueError('commune divergente')
    if city and not code and not path_code:
        raise ValueError('commune non vérifiable')
    if not city or not match(r'(\d+(?:[.,]\d+)? m²)', body[:170]):
        raise ValueError('fiche notariale incomplète')
    cells = match(r'Référence : \S+ : - (\d) \d ', body)
    data = listing(soup, url, location=code or path_code, body=body, price=r'@ charges comprises',
                   heading='Location appartement ' + city + (f' {cells} pièces' if cells else ''))
    data['published'] = cents(r'@ Contactez-nous', body[:190])
    data['charges'] = cents(r'charges locatives mensuelles de @', body)
    data['fees'] = cents(r'Honoraires charge locataire : @', body)
    return data
