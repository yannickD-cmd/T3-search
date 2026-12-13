import re

from veille.extract import text, match, cents, parse

NAME = "PAP"
PATTERN = r"^/annonces/appartement-[^/]+-r\d+$"
PAGE = r"-{page}$"


def detail(soup, url):
    h = text(soup.h1)
    intro = text(soup.body).split(h, 1)[-1][:230]
    body = h + text(soup.body).split(h, 1)[-1]
    body = re.sub(r'(\d)\.(\d{3})(?=[,\s€])', r'\1\2', body)
    data = parse(soup, url, location=match(r'\((\d{5})\)', intro) or '',
                 price=r'@/mois charges comprises', body=body)
    cc = cents(r'Loyer charges comprises @', body)
    if cc is not None:
        data['cc'] = cc
    data['published'] = cents('@', body)
    return data
