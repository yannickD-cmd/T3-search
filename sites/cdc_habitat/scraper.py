from veille.extract import text, match, cents, parse
from veille.registry import PILOT

NAME = "CDC Habitat"
PATTERN = PILOT[NAME][1]


def detail(soup, url):
    body = text(soup.body).split(text(soup.h1), 1)[-1][:480]
    street = match(r'€ (.{2,110}? - [^()]{2,45} \(\d{5}\))', body)
    data = parse(soup, url, location=street or body[:130], price=r'loyer charges comprises @',
                 ref=match(r'Ref : ([\w-]+)', body), kind=match(r'Location (appartement|maison)', text(soup.title)))
    if street:
        data.update(address=street.rsplit(' - ', 1)[0], precision='adresse')
    general = cents(r'charges générales @', body)
    heating = cents(r'charges de chauffage @', body)
    if general is not None:
        data['charges'] = general + (heating or 0)
    if 'Sans honoraires' in body:
        data['fees'] = 0
    return data
