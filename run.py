"""Point d'entrée partagé par les essais locaux et GitHub Actions."""
import argparse
import os
from pathlib import Path
import sys
import json

from veille.collect import collect, SITES
from veille.history import Store
from veille.report import write


def positive(value):
    if not 1 <= int(value) <= 100:
        raise argparse.ArgumentTypeError('Choisir entre 1 et 100')
    return int(value)


def progress(name, states):
    statuses = ', '.join(sorted({s['status'] for s in states}))
    print(f"{name} · {len(states)} recherches · {sum(s['details'] for s in states)} fiches · {statuses}", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--sites', nargs='+', choices=sorted(m.__name__.split('.')[1] for m in SITES.values()))
    parser.add_argument('--pages', type=positive, default=5)
    parser.add_argument('--limit', type=positive, help='Fiches par recherche (40, 100 pour le 94 de Century 21)')
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--http-only', action='store_true')
    modes.add_argument('--chromium-only', action='store_true')
    parser.add_argument('--main-only', action='store_true')
    parser.add_argument('--out', type=Path, default=Path('out/veille'))
    parser.add_argument('--sqlite', action='store_true', help='Ignorer DATABASE_URL')
    parser.add_argument('--replay', action='store_true', help='Rejouer les mêmes données en SQLite')
    parser.add_argument('--defer', action='store_true', help='Attendre la publication avant acquittement')
    parser.add_argument('--ack', action='store_true')
    args = parser.parse_args()
    secret = os.environ.pop('DATABASE_URL', None)
    dsn = None if args.sqlite else secret
    if os.getenv('GITHUB_EVENT_NAME') == 'schedule' and not dsn:
        parser.error('DATABASE_URL est obligatoire pour la veille planifiée')
    if dsn and args.replay:
        parser.error('Utiliser --sqlite pour la relecture')
    args.out.mkdir(parents=True, exist_ok=True)
    label = 'Supabase' if dsn else 'essai SQLite local'
    print(label)
    try:
        db = Store(args.out / 'history.sqlite', dsn)
    except Exception as exc:
        print('Connexion ou migration à vérifier', type(exc).__name__, file=sys.stderr)
        return 2
    try:
        if args.ack:
            db.acknowledge(json.loads((args.out / 'rapport.json').read_text('utf8'))['events'])
            return 0
        pairs = collect(args.sites, args.pages, args.limit, not args.http_only, args.main_only,
                        recent=db.recent_attempts(), watch=db.watch(), chromium_only=args.chromium_only,
                        max_seconds=45 * 60 if os.getenv('GITHUB_ACTIONS') else None, progress=progress)
        run = db.record(pairs, queue_mail=os.getenv('GITHUB_EVENT_NAME') == 'schedule')
        events = db.pending()
        ok = write(args.out, run, pairs, events, label, db.source_metrics(pairs, run))
        print(len(events), 'événements,', sum(s['details'] for s, _ in pairs), 'lectures de fiches')
        if not args.defer:
            db.acknowledge(events)
        if args.replay:
            db.record(pairs)
            if db.pending():
                raise RuntimeError('Doublon à la relecture')
            print('Relecture identique sans doublon')
        return 0 if ok else 2
    finally:
        db.db.close()


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        print('Veille interrompue', type(exc).__name__, file=sys.stderr)
        sys.exit(2)
