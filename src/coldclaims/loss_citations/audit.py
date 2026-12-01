from ..semantics import categories, magnitudes, page_records, toggles, update_impact, use_filters
from .contracts import Field, live


def loss_citations_distribution(records):
    snapshot = {}
    manual_samples = (item['manual'] for item in records)
    snapshot['manual'] = categories(manual_samples)
    min_matches_samples = (item['min_matches'] for item in records)
    snapshot['min_matches'] = magnitudes(min_matches_samples)
    max_characters_samples = (item['max_characters'] for item in records)
    snapshot['max_characters'] = magnitudes(max_characters_samples)
    return snapshot


def review(previous, proposed):
    impact = update_impact(previous, proposed, metrics=loss_citations_distribution)
    impact["prior_warnings"] = loss_citations_warnings(previous)
    impact["current_warnings"] = loss_citations_warnings(proposed)
    return impact


def loss_citations_warnings(entries):
    warnings = []
    for entry in entries:
        signals = []
        if entry['min_matches'] < 1:
            signals.append('citation_minimum_words_invalid')
        if entry['max_characters'] < entry['min_matches']:
            signals.append('quote_limit_cannot_accommodate_words')
        if entry['max_characters'] > 1200:
            signals.append('unbounded_clause_output')
        if signals:
            warnings.append({'id': entry['id'], 'conditions': signals})
    return warnings


def loss_citations_filters(record, query):
    if 'manual' in query and record.get('manual') != query['manual']:
        return False
    if 'min_matches_minimum' in query:
        threshold = query['min_matches_minimum']
        if 'min_matches' not in record or record['min_matches'] < threshold:
            return False
    if 'min_matches_maximum' in query:
        threshold = query['min_matches_maximum']
        if 'min_matches' not in record or record['min_matches'] > threshold:
            return False
    if 'max_characters_minimum' in query:
        threshold = query['max_characters_minimum']
        if 'max_characters' not in record or record['max_characters'] < threshold:
            return False
    if 'max_characters_maximum' in query:
        threshold = query['max_characters_maximum']
        if 'max_characters' not in record or record['max_characters'] > threshold:
            return False
    return True


def normalize_loss_citations_filters(options):
    filters = {}
    if 'manual' in options:
        filters['manual'] = Field('manual', 'text', True).parse(options['manual'])
    if 'min_matches_minimum' in options:
        filters['min_matches_minimum'] = Field('min_matches_minimum', 'integer', True).parse(options['min_matches_minimum'])
    if 'min_matches_maximum' in options:
        filters['min_matches_maximum'] = Field('min_matches_maximum', 'integer', True).parse(options['min_matches_maximum'])
    if 'min_matches_minimum' in filters and 'min_matches_maximum' in filters:
        if filters['min_matches_minimum'] > filters['min_matches_maximum']:
            raise ValueError('min_matches:invalid_range')
    if 'max_characters_minimum' in options:
        filters['max_characters_minimum'] = Field('max_characters_minimum', 'integer', True).parse(options['max_characters_minimum'])
    if 'max_characters_maximum' in options:
        filters['max_characters_maximum'] = Field('max_characters_maximum', 'integer', True).parse(options['max_characters_maximum'])
    if 'max_characters_minimum' in filters and 'max_characters_maximum' in filters:
        if filters['max_characters_minimum'] > filters['max_characters_maximum']:
            raise ValueError('max_characters:invalid_range')
    return filters


def browse(rows, options, at):
    offset, limit, after_id = use_filters(options, {
        'manual',
        'min_matches_minimum',
        'min_matches_maximum',
        'max_characters_minimum',
        'max_characters_maximum',
    })
    query = normalize_loss_citations_filters(options)
    matching = [record for record in rows if live(record, at) and loss_citations_filters(record, query)]
    return page_records(matching, offset, limit, after_id)
