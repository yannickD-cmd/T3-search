from veille.extract import text, match, parse
from veille.registry import PILOT

NAME = "Lamy"
PATTERN = PILOT[NAME][1]


def detail(soup, url):
    return parse(soup, url, location=text(soup.h1), price=r'@ par mois / CC',
                 ref=match(r'Référence ([A-Z0-9-]+)', text(soup.body)))
