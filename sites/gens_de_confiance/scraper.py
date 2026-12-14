from veille.catalogue import listing
from veille.extract import text, match

NAME = "Gens de Confiance"
BROWSER = True
BROWSER_CHANNEL = 'chrome'
PATTERN = r'^/fr/ui/post/realestate__rent/[a-f0-9-]{36}/?$'
STRIP_QUERY = True


def detail(soup, url):
    body = text(soup.body)
    title = text(soup.h2)
    if 'Locations immobilières -' not in body:
        raise ValueError('fiche publique incomplète')
    detail = body.split('Locations immobilières -', 1)[1]
    if not title or not match(r'(appartement|T3|F3)', title + detail[:400]):
        raise ValueError('type du bien à vérifier')
    data = listing(soup, url, heading=title, location=match(r'\((\d{5})\)', detail[:160]),
                   body=detail, price=r'@ / mois charges comprises')
    if 'Logement entier' not in detail[:100] and match(r'(chambre|colocation)', detail[:100]):
        data['excluded'] = 'Chambre ou colocation'
    elif 'Logement entier' not in detail[:100]:
        data['type'] = None
        data['alerts'].append('Location du logement entier à vérifier')
    return data
