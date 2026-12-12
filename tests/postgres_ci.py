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
    store.record([(STATE, [DATA])])
    events = store.pending()
    assert len(events) == expected
    store.acknowledge(events)
    assert store.sql('select count(*) from publications').fetchone()[0] == 1
    store.db.close()
