from veille.extract import text, match, cents, parse

NAME = "Entreparticuliers"
PATTERN = r"^/annonces-immobilieres/appartement/location/.+/ref-\d+$"


def detail(soup, url):
    intro = text(soup.body).split(text(soup.h1), 1)[-1].split('Ne vous arrêtez pas')[0]
    data = parse(soup, url, location=match(r'\((\d{5})\)', intro) or '',
                 price=r'@ /mois charges comprises', body=text(soup.h1) + ' ' + intro)
    data['published'] = cents(r'@ /mois', intro)
    return data
