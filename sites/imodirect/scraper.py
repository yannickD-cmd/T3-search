from veille.catalogue import listing
from veille.extract import match, text

NAME = "Imodirect"
BROWSER = True
BROWSER_CHANNEL = 'chrome'
STRIP_QUERY = False
PATTERN = r'^/annonces/annonceview/\d+/appartement-[^/]+/?$'


def detail(soup, url):
    body = text(soup.body)
    head = match(r'(Appartement [\d .,]+ € CC .{1,160}?réf\. AN\d+ [^()]+\(\d{5}\))', body)
    if not head:
        raise ValueError('encadré Imodirect absent')
    body = body[body.index(head):]
    data = listing(soup, url, location=match(r'\((\d{5})\)', head), body=body,
                   heading=head, price=r'@ CC', ref=match(r'réf\. (AN\d+)', head))
    data['availability'] = match(r'Dispo le [\d/]+', body, 0)
    return data
