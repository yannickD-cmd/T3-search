"""Utilitaires pour les pages d'annonces publiques. Aucun appel réseau ici."""
import re
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from .extract import CONFIG, cents, match, parse, slug, text
from .http import Incident


def town_slug(name):
    return '-'.join(slug(t) for t in re.findall(r'[^\W_]+', name))


def town_of(label):
    """Un code postal explicite a priorité sur une mention de ville voisine."""
    code = match(r'\b(\d{5})\b', label)
    if code:
        return code
    tokens = re.findall(r'[^\W_]+', label, re.UNICODE)
    words = ' ' + ' '.join(slug(t) for t in tokens) + ' '
    found = [code for code, name in CONFIG['towns'].items()
             if ' ' + ' '.join(slug(t) for t in re.findall(r'[^\W_]+', name)) + ' ' in words]
    return found[0] if len(found) == 1 else ''


def section(soup):
    body = text(soup.body)
    heading = text(soup.h1)
    if not heading or heading not in body:
        raise ValueError('titre de fiche absent')
    return body[body.index(heading):]


def listing(soup, url, *, location, body, price, kind='Appartement', heading=None, **extra):
    """Limiter la lecture à la fiche, sans l'adresse de l'agence ni les suggestions."""
    if re.search(r'déjà loué[e]?\b|annonce (?:désactivée|expirée|supprimée)|bien (?:a été|est) loué\b', body[:350], re.I):
        raise Incident('indisponible', 'Annonce explicitement indisponible')
    if not location:
        raise ValueError('commune non vérifiable')
    if heading:
        copy = BeautifulSoup('<html><body><h1></h1></body></html>', 'html.parser')
        copy.h1.string = heading
        copy.body.append(' ' + body)
        for tag in soup.select('meta[property="og:image"]'):
            copy.body.append(BeautifulSoup(str(tag), 'html.parser'))
        soup = copy
    if not match(r'\b(\d+)\s*pi[eè]ces?\b', body[:650]):
        rooms = match(r'\b(?:[tf]\s*|type\s+)(\d)\b', body[:210])
        if rooms:
            body = f'{rooms} pièces ' + body
    data = parse(soup, url, location=location, body=body, price=price, kind=kind, **extra)
    if not data['beds']:
        bedrooms = match(r'\b(\d)\s*ch\.', body[:400])
        if bedrooms:
            data['beds'] = int(bedrooms)
    if not data['excluded']:
        data['excluded'] = match(r'\b(?:colocation(?!\s+(?:non autorisée|acceptée|possible|interdite))|chambre en coliving|sous[- ]loue)\b', body[:220], 0)
    return data


def public_detail(soup, url):
    """Lecture prudente si un portail redevient accessible avec une fiche HTML."""
    h = text(soup.h1)
    body = section(soup)
    code = town_of(h) or match(r'\((\d{5})\)', body[:200])
    if not code or not re.search(r'\b(?:location|louer|loyer)\b', h + ' ' + text(soup.title) + ' ' + body[:330], re.I):
        raise ValueError('location ou commune à vérifier')
    if not re.search(r'\bappartement\b', h + ' ' + text(soup.title), re.I):
        raise ValueError('type du logement à vérifier')
    item = listing(soup, url, location=code, body=body,
                   price=r'@\s*(?:/\s*mois|par mois)?\s*(?:cc\b|charges comprises)')
    if item['cc'] is None:
        item['published'] = cents(r'@\s*(?:/\s*mois|par mois)', body[:400])
    if not item['rooms'] or not any(item.get(k) for k in ('cc', 'hc', 'published')):
        raise ValueError('loyer ou pièces à vérifier')
    item['ref'] = urlsplit(url).path.strip('/')
    return item
