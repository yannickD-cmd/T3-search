from veille.extract import text, match, parse
from veille.registry import PILOT

NAME = "Bien'ici"
PATTERN = PILOT[NAME][1]
BROWSER = True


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
