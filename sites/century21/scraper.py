from veille.extract import text, parse
from veille.registry import PILOT

NAME = "Century 21"
PATTERN = PILOT[NAME][1]


def detail(soup, url):
    heading = text(soup.h1)
    before = text(soup.body).split(heading)[0]
    data = parse(soup, url, location=before[-60:], price=r'@ par mois charges comprises')
    data['shared_ref'] = 'century21-page:' + data['ref']
    return data
