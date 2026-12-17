from urllib.parse import unquote
from veille.catalogue import town_slug
from veille.extract import CONFIG, text, parse, match

NAME = "Le Site Immo"
BASE = 'https://www.lesiteimmo.com/louer/appartement-3pieces/'
ZONES = {BASE + f'{town_slug(name)}-{cp}': name for cp, name in CONFIG['towns'].items()}
# Chevilly-Larue possède déjà sa propre entrée dans le registre (ligne 77).
SEARCHES = tuple(url for url in ZONES if not url.endswith('-94550'))
PATTERN = r"^/louer/appartement-[^/]+/[^/]+/\d+$"


def detail(soup, url):
    body = text(soup.body)
    description = body.split(text(soup.h1), 1)[-1].split('Découvrez l’agence')[0]
    data = parse(soup, url, location=description[:95], body=description, price=r'@ / mois charges comprises')
    ref = match(r'Réf\.\s*(\d+)\s+APPARTEMENT', body)
    # Référence de l'agence Century 21 Thiais aussi publiée par ParuVendu.
    if ref and 'C2 Century 21 Thiais' in body and (
            'century21.' in body.lower() or f'Réf. {ref} · Century 21 Thiais' in text(soup.title)):
        data['shared_ref'] = 'century21:202_761_' + ref
    affiliate = soup.select_one('a[href^="https://locservice.fr/affiliations/"]')
    if affiliate:
        original = match(r'[?&]url=val-de-marne-94/location-appartement-[^/]+/((?:p-cf-)?\d+)(?:&|$)',
                         unquote(affiliate['href']))
        if original:
            data['shared_ref'] = 'locservice:' + original
    data['published_date'] = match(r'Annonce publiée le (\d+ \w+ \d{4})', body)
    if not data['availability'] and data['published_date']:
        data['availability'] = 'Disponibilité à confirmer · annonce du ' + data['published_date']
    fee = match(r'seuls frais (\d+)\s*[€\x80] sur dossier complet', body)
    if fee:
        data['fees'] = int(fee) * 100
        data['alerts'].append(f'Frais annoncés de {fee} € sur dossier complet. Modalités à vérifier.')
    return data
