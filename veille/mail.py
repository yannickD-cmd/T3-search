"""Un récapitulatif privé par passage planifié, indépendant du rapport."""
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
import json
import os
import smtplib
import ssl

from .collect import stamp
from .evaluate import assess, YES, NO, UNKNOWN
from .history import Store


def pending(db):
    since = (datetime.now(timezone.utc) - timedelta(hours=36)).isoformat(timespec='seconds')
    query = """select e.run_id,e.home,e.payload,p.payload from events e
               join runs r on r.id=e.run_id
               join publications p on p.home=e.home and p.active=1
               where e.notified is null and r.started>=? order by r.started,p.url"""
    for run, home, event, current in db.sql(query, since):
        if not json.loads(event).get('email_requested'):
            continue
        d = json.loads(current)
        if d.get('disappeared_at') or d.get('render_differences'):
            continue
        result = assess(d)
        if result['status'] != NO and result['total'] and all(
                result['criteria'][k][0] == YES for k in ('budget', 'ville', 'logement', 'pièces')):
            yield run, home, dict(d, **result)


def deliver(db, user, password, recipient):
    if db.pg:
        db.sql('select pg_advisory_xact_lock(9424094)')
    else:
        db.sql('begin immediate')
    try:
        events = list(pending(db))
        if not events:
            return 0
        homes = {}
        for _, home, d in events:
            homes.setdefault(home, d)
        lines = []
        for d in homes.values():
            unknown = [k for k, v in d['criteria'].items() if v[0] == UNKNOWN]
            lines.extend([f"{d.get('town') or d['postal']} · {d['total']/100:.2f} € CC · "
                          f"{d.get('area') or '?'} m² · {d.get('beds') or '?'} chambres",
                          'À vérifier — ' + ', '.join(unknown) if unknown else 'Critères confirmés',
                          d['url'], ''])
        msg = EmailMessage()
        msg['From'], msg['To'] = user, recipient
        msg['Subject'] = f"Veille T3 · {len(homes)} offre(s) à consulter"
        msg.set_content('\n'.join(lines))
        with smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=30, context=ssl.create_default_context()) as server:
            server.login(user, password)
            if server.send_message(msg, from_addr=user, to_addrs=[recipient]):
                raise RuntimeError('Destinataire refusé')
            sent = stamp()
            for run, home in {(r, h) for r, h, _ in events}:
                db.sql('update events set notified=? where run_id=? and home=? and notified is null',
                       sent, run, home)
            db.db.commit()
        return len(homes)
    finally:
        db.db.rollback()


if __name__ == '__main__':
    user, password = os.getenv('SMTP_USER'), os.getenv('SMTP_PASSWORD')
    if not user or not password:
        print('::warning::Alertes inactives. Configurer SMTP_USER et SMTP_PASSWORD.')
        raise SystemExit(0)
    try:
        db = Store(None, os.environ['DATABASE_URL'])
        try:
            print(deliver(db, user, password, os.getenv('ALERT_TO') or user), 'offre(s) envoyée(s)')
        finally:
            db.db.close()
    except Exception as exc:
        raise SystemExit('::error::Échec des alertes Gmail — ' + type(exc).__name__) from None
