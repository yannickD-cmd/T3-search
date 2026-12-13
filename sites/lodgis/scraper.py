from veille.extract import text, match, cents, parse

NAME = "Lodgis"
PATTERN = r"^/fr/paris,location-meublee/appartement/LPA\d+.*\.mod\.html$"


def detail(soup, url):
    body = text(soup.body).split(text(soup.h1), 1)[-1]
    data = parse(soup, url, location=text(soup.h1), price=r'@ /mois \(Charges comprises',
                 area=match(r'([\d.,]+) m²', text(soup.title)))
    data['cc'] = cents(r'@ /mois \(Charges comprises', body)
    data['lease'] = match(r'Durée de location\s*:?\s*(min \d+ mois max \d+ mois)', body) or match(r'Durée de location.{0,48}', body, 0)
    # La liste des équipements possibles ne confirme pas la présence d'un garage.
    if not match(r'(?:parking|garage) (?:inclus|compris|en option|facultatif)', body, 0):
        data['parking'] = None
    data['availability'] = match(r'Disponible à partir du \d{2}-\d{2}-\d{4}', body, 0) or data['availability']
    data['ref'] = match(r'/(LPA\d+)-', url)
    return data
