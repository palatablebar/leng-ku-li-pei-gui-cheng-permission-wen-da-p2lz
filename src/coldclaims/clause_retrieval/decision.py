from collections import defaultdict

from ..semantics import outcome, ranked, union_ranks, words


def fragments(term):
    return {term[index:index+3] for index in range(len(term)-2)}


def term_scores(sections, query, weights):
    direct, approximate = {}, {}
    phrases = {piece for term in query for piece in fragments(term)}
    for key, section in sections.items():
        tokens = set(words(section['text']))
        common = query & tokens
        if common:
            direct[key] = sum(weights['word'].get(term, 1) for term in sorted(common)) / max(1, len(tokens))
        overlap = phrases & {piece for token in tokens for piece in fragments(token)}
        if overlap:
            approximate[key] = sum(weights['fuzzy'].get(piece, 1) for piece in sorted(overlap)) / len(phrases)
    return direct, approximate


def evaluate(rows, request, upstream, at):
    scope = upstream['adjuster_scope']
    weights = defaultdict(dict)
    for row in rows:
        if row['weight'] > 0:
            weights[row['lane']][row['term']] = row['weight']
    direct, fuzzy = term_scores(scope['sections'], set(scope['terms']), weights)
    hits, ranks = union_ranks(ranked(direct), ranked(fuzzy))
    reason = scope['visibility'] if scope['visibility'] != 'scoped' else ('matched' if hits else 'unmatched_query')
    return outcome(hits, rank=ranks, sections=scope['sections'], reason=reason, terms=scope['terms'])
