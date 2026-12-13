from veille.extract import text, parse

NAME = "Le Site Immo"
PATTERN = r"^/louer/appartement-[^/]+/[^/]+/\d+$"


def detail(soup, url):
    intro = text(soup.body).split(text(soup.h1), 1)[-1][:95]
    return parse(soup, url, location=intro, price=r'@ / mois charges comprises')
