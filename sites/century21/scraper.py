from veille.extract import text, parse, match
from veille.registry import PILOT

NAME = "Century 21"
PATTERN = PILOT[NAME][1]


def enrich(data, soup):
    # La référence complète de la photo principale est aussi diffusée aux portails.
    ref = match(r'/imagesBien/s3/(\d+)/(\d+)/c21_(\1_\2_\d+)_', data.get('photo') or '', 3)
    data['shared_ref'] = ('century21:' + ref if ref
                          else 'century21-page:' + data['ref'])
    body = text(soup.body).split(text(soup.h1), 1)[-1].split('Vue globale')[0]
    data['availability'] = data['availability'] or match(r'Disponible à partir de [^.!?]{1,38}(?=[.!?]|$)', body, 0)
    return data


def detail(soup, url):
    heading = text(soup.h1)
    before = text(soup.body).split(heading)[0]
    data = parse(soup, url, location=before[-60:], price=r'@ par mois charges comprises')
    return enrich(data, soup)
