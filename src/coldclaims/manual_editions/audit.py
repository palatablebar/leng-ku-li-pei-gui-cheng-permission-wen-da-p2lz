from ..semantics import categories, magnitudes, page_records, toggles, update_impact, use_filters
from .contracts import Field, live


def manual_editions_distribution(records):
    snapshot = {}
    manual_samples = (item['manual'] for item in records)
    snapshot['manual'] = categories(manual_samples)
    section_samples = (item['section'] for item in records)
    snapshot['section'] = categories(section_samples)
    team_samples = (item['team'] for item in records)
    snapshot['team'] = categories(team_samples)
    version_samples = (item['version'] for item in records)
    snapshot['version'] = magnitudes(version_samples)
    state_samples = (item['state'] for item in records)
    snapshot['state'] = categories(state_samples)
    text_samples = (item['text'] for item in records)
    snapshot['text'] = categories(text_samples)
    action_samples = (item['action'] for item in records)
    snapshot['action'] = categories(action_samples)
    return snapshot


def review(previous, proposed):
    impact = update_impact(previous, proposed, metrics=manual_editions_distribution)
    impact["prior_warnings"] = manual_editions_warnings(previous)
    impact["current_warnings"] = manual_editions_warnings(proposed)
    return impact


def manual_editions_warnings(entries):
    warnings = []
    for entry in entries:
        signals = []
        if entry['version'] <= 0:
            signals.append('invalid_manual_edition_number')
        if entry['state'] == 'live' and len(entry['text']) < 10:
            signals.append('live_clause_missing_body')
        if entry['state'] not in {'live','withdrawn'}:
            signals.append('unknown_closure_state')
        if signals:
            warnings.append({'id': entry['id'], 'conditions': signals})
    return warnings


def manual_editions_filters(record, query):
    if 'manual' in query and record.get('manual') != query['manual']:
        return False
    if 'section' in query and record.get('section') != query['section']:
        return False
    if 'team' in query and record.get('team') != query['team']:
        return False
    if 'version_minimum' in query:
        threshold = query['version_minimum']
        if 'version' not in record or record['version'] < threshold:
            return False
    if 'version_maximum' in query:
        threshold = query['version_maximum']
        if 'version' not in record or record['version'] > threshold:
            return False
    if 'state' in query and record.get('state') != query['state']:
        return False
    if 'text' in query and record.get('text') != query['text']:
        return False
    if 'action' in query and record.get('action') != query['action']:
        return False
    return True


def normalize_manual_editions_filters(options):
    filters = {}
    if 'manual' in options:
        filters['manual'] = Field('manual', 'text', True).parse(options['manual'])
    if 'section' in options:
        filters['section'] = Field('section', 'text', True).parse(options['section'])
    if 'team' in options:
        filters['team'] = Field('team', 'text', True).parse(options['team'])
    if 'version_minimum' in options:
        filters['version_minimum'] = Field('version_minimum', 'integer', True).parse(options['version_minimum'])
    if 'version_maximum' in options:
        filters['version_maximum'] = Field('version_maximum', 'integer', True).parse(options['version_maximum'])
    if 'version_minimum' in filters and 'version_maximum' in filters:
        if filters['version_minimum'] > filters['version_maximum']:
            raise ValueError('version:invalid_range')
    if 'state' in options:
        filters['state'] = Field('state', 'text', True).parse(options['state'])
    if 'text' in options:
        filters['text'] = Field('text', 'text', True).parse(options['text'])
    if 'action' in options:
        filters['action'] = Field('action', 'text', True).parse(options['action'])
    return filters


def browse(rows, options, at):
    offset, limit, after_id = use_filters(options, {
        'manual',
        'section',
        'team',
        'version_minimum',
        'version_maximum',
        'state',
        'text',
        'action',
    })
    query = normalize_manual_editions_filters(options)
    matching = [record for record in rows if live(record, at) and manual_editions_filters(record, query)]
    return page_records(matching, offset, limit, after_id)
