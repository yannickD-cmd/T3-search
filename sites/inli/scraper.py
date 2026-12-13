from veille.extract import text, cents, parse
from veille.registry import PILOT

NAME = "in’li"
PATTERN = PILOT[NAME][1]


def detail(soup, url):
    data = parse(soup, url, location=text(soup.title), price=r'@\s*cc/mois')
    photos = [img['src'] for img in soup.select('img.advert-carousel-image[src^="https://"]')]
    if photos:
        data.update(photo=photos[0], photos=list(dict.fromkeys(photos)))
    body = text(soup.body)
    parking = cents(r'loyer stationnement charges comprises @', body)
    data['parking_cc'] = parking
    if parking and None not in (data['cc'], data['hc'], data['charges']):
        if data['cc'] == data['hc'] + data['charges'] + parking:
            data['parking'] = 'inclus dans le total publié'
        else:
            data['alerts'].append('Vérifier le calcul du stationnement')
    return data
