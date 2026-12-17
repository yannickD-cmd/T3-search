import json
import sqlite3
import uuid
from urllib.parse import urlsplit
from collections import defaultdict

from .collect import stamp
from .evaluate import assess, NO, YES
from .http import clean
from .registry import ROOT


def dump(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True)


def publication_key(d):
    if d['site'] == 'Century 21' and urlsplit(d['url']).hostname != 'www.century21.fr':
        return d['site'] + ':' + clean(d['url'])
    return d['site'] + ':' + (d.get('ref') or clean(d['url']))


def same(a, b):
    if a['site'] == b['site'] and (a['site'] != 'Century 21' or
                                   urlsplit(a['url']).hostname == urlsplit(b['url']).hostname):
        return False
    if a.get('shared_ref') and a['shared_ref'] == b.get('shared_ref'):
        return True
    return all(a.get(k) and a[k] == b.get(k) for k in ('postal', 'address', 'floor', 'area', 'rooms', 'photo'))


def close(a, b):
    return all(a.get(k) and a[k] == b.get(k) for k in ('postal', 'area', 'total'))


def primary(items):
    return min((d for d in items if d['status'] != NO), default=None,
               key=lambda d: (d['status'] != YES, d['total'] is None, d['total'] or 0, d['url']))


def summary(items):
    best = primary(items)
    if not best:
        return None
    differences = {k: sorted({str(d[k]) for d in items if d.get(k) is not None})
                   for k in ('total', 'postal', 'rooms', 'beds', 'area')}
    return dict(best, links=sorted({d['url'] for d in items}),
                differences={k: v for k, v in differences.items() if len(v) > 1})


def change(old, new):
    before, after = primary(old), primary(new)
    if after is None:
        return None
    if before is None:
        return 'Entrée dans le budget' if any(
            x['criteria']['budget'][0] == NO for x in old) else 'Nouvelle piste'
    a, b = before['total'], after['total']
    if a is not None and b is not None and b < a:
        return f'Baisse de {(a-b)/100:.2f} €'
    if before['status'] != YES and after['status'] == YES:
        return 'Offre confirmée'
    previous = {d['url']: d for d in old}
    if a != b and after['url'] in previous and previous[after['url']]['total'] != b:
        return 'Loyer modifié'
    for d in new:
        prev = previous.get(d['url'])
        if prev and any(prev.get(k) != d.get(k) for k in ('dossier', 'availability', 'beds', 'parking', 'address')):
            return 'Fiche modifiée'


class Store:
    def __init__(self, path, dsn=None):
        self.pg = bool(dsn)
        if self.pg:
            import psycopg
            host = psycopg.conninfo.conninfo_to_dict(dsn).get('host')
            tls = {'sslmode': 'prefer' if host == '127.0.0.1' else 'require'}
            if host and host.endswith('.supabase.com'):
                tls = {'sslmode': 'verify-full', 'sslrootcert': str(ROOT / 'supabase/prod-ca-2021.crt')}
            self.db = psycopg.connect(dsn, **tls, connect_timeout=12, prepare_threshold=None)
            self.db.execute('set search_path to veille_t3')
            self.db.execute('select 1 from runs limit 1')
            self.db.commit()
        else:
            self.db = sqlite3.connect(path)
            self.db.execute('pragma foreign_keys=on')
            for migration in sorted((ROOT / 'migrations/sqlite').glob('*.sql')):
                self.db.executescript(migration.read_text('utf8'))

    def sql(self, query, *params):
        return self.db.execute(query.replace('?', '%s') if self.pg else query, params)

    def recent_attempts(self):
        """Relire les URL découvertes mais pas encore visitées avant les fiches récentes."""
        recent = {}
        for started, coverage in self.sql('select started, coverage from runs order by started desc limit 30'):
            for state in json.loads(coverage):
                for url in state.get('attempted', []):
                    recent.setdefault(url, started)
        if self.pg:
            self.db.commit()  # Pas de transaction ouverte pendant les requêtes réseau.
        return recent

    def watch(self):
        groups = defaultdict(list)
        for payload, in self.sql('select payload from publications where active=1'):
            data = json.loads(payload)
            if data['status'] != NO:
                groups[data['site']].append(data)
        for items in groups.values():
            items.sort(key=lambda d: d.get('checked_at', ''))
        self.db.commit()
        return groups

    def record(self, pairs, queue_mail=False):
        run = uuid.uuid4().hex
        states = [s for s, _ in pairs]
        if self.pg:
            self.sql('select pg_advisory_xact_lock(9424094)')
        else:
            self.sql('begin immediate')
        self.sql('insert into runs values(?,?,?)', run, stamp(), dump(states))
        old, current, keys = defaultdict(list), defaultdict(dict), {}
        for key, home, active, payload in self.sql('select key_id,home,active,payload from publications'):
            keys[key] = home
            if active:
                data = json.loads(payload)
                current[home][key] = data
                old[home].append(data)

        touched, seen = set(), set()
        for state, listings in pairs:
            for d in listings:
                key = publication_key(d)
                if key in seen:
                    continue
                seen.add(key)
                data = dict(d, **assess(d))
                home = keys.get(key)
                if not home:
                    matches = [h for h, items in current.items() if any(same(data, x) for x in items.values())]
                    home = matches[0] if len(matches) == 1 else uuid.uuid4().hex
                previous = current[home].get(key)
                payload = dump(data)
                self.sql("""insert into publications(key_id,home,source,url,first_seen,last_seen,active,payload)
                         values(?,?,?,?,?,?,1,?)
                         on conflict(key_id) do update set last_seen=excluded.last_seen,
                         active=1,payload=excluded.payload,url=excluded.url""",
                         key, home, d['site'], d['url'], d['seen'], d['seen'], payload)
                if previous is None or any(previous.get(k) != v for k, v in data.items() if k not in ('seen', 'search')):
                    self.sql('insert into versions values(?,?,?)', run, key, payload)
                touched.add(home)
                current[home][key] = data
        checks = {(s['site'], c['url']): (s['at'], c) for s in states for c in s.get('rechecks', [])}
        gone = {(s['site'], i['url']): i for s in states for i in s['incidents'] if i['status'] == 'indisponible'}
        for home, items in current.items():
            for key, data in list(items.items()):
                identity = data['site'], data['url']
                if key in seen or (identity not in checks and identity not in gone):
                    continue
                first_missing = 'disappeared_at' not in data
                if identity in checks:
                    at, check = checks[identity]
                    data.setdefault('disappeared_at', at)
                    if check['status'] != 'à vérifier':
                        data['checked_at'] = check['at']
                    data['check_status'] = check['status']
                removed = identity in gone
                if removed:
                    incident = gone[identity]
                    data.update(availability='indisponible', unavailable_at=incident.get('at') or stamp(),
                                withdrawal=incident)
                    del items[key]
                payload = dump(data)
                self.sql('update publications set active=?,payload=? where key_id=?', int(not removed), payload, key)
                if removed or first_missing:
                    self.sql('insert into versions values(?,?,?)', run, key, payload)
        for home in sorted(touched):
            items = list(current[home].values())
            kind = change(old[home], items)
            if kind:
                event = summary(items)
                if queue_mail and kind in ('Nouvelle piste', 'Entrée dans le budget'):
                    event['email_requested'] = True
                event['possible_duplicate'] = any(close(event, other)
                    for h, group in current.items() if home != h for other in group.values())
                self.sql('insert into events(run_id,home,kind,payload) values(?,?,?,?)',
                         run, home, kind, dump(event))
        self.db.commit()
        return run

    def source_metrics(self, pairs, run):
        """Mesurer uniquement les fiches du lot, rapprochées de l'inventaire actif."""
        groups, keys = defaultdict(list), set()
        for state, items in pairs:
            groups[state['site']].append(state)
            keys.update(publication_key(d) for d in items)
        seen, homes, contributors = defaultdict(set), defaultdict(set), defaultdict(set)
        for key, home, payload in self.sql('select key_id,home,payload from publications where active=1'):
            data = json.loads(payload)
            site = data['site']
            if key in keys:
                seen[site].add(key)
            if data['status'] != NO:
                contributors[home].add(site)
                if key in keys:
                    homes[site].add(home)
        previous = defaultdict(list)
        for coverage, in self.sql('select coverage from runs where id <> ? order by started desc limit 30', run):
            batch = defaultdict(list)
            for state in json.loads(coverage):
                batch[state['site']].append(state)
            for site, states in batch.items():
                previous[site].append(states)
        metrics = {}
        for site, states in groups.items():
            success, failures = None, 0
            for batch in [states] + previous[site]:
                valid = [s['at'] for s in batch if s['details'] or s['status'] == 'vide_confirme']
                if valid:
                    success = max(valid)
                    break
                failures += 1
            metrics[site] = dict(last_checked_at=max(s['at'] for s in states), last_success_at=success,
                                 consecutive_failures=failures, listings_found=len(seen[site]),
                                 candidates=len(homes[site]),
                                 unique_listings=sum(len(contributors[h]) == 1 for h in homes[site]))
        return metrics

    def pending(self):
        return [dict(run=r, home=h, kind=k, listing=json.loads(p)) for r, h, k, p in
                self.sql('select run_id,home,kind,payload from events where reported is null order by run_id,home')]

    def acknowledge(self, events):
        for event in events:
            self.sql('update events set reported=? where run_id=? and home=? and reported is null',
                     stamp(), event['run'], event['home'])
        self.db.commit()
