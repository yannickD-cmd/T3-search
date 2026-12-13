from veille.catalogue import listing, section, town_of
from veille.extract import cents, text

NAME = "Sergic"
PATTERN = r'^/rechercher-un-bien/annonces/location-[^/]+/?$'
BROWSER = True


def detail(soup, url):
    h = text(soup.h1)
    data = listing(soup, url, location=town_of(h), body=section(soup), kind='Appartement' if 'Appartement' in h else None,
                   price=r'@ /mois dont \d[\d ,\.]* € de charges')
    data['charges'] = cents(r'dont @ de charges', section(soup))
    data['published'] = cents(r'@ /mois', section(soup))
    return data
