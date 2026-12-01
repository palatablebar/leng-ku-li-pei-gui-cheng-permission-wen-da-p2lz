from collections import defaultdict

from ..semantics import outcome


def authorized_sections(sections, grants):
    manual_rules = defaultdict(list)
    for grant in grants:
        manual_rules[grant['manual']].append(grant)
    allowed = {}
    for key, section in sections.items():
        current = [grant for grant in manual_rules[section['manual']]
                   if grant['minimum'] <= section['version'] <= grant['maximum']]
        if any(grant['permission'] == 'deny' for grant in current):
            continue
        if any(grant['permission'] == 'allow' for grant in current):
            allowed[key] = section
    return allowed


def evaluate(rows, request, upstream, at):
    edition = upstream['manual_editions']
    scoped = [entry for entry in rows if entry['actor'] == edition['actor'] and entry['team'] == edition['team']]
    allowed = authorized_sections(edition['sections'], scoped)
    visibility = 'scoped' if allowed else 'no_visible_evidence'
    return outcome(sorted(allowed), sections=allowed, terms=edition['terms'], visibility=visibility)
