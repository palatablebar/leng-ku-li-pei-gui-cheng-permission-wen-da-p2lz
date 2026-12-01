from ..semantics import categories, magnitudes, page_records, toggles, update_impact, use_filters
from .contracts import Field, live


def adjuster_scope_distribution(records):
    snapshot = {}
    actor_samples = (item['actor'] for item in records)
    snapshot['actor'] = categories(actor_samples)
    team_samples = (item['team'] for item in records)
    snapshot['team'] = categories(team_samples)
    manual_samples = (item['manual'] for item in records)
    snapshot['manual'] = categories(manual_samples)
    permission_samples = (item['permission'] for item in records)
    snapshot['permission'] = categories(permission_samples)
    minimum_samples = (item['minimum'] for item in records)
    snapshot['minimum'] = magnitudes(minimum_samples)
    maximum_samples = (item['maximum'] for item in records)
    snapshot['maximum'] = magnitudes(maximum_samples)
    return snapshot


def review(previous, proposed):
    impact = update_impact(previous, proposed, metrics=adjuster_scope_distribution)
    impact["prior_warnings"] = adjuster_scope_warnings(previous)
    impact["current_warnings"] = adjuster_scope_warnings(proposed)
    return impact


def adjuster_scope_warnings(entries):
    warnings = []
    for entry in entries:
        signals = []
        if entry['permission'] not in {'allow','deny'}:
            signals.append('unknown_authorization_action')
        if not 1 <= entry['minimum'] <= entry['maximum']:
            signals.append('backwards_clause_grant_window')
        if entry['actor'] == '*' or entry['team'] == '*':
            signals.append('wildcard_staff_grant')
        if signals:
            warnings.append({'id': entry['id'], 'conditions': signals})
    return warnings


def adjuster_scope_filters(record, query):
    if 'actor' in query and record.get('actor') != query['actor']:
        return False
    if 'team' in query and record.get('team') != query['team']:
        return False
    if 'manual' in query and record.get('manual') != query['manual']:
        return False
    if 'permission' in query and record.get('permission') != query['permission']:
        return False
    if 'minimum_minimum' in query:
        threshold = query['minimum_minimum']
        if 'minimum' not in record or record['minimum'] < threshold:
            return False
    if 'minimum_maximum' in query:
        threshold = query['minimum_maximum']
        if 'minimum' not in record or record['minimum'] > threshold:
            return False
    if 'maximum_minimum' in query:
        threshold = query['maximum_minimum']
        if 'maximum' not in record or record['maximum'] < threshold:
            return False
    if 'maximum_maximum' in query:
        threshold = query['maximum_maximum']
        if 'maximum' not in record or record['maximum'] > threshold:
            return False
    return True


def normalize_adjuster_scope_filters(options):
    filters = {}
    if 'actor' in options:
        filters['actor'] = Field('actor', 'text', True).parse(options['actor'])
    if 'team' in options:
        filters['team'] = Field('team', 'text', True).parse(options['team'])
    if 'manual' in options:
        filters['manual'] = Field('manual', 'text', True).parse(options['manual'])
    if 'permission' in options:
        filters['permission'] = Field('permission', 'text', True).parse(options['permission'])
    if 'minimum_minimum' in options:
        filters['minimum_minimum'] = Field('minimum_minimum', 'integer', True).parse(options['minimum_minimum'])
    if 'minimum_maximum' in options:
        filters['minimum_maximum'] = Field('minimum_maximum', 'integer', True).parse(options['minimum_maximum'])
    if 'minimum_minimum' in filters and 'minimum_maximum' in filters:
        if filters['minimum_minimum'] > filters['minimum_maximum']:
            raise ValueError('minimum:invalid_range')
    if 'maximum_minimum' in options:
        filters['maximum_minimum'] = Field('maximum_minimum', 'integer', True).parse(options['maximum_minimum'])
    if 'maximum_maximum' in options:
        filters['maximum_maximum'] = Field('maximum_maximum', 'integer', True).parse(options['maximum_maximum'])
    if 'maximum_minimum' in filters and 'maximum_maximum' in filters:
        if filters['maximum_minimum'] > filters['maximum_maximum']:
            raise ValueError('maximum:invalid_range')
    return filters


def browse(rows, options, at):
    offset, limit, after_id = use_filters(options, {
        'actor',
        'team',
        'manual',
        'permission',
        'minimum_minimum',
        'minimum_maximum',
        'maximum_minimum',
        'maximum_maximum',
    })
    query = normalize_adjuster_scope_filters(options)
    matching = [record for record in rows if live(record, at) and adjuster_scope_filters(record, query)]
    return page_records(matching, offset, limit, after_id)
