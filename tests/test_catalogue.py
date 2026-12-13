import csv
import json
import re
import unittest
from unittest.mock import Mock, patch
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

import audit
from veille.catalogue import public_detail, town_of
from veille.collect import SITES, collect, links, scan
from veille.evaluate import assess, NO
from veille.http import Client, Incident
from veille.registry import ROOT, SOURCES, entries


def html(body):
    return BeautifulSoup('<html><body>' + body + '</body></html>', 'html.parser')


class Catalogue(unittest.TestCase):
    def test_all_sites_with_mixed_access(self):
        def fake(url, *args, **kwargs):
            if url.startswith('https://www.arthurimmo.com/'):
                return url, html('0 annonces Date de publication')
            if url.startswith('https://www.locservice.fr/'):
                if url.endswith('.html'):
                    return url, html('<a href="location-appartement-thiais/1234">T3</a>')
                return url, html('<h1>Appartement T3</h1>1 280 € / mois charges comprises Thiais (94320) 65 m²')
            raise Incident('acces_bloque', 'HTTP 403')

        with patch.object(Client, 'get', side_effect=fake):
            results = collect(None, 1, 1, True)
        self.assertEqual({s['index'] for s, _ in results}, set(range(1, 83)))
        self.assertEqual({s['site'] for s, _ in results}, set(SITES))
        self.assertFalse(any(s['status'] == 'non_integre' for s, _ in results))
        self.assertEqual(sum(s['status'] == 'vide_confirme' for s, _ in results), 8)
        self.assertEqual(sum(len(s['attempted']) for s, _ in results), 1)
        self.assertEqual(sum(len(d) for s, d in results), 9)

    def test_sites_and_published_inventory(self):
        registry = list(entries())
        with (ROOT / 'docs/couverture.csv').open(encoding='utf8') as f:
            checks = list(csv.DictReader(f))
        for row in registry:
            site = SITES[row['site']]
            searches = getattr(site, 'SEARCHES', ()) if row['type'] != 'recherche_locale' else ()
            checked = {c['recherche'] for c in checks if int(c['id']) == row['index']}
            self.assertEqual(checked, set(searches or [row['url']]))
            for url in searches:
                self.assertEqual(urlsplit(url).scheme, 'https')
                self.assertIn(urlsplit(url).netloc, SOURCES[row['slug']]['hosts'])
        self.assertEqual({(int(c['id']), c['registre']) for c in checks},
                         {(r['index'], r['url_recherche']) for r in registry})
        directory = json.loads((ROOT / 'frontend/sources.json').read_text('utf8'))['sources']
        self.assertEqual(len(directory), 59)
        self.assertEqual({d['name'] for d in directory}, set(SITES))
        for source in directory:
            name = source['name']
            site = SITES[name]
            with self.subTest(name):
                rows = [c for c in checks if c['site'] == name]
                self.assertEqual({c['recherche'] for c in rows}, {s['url'] for s in source['searches']})
                self.assertEqual(sum(int(c['lectures']) for c in rows), source['read'])
                if not hasattr(site, 'ACCESS'):
                    re.compile(site.PATTERN)
                    self.assertTrue(hasattr(site, 'detail') or hasattr(site, 'from_card'))

    def test_manual_sources_no_network(self):
        for row in entries():
            site = SITES[row['site']]
            if not getattr(site, 'ACCESS', None):
                continue
            with self.subTest(site.NAME), patch.object(Client, 'get') as get:
                status, listings = scan(row, site, Client(), 1, 3, True, {})
                self.assertEqual((status['status'], status['mode'], listings), (site.ACCESS[0], 'manuel', []))
                self.assertIn(site.ACCESS[0], audit.inspect([row])[0]['statut'])
                get.assert_not_called()

    def test_redirect_to_login(self):
        client = Client()
        client.allowed = Mock()
        client.request = Mock(return_value=Mock(is_redirect=True, headers={'location':'https://auth.test/oauth2/start'}))
        with self.assertRaises(Incident) as exc:
            client.get('https://agency.test/annonces')
        self.assertEqual(exc.exception.status, 'compte_requis')
        client.request.assert_called_once()
        client.close()

    def test_locservice_price_and_pagination(self):
        site = SITES['LocService']
        base = 'https://www.locservice.fr/val-de-marne-94/location-appartement-particulier.html'
        page = html('<a href="location-appartement-thiais/1234">T3</a>'
                    '<a href="location-appartement-particulier-p2.html">2</a>')
        found, nxt = links(site, page, base, 1)
        self.assertEqual(nxt, base.replace('.html', '-p2.html'))
        self.assertEqual(len(found), 1)
        detail = html('<h1>Appartement T3 à Thiais</h1>1 340 € / mois charges comprises '
                      'Thiais (94320) 62 m² 3 pièces Quelques appartements 1 000 € 3 chambres')
        item = site.detail(detail, next(iter(found)))
        self.assertEqual((item['cc'], item['area'], item['beds']), (134000, 62, None))
        self.assertEqual(assess(item)['status'], NO)

    def test_public_detail_location_and_terms(self):
        self.assertEqual(town_of('Thiais près de Villejuif'), '')
        self.assertEqual(town_of('Cachan, proche de Villejuif (94230)'), '94230')
        self.assertEqual(town_of('L’Haÿ-les-Roses'), '94240')
        with self.assertRaises(ValueError):
            public_detail(html('<h1>Location appartement 3 pièces</h1>Agence de Thiais 900 € CC'), 'https://a.test/1')
        data = public_detail(html('<h1>Location appartement Thiais T3</h1>2 ch. 60 m² 1 300 € / mois CC'), 'https://a.test/1')
        self.assertEqual((data['rooms'], data['beds'], data['cc']), (3, 2, 130000))

    def test_imodirect_without_heading(self):
        item = SITES['Imodirect'].detail(html('Appartement 1 143 € CC 3 pièces - 37,8 m² - '
            'Colocation non autorisée réf. AN004689 FRESNES (94260) Dispo le 15/12/26'), 'https://a.test/1')
        self.assertEqual((item['ref'], item['postal'], item['excluded']), ('AN004689', '94260', None))
        self.assertEqual(assess(item)['criteria']['surface'][0], NO)

    def test_locservice_available_and_occupied(self):
        url = 'https://www.locservice.fr/val-de-marne-94/location-appartement-rungis/12345'
        site = SITES['LocService']
        body = '<h1>Appartement T3</h1>1 199 € / mois charges comprises Rungis (94150) 56 m² '
        for marker in ('<div id="accommodation-ad-tag">Loué</div>', '<li class="accommodation-ad-occupied">Occupé</li>'):
            with self.assertRaises(Incident) as exc:
                site.detail(html(body + marker), url)
            self.assertEqual(exc.exception.status, 'indisponible')
        item = site.detail(html(body + 'Disponible immédiatement Loyer de 1 199,72 euros par mois charges comprises '
                               'dont 130,00 euros par mois de provision pour charges'), url)
        self.assertEqual((item['cc'], item['published'], item['charges']), (119972, 119900, 13000))
        shared = html('<h1>Appartement 3 pièces</h1>Rungis (94150) 56 m² 1 199 € / mois charges comprises '
                      '<a href="https://locservice.fr/affiliations/?Partner=lesiteimmo&amp;url='
                      'val-de-marne-94%2Flocation-appartement-rungis%2F12345">Source</a>')
        other = SITES['Le Site Immo'].detail(shared, 'https://www.lesiteimmo.com/louer/appartement-3pieces/rungis/12')
        self.assertEqual(item['shared_ref'], other['shared_ref'])

    def test_notary_published_price(self):
        item = SITES['Immobilier.notaires.fr'].detail(html('<h1>1 400 €</h1> Retour > Chevilly Larue > '
            '54 m² 1 400 € Contactez-nous Référence : REF-12 : - 3 2 1'), 'https://a.test/chevilly-larue/123/')
        self.assertEqual((item['postal'], item['rooms'], item['cc'], item['published']), ('94550', 3, None, 140000))
        self.assertEqual(assess(item)['status'], NO)

    def test_two_catalogues_share_a_reference(self):
        detail = html('<h1>Location Appartement 3 pièces 55 m² Orly</h1> 1 100 € h.c. / mois '
                      'Charges locatives 120 € Dépôt de garantie 1 100 €')
        for name in ('LogiRep', 'Polylogis Immo'):
            item = SITES[name].from_card(detail, 'https://a.test/annonce/a-123', 'Orly 94310')
            self.assertEqual((item['shared_ref'], assess(item)['total']), ('polylogis:a-123', 122000))

    def test_empty_and_relative_links(self):
        site = SITES['Arthurimmo.com']
        self.assertTrue(site.is_empty(html('0 annonces Date de publication')))
        self.assertFalse(site.is_empty(html('10 annonces Date de publication')))
        self.assertEqual(len(set(site.SEARCHES)), 8)
        page = html('<base href="https://nestenn.com/"><a href="appartement-ref-113">T3</a>')
        found, _ = links(SITES['Nestenn'], page, 'https://nestenn.com/location/appartement/thiais', 1)
        self.assertEqual(found, {'https://nestenn.com/appartement-ref-113': 'T3'})
