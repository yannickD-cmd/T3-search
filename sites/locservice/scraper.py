import re

from veille.catalogue import listing, section, town_slug
from veille.extract import CONFIG, cents, match, text
from veille.http import Incident

NAME = "LocService"
BASE = 'https://www.locservice.fr/val-de-marne-94/location-appartement-'
ZONES = {BASE + 'particulier.html': 'Val-de-Marne'}
ZONES.update({BASE + town_slug(town) + '.html': town for town in CONFIG['towns'].values()})
SEARCHES = tuple(ZONES)
PATTERN = r'^/val-de-marne-94/location-appartement-[^/]+/(?:p-cf-)?\d+/?$'
PAGE = r'-p{page}\.html$'


def detail(soup, url):
    body = section(soup).split('Quelques appartements')[0]
    if (text(soup.select_one('#accommodation-ad-tag')).lower() == 'loué'
            or soup.select_one('.accommodation-ad-occupied')
            or re.search(r'\bOccupé\s+(?:Particulier|Logement partenaire|Professionnel)\b', body[:400])):
        raise Incident('indisponible', 'LocService indique Loué ou Occupé')
    subscription = match(r'pour seulement (\d+(?:[,.]\d+)? € / mois)', body)
    body = body.split('Diffuser ma candidature')[0]
    data = listing(soup, url, location=match(r'\((\d{5})\)', body[:370]), body=body,
                   price=r'@ / mois charges comprises')
    data['shared_ref'] = 'locservice:' + data['ref']
    if not data['photo'] or not data['photo'].startswith('https://img.locservice.fr/'):
        data['photo'] = None
    photos = [x['src'] for x in soup.select('picture.carousel-item-photo img[src^="https://img.locservice.fr/"]')]
    data['photos'] = list(dict.fromkeys(filter(None, [data['photo'], *photos])))
    euros = re.sub(r'\beuros?\b', '€', body, flags=re.I)
    precise = cents(r'loyer de @ par mois charges comprises', euros)
    if precise is not None:
        data['published'] = data['cc']
        data['cc'] = precise
        data['proof']['prix_description'] = match(r'loyer de [\d ,.]+ euros? par mois charges comprises', body, 0)
    data['charges'] = (cents(r'charges locatives @', euros) or cents(r'dont @ par mois de provision pour charges', euros)
                       or data['charges'])
    parking = cents(r'@ de complément de loyer pour le stationnement', euros)
    if parking and 'incluant' in euros:
        data.update(parking_cc=parking, parking='inclus dans le total')
    data['fees'] = (cents(r'honoraires charge locataire sont de @', euros) or
                    cents(r'honoraires de @ TTC à la charge du locataire', euros) or data['fees'])
    if "sans frais d'agence" in body.lower():
        data['fees'] = 0
    if subscription:
        data['dossier']['pieces'] = 'LocService affiche un abonnement de ' + subscription + ' pour diffuser la candidature. Pièces à confirmer.'
    if 'dossiers sont à déposer directement en ligne' in body and re.search(r'www\.\s*citya\.\s*com', body, re.I):
        data['dossier']['pieces'] = 'Dépôt du dossier en ligne sur Citya. Pièces à confirmer auprès de l’agence.'
    data['availability'] = match(r'Disponible à partir du \d+ \w+ \d{4}', body, 0) or data['availability']
    return data
