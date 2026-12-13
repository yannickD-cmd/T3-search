from veille.extract import text, parse

NAME = "Guy Hoquet"
PATTERN = r"^/agence/[^/]+/location/appartement-[^/]+$"


def detail(soup, url):
    return parse(soup, url, location=text(soup.h1), price=r'@ /mois charges comprises')
