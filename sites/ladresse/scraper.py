from veille.catalogue import town_slug
from veille.extract import CONFIG, text, match, parse
from veille.registry import PILOT

NAME = "l’Adresse"
PATTERN = PILOT[NAME][1]
EMPTY = 'Aucune annonce ne correspond à votre recherche'
BASE = 'https://www.ladresse.com/recherche/location/appartement/'
ZONES = {BASE + f'{town_slug(name)}-{cp}': name for cp, name in CONFIG['towns'].items()}
ZONES[BASE + 'val-de-marne-94'] = 'Val-de-Marne'
SEARCHES = tuple(sorted(ZONES, key=lambda u: ZONES[u] != 'Thiais'))


def detail(soup, url):
    location = match(r'-(\d{5})/', url) or text(soup.h1).split(',')[-1]
    data = parse(soup, url, location=location, price=r'@ / mois charges comprises')
    body = text(soup.body)
    references = match(r"Réf\. de l.annonce\s*:\s*\d+\s*/\s*(\d+)", body[:400])
    if references and 'ADJ GESTION' in body.upper():
        data['shared_ref'] = f"ladresse:adj:{data['ref']}:{references}"
    photos = [a['src'].split('?')[0] for a in soup.select('img[src^="https://admin.exceladresse.com/"]')
              if '/' + data['ref'] in a['src']]
    if photos:
        data.update(photo=photos[0], photos=list(dict.fromkeys(photos)))
    return data
