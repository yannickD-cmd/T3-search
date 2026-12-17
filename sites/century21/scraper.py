from urllib.parse import urlsplit

from veille.extract import text, parse, match, CONFIG
from veille.catalogue import town_slug
from veille.registry import PILOT

NAME = "Century 21"
PATTERN = PILOT[NAME][1]
STRIP_QUERY = True  # Le chemin numérique identifie la fiche, came_from décrit la recherche.
EMPTY = 'Nos biens actuels ne correspondent pas à votre recherche'
BASE = 'https://www.century21.fr/annonces/location-appartement/'
ZONES = {}
for cp, town in CONFIG['towns'].items():
    slug = town_slug(town).replace('-', '%2B')
    prefix = f'cpv-{cp}_' if cp in ('94240', '94260', '94550') else 'v-'
    ZONES[BASE + prefix + slug + '/'] = town
ZONES[PILOT[NAME][0]] = 'Val-de-Marne'
DEFAULT_LIMITS = {PILOT[NAME][0]: 100}
BRANCHES = {
    'www.century21eureka.com': 'Eureka · Fresnes',
    'www.century21-les-arcades-cachan.com': 'Les Arcades · Cachan',
    'www.century21kbimmobiliervillejuif.com': 'K.B. Immobilier · Villejuif',
}
for host, agency in BRANCHES.items():
    ZONES[f'https://{host}/annonces/location-appartement/'] = agency
SEARCHES = tuple(ZONES)


def card(anchor):
    return text(anchor.find_parent(class_='c-the-property-thumbnail-with-content') or anchor)[:220]


def enrich(data, soup):
    # La référence complète de la photo principale est aussi diffusée aux portails.
    ref = match(r'/imagesBien/s3/(\d+)/(\d+)/c21_(\1_\2_\d+)_', data.get('photo') or '', 3)
    data['shared_ref'] = ('century21:' + ref if ref
                          else 'century21-page:' + data['ref'])
    body = text(soup.body).split(text(soup.h1), 1)[-1].split('Vue globale')[0]
    data['availability'] = data['availability'] or match(r'Disponible à partir de [^.!?]{1,38}(?=[.!?]|$)', body, 0)
    return data


def agency_detail(soup, url):
    heading = text(soup.h1)
    if 'à louer' not in heading.lower():
        raise ValueError('transaction')
    data = parse(soup, url, location=text(soup.body).split(heading)[0][-60:],
                 price=r'Ref\s*:\s*\d+ @ par mois charges comprises')
    return enrich(data, soup)


def detail(soup, url):
    if urlsplit(url).hostname in BRANCHES:
        return agency_detail(soup, url)
    heading = text(soup.h1)
    before = text(soup.body).split(heading)[0]
    data = parse(soup, url, location=before[-60:], price=r'@ par mois charges comprises')
    return enrich(data, soup)
