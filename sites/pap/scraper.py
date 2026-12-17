import re

from veille.catalogue import town_of
from veille.extract import text, match, cents, parse, MONEY

NAME = "PAP"
PATTERN = r"^/annonces/appartement-[^/]+-r\d+$"
PAGE = r"-{page}$"


def detail(soup, url):
    h = text(soup.h1)
    intro = text(soup.body).split(h, 1)[-1][:230]
    body = (h + ' ' + text(soup.body).split(h, 1)[-1]).split('Vous êtes intéressé')[0]
    body = re.sub(r'(\d)\.(\d{3})(?=[,\s€])', r'\1\2', body)
    location = town_of(h) or match(r'\((\d{5})\)', intro)
    if not location and 'choisy-le-roi' in h.lower() and '/appartement-choisy-le-roi-' in url:
        location = 'Choisy-le-Roi (94600)'
    data = parse(soup, url, location=location or '',
                 price=r'@/mois charges comprises', body=body)
    cc = cents(r'Loyer charges comprises @', body)
    if cc is not None:
        data['cc'] = cc
        data['proof']['prix'] = match(r'Loyer charges comprises ' + MONEY, body, 0)
    data['lease'] = match(r'Durée\s*:\s*\d+\s*(?:ans?|mois)(?:\s*\([^)]{1,60}\))?', body, 0) or data['lease']
    data['published'] = cents('@', body)
    return data
