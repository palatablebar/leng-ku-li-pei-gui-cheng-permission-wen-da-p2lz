from ..semantics import outcome


def handbook(rows):
    disabled = {row['action'] for row in rows if not row['enabled']}
    return {row['action']: row['instruction'] for row in rows if row['action'] not in disabled}


def evaluate(rows, request, upstream, at):
    verified = upstream['loss_citations']
    options = handbook(rows)
    evidence = [verified['citations'][key] for key in verified['items']]
    recommended = {entry['action'] for entry in evidence}
    if len(recommended) == 1:
        action = recommended.pop()
        if action in options:
            return outcome(verified['items'], citations=evidence, action=action, instruction=options[action])
    reason = 'action_unavailable_or_conflicting' if evidence else verified['reason']
    return outcome(reasons={'evidence': reason}, citations=[], action='manual_queue',
                   instruction=options.get('manual_queue', '请求人工复核'))
