"""PostgreSQL jetable du service CI, sans secret de production."""
from pathlib import Path
import psycopg
from veille.history import Store
from .test_veille import DATA, STATE

DSN = 'postgresql://postgres:local_ci_only@127.0.0.1:5432/postgres'
with psycopg.connect(DSN) as conn:
    conn.execute('create role anon')
    conn.execute('create role authenticated')
    for path in sorted(Path('supabase/migrations').glob('*.sql')):
        conn.execute(path.read_text('utf8'))

for expected in [1, 0]:
    store = Store(None, DSN)
    store.sql('set role t3_collector')
    assert store.sql("select has_column_privilege(current_user, 'veille_t3.events', 'notified', 'UPDATE')").fetchone()[0]
    assert not store.sql("select has_table_privilege(current_user, 'veille_t3.events', 'DELETE')").fetchone()[0]
    store.record([(dict(STATE, attempted=[DATA['url']]), [
        dict(DATA, area=45, private_marker='omit_this', dossier={'internal':'omit_this'}),
        dict(DATA, ref='small', url=DATA['url'] + '-small', area=44.99),
    ])])
    assert DATA['url'] in store.recent_attempts()
    feed = store.sql('select listings from public.t3_listing_feed').fetchone()[0]
    assert len(feed) == 1 and feed[0]['offers'][0]['url'] == DATA['url']
    assert feed[0]['offers'][0]['rent'] == 120000 and 'omit_this' not in str(feed)
    assert store.sql("select has_table_privilege('anon', 'public.t3_listing_feed', 'SELECT')").fetchone()[0]
    assert not store.sql("select has_table_privilege('anon', 'public.t3_listing_feed', 'INSERT,UPDATE,DELETE')").fetchone()[0]
    assert not store.sql("select has_schema_privilege('anon', 'veille_t3', 'USAGE')").fetchone()[0]
    events = store.pending()
    assert len(events) == expected
    store.acknowledge(events)
    assert store.sql('select count(*) from publications').fetchone()[0] == 2
    store.db.close()
