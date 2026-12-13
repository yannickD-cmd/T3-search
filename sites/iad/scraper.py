from veille.extract import text, parse

NAME = "iad"
PATTERN = r"^/annonce/appartement-location-.+/r\d+$"


def detail(soup, url):
    return parse(soup, url, location=text(soup.title), price=r'@ charges comprises')
