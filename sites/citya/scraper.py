from veille.extract import text, parse
from veille.registry import PILOT

NAME = "Citya"
PATTERN = PILOT[NAME][1]


def detail(soup, url):
    data = parse(soup, url, location=text(soup.h1), price=r'@ / mois charges comprises')
    data['shared_ref'] = 'citya:' + data['ref']
    return data
