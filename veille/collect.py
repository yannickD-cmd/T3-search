from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from importlib import import_module
import re
import time
from urllib.parse import urljoin, urlsplit

from .extract import prioritize, text
from .evaluate import assess, NO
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
    tag = soup.select_one('base[href]')
    document_base = urljoin(base, tag['href']) if tag else base
    if not local(document_base, base):
        document_base = base
    for a in soup.select('a[href]'):
        url = clean(urljoin(document_base, a['href']))
        if not local(url, base):
            continue
        path = urlsplit(url).path
        if re.search(site.PATTERN, path) and (not hasattr(site, 'is_detail') or site.is_detail(url)):
            if getattr(site, 'STRIP_QUERY', getattr(site, 'BROWSER', False)):
                url = url.split('?')[0]
            label = site.card(a) if hasattr(site, 'card') else text(a)
            if len(label) > len(found.get(url, '')) or url not in found:
                found[url] = label
        elif hasattr(site, 'next_page'):
            if site.next_page(a, url, number):
                following = url
        elif re.search(rf'(?:[?&](?:page|p)=|/page-){number + 1}(?:/|&|$)', url):
            following = url
        elif getattr(site, 'PAGE', '') and text(a) == str(number + 1) and re.search(
                site.PAGE.format(page=number + 1), url):
            following = url
    return found, following


STOP = {'acces_bloque', 'compte_requis', 'indisponible'}


def search_page(site, client, url, number, modes, state):
    """Unir les résultats statiques et rendus, même si HTTP a trouvé des liens."""
    cards, following, loaded = {}, None, False
    empty = False
    for js in modes:
        before = getattr(client, 'search_attempts', 0)
        try:
            target, soup = client.get(url, js, search=True)
            if urlsplit(target).path == '/' and urlsplit(url).path != '/':
                raise Incident('erreur', 'Page générique')
            found, nxt = links(site, soup, target, number)
            loaded = True
            for link, label in found.items():
                if link not in cards or len(label) > len(cards[link]):
                    cards[link] = label
            if js:
                state['browser_pages'] += 1
            following = following or nxt
            if hasattr(site, 'is_empty'):
                empty |= site.is_empty(soup)
            else:
                empty |= bool(getattr(site, 'EMPTY', None) and site.EMPTY in text(soup))
        except Incident as exc:
            if exc.status in STOP or exc.reason in ('Temps de collecte écoulé', 'Redirection hors site') or len(modes) == 1:
                raise
            if exc.reason.startswith('HTTP ') and not cards:
                raise
            state['incidents'].append(dict(url=url, status=exc.status, reason=exc.reason))
        finally:
            if js and isinstance(before, int):
                state['browser_attempts'] += getattr(client, 'search_attempts', 0) - before
    if not loaded:
        last = state['incidents'][-1]
        raise Incident(last['status'], last['reason'])
    return cards, following, empty


def read_detail(site, client, direct, js, label):
    final, soup = client.get(direct, js)
    return parse_detail(site, final, soup, label)


def parse_detail(site, final, soup, label):
    if not re.search(site.PATTERN, urlsplit(final).path):
        raise Incident('erreur', 'Fiche redirigée, disponibilité à vérifier')
    notice = re.search(r"\b(?:annonce|ce bien|ce logement|cet appartement) (?:a été retirée?|n['’]est plus disponible|est indisponible|a déjà été loué[e]?)\b",
                       text(soup)[:1200], re.I)
    if notice:
        raise Incident('indisponible', notice.group())
    if hasattr(site, 'from_card'):
        return site.from_card(soup, final, label)
    return site.detail(soup, final)


def missing(data):
    fields = [data.get(k) for k in ('postal', 'rooms', 'area', 'beds')]
    return sum(v is None for v in fields) + 2 * (assess(data)['total'] is None)


def extract_detail(site, client, direct, modes, state, label):
    if len(modes) == 1:
        return read_detail(site, client, direct, modes[0], label)
    initial = None
    try:
        initial = read_detail(site, client, direct, False, label)
    except (ValueError, AttributeError, IndexError, KeyError, TypeError):
        pass  # Le rendu peut fournir les éléments absents du HTML initial.
    if initial and (assess(initial)['status'] == NO or not missing(initial)):
        return initial
    state['browser_details'] += 1
    try:
        rendered = read_detail(site, client, direct, True, label)
    except Exception as exc:
        if not initial or getattr(exc, 'status', '') in STOP or getattr(exc, 'reason', '') == 'HTTP 410':
            raise
        state['incidents'].append(dict(url=direct, status=getattr(exc, 'status', 'erreur'),
                                      reason='Rendu incomplet, fiche HTTP conservée'))
        return initial
    if not initial:
        return rendered
    differences = {k: [initial[k], rendered[k]] for k in
                   ('ref', 'postal', 'area', 'rooms', 'beds', 'cc', 'hc', 'charges', 'mandatory')
                   if initial.get(k) is not None and rendered.get(k) is not None and initial[k] != rendered[k]}
    if differences:
        state['incidents'].append(dict(url=direct, status='erreur', reason='Divergence entre HTTP et Chromium'))
        initial['render_differences'] = differences
        initial.setdefault('alerts', []).append('Données divergentes entre HTTP et Chromium — ' + str(differences))
        return initial
    return rendered if missing(rendered) < missing(initial) else initial


def reading_order(cards, recent, limit):
    """Réserver des places aux T3 locaux, sans affamer les annonces mal renseignées."""
    ranked = {url: prioritize((url, label)) for url, label in cards.items()}
    rotation = sorted(cards, key=lambda u: (recent.get(u, ''), ranked[u]))
    if len(cards) <= limit or limit < 2:
        return rotation
    preferred = [u for u in rotation if ranked[u][:2] == (False, False)]
    return list(dict.fromkeys(preferred[:limit // 2] + rotation))


def scan(row, site, client, pages, limit, browser, cache, recent=None, chromium_only=False, deadline=None):
    js = browser and (chromium_only or getattr(site, 'BROWSER', False))
    modes = (True,) if js else (False, True) if browser else (False,)
    engine = 'chrome' if getattr(client, 'channel', None) == 'chrome' else 'chromium'
    state = dict(index=row['index'], site=row['site'], url=row['url'], at=stamp(),
                 mode=engine if js else 'http+' + engine if browser else 'http',
                 status='non_integre', pages=0, browser_attempts=0, browser_pages=0, browser_details=0, attempted=[],
                 links=[], details=0, incidents=[], reason='Adaptateur à valider', more=False)
    if not site:
        state['mode'] = '—'
        if row['statut'] == 'compte_requis':
            state.update(status='compte_requis', reason='Selon le registre')
        return state, []
    if 'registry_url' in row:
        state['registry_url'] = row['registry_url']
    if getattr(site, 'ACCESS', None):
        status, reason = site.ACCESS
        state.update(mode='manuel', status=status, reason=reason)
        return state, []
    listings, cards, visited = [], {}, set()
    url = row['url']
    state['reason'] = ''
    try:
        for i in range(1, pages + 1):
            if deadline and time.monotonic() >= deadline:
                raise Incident('erreur', 'Temps de collecte écoulé')
            # CDC Habitat peut revenir à l'URL de départ avec une autre page de résultats.
            if url in visited:
                raise Incident('erreur', 'Boucle de pagination')
            visited.add(url)
            found, url, empty = search_page(site, client, url, i, modes, state)
            state['pages'] += 1
            state['more'] = bool(url)
            if not found:
                if i == 1 and empty and not state['incidents']:
                    state['status'] = 'vide_confirme'
                    return state, []
                if getattr(site, 'NO_LINKS', None):
                    raise Incident(*site.NO_LINKS)
                status = 'javascript_requis' if getattr(site, 'BROWSER', False) else 'erreur'
                raise Incident(status, 'Aucun lien extrait, résultat à vérifier')
            if cards and not found.keys() - cards.keys():
                state['more'] = True
                raise Incident('erreur', 'Page répétée sans nouvelle fiche')
            cards.update(found)
            if not url:
                break
    except Exception as exc:
        state.update(status=getattr(exc, 'status', 'erreur'),
                     reason=getattr(exc, 'reason', type(exc).__name__))
        if not cards or state['status'] in STOP:
            state['links'] = list(cards)
            state['more'] = bool(cards) or state['reason'] == 'Temps de collecte écoulé'
            return state, []
    state['links'] = list(cards)
    pending = {u: label for u, label in cards.items() if u not in cache}
    ordered = [u for u in cards if u in cache] + reading_order(pending, recent or {}, limit)
    for direct in ordered:
        label = cards[direct]
        if deadline and time.monotonic() >= deadline:
            state.update(more=True, status='erreur', reason='Temps de collecte écoulé')
            break
        if direct not in cache and len(state['attempted']) >= limit:
            state['more'] = True
            continue
        try:
            if direct not in cache:
                state['attempted'].append(direct)
                if js:
                    state['browser_details'] += 1
                data = extract_detail(site, client, direct, modes, state, label)
                data.update(site=row['site'], seen=stamp())
                cache[direct] = data
            listings.append(dict(cache[direct], search=row['url']))
            state['details'] += 1
        except Exception as exc:
            code = getattr(exc, 'status', 'erreur')
            reason = 'Champs de fiche non reconnus' if isinstance(exc, ValueError) else getattr(exc, 'reason', type(exc).__name__)
            if reason == 'HTTP 410':
                code = 'indisponible'
            state['incidents'].append(dict(url=direct, status=code, reason=reason))
            if code in ('acces_bloque', 'compte_requis'):
                state['more'] = True
                state.update(status=code, reason=reason)
                break
    if not state['reason']:
        if state['details']:
            state['status'] = 'ok'
            if state['incidents']:
                state['reason'] = 'Lecture partielle — ' + state['incidents'][0]['reason']
        else:
            issue = state['incidents'][0]
            state.update(status=issue['status'], reason=issue['reason'])
    return state, listings


def recheck(site, client, result, candidates, limit):
    """Relire les absentes de leur recherche complète, après union des listes."""
    searches = {s['url']: s for s, _ in result if s['status'] in ('ok', 'vide_confirme')
                and not s['more'] and not s['incidents']}
    found = {u for s, _ in result for u in s['links']}
    for data in candidates:
        state = searches.get(data.get('search'))
        url = data['url']
        if not state or url in found or not local(url, state['url']):
            continue
        check = dict(url=url, at=stamp(), status='à vérifier')
        state.setdefault('rechecks', []).append(check)
        if not limit:
            continue
        limit -= 1
        try:
            js = state['mode'] in ('chromium', 'chrome')
            final, soup = client.get(url, js)
            if clean(final) != clean(url):
                raise Incident('erreur', 'Redirection à vérifier')
            parse_detail(site, final, soup, '')
            check['status'] = 'accessible'
        except Exception as exc:
            reason = getattr(exc, 'reason', type(exc).__name__)
            status = 'indisponible' if reason == 'HTTP 410' else getattr(exc, 'status', 'erreur')
            check.update(status=status, reason=reason)
            state['incidents'].append(check)
            if status in ('acces_bloque', 'compte_requis'):
                break


def collect(selected, pages, limit, browser, main_only=False, recent=None, chromium_only=False, max_seconds=None,
            progress=None, watch=None):
    deadline = time.monotonic() + max_seconds if max_seconds else None
    groups = defaultdict(list)
    for row in entries():
        site = SITES.get(row['site'])
        if selected and (not site or site.__name__.split('.')[1] not in selected):
            continue
        if main_only and row['type'] == 'recherche_locale':
            continue
        searches = getattr(site, 'SEARCHES', ()) if row['type'] != 'recherche_locale' else ()
        if searches:
            for url in searches:
                groups[row['site'], urlsplit(url).hostname].append(dict(row, url=url, registry_url=row['url']))
        else:
            groups[row['site'], urlsplit(row['url']).hostname].append(row)

    def visit(rows):
        adapter = SITES.get(rows[0]['site'])
        channel = getattr(adapter, 'BROWSER_CHANNEL', None) if browser and not chromium_only else None
        client, cache, result = Client(deadline=deadline, channel=channel), {}, []
        try:
            for row in rows:
                cap = limit or getattr(adapter, 'DEFAULT_LIMITS', {}).get(row['url'], 40)
                state, listings = scan(row, adapter, client, pages, cap, browser, cache,
                                       recent=recent, chromium_only=chromium_only, deadline=deadline)
                if client.browser is not None:
                    state['browser_version'] = client.browser.version
                result.append((state, listings))
                if state['status'] in ('acces_bloque', 'compte_requis') or any(
                        i['status'] == 'acces_bloque' for i in state['incidents']):
                    stop = 'compte_requis' if state['status'] == 'compte_requis' else 'acces_bloque'
                    for other in rows[len(result):]:
                        result.append((dict(state, index=other['index'], url=other['url'], more=False,
                                            pages=0, links=[], details=0, incidents=[], attempted=[],
                                            browser_pages=0, browser_attempts=0, browser_details=0, status=stop,
                                            reason='Collecte suspendue après demande de connexion' if stop == 'compte_requis'
                                            else 'Collecte suspendue après blocage du site'), []))
                    break
            else:
                if watch and adapter:
                    recheck(adapter, client, result, watch.get(adapter.NAME, []), min(limit or 40, 10))
        finally:
            client.close()
        if progress:
            progress(rows[0]['site'], [s for s, _ in result])
        return result

    def priority(rows):
        site = rows[0]['site']
        if site in ('l’Adresse', 'Lamy') or (site == 'Century 21' and urlsplit(rows[0]['url']).hostname == 'www.century21.fr'):
            return 0
        return 1 if site.startswith('Century 21') else 2

    batches = sorted(groups.values(), key=priority)
    with ThreadPoolExecutor(3) as pool:
        return [pair for result in pool.map(visit, batches) for pair in result]
