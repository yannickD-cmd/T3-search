"""Vérification hors ligne du DOM JavaScript avec le navigateur du runner."""
from unittest.mock import Mock

from playwright.sync_api import sync_playwright

from sites.inli import scraper
from veille.collect import scan
from veille.http import Client
from .test_veille import LINK, ROW


def fixture(route):
    if route.request.url.endswith('/robots.txt'):
        return route.fulfill(content_type='text/plain', body='User-agent: *\nDisallow: /prive')
    if route.request.url == ROW['url']:
        html = f"""<body><script>
        sessionStorage.setItem('page', 'recherche');
        localStorage.setItem('catalogue', 'ok');
        setTimeout(() => document.body.insertAdjacentHTML('beforeend',
            '<a href="{LINK}">Appartement T3 à Thiais</a>'), 150);
        </script></body>"""
    elif route.request.url == LINK:
        html = """<title>Appartement (94320)</title><body><script>
        if (localStorage.getItem('catalogue') === 'ok') setTimeout(() => document.body.innerHTML =
            '<h1>Appartement 3 pièces 52 m²</h1>1 300 € cc/mois 2 chambres', 150);
        </script></body>"""
    else:
        return route.abort()
    route.fulfill(content_type='text/html; charset=utf-8', body=html)


with sync_playwright() as pw:
    browser = pw.chromium.launch()

    client = Client(pause=0)
    client.request = Mock(side_effect=AssertionError('Appel HTTP inattendu'))
    client.browser = browser
    client.engine = pw
    client.context = browser.new_context(locale='fr-FR', service_workers='block')
    client.context.route('**/*', fixture)
    state, items = scan(ROW, scraper, client, 1, 3, True, {}, chromium_only=True)
    assert state['status'] == 'ok', state
    assert state['browser_attempts'] == state['browser_pages'] == state['browser_details'] == 1
    assert len(items) == 1 and items[0]['cc'] == 130000 and items[0]['area'] == 52
    assert not client.context.pages
    client.request.assert_not_called()
    client.context.close()
    browser.close()
    client.session.close()
    print('Chromium OK')
