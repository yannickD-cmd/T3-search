from sites.century21.scraper import agency_detail as detail, card, STRIP_QUERY, EMPTY

NAME = "Century 21 AARS Immo"
BASE = 'https://www.century21-aars-thiais.com/annonces/location-appartement/'
ZONES = {BASE: 'Toutes communes', BASE + 'v-orly/': 'Orly'}
SEARCHES = tuple(ZONES)
PATTERN = r"^/trouver_logement/detail/\d+/?$"
