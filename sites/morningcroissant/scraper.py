from veille.extract import text, match, cents, parse

NAME = "MorningCroissant"
PATTERN = r"^/appartement/[^/]+-\d+$"


def detail(soup, url):
    body = text(soup.body).split(text(soup.h1), 1)[-1]
    data = parse(soup, url, location=match(r', (\d{5}) France', body) or '',
                 price=r'Loyer mensuel charges comprises @')
    data['cc'] = cents(r'Loyer mensuel charges comprises @', body)
    data['hc'] = cents(r'Loyer mensuel hors charges @', body)
    data['charges'] = cents(r'Charges mensuelles @', body)
    return data
