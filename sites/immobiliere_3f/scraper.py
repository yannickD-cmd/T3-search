from veille.catalogue import public_detail as detail

NAME = "Immobilière 3F"
PATTERN = r'^/annonces/[^/]*(?:fiche|detail|annonce-location)[^/]*\.php$'
NO_LINKS = ('erreur', 'Formulaire 3F sans fiche publique exploitable')
