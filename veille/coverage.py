"""Reconstituer le bilan public des sources à partir des rapports locaux, sans les fiches."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .collect import SITES
from .registry import ROOT, entries


def build(paths):
    registry = {r['index']: r for r in entries()}
    # Un rapport plus récent remplace les anciennes observations de la même recherche.
    by_id, agencies = {}, {}
    for path in paths:
        report = json.loads(path.read_text(encoding='utf8'))
        batch = defaultdict(list)
        for state in report['sources']:
            idx = state['index']
            if registry[idx]['site'] != state['site']:
                raise ValueError(f'Source inattendue à la ligne {idx}')
            if state['status'] != 'non_integre':
                batch[idx].append(state)
        for idx, states in batch.items():
            if idx not in by_id or states[0]['at'] >= by_id[idx][0]['at']:
                by_id[idx] = states
                name = states[0]['site']
                agencies[name] = report.get('agencies', {}).get(name)
    if registry.keys() != by_id.keys():
        raise ValueError(f'Recherches manquantes : {sorted(registry.keys() - by_id.keys())}')
    for idx, row in registry.items():
        extra = getattr(SITES[row['site']], 'SEARCHES', ()) if row['type'] != 'recherche_locale' else ()
        expected = set(extra or [row['url']])
        if expected != {s['url'] for s in by_id[idx]}:
            raise ValueError(f'Refaire les recherches de la ligne {idx} avant publication')
    rows, directory = [], []
    for name in sorted(SITES, key=str.casefold):
        searches = [s for idx in sorted(by_id) for s in by_id[idx] if s['site'] == name]
        seen = sum(s['details'] for s in searches)
        statuses = {s['status'] for s in searches}
        status = 'fiches' if seen else 'vide_confirme' if statuses == {'vide_confirme'} else searches[0]['status']
        if status == 'vide_confirme' and len(statuses) > 1:
            status = 'erreur'
        if getattr(SITES[name], 'TERMS', None):
            status = 'manuel'
        links = {}
        for s in searches:
            row = registry[s['index']]
            if not s['url'].startswith('https://'):
                raise ValueError(f'Lien de recherche inattendu pour {name}')
            label = row['zone'] or 'Recherche'
            if hasattr(SITES[name], 'ZONES'):
                label = SITES[name].ZONES[s['url']]
            elif name == 'Manda':
                label = 'France'
            elif name == 'Studapart':
                label = 'Appartements' if 'appartement' in s['url'] else 'Entrée studios'
            elif name in ('LogiRep', 'Polylogis Immo'):
                label = 'Prix décroissant' if s['url'].endswith('desc') else 'Prix croissant'
            links[s['url']] = label
            rows.append(dict(id=s['index'], site=name, zone=label, registre=row['url_recherche'], recherche=s['url'],
                             date_utc=s['at'], mode=s['mode'], statut=s['status'], pages=s['pages'],
                             version_navigateur=s.get('browser_version', ''),
                             essais_recherche_navigateur=s.get('browser_attempts', ''),
                             pages_navigateur=s.get('browser_pages', 0), essais_fiches_navigateur=s.get('browser_details', 0),
                             liens=len(s['links']), lectures=s['details'], limite=int(s['more']),
                             raison=s['reason'].replace('ValueError', 'Champs de fiche non reconnus')))
        terms = getattr(SITES[name], 'TERMS', None)
        reasons = dict.fromkeys(s['reason'].split(' — https://')[0] for s in searches if s['reason'])
        directory.append(dict(name=name, status=status, read=seen, terms=terms,
                              reason=' · '.join(reasons).replace('ValueError', 'Champs de fiche non reconnus'),
                              partial=any(s['more'] or s['incidents'] or s['reason'] for s in searches),
                              searches=[dict(label=v, url=k) for k, v in links.items()]))
        if agencies.get(name):
            directory[-1]['coverage'] = agencies[name]
        if any('browser_attempts' in s for s in searches):
            directory[-1]['browserAttempts'] = sum(s.get('browser_attempts', 0) for s in searches)
            if all(s['mode'] == 'chrome' for s in searches):
                directory[-1]['browser'] = 'Google Chrome'
            elif all('chromium' in s['mode'] for s in searches):
                directory[-1]['browser'] = 'Chromium'
    day = datetime.fromisoformat(max(r['date_utc'] for r in rows)).astimezone(ZoneInfo('Europe/Paris')).date()
    return rows, dict(date=day.isoformat(), sources=directory)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('reports', type=Path, nargs='+')
    args = parser.parse_args()
    rows, directory = build(args.reports)
    with (ROOT / 'docs/couverture.csv').open('w', encoding='utf8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda row: row['id']))
    (ROOT / 'frontend/sources.json').write_text(
        json.dumps(directory, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(Counter(s['status'] for s in directory['sources']))


if __name__ == '__main__':
    main()
