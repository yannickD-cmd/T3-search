from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from importlib import import_module
import re
from urllib.parse import urljoin, urlsplit

from .extract import prioritize, text
from .http import Client, Incident, clean, local
from .registry import ROOT, entries

SITES = {}
for path in sorted((ROOT / 'sites').glob('*/scraper.py')):
    mod = import_module(f'sites.{path.parent.name}.scraper')
    SITES[mod.NAME] = mod


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def links(site, soup, base, number):
    found, following = {}, None
    for a in soup.select('a[href]'):
        url = clean(urljoin(base, a['href']))
        if not local(url, base):
            continue
        path = urlsplit(url).path
        if re.search(site.PATTERN, path):
            if getattr(site, 'BROWSER', False):
                url = url.split('?')[0]
            if len(text(a)) > len(found.get(url, '')) or url not in found:
                found[url] = text(a)
        elif re.search(rf'(?:[?&](?:page|p)=|/page-){number + 1}(?:/|&|$)', url):
            following = url
        elif getattr(site, 'PAGE', '') and text(a) == str(number + 1) and re.search(
                site.PAGE.format(page=number + 1), url):
            following = url
    return found, following


def scan(row, site, client, pages, limit, browser, cache):
    js = bool(site and getattr(site, 'BROWSER', False) and browser)
    state = dict(index=row['index'], site=row['site'], url=row['url'], at=stamp(),
                 mode='chromium' if js else 'http', status='non_integre', pages=0,
                 links=[], details=0, incidents=[], reason='Adaptateur à valider', more=False)
    if not site:
        state['mode'] = '—'
        if row['statut'] == 'compte_requis':
            state.update(status='compte_requis', reason='Selon le registre')
        return state, []
    listings, cards, visited = [], {}, set()
    url = row['url']
    state['reason'] = ''
    try:
        for i in range(1, pages + 1):
            final, soup = client.get(url, js)
            if final in visited or urlsplit(final).path == '/':
                raise Incident('erreur', 'Page générique ou répétée')
            visited.add(final)
            state['pages'] += 1
            found, url = links(site, soup, final, i)
            state['more'] = bool(url)
            if not found:
                if i == 1 and getattr(site, 'EMPTY', None) and site.EMPTY in text(soup):
                    state['status'] = 'vide_confirme'
                    return state, []
                status = 'javascript_requis' if getattr(site, 'BROWSER', False) else 'erreur'
                raise Incident(status, 'Aucun lien extrait, résultat à vérifier')
            cards.update(found)
            if not url:
                break
    except Exception as exc:
        state.update(status=getattr(exc, 'status', 'erreur'),
                     reason=getattr(exc, 'reason', type(exc).__name__))
        if not cards:
            return state, []
    state['links'] = list(cards)
    state['more'] |= len(cards) > limit
    for direct, _ in sorted(cards.items(), key=prioritize)[:limit]:
        try:
            if direct not in cache:
                final, soup = client.get(direct, js)
                if not re.search(site.PATTERN, urlsplit(final).path):
                    raise Incident('erreur', 'Fiche redirigée, disponibilité à vérifier')
                if re.search(r'annonce (?:a été retirée|n.est plus disponible)', text(soup)[:1200], re.I):
                    raise Incident('indisponible', 'Retrait explicite')
                data = site.detail(soup, final)
                data.update(site=row['site'], seen=stamp())
                cache[direct] = data
            listings.append(dict(cache[direct], search=row['url']))
            state['details'] += 1
        except Exception as exc:
            code = getattr(exc, 'status', 'erreur')
            reason = getattr(exc, 'reason', type(exc).__name__)
            if reason == 'HTTP 410':
                code = 'indisponible'
            state['incidents'].append(dict(url=direct, status=code, reason=reason))
            if code in ('acces_bloque', 'compte_requis', 'javascript_requis'):
                break
    if not state['reason']:
        if state['details']:
            state['status'] = 'ok'
            if state['incidents']:
                state['reason'] = 'Fiches partiellement lisibles'
        else:
            issue = state['incidents'][0]
            state.update(status=issue['status'], reason=issue['reason'])
    return state, listings


def collect(selected, pages, limit, browser, main_only=False):
    groups = defaultdict(list)
    for row in entries():
        site = SITES.get(row['site'])
        if selected and (not site or site.__name__.split('.')[1] not in selected):
            continue
        if main_only and row['type'] == 'recherche_locale':
            continue
        groups[row['site']].append(row)

    def visit(rows):
        client, cache, result = Client(), {}, []
        try:
            for row in rows:
                state, listings = scan(row, SITES.get(row['site']), client, pages, limit, browser, cache)
                result.append((state, listings))
                if state['status'] == 'acces_bloque' or any(
                        i['status'] == 'acces_bloque' for i in state['incidents']):
                    for other in rows[len(result):]:
                        result.append((dict(state, index=other['index'], url=other['url'],
                                            pages=0, links=[], details=0, incidents=[], status='acces_bloque',
                                            reason='Collecte suspendue après blocage du site'), []))
                    break
        finally:
            client.close()
        return result

    with ThreadPoolExecutor(3) as pool:
        return [pair for result in pool.map(visit, groups.values()) for pair in result]
