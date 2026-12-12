from veille.extract import text, match, parse
from veille.registry import PILOT

NAME = "Laforêt"
PATTERN = PILOT[NAME][1]


def detail(soup, url):
    return parse(soup, url, location=text(soup.h1.parent)[:140], price=r'@/mois charges comprises',
                 area=match(r'Surface : ([\d.,]+) m²', text(soup.body)))
