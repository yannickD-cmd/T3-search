import json
import unittest
from unittest.mock import Mock, patch

from sites.ladresse import scraper
from tests.test_veille import DATA, STATE, soup
from veille.collect import recheck, stamp
from veille.history import Store
from veille.http import Incident
from veille.mail import deliver


class Alertes(unittest.TestCase):
    def setUp(self):
        self.store = Store(':memory:')
        self.addCleanup(self.store.db.close)
        self.url = 'https://www.ladresse.com/annonce/location/appartement/thiais-94320/13780116'
        self.state = dict(STATE, site=scraper.NAME, links=[], url=scraper.BASE + 'thiais-94320', at=stamp())
        self.item = dict(DATA, url=self.url, site=scraper.NAME, search=self.state['url'], cc=127500)

    def send(self):
        return deliver(self.store, 'test@example.org', 'secret', 'test@example.org')

    @patch('veille.mail.smtplib.SMTP_SSL')
    def test_retry(self, smtp):
        server = smtp.return_value.__enter__.return_value
        server.send_message.side_effect = [OSError(), {}]
        self.store.record([(self.state, [self.item])], queue_mail=True)
        self.store.acknowledge(self.store.pending())
        with self.assertRaises(OSError):
            self.send()
        self.assertIsNone(self.store.sql('select notified from events').fetchone()[0])
        self.assertEqual(self.send(), 1)
        self.assertIsNotNone(self.store.sql('select notified from events').fetchone()[0])
        self.store.record([(self.state, [self.item])], queue_mail=True)
        self.assertEqual(self.send(), 0)
        self.assertEqual(server.send_message.call_count, 2)
        body = server.send_message.call_args.args[0].get_content()
        self.assertIn('1275.00', body)
        self.assertIn(self.url, body)
        self.assertNotIn('secret', body)

    @patch('veille.mail.smtplib.SMTP_SSL')
    def test_filters_and_old_events(self, smtp):
        self.store.record([(STATE, [DATA])])
        items = [dict(self.item, ref=str(i), **params) for i, params in enumerate(
            [dict(cc=None), dict(cc=130001), dict(rooms=None), dict(mandatory=2501), dict(postal=None)])]
        self.store.record([(self.state, items)], queue_mail=True)
        self.assertEqual(self.send(), 0)
        smtp.assert_not_called()

    def test_thiais(self):
        page = soup("CE BIEN N'EST PLUS DISPONIBLE A LA LOCATION <h1>Appartement 3 pièces</h1>"
                    "1 275 € / mois charges comprises Etage 2 Immeuble de 4 étages")
        d = scraper.detail(page, self.url)
        self.assertEqual((d['floor'], d['building_floors']), ('Etage 2', '4'))
        self.store.record([(self.state, [self.item])], queue_mail=True)
        client = Mock()
        client.get.side_effect = [Incident('erreur', 'Timeout'), (self.url, page)]
        for state in [dict(self.state, more=True), dict(self.state, links=[self.url]), dict(self.state, status='erreur')]:
            recheck(scraper, client, [(state, [])], self.store.watch()[scraper.NAME], 1)
        client.get.assert_not_called()
        for active in (1, 0):
            pairs = [(dict(self.state, incidents=[]), [])]
            recheck(scraper, client, pairs, self.store.watch()[scraper.NAME], 1)
            self.store.record(pairs)
            flag, payload = self.store.sql('select active,payload from publications').fetchone()
            self.assertEqual(flag, active)
            self.assertEqual(json.loads(payload)['disappeared_at'], self.state['at'])
            self.assertEqual(self.send(), 0)
        self.assertTrue(json.loads(payload)['unavailable_at'])
        self.assertEqual(self.store.sql('select count(*) from versions').fetchone()[0], 3)
