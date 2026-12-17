import json
import re
import unicodedata
from decimal import Decimal
from urllib.parse import urlsplit
from .registry import ROOT

CONFIG = json.loads((ROOT / 'config.json').read_text('utf8'))
MONEY = r'(?<![\d.,])(\d{1,3}(?: \d{3})+|\d+)(?:[.,](\d{1,2}))?\s*€'


def text(element):
    return ' '.join(element.get_text(' ', strip=True).split()) if element else ''


def match(pattern, value, group=1):
    m = re.search(pattern, value, re.I)
    return m.group(group) if m else None


def cents(pattern, value):
    m = re.search(pattern.replace('@', MONEY), value, re.I)
    if m:
        return int(m[1].replace(' ', '')) * 100 + int((m[2] or '').ljust(2, '0'))


def slug(value):
    ascii_value = unicodedata.normalize('NFD', value.lower())
    return re.sub('[^a-z0-9]', '', ascii_value)


def prioritize(item):
    url, card = item
    location = urlsplit(url).path + ' ' + card[:220]
    normalized = slug(location)
    target = any(re.search(rf'(?<!\d){cp}(?!\d)', location) or slug(name) in normalized
                 for cp, name in CONFIG['towns'].items())
    three = re.search(r'(?<!\d)3[\s-]*pi[eè]ces?|\b[tf][\s-]*3\b', location, re.I)
    amount = cents('@', card)
    return (not target, not three, amount is None or amount > CONFIG['budget'])


def parse(soup, url, *, location, price, ref=None, area=None, body=None, kind=None):
    """Les champs décisifs proviennent uniquement de la fiche du bien."""
    h = text(soup.h1)
    if not h:
        raise ValueError('h1')
    full = text(soup.body)
    detail = body or full[full.index(h):]
    detail = re.split(r'Annonces similaires|Ces biens peuvent|Autres biens à louer|Vous aimerez aussi|Offres pouvant vous intéresser|Autres logements similaires|A propos de l.agence',
                      detail, flags=re.I)[0][:4200]
    intro = detail[:650]
    cp = match(r'\b(\d{5})\b', location)
    name = CONFIG['towns'].get(cp)
    if not cp:
        for code, town in CONFIG['towns'].items():
            if slug(town) == slug(location):
                cp, name = code, town
                break
    rooms = match(r'\b(\d+)\s*pi[eè]ces?\b', h + ' ' + intro) or match(r'\b[tf]-?(\d+)\b', h)
    beds = match(r'\b(\d+|deux|une|trois)\s+(?:grandes? )?(?:chambres?|chbres?)\b', detail)
    if not beds:
        beds = match(r'nombre de chambres?\s*:?\s*(\d+)', detail)
    size = area or match(r'(\d+(?:[.,]\d+)?)\s*m\s*[²2]\b', h + ' ' + intro)
    cc = cents(price, intro)
    hc = cents(r'(?:loyer hors charges|loyer de base)\s*:?\s*@', detail)
    if hc is None:
        hc = cents(r'@ de loyer hors charges', detail)
    if not rooms and cc is None and hc is None:
        raise ValueError('details')
    parking = match(r'.{0,32}\b(?:parking|stationnement|box|garage)s?\b.{0,50}', detail, 0)
    parking_type = None
    if parking:
        parking_type = 'mentionné, prix à vérifier'
        if re.search('option|facultatif|possibilité', parking, re.I):
            parking_type = 'facultatif'
        elif re.search('inclus|compris|loué avec', parking, re.I):
            parking_type = 'inclus'
        elif '€' in parking:
            parking_type = 'payant'
    extras = re.findall(r'(?:parking|supplément|garage|forfait|stationnement) obligatoire (?:en sus |en supplément )?(?:de |: )?[\d ,.]+ ?€(?:/mois| par mois| mensuels?)?', detail, re.I)
    dossier = {key: match(pattern, detail, 0) for key, pattern in {
        'seuil': r'(?:revenus? (?:minimums?|mensuels?)|ressources? minimums?).{0,58}',
        'base': r'(?:revenus?|salaires?) (?:nets?|bruts?).{0,35}',
        'contrat': r'\b(?:CDI|CDD)\b.{0,38}',
        'essai': r'.{0,16}période d.essai.{0,32}',
        'garant': r'(?:sans garant(?: personne physique)?|garant exigé|garantie visale|visale)',
        'plafond': r'plafonds? (?:de )?ressources.{0,54}',
        'pieces': r'(?:pièces à fournir|justificatifs requis).{0,70}',
    }.items()}
    photo = soup.select_one('meta[property="og:image"][content^="https://"]')
    return dict(url=url, ref=ref or urlsplit(url).path.rstrip('/').split('/')[-1],
                title=h, type=kind or match(r'\b(appartement|maison|studio)\b', h + ' ' + text(soup.title)),
                rooms=int(rooms) if rooms else None,
                beds=int(beds) if beds and beds.isdigit() else {'deux': 2, 'une': 1, 'trois': 3}.get((beds or '').lower()),
                area=float(Decimal(size.replace(',', '.'))) if size else None,
                postal=cp, town=name, address=None, district=None, precision='commune' if cp else None,
                floor=match(r'\b(\d+(?:er|ème|e)? étage\b|rez-de-chaussée|(?<!nombre d.)(?<!nombre de )[ée]tage\s*:?\s*\d+\b)', detail),
                building_floors=match(r'(?:immeuble|bâtiment|résidence) de (\d+) [ée]tages?', detail)
                or match(r"nombre d.[ée]tages?(?:\(s\))?[^\d]{0,30}(\d+)", detail),
                published_at=match(r'(?:annonce publiée le|date de publication\s*:?)\s*(\d{1,2}(?:/\d{1,2}/| \w+ )\d{4})', detail),
                lift=match(r'(sans ascenseur|ascenseur(?: non| oui)?)', detail),
                furnished=match(r'\b(non meublé|meublé non|meublé|location nue)\b', detail),
                lease=match(r'\bbail (?:mobilité|civil|étudiant|de \d+ (?:mois|ans))', detail, 0),
                availability=match(r'disponible (?:immédiatement|le [\d/]+|à partir du [\d/]+)', detail, 0),
                balcony=match(r'\b(balcon(?: non| oui)?)\b', detail),
                dpe=match(r'\bDPE\)?\s*:?\s*([A-G])\b', detail),
                parking=parking_type, cc=cc, hc=hc,
                charges=cents(r'(?:provisions? (?:(?:pour|de|sur) )?charges(?: de)?|charges générales|(?<!hors )charges)\s*:?\s*@', detail),
                extras=list(dict.fromkeys(extras)), mandatory=sum(cents('@', x) for x in set(extras)),
                deposit=cents(r'dépôt de garantie(?: logement et stationnement)?\s*:?\s*@', detail)
                or cents(r'@ de dépôt de garantie', detail),
                fees=cents(r'honoraires(?: TTC)?(?: à la | )?(?:charge (?:du )?locataire)?\s*:?\s*@', detail),
                excluded=match(r'(?:chambre (?:à louer|en colocation)|colocation (?:uniquement|obligatoire)|sous-location temporaire)', detail, 0),
                dossier=dossier, photo=photo['content'].split('?')[0] if photo else None,
                plan=None, routes=[None, None],
                observations=[m.group() for m in re.finditer(r'\b(?:lumineux|au calme|proche des commerces|travaux en cours|ligne 14|gustave[ -]roussy)\b', detail, re.I)][:6],
                alerts=re.findall(r'.{0,20}(?:paiement|virement|acompte).{0,25}avant (?:la )?visite', detail, re.I),
                proof={'localisation': location, 'prix': match(price.replace('@', MONEY), intro, 0),
                       'parking': parking, 'chambres': match(r'.{0,12}\bchambres?\b.{0,14}', detail, 0)})
