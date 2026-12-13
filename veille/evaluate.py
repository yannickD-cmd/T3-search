from .extract import CONFIG

YES, UNKNOWN, NO = 'confirmé', 'à vérifier', 'hors critères'


def assess(d, config=CONFIG):
    criteria = {}

    def add(key, value, good, reason):
        status = UNKNOWN if value is None else YES if good else NO
        criteria[key] = [status, reason if value is not None else 'information manquante']

    cp = d.get('postal')
    add('ville', cp, cp in config['towns'], str(cp))
    kind = (d.get('type') or '').lower()
    excluded = d.get('excluded')
    add('logement', excluded or kind or None, not excluded and kind == 'appartement', excluded or kind)
    add('pièces', d.get('rooms'), d.get('rooms') == 3, str(d.get('rooms')))
    add('chambres', d.get('beds'), d.get('beds') == 2, str(d.get('beds')))
    area = d.get('area')
    minimum = config['min_area_m2']
    if area is not None and area > 0:
        add('surface', area, area >= minimum, f'{area:g} m² (minimum {minimum:g} m²)')
    else:
        add('surface', None, False, '')

    cc, hc, charges = (d.get(k) for k in ('cc', 'hc', 'charges'))
    extra = d.get('mandatory', 0)
    computed = hc + charges + (d.get('parking_cc') or 0) if None not in (hc, charges) else None
    total = cc if cc is not None else computed
    if total is not None:
        total += extra
    floor = max(hc or 0, d.get('published') or 0) + extra
    conflict = cc is not None and (floor > total or computed is not None and cc != computed)
    if total is not None and total > config['budget']:
        reason = f'{total / 100:.2f} € CC'
        if conflict:
            reason += ' · montants publiés incohérents'
        add('budget', total, False, reason)
    elif conflict:
        criteria['budget'] = [UNKNOWN, 'montants publiés incohérents']
    elif total is None and floor <= config['budget']:
        criteria['budget'] = [UNKNOWN, 'charges ou loyer manquants']
    else:
        amount = total if total is not None else floor
        add('budget', amount, amount <= config['budget'], f'{amount / 100:.2f} €' + (' HC minimum' if total is None else ' CC'))

    for key, route, time in zip(('matin', 'soir'), d.get('routes', [None, None]), config['times']):
        if not route or not config['confirmed'] or d.get('precision') != 'adresse' or not route.get('peak'):
            reason = f'{time} provisoire, ' + (f"{route['minutes']} min indicatives" if route else 'non calculé')
            criteria[key] = [UNKNOWN, reason]
        else:
            minutes = route['minutes']
            add(key, minutes, minutes <= config['minutes'], f'{time} · {minutes} min')

    statuses = [v[0] for v in criteria.values()]
    status = NO if NO in statuses else UNKNOWN if UNKNOWN in statuses else YES
    coverage = {}
    if d.get('parking') and d['parking'].startswith('inclus'):
        coverage['parking'] = 1
    if all(criteria[k][0] == YES for k in ('matin', 'soir')):
        coverage['trajets'] = 1
    if d.get('town') == 'Villejuif' and 'gustave-roussy' in (d.get('district') or '').lower():
        coverage['quartier'] = 1
    if any(v.lower() == 'ligne 14' for v in d.get('observations', [])):
        coverage['ligne14'] = 1
    if total and criteria['surface'][0] == YES and criteria['budget'][0] == YES:
        coverage['surface_prix'] = min(1, d['area'] * 2000 / total)
    weights = config['weights']
    possible = sum(weights[k] for k in coverage)
    points = sum(weights[k] * v for k, v in coverage.items())
    score = round(points * 100 / possible) if possible and possible >= config['minimum'] and status != NO else UNKNOWN
    return dict(total=total, criteria=criteria, status=status, score=score,
                coverage=possible, assessed=list(coverage))
