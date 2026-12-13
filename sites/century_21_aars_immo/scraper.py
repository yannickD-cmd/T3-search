from veille.extract import text, parse

NAME = "Century 21 AARS Immo"
PATTERN = r"^/trouver_logement/detail/\d+/?$"


def detail(soup, url):
    heading = text(soup.h1)
    if 'à louer' not in heading.lower():
        raise ValueError('transaction')
    data = parse(soup, url, location=text(soup.body).split(heading)[0][-60:],
                 price=r'Ref\s*:\s*\d+ @ par mois charges comprises')
    data['shared_ref'] = 'century21-page:' + data['ref']
    return data
