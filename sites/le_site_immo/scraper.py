from veille.extract import text, parse, match

NAME = "Le Site Immo"
PATTERN = r"^/louer/appartement-[^/]+/[^/]+/\d+$"


def detail(soup, url):
    body = text(soup.body)
    intro = body.split(text(soup.h1), 1)[-1][:95]
    data = parse(soup, url, location=intro, price=r'@ / mois charges comprises')
    ref = match(r'Réf\.\s*(\d+)\s+APPARTEMENT', body)
    # Référence de l'agence Century 21 Thiais aussi publiée par ParuVendu.
    if ref and 'C2 Century 21 Thiais' in body and 'century21.' in body.lower():
        data['shared_ref'] = 'century21:202_761_' + ref
    data['published_date'] = match(r'Annonce publiée le (\d+ \w+ \d{4})', body)
    if not data['availability'] and data['published_date']:
        data['availability'] = 'Disponibilité à confirmer · annonce du ' + data['published_date']
    fee = match(r'seuls frais (\d+)\s*[€\x80] sur dossier complet', body)
    if fee:
        data['fees'] = int(fee) * 100
        data['alerts'].append(f'Frais annoncés de {fee} € sur dossier complet. Modalités à vérifier.')
    return data
