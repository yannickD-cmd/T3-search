from collections import Counter
import html
import json
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from .evaluate import YES, UNKNOWN
from .extract import CONFIG


def safe(value):
    return html.escape(str(value)).replace('[', '［').replace(']', '］').replace('@', '＠')


def listing(event):
    d = event['listing']
    money = f"{d['total']/100:.2f} € CC" if d['total'] is not None else 'loyer à vérifier'
    dossier = ', '.join(safe(x) for x in d['dossier'].values() if x) or 'conditions non précisées'
    unknown = [k for k, v in d['criteria'].items() if v[0] == UNKNOWN]
    urls = ' · '.join(f'[Fiche {i}](<{url}>)' for i, url in enumerate(d['links'], 1))
    lines = [
        f"### {safe(d.get('town') or d.get('postal') or 'Commune à vérifier')} · {money} · {event['kind']}",
        f"{safe(d['site'])} · {urls} · {d.get('area') or '?'} m² · {d.get('beds') or '?'} chambres  ",
        f"{safe(d.get('district') or 'Quartier inconnu')} ({d.get('precision') or 'localisation imprécise'}) · "
        f"Parking {d.get('parking') or 'inconnu'} · Bail {safe(d.get('lease') or 'à vérifier')}  ",
        f"Matin vers l’école {d['criteria']['matin'][1]} · Soir retour {d['criteria']['soir'][1]}  ",
        f"Dossier — {dossier} · Score {d['score']} (couverture {d['coverage']}/100)  ",
        'À vérifier — ' + ', '.join(unknown) if unknown else '',
    ]
    if event['listing']['possible_duplicate']:
        lines.append('Doublon possible')
    if d['differences']:
        lines.append('Divergences entre fiches — ' + safe(d['differences']))
    if d.get('alerts'):
        lines.append('Indices à vérifier sur la fiche — ' + safe(d['alerts']))
    return '\n'.join(lines)


def write(folder, run, pairs, events, label, metrics=None):
    folder = Path(folder)
    folder.mkdir(exist_ok=True, parents=True)
    states = [s for s, _ in pairs]
    usable = [s for s in states if s['details'] or s['status'] == 'vide_confirme']
    count = len(set(s['site'] for s in usable))
    day = datetime.fromisoformat(states[0]['at']).astimezone(ZoneInfo(CONFIG['timezone'])).date()
    lines = [f"# Veille T3 · {label} · {day}",
             f"Surface minimale — {CONFIG['min_area_m2']:g} m²",
             f"École provisoire — {CONFIG['school']} · {CONFIG['timezone']}"]
    for title, status in (('Offres confirmées et changements', YES), ('Pistes à vérifier', UNKNOWN)):
        section = [listing(e) for e in events if e['listing']['status'] == status]
        lines.extend(['## ' + title, '\n\n'.join(section) if section else 'Aucune nouvelle entrée.'])
    lines.extend(['## Couverture', f'{count}/59 sources avec fiche ou résultat vide confirmé. '
                  f'{len(usable)}/{len(states)} recherches exploitables dans ce lot.',
                  ' · '.join(f'{k} × {v}' for k, v in Counter(x['status'] for x in states).items())])
    priority = [s for s in states if s['site'] == 'l’Adresse']
    if priority:
        urls = {u for s in priority for u in s.get('links', [])}
        target = {u for u in urls if any('-' + cp + '/' in u for cp in CONFIG['towns'])}
        checks = [c for s in priority for c in s.get('rechecks', [])]
        lines.extend(['## Suivi l’Adresse',
                      f"{len(urls)} liens distincts, dont {len(target)} dans les communes suivies selon les URL. "
                      f"{sum(c['status'] == 'indisponible' for c in checks)} retrait(s) confirmé(s) "
                      f"sur {len(checks)} absence(s) en liste."])
        for s in priority:
            if '/thiais-' in s['url'] or '/rungis-' in s['url']:
                lines.append(f"- [{s['url'].split('/')[-1]}](<{s['url']}>) · {s['status']} · "
                             f"{len(s.get('links', []))} lien(s) · {s['details']} lecture(s)")
    limited = [s for s in states if s['more']]
    if limited:
        lines.append(f'Collecte partielle sur {len(limited)} recherches. Des pages ou des fiches restent à lire.')
        for s in limited:
            lines.append(f"- [{safe(s['site'])} nº{s['index']}](<{s['url']}>) — "
                         f"{s['details']} fiches lues sur {len(s.get('links', []))} liens repérés. "
                         "Vérifier la pagination ou les limites.")
    for engine, name in [('chrome', 'Google Chrome'), ('chromium', 'Chromium')]:
        group = [s for s in states if s.get('mode', '').split('+')[-1] == engine]
        if group:
            lines.append(f"{name} — {sum(s.get('browser_attempts', 0) for s in group)} ouvertures de recherche tentées, "
                         f"{sum(s.get('browser_pages', 0) for s in group)} pages de résultats rendues, "
                         f"{sum(s.get('browser_details', 0) for s in group)} lectures de fiches tentées.")
    if not usable:
        lines.append('**Collecte inexploitable.**')
    for s in states:
        if s['reason'] and s['status'] != 'non_integre':
            lines.append(f"- [{safe(s['site'])} nº{s['index']}](<{s['url']}>) — {s['reason']}")
    if metrics:
        lines.extend(['## Contribution des sites',
                      'Fiches distinctes lues et pistes du passage après filtres et rapprochement. '
                      'Une piste exclusive apparaît sur un seul site connu dans la base active. '
                      'Les échecs consécutifs sont calculés sur ce passage et les 30 précédents, '
                      'en ignorant les passages sans contrôle du site.'])
        table = ['Site | Fiches | Pistes | Exclusives | Échecs consécutifs | Dernier succès UTC',
                 '---|---:|---:|---:|---:|---']
        for name, m in sorted(metrics.items(), key=lambda p: (-p[1]['unique_listings'], p[0].casefold())):
            last = (m['last_success_at'] or '—')[:16].replace('T', ' ')
            table.append(f"{safe(name)} | {m['listings_found']} | {m['candidates']} | "
                         f"{m['unique_listings']} | {m['consecutive_failures']} | {last}")
        lines.append('\n'.join(table))
    payload = dict(run=run, label=label, events=events, sources=states, metrics=metrics or {})
    for name, content in [('rapport.md', '\n\n'.join(lines) + '\n'),
                          ('rapport.json', json.dumps(payload, indent=2, ensure_ascii=False))]:
        temp = folder / (name + '.tmp')
        temp.write_text(content, encoding='utf8')
        temp.replace(folder / name)
    return bool(usable)
