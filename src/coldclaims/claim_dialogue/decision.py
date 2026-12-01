from .contracts import seconds_until
from ..semantics import outcome, text, words

STOP = {'how','for','long','is','can','when','the','what','a','of','my'}


def follow_topic(rows, actor, team, thread, now):
    candidates = [entry for entry in rows if entry['actor'] == actor and entry['team'] == team
                  and entry['thread'] == thread and 0 <= seconds_until(now, entry['last_seen']) < 1800]
    if not candidates:
        return None
    seen = max(entry['last_seen'] for entry in candidates)
    topics = {entry['topic'] for entry in candidates if entry['last_seen'] == seen}
    return topics.pop() if len(topics) == 1 else None


def evaluate(rows, request, upstream, at):
    actor, team = text(request, 'actor'), text(request, 'team')
    question = text(request, 'question')
    thread = text(request, 'thread')
    explicit = request.get('topic')
    topic = text(request, 'topic') if explicit is not None else follow_topic(rows, actor, team, thread, at)
    query = list(dict.fromkeys(token for token in words(question + ' ' + (topic or '')) if token not in STOP))
    return outcome(query, actor=actor, topic=topic, team=team, question=question)
