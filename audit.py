"""Vérification ponctuelle du registre. Un HTTP 200 ne valide pas un adaptateur."""
import csv
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin
from veille.registry import entries, SOURCES
from veille.collect import SITES
from veille.http import Client, Incident, clean, local


def inspect(group):
    client = Client()
    results = []
    blocked = None
    for row in group:
        url = row['url']
        state = dict(index=row['index'], site=row['site'], url=url,
                     date=datetime.now(timezone.utc).isoformat(), statut='', liens=0, conditions='')
        try:
            if blocked:
                raise blocked
            site = SITES.get(row['site'])
            if getattr(site, 'ACCESS', None):
                raise Incident(*site.ACCESS)
            if row['statut'] == 'compte_requis':
                raise Incident('compte_requis', 'Registre')
            final, soup = client.get(url)
            links = {clean(urljoin(final, a['href'])) for a in soup.select('a[href]')}
            state['liens'] = sum(local(link, final) for link in links)
            state['conditions'] = next((u for u in sorted(links) if local(u, final)
                                        and any(x in u for x in ('/cgu', 'mentions-legales', 'informations-legales'))), '')
            state['statut'] = 'HTML reçu' if state['liens'] else 'aucun lien local'
        except Incident as exc:
            state['statut'] = f'{exc.status} – {exc.reason}'
            if exc.status == 'acces_bloque' and 'Chemin' not in exc.reason:
                blocked = exc
        except Exception as exc:
            state['statut'] = type(exc).__name__
        results.append(state)
    client.close()
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--sites', nargs='+', choices=sorted(SOURCES))
    args = parser.parse_args()
    groups = defaultdict(list)
    for row in entries():
        if args.sites and row['slug'] not in args.sites:
            continue
        groups[row['site']].append(row)
    with ThreadPoolExecutor(3) as pool:
        results = [r for result in pool.map(inspect, groups.values()) for r in result]
    Path('out').mkdir(exist_ok=True)
    with open('out/audit.csv', 'w', encoding='utf8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=results[0])
        writer.writeheader()
        writer.writerows(sorted(results, key=lambda r: r['index']))
    print(len(results), 'URL', len(groups), 'sources')
