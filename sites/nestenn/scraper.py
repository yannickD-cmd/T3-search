from veille.catalogue import listing, town_slug
from veille.extract import CONFIG, match, text
from veille.http import Incident

NAME = "Nestenn"
ZONES = {f'https://nestenn.com/location/appartement/{town_slug(town)}-{code}': town
         for code, town in CONFIG['towns'].items()}
SEARCHES = tuple(ZONES)
PATTERN = r'^/[^/]+-ref-\d+/?$'


def detail(soup, url):
    body = text(soup.body)
    head = text(soup.h1)
    if not head:
        raise ValueError('titre Nestenn absent')
    pos = body.index(head)
    intro = body[max(0, pos-140):pos]
    if intro.rstrip().endswith('Plus disponible'):
        raise Incident('indisponible', 'Nestenn indique Plus disponible sur la fiche')
    if 'Appartement à louer' not in intro:
        raise ValueError('location appartement à vérifier')
    return listing(soup, url, location=match(r'(\d{5}) [^\d]{2,48}Appartement à louer', intro),
                   body=intro + body[pos:pos+950], price=r'@ CC/Mois')
