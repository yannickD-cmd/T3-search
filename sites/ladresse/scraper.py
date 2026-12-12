from veille.extract import text, match, parse
from veille.registry import PILOT

NAME = "l’Adresse"
PATTERN = PILOT[NAME][1]


def detail(soup, url):
    location = match(r'-(\d{5})/', url) or text(soup.h1).split(',')[-1]
    return parse(soup, url, location=location, price=r'@ / mois charges comprises')
