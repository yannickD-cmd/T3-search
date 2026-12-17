from veille.catalogue import town_slug
from veille.extract import CONFIG, text, match, parse
from veille.registry import PILOT

NAME = "Bien'ici"
PATTERN = PILOT[NAME][1]
BROWSER = True
ZONES = {f'https://www.bienici.com/recherche/location/{town_slug(town)}-{cp}/3-pieces': town
         for cp, town in CONFIG['towns'].items()}
ZONES[PILOT[NAME][0]] = 'Val-de-Marne'
# Orly est également sélectionnée par la ligne 68 du CSV.
SEARCHES = tuple(url for url in ZONES if '/orly-94310/' not in url)


def detail(soup, url):
    h = text(soup.h1)
    data = parse(soup, url, location=h, price=r'@ par mois charges comprises',
                 body=text(soup.select_one('.detailedSheetContainer')) or None)
    data['district'] = match(r'\(([^)]+)\)$', h)
    citya = match(r'^citya-immobilier-\d+-(GES[\w-]+)$', data['ref'])
    if citya:
        data['shared_ref'] = 'citya:' + citya
    c21 = match(r'^century-21-(\d+_\d+_\d+)$', data['ref'])
    if c21:
        data['shared_ref'] = 'century21:' + c21
    if data['district']:
        data['precision'] = 'quartier'
    return data
