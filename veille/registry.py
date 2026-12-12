import csv
import json
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
PILOT = json.loads((ROOT / 'pilote.json').read_text('utf8'))
SOURCES = {p.parent.name: json.loads(p.read_text('utf8'))
           for p in (ROOT / 'sites').glob('*/source.json')}
BY_NAME = {s['site']: slug for slug, s in SOURCES.items()}


def entries():
    with (ROOT / 'sources-t3-59.csv').open(encoding='utf-8-sig', newline='') as f:
        for index, row in enumerate(csv.DictReader(f), 1):
            url = row['url_pilote'] or row['url_recherche']
            slug = BY_NAME[row['site']]
            source = SOURCES[slug]
            if index not in source['rows'] or urlsplit(url).netloc not in source['hosts']:
                raise ValueError(f'Vérifier sites/{slug}/source.json et la ligne {index}')
            yield dict(row, index=index, url=url, slug=slug)
