from ..semantics import categories, magnitudes, page_records, toggles, update_impact, use_filters
from .contracts import Field, live


def clause_retrieval_distribution(records):
    snapshot = {}
    term_samples = (item['term'] for item in records)
    snapshot['term'] = categories(term_samples)
    weight_samples = (item['weight'] for item in records)
    snapshot['weight'] = magnitudes(weight_samples)
    lane_samples = (item['lane'] for item in records)
    snapshot['lane'] = categories(lane_samples)
    return snapshot


def review(previous, proposed):
    impact = update_impact(previous, proposed, metrics=clause_retrieval_distribution)
    impact["prior_warnings"] = clause_retrieval_warnings(previous)
    impact["current_warnings"] = clause_retrieval_warnings(proposed)
    return impact


def clause_retrieval_warnings(entries):
    warnings = []
    for entry in entries:
        signals = []
        if entry['lane'] not in {'word','fuzzy'}:
            signals.append('unsupported_retrieval_lane')
        if entry['lane'] == 'fuzzy' and len(entry['term']) != 3:
            signals.append('invalid_fuzzy_query_fragment')
        if not 0 < entry['weight'] <= 100:
            signals.append('zero_or_excessive_term_boost')
        if signals:
            warnings.append({'id': entry['id'], 'conditions': signals})
    return warnings


def clause_retrieval_filters(record, query):
    if 'term' in query and record.get('term') != query['term']:
        return False
    if 'weight_minimum' in query:
        threshold = query['weight_minimum']
        if 'weight' not in record or record['weight'] < threshold:
            return False
    if 'weight_maximum' in query:
        threshold = query['weight_maximum']
        if 'weight' not in record or record['weight'] > threshold:
            return False
    if 'lane' in query and record.get('lane') != query['lane']:
        return False
    return True


def normalize_clause_retrieval_filters(options):
    filters = {}
    if 'term' in options:
        filters['term'] = Field('term', 'text', True).parse(options['term'])
    if 'weight_minimum' in options:
        filters['weight_minimum'] = Field('weight_minimum', 'decimal', True).parse(options['weight_minimum'])
    if 'weight_maximum' in options:
        filters['weight_maximum'] = Field('weight_maximum', 'decimal', True).parse(options['weight_maximum'])
    if 'weight_minimum' in filters and 'weight_maximum' in filters:
        if filters['weight_minimum'] > filters['weight_maximum']:
            raise ValueError('weight:invalid_range')
    if 'lane' in options:
        filters['lane'] = Field('lane', 'text', True).parse(options['lane'])
    return filters


def browse(rows, options, at):
    offset, limit, after_id = use_filters(options, {
        'term',
        'weight_minimum',
        'weight_maximum',
        'lane',
    })
    query = normalize_clause_retrieval_filters(options)
    matching = [record for record in rows if live(record, at) and clause_retrieval_filters(record, query)]
    return page_records(matching, offset, limit, after_id)
