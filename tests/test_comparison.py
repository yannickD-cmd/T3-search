import unittest
from unittest.mock import Mock, patch

from tests.compare_chrome import compare, report, SAMPLE
from veille.http import Client
from veille.registry import entries


class Comparison(unittest.TestCase):
    def test_browser_is_explicit(self):
        for channel in (None, 'chrome'):
            client = Client(channel=channel)
            client.engine = Mock()
            client.new_page()
            client.engine.chromium.launch.assert_called_once_with(channel=channel)
            client.close()

    def test_sample(self):
        rows = [r for r in entries() if r['type'] != 'recherche_locale' and r['slug'] in SAMPLE]
        self.assertEqual(len(rows), len(SAMPLE))
        self.assertEqual({r['index'] for r in rows}, {3, 20, 23, 29, 44, 45})

    @patch('tests.compare_chrome.read')
    def test_no_retry_after_refusal(self, read):
        for status in ('acces_bloque', 'compte_requis', 'erreur'):
            read.reset_mock()
            read.return_value = dict(status=status)
            row = dict(index=3, site='Test')
            self.assertNotIn('chromium', compare(row))
            read.assert_called_once_with(row, 'chrome')

    @patch('tests.compare_chrome.time.sleep')
    @patch('tests.compare_chrome.read')
    def test_compare_by_url(self, read, sleep):
        state = dict(status='ok', version='1', reason='')
        read.side_effect = [dict(state, links=['x','a'], values={'x':dict(total=105000)}),
                            dict(state, links=['y','x'], values={'x':dict(total=107000), 'y':dict(total=None)})]
        result = compare(dict(index=3, site='Test'))
        self.assertEqual(result['differences'], {'x':['total']})
        self.assertEqual(result['common_links'], 1)
        self.assertEqual(report([result])[2], 1)
