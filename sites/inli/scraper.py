import re

from veille.extract import text, cents, parse
from veille.registry import PILOT

NAME = "in’li"
PATTERN = PILOT[NAME][1]


def contract_terms(body):
    terms = []
    if re.search(r'réservation sur plan uniquement sans visites?', body, re.I):
        terms.append('Réservation sur plan, sans visite.')
    if re.search(r'photos.{0,30}non contractuelles', body, re.I):
        terms.append('Photos non contractuelles.')
    increase = re.search(r'loyer indiqué sur cette annonce sera augmenté de ([\d,.]+)\s*% au (\d+(?:er)? \w+ \d{4})', body, re.I)
    if increase:
        terms.append(f'Hausse de loyer annoncée de {increase[1]} % au {increase[2]}. Montant actualisé à confirmer.')
    return ' '.join(terms)


def detail(soup, url):
    data = parse(soup, url, location=text(soup.title), price=r'@\s*cc/mois')
    photos = [img['src'] for img in soup.select('img.advert-carousel-image[src^="https://"]')]
    if photos:
        data.update(photo=photos[0], photos=list(dict.fromkeys(photos)))
    body = text(soup.body)
    terms = contract_terms(body.split('Offres pouvant vous intéresser')[0])
    if terms:
        data['dossier']['contrat'] = ' '.join(filter(None, (data['dossier'].get('contrat'), terms)))
    parking = cents(r'loyer stationnement charges comprises @', body)
    data['parking_cc'] = parking
    if parking and None not in (data['cc'], data['hc'], data['charges']):
        if data['cc'] == data['hc'] + data['charges'] + parking:
            data['parking'] = 'inclus dans le total publié'
        else:
            data['alerts'].append('Vérifier le calcul du stationnement')
    return data
