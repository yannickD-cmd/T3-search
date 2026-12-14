"""Comparaison publique bornée, sans accès à la base ni au profil utilisateur."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import time

from veille.collect import SITES, scan, stamp
from veille.evaluate import assess
from veille.http import Client
from veille.registry import entries


SAMPLE = ('bienici', 'inli', 'cdc_habitat', 'orpi', 'citya', 'sergic')
FIELDS = ('postal', 'rooms', 'beds', 'area', 'cc', 'hc', 'charges', 'mandatory', 'published')


def read(row, channel):
    client = Client(channel=channel)
    try:
        state, listings = scan(row, SITES[row['site']], client, 1, 2, True, {}, chromium_only=True)
        values = {d['url']: {**{k: d.get(k) for k in FIELDS}, 'total': assess(d)['total']}
                  for d in listings}
        return dict(version=client.browser.version if client.browser else None, mode=state['mode'],
                    status=state['status'], reason=state['reason'], at=state['at'],
                    links=sorted(set(state['links'])), values=values)
    finally:
        client.close()


def compare(row):
    result = dict(site=row['site'], index=row['index'], chrome=read(row, 'chrome'))
    first = result['chrome']
    # Une comparaison n'est jamais une tentative de reprise après refus.
    if first['status'] not in ('ok', 'vide_confirme'):
        return result
    time.sleep(1.2)
    second = result['chromium'] = read(row, None)
    a, b = first['values'], second['values']
    result['common_links'] = len(set(first['links']).intersection(second['links']))
    result['common'] = sorted(a.keys() & b.keys())
    result['differences'] = {url: [k for k in a[url] if a[url][k] != b[url][k]]
                             for url in result['common'] if a[url] != b[url]}
    return result


def report(results):
    lines = ['# Comparaison Chrome et Chromium', '',
             'Première page publique, au plus deux fiches par site et par navigateur. '
             'Les valeurs sont comparées uniquement à URL identique. Un tiret indique un test non effectué.',
             '', 'Site | Navigateur | Version | Liens | Fiches | Loyers CC connus | État',
             '---|---|---|---:|---:|---:|---']
    for r in results:
        for engine in ('chrome', 'chromium'):
            d = r.get(engine)
            if not d:
                lines.append(f"{r['site']} | {engine} | – | – | – | – | Test interrompu")
                continue
            rents = sum(v['total'] is not None for v in d['values'].values())
            lines.append(f"{r['site']} | {engine} | {d['version']} | {len(d['links'])} | "
                         f"{len(d['values'])} | {rents} | {d['reason'] or d['status']}")
    pairs = [r for r in results if 'chromium' in r and r['chromium']['status'] in ('ok', 'vide_confirme')]
    totals = [sum(len(r[e][field]) for r in pairs) for field in ('links','values') for e in ('chrome','chromium')]
    common = sum(len(r['common']) for r in pairs)
    shared = sum(r['common_links'] for r in pairs)
    differences = sum(len(r['differences']) for r in pairs)
    summary = (f"Chrome / Chromium · {len(pairs)}/{len(results)} sites comparables · "
               f"{totals[0]}/{totals[1]} liens ({shared} communs) · {totals[2]}/{totals[3]} fiches · "
               f"{common} comparées · {differences} avec écart")
    lines.extend(['', summary, '', 'La comparaison porte sur le code postal, les pièces, les chambres, la surface, le '
                  'loyer CC et HC, charges, suppléments, prix publié et total calculé.'])
    return '\n'.join(lines) + '\n', summary, common


def main():
    rows = {r['slug']: r for r in entries() if r['type'] != 'recherche_locale'}
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(compare, [rows[slug] for slug in SAMPLE]))
    directory = Path('out/comparaison')
    directory.mkdir(parents=True, exist_ok=True)
    markdown, summary, common = report(results)
    print(markdown)
    (directory / 'rapport.md').write_text(markdown, encoding='utf8')
    (directory / 'rapport.json').write_text(json.dumps(dict(at=stamp(), sites=results), indent=2,
                                                        ensure_ascii=False), encoding='utf8')
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf8') as f:
            f.write(markdown)
    if os.getenv('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf8') as f:
            print('summary=' + summary, file=f)
            counts = [f"{r['site']} {len(r['chrome']['values'])}/" +
                      (str(len(r['chromium']['values'])) if 'chromium' in r else '–') for r in results]
            print('counts=' + ' · '.join(counts), file=f)
    if not common:
        raise SystemExit('Aucune fiche commune vérifiable')


if __name__ == '__main__':
    main()
