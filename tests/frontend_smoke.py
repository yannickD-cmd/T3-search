"""Exercise the actual frontend in Chromium with local assets and synthetic data."""
import json
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright
from veille.extract import CONFIG


ROOT = Path(__file__).resolve().parents[1] / 'frontend'
URL = 'https://t3.test/'
FIRST = dict(source='Agence', town='Thiais', rent=120000, area=68, url=URL+'offer',
             seen='2026-12-13T10:00:00Z', photos=[URL+'icon.svg?1', URL+'icon.svg?2'],
             conditions=dict(pieces='Attestation employeur', garant='Garantie à vérifier'))
SECOND = dict(source='Autre', town='Orly', hc=83000, url=URL+'second', seen=FIRST['seen'])
FEED = dict(updated_at=FIRST['seen'], listings=[
    dict(id='1', offers=[FIRST, dict(FIRST, source='Century 21', area=67.6, rent=120741, url=URL+'bis')]),
    dict(id='2', offers=[SECOND]),
    dict(id='3', offers=[dict(SECOND, url='javascript:alert(1)')]),
])


def respond(route):
    url = urlparse(route.request.url)
    if url.hostname != 't3.test':
        return route.abort()
    if url.path == '/api/listings':
        return route.fulfill(json=FEED)
    asset = ROOT / (url.path.lstrip('/') or 'index.html')
    if asset.is_file() and asset.resolve().is_relative_to(ROOT):
        return route.fulfill(path=asset)
    return route.fulfill(status=404)


with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page(locale='fr-FR')
    page.set_default_timeout(5000)
    page.route('**/*', respond)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(URL)
    cards = page.locator('.card')
    cards.first.wait_for()
    assert cards.count() == 2
    assert '45 m² min.' in page.locator('.intro').inner_text()
    assert '1 300 € CC max.' in page.locator('.intro').inner_text()
    assert '67,6 m²' in cards.first.inner_text()
    assert 'Century 21' in cards.first.locator('.source').inner_text()
    assert not cards.first.locator('a').count()
    page.locator('#town').select_option('Thiais')
    cards.first.locator('.source').click()
    assert '#groupe/1' in page.url and len(browser.contexts[0].pages) == 1
    assert page.locator('.actions a').evaluate_all('(links) => links.map(a => a.href)') == [URL+'bis', FIRST['url']]
    assert '68 m²' in cards.last.inner_text()
    page.go_back()
    page.locator('.intro').wait_for()
    assert page.locator('#town').input_value() == 'Thiais'
    page.locator('#individual').check()
    assert cards.count() == 2 and page.locator('.actions a').count() == 2
    page.locator('#individual').uncheck()
    assert cards.count() == 1
    page.locator('#town').select_option('')
    assert cards.last.locator('.heart').count() == 1
    group = page.evaluate('offers => groupPublications([{id:"a",offers}])',
                          [*FEED['listings'][0]['offers'],dict(FIRST, source='Relais', area=79, url=URL+'79'),
                           dict(FIRST, source='ParuVendu', area=None, url=URL+'paruvendu'),
                           dict(FIRST, source='Century 21', url='https://www.century21eureka.com/fiche')])
    assert [len(g['offers']) for g in group] == [5]
    assert group[0]['offers'][2]['url'] == URL+'79'
    assert page.evaluate('offer => agencyName(offer)',group[0]['offers'][-1]) == 'Century 21 Eureka · Fresnes'
    assert page.evaluate('rows => groupPublications(rows).length',
                         [dict(id=str(i),offers=[o]) for i,o in enumerate(FEED['listings'][0]['offers'])]) == 2
    for agency in ('Lamy', 'l’Adresse'):
        assert page.evaluate('offers => normalize({offers}).source', [FIRST, dict(FIRST, source=agency)]) == agency
    assert 'Surface à vérifier' in cards.last.inner_text()
    assert 'hors charges' in cards.last.inner_text()
    assert 'Photo indisponible' in cards.last.inner_text()
    towns = page.locator('#town option').evaluate_all('(options) => options.map(o => o.value)')
    assert set(towns[1:]) == set(CONFIG['towns'].values())
    assert 'Thiais (1)' in page.locator('#town').inner_text()
    assert 'Villejuif (0)' in page.locator('#town').inner_text()
    page.locator('#town').select_option('Villejuif')
    assert 'Aucune annonce retenue à Villejuif' in page.locator('.empty').inner_text()
    page.locator('.empty button').click()
    assert cards.count() == 2
    cards.first.locator('.heart').click()
    page.reload()
    cards.first.wait_for()
    page.locator('#saved').click()
    assert cards.count() == 1
    cards.first.locator('.open').click()
    page.reload()
    page.locator('#groupIntro').wait_for()
    assert cards.count() == 2
    cards.first.locator('.open').click()
    page.locator('dialog .next').click()
    assert page.locator('dialog img').get_attribute('src') == FIRST['photos'][1]
    page.keyboard.press('Escape')
    page.set_viewport_size(dict(width=320, height=700))
    directory = json.loads((ROOT / 'sources.json').read_text('utf8'))
    for source in directory['sources']:
        if source['name'] in ('Leboncoin', 'Figaro Immobilier'):
            source.update(status='acces_bloque', browser='Google Chrome', browserAttempts=int(source['name']=='Leboncoin'), read=0)
    page.route('**/sources.json', lambda route: route.fulfill(json=directory))
    page.locator('#coverage').click()
    page.locator('.sourceRow').first.wait_for()
    assert page.locator('.sourceRow').count() == 59
    assert page.locator('.sourceRow a').count() >= 82
    page.locator('dialog input').fill('inli')
    assert page.locator('.sourceRow:visible').count() == 1
    page.locator('.sourceRow:visible summary').click()
    assert page.locator('.sourceRow:visible a').first.get_attribute('href').startswith('https://')
    page.locator('dialog input').fill('FNAIM')
    page.locator('.sourceRow:visible summary').click()
    assert 'Consultation manuelle' in page.locator('dialog').inner_text()
    assert page.locator('#body').evaluate('n => n.scrollWidth <= n.clientWidth')
    for portal, message in [('Leboncoin', 'Google Chrome a tenté'), ('Figaro', 'avant la recherche')]:
        page.locator('dialog input').fill(portal)
        page.locator('.sourceRow:visible summary').click()
        assert message in page.locator('dialog').inner_text()
    page.keyboard.press('Escape')
    cards.first.locator('.link').click()
    assert 'Attestation employeur' in page.locator('dialog').inner_text()
    assert page.locator('dialog .sources a').count() == 1
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.locator('.close').click()
    page.locator('#groupIntro button').click()
    page.locator('.intro').wait_for()
    page.locator('#folder').click()
    page.locator('dialog input').first.check()
    page.keyboard.press('Escape')
    page.locator('#folder').click()
    assert page.locator('dialog input').first.is_checked()
    page.keyboard.press('Escape')
    page.route('**/api/listings', lambda route: route.fulfill(status=503), times=1)
    page.reload()
    page.get_by_text('Réessayer').click()
    cards.first.wait_for()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    cards.first.locator('.open').click()
    cards.first.locator('.archiveAction').click()
    assert cards.count() == 1 and 'Agence' in cards.first.inner_text()
    assert page.locator('#archiveCount').inner_text() == '1'
    page.locator('#notice button').click()
    assert cards.count() == 2
    page.locator('#groupIntro button').click()
    page.locator('.intro').wait_for()
    cards.first.locator('.archiveAction').click()
    assert cards.count() == 1 and page.locator('#count').inner_text() == '0'
    page.reload()
    cards.first.wait_for()
    assert cards.count() == 1 and 'Orly' in cards.first.inner_text()
    FEED['listings'][0]['offers'].append(dict(FIRST, source='Nouveau relais', url=URL+'new'))
    page.reload()
    cards.first.wait_for()
    assert cards.count() == 2 and 'Nouveau relais' in cards.first.inner_text()
    FEED['listings'][0]['offers'].pop()
    page.reload()
    cards.first.wait_for()
    page.locator('#archives').click()
    assert cards.count() == 1 and 'Restaurer les 2 annonces' in cards.first.inner_text()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    cards.first.locator('.archiveAction').click()
    page.locator('#saved').click()
    assert cards.count() == 1 and 'Thiais' in cards.first.inner_text()
    page.locator('#all').click()
    cards.last.locator('.archiveAction').click()
    page.route('**/api/listings', lambda route: route.fulfill(status=503), times=1)
    page.reload()
    page.get_by_text('Réessayer').wait_for()
    page.locator('#archives').click()
    assert 'Orly' in cards.first.inner_text()
    FEED['listings'] = []
    page.reload()
    page.locator('#archives').click()
    cards.first.wait_for()
    assert 'Orly' in cards.first.inner_text()
    cards.first.locator('.archiveAction').click()
    page.locator('#all').click()
    page.get_by_text('Aucune annonce pour le moment').wait_for()
    assert not errors, errors
    browser.close()
    print('Frontend OK')
