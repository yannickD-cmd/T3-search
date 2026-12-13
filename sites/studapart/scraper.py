from veille.catalogue import listing, section, town_of
from veille.extract import text, cents, match

NAME = "Studapart"
PATTERN = r'^/fr/(?:logement-[^/]+/[^/]+/)?property/[\da-f-]{36}/?$'
SEARCHES = ('https://www.studapart.com/fr/location-appartement-villejuif',
            'https://www.studapart.com/index.php/fr/location-studio-villejuif')
BROWSER = True
NO_LINKS = ('javascript_requis', 'Aucune fiche publique sur cette page Studapart')


def detail(soup, url):
    body = section(soup)
    title = text(soup.title)
    rent = match(r'[\d ,.]+€ / mois Charges comprises', body, 0)
    h = text(soup.h1)
    data = listing(soup, url, location=town_of(title), body=h + ' ' + (rent or '') + ' ' + body[:900],
                   kind='Studio' if 'studio' in h.lower() else 'Appartement', price=r'@ / mois Charges comprises')
    if 'Logement entier' not in body[:250] and match(r'(chambre (?:privée|dans|à louer)|colocation|coliving)', body[:250]):
        data['excluded'] = 'Chambre ou logement partagé'
    elif 'Logement entier' not in body[:250] and data['type'] == 'Appartement':
        data['type'] = None
        data['alerts'].append('Location du logement entier à vérifier')
    data['fees'] = cents(r'Frais de réservation @', body)
    return data
