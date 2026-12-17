import unittest
from unittest.mock import Mock, patch

from sites.inli import scraper as inli
from veille.collect import scan, collect, SITES
from veille.http import Client, Incident, check
from veille.registry import entries
from veille.history import Store
from .test_veille import LINK, ROW, soup


def detail(price=1250):
    return soup('<title>Appartement (94320)</title><h1>Appartement 3 pièces 50 m²</h1>'
                f'{price} € cc/mois 2 chambres')


def search(*urls):
    return soup(''.join(f'<a href="{url}">T3 Thiais</a>' for url in urls))


class Coverage(unittest.TestCase):
    def test_century_limits_and_separate_domains(self):
        site = SITES['Century 21']
        department = next(url for url, label in site.ZONES.items() if label == 'Val-de-Marne')
        for limit in (None, 2):
            caps = {}

            def fake(row, adapter, client, pages, cap, *args, **kwargs):
                url = row['url']
                caps[url] = cap
                status = 'acces_bloque' if 'century21eureka.com' in url else 'vide_confirme'
                return dict(url=url, status=status, incidents=[]), []

            with patch('veille.collect.scan', side_effect=fake):
                collect(['century21'], 5, limit, False)
            self.assertEqual(set(caps), set(site.SEARCHES))
            self.assertEqual(caps.pop(department), limit or 100)
            self.assertEqual(set(caps.values()), {limit or 40})

    def test_auto_routes_only_fifteen_sites_to_chrome(self):
        indexes = {1, 2, 5, 6, 7, 11, 12, 17, 24, 37, 40, 46, 53, 54, 57}
        names = {r['site'] for r in entries() if r['index'] in indexes}
        with patch.object(Client, 'get', side_effect=Incident('acces_bloque', 'HTTP 403')):
            states = [s for s, _ in collect(None, 1, 2, True)]
        self.assertEqual({s['site'] for s in states if s['mode'] == 'chrome'}, names)
        self.assertTrue(all(s['mode'] == 'chrome' for s in states if s['site'] in names))
        self.assertEqual(len({s['site'] for s in states if s['mode'] != 'chrome'}), 44)

    def test_channel_includes_details_without_fallback(self):
        seen = []
        def fake(client, url, browser, **kwargs):
            seen.append((client.channel, browser))
            if kwargs.get('search'):
                return url, search('https://www.leboncoin.fr/ad/locations/125')
            raise Incident('acces_bloque', 'HTTP 403')
        with patch.object(Client, 'get', fake):
            states = [s for s, _ in collect(['leboncoin'], 1, 2, True)]
            self.assertEqual(seen, [('chrome', True), ('chrome', True)])
            self.assertEqual(len(states), 3)
            self.assertTrue(all(s['status'] == 'acces_bloque' for s in states))
            self.assertEqual(states[0]['browser_details'], 1)
            for enabled, forced, expected in [(False, False, 'http'), (True, True, 'chromium')]:
                seen.clear()
                state, _ = collect(['leboncoin'], 1, 2, enabled, main_only=True, chromium_only=forced)[0]
                self.assertEqual(state['mode'], expected)
                self.assertEqual(seen, [(None, enabled), (None, enabled)])

    def test_browser_first_and_denial(self):
        indexes = {1, 2, 5, 6, 7, 11, 12, 17, 24, 37, 40, 46, 53, 54, 57}
        for row in entries():
            if row['index'] not in indexes:
                continue
            client = Mock()
            client.get.side_effect = Incident('acces_bloque', 'HTTP 403')
            state, items = scan(row, SITES[row['site']], client, 2, 5, True, {})
            client.get.assert_called_once_with(row['url'], True, search=True)
            self.assertEqual((state['mode'], state['status'], items), ('chromium', 'acces_bloque', []))

    def test_block_before_navigation(self):
        for rules in [(403, ''), (202, ''), (200, '<html>Captcha</html>'), (200, 'User-agent: *\nDisallow: /')]:
            client = Client(pause=0)
            self.addCleanup(client.close)
            client.browser_rules = Mock(return_value=rules)
            client.render = Mock()
            client.request = Mock()
            state, _ = scan(ROW, inli, client, 1, 1, True, {}, chromium_only=True)
            self.assertEqual((state['status'], state['browser_attempts']), ('acces_bloque', 0))
            client.render.assert_not_called()
            client.request.assert_not_called()

    def test_challenge_is_not_an_empty_search(self):
        with self.assertRaises(Incident) as refused:
            check(200, ROW['url'], soup('<title>Challenge Validation</title>'))
        self.assertEqual(refused.exception.status, 'acces_bloque')

    def test_merge_and_rotate(self):
        client = Mock()
        second = LINK + '2'

        def get(url, js, **kwargs):
            if url == ROW['url']:
                return url, search(second if js else LINK)
            return url, detail()

        client.get.side_effect = get
        store = Store(':memory:')
        self.addCleanup(store.db.close)
        first, items = scan(ROW, inli, client, 1, 1, True, {})
        self.assertEqual(set(first['links']), {LINK, second})
        self.assertTrue(first['more'])
        self.assertEqual(first['attempted'], [LINK])
        store.record([(first, items)])
        again, _ = scan(ROW, inli, client, 1, 1, True, {}, recent=store.recent_attempts())
        self.assertEqual(again['attempted'], [second])
        self.assertEqual(again['browser_details'], 0)

    def test_cached_links_do_not_consume_limit(self):
        client = Mock()
        client.get.side_effect = [(ROW['url'], search(LINK, LINK+'2')), (LINK+'2', detail())]
        state, rows = scan(ROW, inli, client, 1, 1, False, {LINK: {'url': LINK}})
        self.assertEqual(len(rows), 2)
        self.assertFalse(state['more'])
        self.assertEqual(state['attempted'], [LINK+'2'])

    def test_same_final_url_with_new_cards(self):
        client = Mock()
        start = ROW['url']
        first = soup(f'<a href="{LINK}">T3</a><a href="?page=2">2</a>')
        client.get.side_effect = [(start, first), (start, search(LINK+'2')),
                                  (LINK, detail()), (LINK+'2', detail())]
        state, rows = scan(ROW, inli, client, 2, 4, False, {})
        self.assertEqual((len(rows), state['status']), (2, 'ok'))
        client.get.side_effect = [(start, first), (start, search(LINK)), (LINK, detail())]
        state, rows = scan(ROW, inli, client, 2, 4, False, {})
        self.assertEqual(len(rows), 1)
        self.assertTrue(state['more'])
        self.assertIn('répétée', state['reason'])

    def test_missing_price(self):
        client = Mock()
        page = (ROW['url'], search(LINK))
        client.get.side_effect = [page, page, (LINK, soup('<h1>Appartement 3 pièces</h1>')), (LINK, detail())]
        state, items = scan(ROW, inli, client, 1, 5, True, {})
        self.assertEqual(items[0]['cc'], 125000)
        self.assertEqual(state['browser_details'], 1)

    def test_render_timeout_keeps_http(self):
        client = Mock()
        client.get.side_effect = [(ROW['url'], search(LINK)), Incident('javascript_requis','Chromium Timeout'),
                                  (LINK, detail())]
        state, items = scan(ROW, inli, client, 1, 1, True, {})
        self.assertEqual(len(items), 1)
        self.assertIn('Timeout', state['reason'])

    def test_no_retry_of_denied_page(self):
        for code in ('acces_bloque', 'compte_requis'):
            client = Mock()
            client.get.side_effect = Incident(code, 'indisponible')
            state, items = scan(ROW, inli, client, 1, 4, True, {})
            self.assertEqual((state['status'], items, client.get.call_count), (code, [], 1))

    def test_deadline_is_reported(self):
        client = Mock()
        state, rows = scan(ROW, inli, client, 2, 4, True, {}, deadline=-1)
        self.assertEqual(rows, [])
        self.assertTrue(state['more'])
        self.assertEqual(state['status'], 'erreur')
        client.get.assert_not_called()

    def test_rendered_conflict(self):
        client = Mock()
        page = (ROW['url'], search(LINK))
        first = soup('<title>Appartement (94320)</title><h1>Appartement 3 pièces</h1>1 100 € cc/mois')
        client.get.side_effect = [page, page, (LINK, first), (LINK, detail())]
        state, rows = scan(ROW, inli, client, 1, 5, True, {})
        self.assertEqual(rows[0]['render_differences']['cc'], [110000, 125000])
        self.assertIn('Divergence', state['reason'])

    def test_chromium_only(self):
        client = Mock()
        client.get.side_effect = [(ROW['url'], search(LINK)), (LINK, detail())]
        state, _ = scan(ROW, inli, client, 1, 4, True, {}, chromium_only=True)
        self.assertEqual(state['mode'], 'chromium')
        self.assertTrue(all(call.args[1] for call in client.get.call_args_list))

    def test_contract(self):
        terms = inli.contract_terms('Photos des logements non contractuelles. Réservation sur plan uniquement SANS VISITES.')
        self.assertIn('sans visite', terms)
        self.assertIn('non contractuelles', terms)
        change = inli.contract_terms('Le loyer indiqué sur cette annonce sera augmenté de 1,15 % au 1er janvier 2027.')
        self.assertIn('1,15 % au 1er janvier 2027', change)
