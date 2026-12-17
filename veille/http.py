"""Accès public uniquement. Une session par site et un seul chargement à la fois."""
import re
import os
from pathlib import Path
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin, urlsplit, urlunsplit, parse_qsl, urlencode
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

USER_AGENT = 'T3-link-monitor/0.2'


class Incident(Exception):
    def __init__(self, status, reason):
        self.status, self.reason = status, reason
        super().__init__(reason)


def clean(url):
    u = urlsplit(url)
    args = [(k, v) for k, v in parse_qsl(u.query, keep_blank_values=True)
            if not k.lower().startswith('utm_') and k.lower() not in
            {'fbclid', 'gclid', 'msclkid', 'token', 'access_token', 'password', 'session'}]
    return urlunsplit((u.scheme, u.netloc.lower(), u.path, urlencode(args), ''))


def local(url, base):
    if not isinstance(url, str):
        return False
    try:
        u = urlsplit(url)
    except ValueError:
        return False
    return u.scheme == 'https' and u.netloc == urlsplit(base).netloc and not u.username


def delay(value):
    if not value:
        return 2
    if value.isdigit():
        return int(value)
    try:
        return max(0, (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds())
    except (ValueError, TypeError, OverflowError):
        return 2


def check(status, url, soup):
    if status in (403, 429, 451):
        raise Incident('acces_bloque', f'HTTP {status} sur la page demandée')
    if soup.select_one('#challenge-running, #cf-challenge-running'):
        raise Incident('acces_bloque', 'Contrôle d’accès sur la page demandée')
    if status == 401 or re.search(r'/(?:login|connexion|sign-in)(?:[/?]|$)', url, re.I):
        raise Incident('compte_requis', 'Connexion requise')
    if status >= 400:
        raise Incident('erreur', f'HTTP {status}')
    title = soup.title.get_text(strip=True) if soup.title else ''
    if re.search('captcha|challenge validation|just a moment|access denied|vérification de sécurité', title, re.I):
        raise Incident('acces_bloque', 'Vérification anti-robot')
    if soup.select_one('input[type=password]') and re.search('connexion|login', title, re.I):
        raise Incident('compte_requis', 'Formulaire de connexion')


class Client:
    def __init__(self, pause=1.2, deadline=None, *, channel=None):
        if channel not in (None, 'chrome'):
            raise ValueError('Canal de navigateur inconnu')
        self.channel = channel
        self.browser_name = 'Google Chrome' if channel == 'chrome' else 'Chromium'
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': USER_AGENT})
        self.rules = {}
        self.pause, self.next_request = pause, 0
        self.deadline = deadline
        self.browser = self.engine = self.context = None
        self.search_attempts = 0

    def close(self):
        self.session.close()
        if self.context:
            self.context.close()
        if self.browser:
            self.browser.close()
        if self.engine:
            self.engine.stop()

    def wait(self):
        if self.deadline and max(time.monotonic(), self.next_request) >= self.deadline:
            raise Incident('erreur', 'Temps de collecte écoulé')
        time.sleep(max(0, self.next_request - time.monotonic()))
        self.next_request = time.monotonic() + self.pause

    def request(self, url):
        for attempt in range(2):
            self.wait()
            try:
                r = self.session.get(url, timeout=(6, 14), allow_redirects=False)
            except requests.RequestException as exc:
                if not attempt and isinstance(exc, (requests.Timeout, requests.ConnectionError)):
                    continue
                raise Incident('erreur', type(exc).__name__) from None
            if r.status_code not in (429, 500, 502, 503, 504):
                return r
            seconds = delay(r.headers.get('Retry-After'))
            self.next_request = max(self.next_request, time.monotonic() + seconds)
            if attempt or seconds > 20:
                raise Incident('acces_bloque' if r.status_code == 429 else 'erreur',
                               f'HTTP {r.status_code}, reprise différée')

    def new_page(self):
        from playwright.sync_api import sync_playwright
        if not self.engine:
            local_browsers = Path(__file__).resolve().parents[1] / '.browsers'
            if local_browsers.is_dir():
                os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', str(local_browsers))
            self.engine = sync_playwright().start()
        if not self.browser:
            self.browser = self.engine.chromium.launch(channel=self.channel)
        if not self.context:
            self.context = self.browser.new_context(locale='fr-FR', service_workers='block')
        return self.context.new_page()

    def browser_rules(self, url):
        """Première visite du site. Ne pas essayer un autre mode en cas de refus."""
        from playwright.sync_api import Error
        self.wait()
        page = None
        try:
            page = self.new_page()
            page.route('**/*', lambda route: route.fallback() if route.request.url == url
                       and route.request.resource_type == 'document' else route.abort())
            response = page.goto(url, wait_until='domcontentloaded', timeout=15000)
            if not response or page.url != url or response.request.redirected_from:
                raise Incident('acces_bloque', 'robots.txt redirigé ou indisponible')
            if response.status == 429:
                self.next_request = max(self.next_request, time.monotonic() + delay(response.headers.get('retry-after')))
            return response.status, response.text() if response.status == 200 else ''
        except Error as exc:
            raise Incident('erreur', f'robots.txt {self.browser_name} {type(exc).__name__}') from None
        finally:
            if page:
                page.close()

    def allowed(self, url, browser=False):
        site = urlsplit(url).netloc
        if site not in self.rules:
            robots = f'https://{site}/robots.txt'
            if browser:
                status, content = self.browser_rules(robots)
            else:
                r = self.request(robots)
                status, content = r.status_code, r.text if r.status_code == 200 else ''
            if status not in (200, 404, 410):
                raise Incident('acces_bloque', f'robots.txt HTTP {status}')
            if re.search(r'<(?:!doctype\s+html|html|body)\b', content, re.I):
                raise Incident('acces_bloque', 'robots.txt remplacé par une page HTML')
            parser = RobotFileParser()
            parser.parse(content.lstrip('\ufeff').splitlines() if status == 200 else [])
            self.rules[site] = parser
            self.pause = max(self.pause, parser.crawl_delay(USER_AGENT) or 0)
        if not self.rules[site].can_fetch(USER_AGENT, url):
            raise Incident('acces_bloque', 'Chemin exclu par robots.txt')

    def get(self, url, browser=False, *, search=False):
        base = url
        for _ in range(5):
            if not local(url, base):
                raise Incident('erreur', 'Redirection hors site')
            self.allowed(url, browser=browser)
            if browser:
                return self.render(url, search=search)
            r = self.request(url)
            if r.is_redirect:
                url = urljoin(url, r.headers['location'])
                if re.search(r'/(?:oauth2|login|connexion|sign-in)(?:[/?]|$)', url, re.I):
                    raise Incident('compte_requis', 'Redirection vers une authentification')
                continue
            soup = BeautifulSoup(r.content.decode('utf-8', 'replace'), 'html.parser')
            check(r.status_code, url, soup)
            return clean(url), soup
        raise Incident('erreur', 'Trop de redirections')

    def render(self, url, *, search=False):
        from playwright.sync_api import Error
        try:
            self.wait()
            page = self.new_page()
            try:
                denied = []

                def guard(route):
                    req = route.request
                    if req.is_navigation_request():
                        if not local(req.url, url):
                            return route.abort()
                        try:
                            self.allowed(req.url)
                        except Incident as exc:
                            denied.append(exc)
                            return route.abort()
                    if req.resource_type in ('image', 'media', 'font'):
                        return route.abort()
                    route.fallback()

                page.route('**/*', guard)
                try:
                    if search:
                        self.search_attempts += 1
                    r = page.goto(url, wait_until='domcontentloaded', timeout=25000)
                except Error:
                    if denied:
                        raise denied[0]
                    raise
                if r is None:
                    raise Incident('erreur', 'Navigation interrompue')
                if r.status == 429:
                    self.next_request = max(self.next_request, time.monotonic() + delay(r.headers.get('retry-after')))
                anchors = {}
                if r.status < 400 and search:
                    page.wait_for_timeout(1800)
                    check(r.status, page.url, BeautifulSoup(page.content(), 'html.parser'))
                    # Les listes différées se remplissent parfois au défilement.
                    for _ in range(3):
                        for href, label in page.eval_on_selector_all(
                                'a[href]', 'a => a.filter(n => n instanceof HTMLAnchorElement).map(n=>[n.href,n.innerText])'):
                            if local(href, url) and (href not in anchors or len(label or '') > len(anchors[href])):
                                anchors[href] = label or ''
                        page.evaluate('window.scrollTo(0, document.documentElement.scrollHeight)')
                        page.wait_for_timeout(1400)
                elif r.status < 400:
                    page.wait_for_timeout(6000)
                if denied:
                    raise denied[0]
                if not local(page.url, url):
                    raise Incident('erreur', 'Redirection hors site')
                soup = BeautifulSoup(page.content(), 'html.parser')
                check(r.status, page.url, soup)
                if anchors and soup.body:
                    for href, label in anchors.items():
                        a = soup.new_tag('a', href=href)
                        a.string = label
                        soup.body.append(a)
                return clean(page.url), soup
            finally:
                page.close()
        except Error as exc:
            raise Incident('javascript_requis', self.browser_name + ' ' + type(exc).__name__) from None
