from copy import deepcopy
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import uuid
import unittest
from unittest.mock import Mock, patch
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup
import requests
import yaml

from sites.inli import scraper as inli
from sites.cdc_habitat import scraper as cdc
from sites.bienici import scraper as bienici
from sites.square_habitat import scraper as square
from sites.paruvendu import scraper as paruvendu
from sites.le_site_immo import scraper as lesite
from sites.lodgis import scraper as lodgis
from sites.century_21_aars_immo import scraper as aars
from sites.century21 import scraper as century
from veille.registry import entries, ROOT
from veille.http import check, clean, Client, Incident
from veille.collect import scan, links, SITES
from veille.evaluate import assess, CONFIG, UNKNOWN, YES, NO
from veille.history import Store
from veille.report import write, agency_coverage

ROW = next(r for r in entries() if r['site'] == inli.NAME)
LINK = 'https://www.inli.fr/location-appartement-thiais-94320/ref'
STATE = dict(index=44, site=inli.NAME, url=ROW['url'], at='2026-12-13', mode='http',
             status='ok', details=1, incidents=[], reason='', more=False)
DATA = dict(site=inli.NAME, url=LINK, ref='a', seen='2026-12-13', postal='94320',
            rooms=3, beds=2, cc=120000, type='Appartement', area=60, dossier={}, town='Thiais')


def soup(body):
    return BeautifulSoup('<html><body>' + body + '</body></html>', 'html.parser')


class Cases(unittest.TestCase):
    def test_century_searches_and_card(self):
        for site in (century, SITES['l’Adresse']):
            self.assertTrue(set(CONFIG['towns'].values()) <= set(site.ZONES.values()))
        path = '/trouver_logement/detail/123/'
        page = soup(f'<div class="c-the-property-thumbnail-with-content">FRESNES 94 3 pièces'
                    f'<a href="{path}"></a><a href="{path}?came_from=/annonces/">Voir le détail</a></div>')
        cards, _ = links(century, page, century.BASE, 1)
        self.assertEqual(list(cards), ['https://www.century21.fr'+path])
        self.assertIn('FRESNES 94 3 pièces', next(iter(cards.values())))

    def test_agency_location_and_multiple_publications(self):
        store = Store(':memory:')
        self.addCleanup(store.db.close)
        path = '/trouver_logement/detail/123/'
        url = 'https://www.century21eureka.com'+path
        page = soup('L’Haÿ-les-Roses (94240) <h1>Appartement F3 à louer 3 pièces 68 m²</h1>'
                    'Ref : 27866 1 199 € par mois charges comprises 2 chambres Agence Fresnes (94260)')
        local = dict(century.detail(page, url), site=century.NAME, seen=DATA['seen'])
        self.assertEqual(local['postal'], '94240')
        central = dict(local, url='https://www.century21.fr'+path)
        state = dict(STATE, site=century.NAME, links=[url,central['url']])
        pairs = [(state,[central,local]), (state,[central])]
        store.record(pairs)
        self.assertEqual(store.sql('select count(*),count(distinct home) from publications').fetchone(), (2,1))
        self.assertEqual(set(store.pending()[0]['listing']['links']),set(state['links']))
        self.assertEqual(agency_coverage(pairs)[century.NAME]['towns'], {'L’Haÿ-les-Roses':2})

    def test_inventory(self):
        rows = list(entries())
        self.assertEqual((len(rows), len({r['site'] for r in rows})), (82, 59))
        ids = [(r['site'], r['url_recherche']) for r in rows]
        self.assertEqual(hashlib.sha256(str(ids).encode()).hexdigest(),
                         '3eb4cdb59c3be37cbfc5bb93aa27b08879206a0768cce78990f6df88e2a60a42')
        self.assertEqual(set(SITES), {s for s, _ in ids})

    def test_budget(self):
        for inputs, expected in [({}, YES), ({'cc': 120001}, YES), ({'cc': 130000}, YES),
                                 ({'cc': 130001}, NO), ({'mandatory': 10000}, YES), ({'mandatory': 10001}, NO),
                                 ({'cc': None, 'hc': 119000}, UNKNOWN),
                                 ({'cc': None, 'hc': 130001}, NO),
                                 ({'cc': None, 'hc': 110000, 'charges': 10000}, YES)]:
            self.assertEqual(assess(dict(DATA, **inputs))['criteria']['budget'][0], expected)
        old_budget = dict(CONFIG, budget=120000)
        self.assertEqual(assess(DATA, old_budget)['criteria']['budget'][0], YES)
        self.assertEqual(assess(dict(DATA, cc=120001), old_budget)['criteria']['budget'][0], NO)
        above = dict(DATA, cc=142900, hc=112500, charges=24500, parking_cc=6000)
        self.assertEqual(assess(above)['status'], NO)
        rounded = dict(DATA, cc=102700, hc=80800, charges=21800)
        self.assertEqual(assess(rounded)['criteria']['budget'][0], UNKNOWN)
        self.assertEqual(assess(dict(DATA, beds=None))['status'], UNKNOWN)
        self.assertEqual(assess(dict(DATA, postal='94000'))['status'], NO)
        self.assertEqual(assess(dict(DATA, excluded='colocation uniquement'))['status'], NO)

    def test_minimum_area(self):
        for area, expected in [(44.99, NO), (45, YES), (45.01, YES), (None, UNKNOWN), (0, UNKNOWN)]:
            with self.subTest(area=area):
                result = assess(dict(DATA, area=area))
                self.assertEqual(result['criteria']['surface'][0], expected)
                self.assertEqual(result['status'] == NO, expected == NO)
        self.assertEqual(assess(DATA, dict(CONFIG, min_area_m2=61))['status'], NO)

    def test_commute(self):
        routes = [dict(peak=True, minutes=m) for m in (30, 31)]
        cfg = dict(CONFIG, confirmed=True)
        self.assertEqual(assess(dict(DATA, routes=routes), cfg)['status'], UNKNOWN)
        item = dict(DATA, routes=routes, precision='adresse')
        self.assertEqual(assess(item)['status'], UNKNOWN)
        self.assertEqual(assess(item, cfg)['status'], NO)
        routes[1]['minutes'] = 30
        self.assertEqual(assess(item, cfg)['status'], YES)

    def test_inli_no_double_count(self):
        s = soup('<title>Appartement (94240)</title><h1>Appartement de 61.4 m²</h1>'
                 '3 pièces 1 247 € cc/mois Loyer hors charges 970 € Provisions de charges 217 € '
                 'Loyer stationnement charges comprises 60 € Dépôt de garantie 1 030 € 2 chambres')
        d = inli.detail(s, LINK)
        self.assertEqual((d['parking_cc'], d['charges'], d['beds'], assess(d)['total']), (6000, 21700, 2, 124700))

    def test_inli_gallery(self):
        body = '<title>Appartement (94240)</title><h1>Appartement 3 pièces de 61 m²</h1>'
        body += '<img src="https://example.org/other">'
        body += ''.join(f'<img class="advert-carousel-image" src="https://example.org/{i}">' for i in [1, 1, 2])
        d = inli.detail(soup(body), LINK)
        self.assertEqual(d['photo'], 'https://example.org/1')
        self.assertEqual(d['photos'], ['https://example.org/1', 'https://example.org/2'])

    def test_cdc_price_and_location(self):
        s = soup('<title>Location appartement</title><h1>3 pièces - 1er étage - 62m²</h1>'
                 '1299,99 € 2 RUE DU TEST - THIAIS (94320) Ref : A-42 '
                 'Loyer charges comprises 1299,99 € / mois Parking obligatoire en sus 15 € par mois')
        d = cdc.detail(s, LINK)
        self.assertEqual((d['cc'], d['postal'], d['ref'], d['mandatory']), (129999, '94320', 'A-42', 1500))
        self.assertEqual(assess(d)['status'], NO)

    def test_reference_before_price(self):
        page = soup('Thiais (94320) <h1>Appartement F2 à louer 2 pièces</h1>'
                    'Ref : 27866 975,88 € par mois charges comprises')
        self.assertEqual(aars.detail(page, LINK)['cc'], 97588)

    def test_shared_agency_ref(self):
        body = ('Réf. 27892 APPARTEMENT <h1>Appartement 3 pièces</h1> Orly (94310) '
                '1 207 € / mois charges comprises sur le site century21.fr')
        self.assertNotIn('shared_ref', lesite.detail(soup(body), LINK))
        agency = lesite.detail(soup(body + ' C2 Century 21 Thiais'), LINK)
        self.assertEqual(agency['shared_ref'], 'century21:202_761_27892')

    def test_villejuif_conditions(self):
        page = soup('<h1>Appartement 3 pièces</h1> Villejuif (94800) 1 300 € / mois charges comprises '
                    'seuls frais 290 € sur dossier complet Annonce publiée le 16 octobre 2024')
        d = lesite.detail(page, LINK)
        self.assertEqual((d['fees'], assess(d)['total']), (29000, 130000))
        self.assertIn('2024', d['availability'])
        page = soup('<title>58 m²</title><h1>Appartement 2 chambres Villejuif (94800)</h1>'
                    '1 300 € /mois (Charges comprises) Disponible à partir du 31-12-2026 '
                    'Durée de location : min 1 mois max 12 mois Ménage inclus Garage Ordinateur')
        d = lodgis.detail(page, 'https://www.lodgis.com/LPA20473-test')
        self.assertEqual(d['lease'], 'min 1 mois max 12 mois')
        self.assertIn('31-12-2026', d['availability'])
        self.assertIsNone(d['parking'])

    def test_workflow_lists_all_sites(self):
        doc = yaml.safe_load((ROOT / '.github/workflows/veille.yml').read_text('utf8'))
        triggers = doc.get('on', doc.get(True))
        options = triggers['workflow_dispatch']['inputs']['site']['options']
        self.assertEqual(set(options), {'tous', 'agences_prioritaires'} | {m.__name__.split('.')[1] for m in SITES.values()})

    def test_empty_js_and_square(self):
        client = Mock()
        client.get.return_value = (ROW['url'], soup('<script></script>'))
        self.assertEqual(scan(ROW, bienici, client, 1, 1, False, {})[0]['status'], 'javascript_requis')
        listing = soup('<a href="/annonces/location/bien/appartement/immobilier/ile-de-france-11">Région</a>' + square.EMPTY)
        client.get.return_value = (ROW['url'], listing)
        self.assertEqual(scan(ROW, square, client, 1, 1, False, {})[0]['status'], 'vide_confirme')

    def test_redirect(self):
        client = Mock()
        client.get.side_effect = [(ROW['url'], soup(f'<a href="{LINK}">voir</a>')), (ROW['url'], soup(''))]
        state, items = scan(ROW, inli, client, 1, 1, False, {})
        self.assertFalse(items)
        self.assertIn('redirigée', state['reason'])

    def test_block_and_login(self):
        for code, path, status in [(429, '/', 'acces_bloque'), (200, '/login', 'compte_requis')]:
            with self.assertRaises(Incident) as ctx:
                check(code, path, soup(''))
            self.assertEqual(ctx.exception.status, status)

    def test_timeout_and_retry_after(self):
        client = Client()
        client.session.get = Mock(side_effect=requests.Timeout())
        with patch.object(client, 'wait'), self.assertRaises(Incident):
            client.request(LINK)
        self.assertEqual(client.session.get.call_count, 2)
        client.session.get = Mock(return_value=Mock(status_code=429, headers={'Retry-After': '60'}))
        with patch.object(client, 'wait'), self.assertRaises(Incident):
            client.request(LINK)
        self.assertEqual(client.session.get.call_count, 1)
        client.close()

    def test_canonical_and_page(self):
        self.assertEqual(clean(LINK + '?utm_source=s&id=42#x'), LINK + '?id=42')
        s = soup('<a href="?page=2">2</a><a href="https://elsewhere.test/fiche">3</a>')
        self.assertEqual(links(inli, s, ROW['url'], 1), ({}, ROW['url'] + '?page=2'))

    def test_paris_schedule(self):
        doc = yaml.safe_load((ROOT / '.github/workflows/veille.yml').read_text('utf8'))
        triggers = doc.get('on', doc.get(True))
        self.assertEqual(triggers['schedule'], [{'cron': '0 7,19 * * *', 'timezone': 'Europe/Paris'}])
        self.assertEqual(triggers['workflow_dispatch']['inputs']['mode']['default'], 'auto')
        self.assertEqual(triggers['workflow_dispatch']['inputs']['site']['default'], 'tous')
        for month, hour in ((1, 6), (7, 5)):
            self.assertEqual(datetime(2027, month, 5, 19, tzinfo=ZoneInfo('Europe/Paris')).astimezone(ZoneInfo('UTC')).hour, hour + 12)
            self.assertEqual(datetime(2027, month, 5, 7, tzinfo=ZoneInfo('Europe/Paris')).astimezone(ZoneInfo('UTC')).hour, hour)
        for file in ROOT.glob('.github/workflows/*.yml'):
            self.assertIn('jobs', yaml.safe_load(file.read_text('utf8')))


class History(unittest.TestCase):
    def setUp(self):
        self.tmp = ROOT / 'out' / uuid.uuid4().hex
        self.tmp.mkdir(parents=True)
        self.path = self.tmp / 'test.sqlite'
        self.store = Store(self.path)

    def tearDown(self):
        self.store.db.close()
        for file in self.tmp.iterdir():
            file.unlink()
        self.tmp.rmdir()

    def record(self, *items):
        self.store.record([(STATE, items)])
        events = self.store.pending()
        self.store.acknowledge(events)
        return events

    def test_distinct_and_replay(self):
        items = [DATA, dict(DATA, ref='b', url=LINK + '2')]
        self.assertEqual(len(self.record(*items)), 2)
        self.store.db.close()
        self.store = Store(self.path)
        self.assertEqual(self.record(*items), [])

    def test_area_crossing(self):
        self.assertEqual(self.record(dict(DATA, area=44.99)), [])
        self.assertEqual(len(self.record(dict(DATA, area=45))), 1)
        self.assertEqual(self.record(dict(DATA, area=45)), [])

    def test_shared_and_lower(self):
        a = dict(DATA, shared_ref='agency:1')
        b = dict(a, site='Orpi', url='https://www.orpi.com/id')
        self.assertEqual(len(self.record(a)), 1)
        self.assertEqual(self.record(b), [])
        a['cc'] = b['cc'] = 115000
        changes = self.record(a, b)
        self.assertEqual(len(changes), 1)
        self.assertEqual(len(changes[0]['listing']['links']), 2)
        self.assertIn('Baisse', changes[0]['kind'])
        self.assertFalse(self.record(a, b))

    def test_evidence_and_budget_crossing(self):
        a = dict(DATA, cc=138000, address='3 rue A', floor='1er', photo='https://test/img')
        b = dict(a, site='Orpi', url='https://www.orpi.com/id')
        self.assertEqual(self.record(a, b), [])
        a['cc'] = b['cc'] = 120000
        self.assertEqual([x['kind'] for x in self.record(a, b)], ['Entrée dans le budget'])

    def test_delayed_cross_post(self):
        a = dict(DATA, shared_ref='agency:1')
        b = dict(a, site='Orpi', url='https://www.orpi.com/id')
        self.record(a, b)
        first = self.record(dict(a, cc=110000))
        self.assertIn('Baisse', first[0]['kind'])
        self.assertTrue(first[0]['listing']['differences'])
        self.assertEqual(self.record(dict(b, cc=110000)), [])
        self.assertEqual(self.store.sql('select count(*) from versions').fetchone()[0], 4)

    def test_real_agency_reference(self):
        first = bienici.detail(soup('<h1>Location appartement 3 pièces 56 m² 94310 Orly</h1>'
                                    '1 200 € par mois charges comprises 2 chambres'),
                               'https://www.bienici.com/annonce/location/orly/appartement/3pieces/century-21-202_761_27889')
        other = paruvendu.detail(soup('<h1>Location Appartement 3 pièces 56 m² Orly (94310)</h1>'
                                     '1 200 € CC CENTURY 21 2 chambres Réf. annonce ParuVendu 202_761_27889'),
                                 'https://www.paruvendu.fr/immobilier/location/appartement/1298543591A1KILHAP000')
        events = self.record(dict(first, site=bienici.NAME, seen='1'), dict(other, site=paruvendu.NAME, seen='1'))
        self.assertEqual(len(events), 1)
        self.assertEqual(len(events[0]['listing']['links']), 2)

    def test_partial_and_withdrawal(self):
        self.record(DATA)
        bad = dict(STATE, status='erreur', details=0, reason='Timeout')
        self.store.record([(bad, []), (dict(STATE, site='Orpi'), [])])
        self.assertEqual(self.store.sql('select active from publications').fetchone()[0], 1)
        self.assertFalse(self.record(DATA))
        gone = dict(bad, incidents=[dict(url=LINK, status='indisponible')])
        self.store.record([(gone, [])])
        self.assertEqual(self.store.sql('select active from publications').fetchone()[0], 0)
        self.assertEqual(self.store.sql('select count(*) from versions').fetchone()[0], 2)

    def test_outbox_and_privacy(self):
        pairs = [(STATE, [deepcopy(DATA)])]
        with patch.dict(os.environ, DATABASE_URL='sentinel_secret', PRIVATE_INCOME='sentinel_salary'):
            run = self.store.record(pairs)
            self.store.record(pairs)
            events = self.store.pending()
            self.assertEqual(len(events), 1)
            write(self.tmp, run, pairs, events, 'recette')
            for path in self.path.parent.glob('rapport.*'):
                self.assertNotIn('sentinel_', path.read_text('utf8'))
            self.store.acknowledge(events)
            self.assertEqual(self.store.pending(), [])
