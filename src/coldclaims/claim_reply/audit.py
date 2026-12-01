from ..semantics import categories, magnitudes, page_records, toggles, update_impact, use_filters
from .contracts import Field, live


def claim_reply_distribution(records):
    snapshot = {}
    action_samples = (item['action'] for item in records)
    snapshot['action'] = categories(action_samples)
    instruction_samples = (item['instruction'] for item in records)
    snapshot['instruction'] = categories(instruction_samples)
    enabled_samples = (item['enabled'] for item in records)
    snapshot['enabled'] = toggles(enabled_samples)
    return snapshot


def review(previous, proposed):
    impact = update_impact(previous, proposed, metrics=claim_reply_distribution)
    impact["prior_warnings"] = claim_reply_warnings(previous)
    impact["current_warnings"] = claim_reply_warnings(proposed)
    return impact


def claim_reply_warnings(entries):
    warnings = []
    for entry in entries:
        signals = []
        if entry['action'] == 'manual_queue' and not entry['enabled']:
            signals.append('manual_queue_disabled')
        if len(entry['instruction']) < 4:
            signals.append('unsafe_empty_adjuster_instruction')
        if ' ' in entry['action']:
            signals.append('unsupported_adjuster_action')
        if signals:
            warnings.append({'id': entry['id'], 'conditions': signals})
    return warnings


def claim_reply_filters(record, query):
    if 'action' in query and record.get('action') != query['action']:
        return False
    if 'instruction' in query and record.get('instruction') != query['instruction']:
        return False
    if 'enabled' in query and record.get('enabled') != query['enabled']:
        return False
    return True


def normalize_claim_reply_filters(options):
    filters = {}
    if 'action' in options:
        filters['action'] = Field('action', 'text', True).parse(options['action'])
    if 'instruction' in options:
        filters['instruction'] = Field('instruction', 'text', True).parse(options['instruction'])
    if 'enabled' in options:
        filters['enabled'] = Field('enabled', 'flag', True).parse(options['enabled'])
    return filters


def browse(rows, options, at):
    offset, limit, after_id = use_filters(options, {
        'action',
        'instruction',
        'enabled',
    })
    query = normalize_claim_reply_filters(options)
    matching = [record for record in rows if live(record, at) and claim_reply_filters(record, query)]
    return page_records(matching, offset, limit, after_id)
