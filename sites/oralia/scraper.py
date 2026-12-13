from veille.extract import text, match, parse

NAME = "Oralia"
PATTERN = r"^/location/nos-biens-a-louer/.+/appartement-[^/]+$"


def detail(soup, url):
    return parse(soup, url, location=text(soup.h1), price=r'@ par mois / CC',
                 ref=match(r'Référence ([A-Z0-9-]+)', text(soup.body)))
