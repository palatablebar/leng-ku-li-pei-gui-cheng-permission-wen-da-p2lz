from collections import defaultdict

from ..semantics import outcome


def controlling_edition(rows, team):
    history = defaultdict(list)
    for item in rows:
        if item['team'] == team and item['version'] > 0:
            history[item['manual'], item['section']].append(item)
    live, suppressed = {}, 0
    for revisions in history.values():
        newest = max(item['version'] for item in revisions)
        matching = [row for row in revisions if row['version'] == newest]
        if len(matching) != 1 or matching[0]['state'] != 'live':
            suppressed += 1
            continue
        entry = matching[0]
        live[entry['id']] = entry
    return live, suppressed


def evaluate(rows, request, upstream, at):
    query = upstream['claim_dialogue']
    head, tombstoned = controlling_edition(rows, query['team'])
    return outcome(sorted(head), sections=head, suppressed=tombstoned, actor=query['actor'],
                   team=query['team'], terms=query['items'])
