from veille.extract import text, match, parse
from veille.registry import PILOT

NAME = "Lamy"
PATTERN = PILOT[NAME][1]
ZONES = {PILOT[NAME][0]: 'Val-de-Marne'}


def detail(soup, url):
    data = parse(soup, url, location=text(soup.h1), price=r'@ par mois / CC',
                 ref=match(r'Référence ([A-Z0-9-]+)', text(soup.body)))
    photos = [tag['src'] for tag in soup.select('img.estate__img[src^="https://res.cloudinary.com/"]')
              if '/' + data['ref'] + '/' in tag['src']]
    if photos:
        data.update(photo=photos[0], photos=list(dict.fromkeys(photos)))
    return data
