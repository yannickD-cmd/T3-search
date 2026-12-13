"""Moteur de recherche public commun aux deux catalogues du groupe."""
from urllib.parse import urljoin

from .catalogue import listing, section
from .extract import CONFIG, cents, match, text

PATTERN = r'^/annonce/[\w-]+/?$'
BROWSER = True


def searches(host):
    query = (f'https://{host}/recherche?ss_trnsctntp=leasing&ts_tplg%5B3%5D=3'
             f'&fts_lvngspcmn={CONFIG["min_area_m2"]}&fts_dmnprcmx={CONFIG["budget"] / 100:g}')
    # Deux tris de la liste nationale, dont les résultats peuvent se recouper.
    return tuple(query + '&srt=fts_field_ad_min_price~' + order for order in ('desc', 'asc'))


def card(anchor):
    return text(anchor.find_parent('article'))


def from_card(soup, url, label):
    head = text(soup.h1)
    if not head.startswith('Location Appartement'):
        raise ValueError('type ou transaction Polylogis')
    body = section(soup).split('Ces logements pourraient')[0]
    postal = match(r'\b(\d{5})\b', label)
    data = listing(soup, url, location=postal, body=body, price=r'@\s*(?:cc|charges comprises)')
    data['hc'] = cents(r'@ h\.c\. / mois', body)
    data['charges'] = cents(r'Charges locatives @', body)
    data['shared_ref'] = 'polylogis:' + data['ref']
    data['proof']['localisation'] = label[:160]
    data['precision'] = 'commune sur la carte de résultat'
    photos = [urljoin(url, tag['src']) for tag in soup.select('img[src*="/slider_gallery/"]')]
    if photos:
        data.update(photo=photos[0], photos=list(dict.fromkeys(photos)))
    return data
