from collections.abc import Mapping
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from .runtime import Registry
from .claim_dialogue import service as claim_dialogue
from .manual_editions import service as manual_editions
from .adjuster_scope import service as adjuster_scope
from .clause_retrieval import service as clause_retrieval
from .loss_citations import service as loss_citations
from .claim_reply import service as claim_reply

TITLE = '冷库理赔规程权限问答'
CHANNELS = {
    'claim_dialogue': claim_dialogue,
    'manual_editions': manual_editions,
    'adjuster_scope': adjuster_scope,
    'clause_retrieval': clause_retrieval,
    'loss_citations': loss_citations,
    'claim_reply': claim_reply,
}
SAMPLE = Path(__file__).resolve().parents[2] / 'sample_data' / 'operations.json'


def fixture():
    source = Path(os.environ.get('SERVICE_FIXTURE', SAMPLE))
    return json.loads(source.read_text(encoding='utf-8'))


def open_store(path=None):
    target = path or os.environ.get('SERVICE_DB', 'var/state.sqlite3')
    store = Registry(target, CHANNELS)
    store.provision(fixture())
    return store


def summarize(result):
    if result['status'] != 'served':
        return result
    return {'receipt': result.get('receipt'), 'result': result['result'],
            'versions': {stage['channel']: stage['revision'] for stage in result['trace']},
            'quarantined': {stage['channel']: stage['quarantined'] for stage in result['trace'] if stage['quarantined']}}


def demonstration():
    sample = fixture()
    with TemporaryDirectory(prefix='service-demo-') as directory:
        database = Path(directory) / 'decisions.sqlite'
        store = open_store(database)
        change = sample['change']
        channel = change['channel']
        baseline = store.decide(sample['request'])
        update = store.publish(channel, change['publication'])
        changed = open_store(database).decide(dict(sample['request'], at=change['after']))
        reversal = store.rollback(channel, change['rollback'])
        restored = open_store(database).decide(dict(sample['request'], at=change['restored']))
        dirty_request = sample['degraded']
        if not isinstance(dirty_request, Mapping):
            raise ValueError('degraded fixture must be a request object')
        degraded = store.decide(dirty_request)
        return {'service': TITLE, 'baseline': summarize(baseline), 'publication': update,
                'changed': summarize(changed), 'rollback': reversal,
                'restored': summarize(restored), 'degraded': summarize(degraded)}
