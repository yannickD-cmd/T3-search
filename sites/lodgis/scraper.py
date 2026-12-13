from veille.extract import text, match, cents, parse

NAME = "Lodgis"
PATTERN = r"^/fr/paris,location-meublee/appartement/LPA\d+.*\.mod\.html$"


def detail(soup, url):
    body = text(soup.body).split(text(soup.h1), 1)[-1]
    data = parse(soup, url, location=text(soup.h1), price=r'@ /mois \(Charges comprises',
                 area=match(r'([\d.,]+) m²', text(soup.title)))
    data['cc'] = cents(r'@ /mois \(Charges comprises', body)
    data['lease'] = match(r'Durée de location.{0,48}', body, 0)
    data['ref'] = match(r'/(LPA\d+)-', url)
    return data
