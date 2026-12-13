from veille.extract import text, cents, parse
from veille.http import Incident

NAME = "At Home Immo"
PATTERN = r"^/listing/(?!.*colocation)[^/]+/$"


def detail(soup, url):
    h = text(soup.h1)
    body = text(soup.body).split(h, 1)[-1]
    if 'n’est pour le moment pas disponible' in body[:160]:
        raise Incident('indisponible', 'Annonce explicitement louée')
    data = parse(soup, url, location=h.split(' – ')[0], price=r'@/mois charges comprises')
    data['cc'] = cents(r'location @/mois charges comprises', body.replace('/mois', '€/mois').replace('€€', '€')) or data['cc']
    return data
