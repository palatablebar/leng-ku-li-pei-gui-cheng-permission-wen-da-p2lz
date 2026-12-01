from ..semantics import outcome, words


def citation(section, limits, query):
    visible = section['text'].strip()
    if not 1 <= limits['min_matches'] <= len(set(words(visible)) & query):
        return None
    if not 1 <= len(visible) <= limits['max_characters']:
        return None
    return {'text': visible, 'manual': section['manual'], 'section': section['section'],
            'version': section['version'], 'action': section['action']}


def evaluate(rows, request, upstream, at):
    ranked = upstream['clause_retrieval']
    guard = {rule['manual']: rule for rule in rows}
    evidence = {}
    query = set(ranked['terms'])
    for key in ranked['items']:
        record = ranked['sections'][key]
        allowance = guard.get(record['manual'])
        if allowance:
            verified = citation(record, allowance, query)
            if verified:
                evidence[key] = verified
    reason = 'verified' if evidence else ('citation_threshold' if ranked['items'] else ranked['reason'])
    return outcome(evidence, citations=evidence, reason=reason)
