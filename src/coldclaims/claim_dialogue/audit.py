from ..semantics import categories, magnitudes, page_records, toggles, update_impact, use_filters
from .contracts import Field, live


def claim_dialogue_distribution(records):
    snapshot = {}
    thread_samples = (item['thread'] for item in records)
    snapshot['thread'] = categories(thread_samples)
    actor_samples = (item['actor'] for item in records)
    snapshot['actor'] = categories(actor_samples)
    team_samples = (item['team'] for item in records)
    snapshot['team'] = categories(team_samples)
    topic_samples = (item['topic'] for item in records)
    snapshot['topic'] = categories(topic_samples)
    last_seen_samples = (item['last_seen'] for item in records)
    snapshot['last_seen'] = magnitudes(last_seen_samples)
    return snapshot


def review(previous, proposed):
    impact = update_impact(previous, proposed, metrics=claim_dialogue_distribution)
    impact["prior_warnings"] = claim_dialogue_warnings(previous)
    impact["current_warnings"] = claim_dialogue_warnings(proposed)
    return impact


def claim_dialogue_warnings(entries):
    warnings = []
    for entry in entries:
        signals = []
        if entry['actor'] == '*' or entry['thread'] == '*':
            signals.append('anonymous_claim_thread')
        if not any(character.isalnum() for character in entry['topic']):
            signals.append('topic_has_no_searchable_words')
        if 'ends' in entry and entry['last_seen'] >= entry['ends']:
            signals.append('conversation_past_retention')
        if signals:
            warnings.append({'id': entry['id'], 'conditions': signals})
    return warnings


def claim_dialogue_filters(record, query):
    if 'thread' in query and record.get('thread') != query['thread']:
        return False
    if 'actor' in query and record.get('actor') != query['actor']:
        return False
    if 'team' in query and record.get('team') != query['team']:
        return False
    if 'topic' in query and record.get('topic') != query['topic']:
        return False
    if 'last_seen_minimum' in query:
        threshold = query['last_seen_minimum']
        if 'last_seen' not in record or record['last_seen'] < threshold:
            return False
    if 'last_seen_maximum' in query:
        threshold = query['last_seen_maximum']
        if 'last_seen' not in record or record['last_seen'] > threshold:
            return False
    return True


def normalize_claim_dialogue_filters(options):
    filters = {}
    if 'thread' in options:
        filters['thread'] = Field('thread', 'text', True).parse(options['thread'])
    if 'actor' in options:
        filters['actor'] = Field('actor', 'text', True).parse(options['actor'])
    if 'team' in options:
        filters['team'] = Field('team', 'text', True).parse(options['team'])
    if 'topic' in options:
        filters['topic'] = Field('topic', 'text', True).parse(options['topic'])
    if 'last_seen_minimum' in options:
        filters['last_seen_minimum'] = Field('last_seen_minimum', 'instant', True).parse(options['last_seen_minimum'])
    if 'last_seen_maximum' in options:
        filters['last_seen_maximum'] = Field('last_seen_maximum', 'instant', True).parse(options['last_seen_maximum'])
    if 'last_seen_minimum' in filters and 'last_seen_maximum' in filters:
        if filters['last_seen_minimum'] > filters['last_seen_maximum']:
            raise ValueError('last_seen:invalid_range')
    return filters


def browse(rows, options, at):
    offset, limit, after_id = use_filters(options, {
        'thread',
        'actor',
        'team',
        'topic',
        'last_seen_minimum',
        'last_seen_maximum',
    })
    query = normalize_claim_dialogue_filters(options)
    matching = [record for record in rows if live(record, at) and claim_dialogue_filters(record, query)]
    return page_records(matching, offset, limit, after_id)
