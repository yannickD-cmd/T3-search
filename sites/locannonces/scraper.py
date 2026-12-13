from urllib.parse import parse_qs, urlsplit

from veille.catalogue import public_detail as detail

NAME = "LOC’annonces"
PATTERN = r'^/locannonces/(?:annonces?/[^/]+|jsp/site/Portal\.jsp)$'
NO_LINKS = ('javascript_requis', 'Aucune fiche individuelle publique sur LOC’annonces')


def is_detail(url):
    parsed = urlsplit(url)
    if '/annonce' in parsed.path:
        return True
    fields = parse_qs(parsed.query)
    return any(key in fields for key in ('id_annonce', 'idAnnonce'))
