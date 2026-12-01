from copy import deepcopy

from coldclaims.claim_reply.service import inspect, materialize, run
from coldclaims.runtime import instant


ROWS = [{'id': 'preserve', 'action': 'preserve_sensor_export', 'instruction': '通知理赔岗保留传感器导出', 'enabled': True},
 {'id': 'escalate', 'action': 'manual_queue', 'instruction': '转当班主管补查条文', 'enabled': True}]
UPSTREAM = {'loss_citations': {'items': ['north-a-1'],
                    'reasons': {},
                    'citations': {'north-a-1': {'text': 'Keep the temperature report for spoiled '
                                                        'freight for 24 hours.',
                                                'manual': 'cargo',
                                                'section': 'temp-report',
                                                'version': 1,
                                                'action': 'preserve_sensor_export'}},
                    'reason': 'verified'}}
QUERY = {'actor': 'desk-4',
 'team': 'north',
 'thread': 'case-a',
 'question': 'how long for temperature report',
 'at': '2026-12-01T08:00:00Z'}
AT = instant(QUERY['at'])
EXPECTED = {'items': ['north-a-1'], 'action': 'preserve_sensor_export'}


def test_current_claim_reply_decision_matches_reference():
    receipt = inspect(deepcopy(ROWS), QUERY, UPSTREAM, AT)
    assert receipt['evaluated'] == len(ROWS)
    assert receipt['rejected'] == []
    for key, value in EXPECTED.items():
        assert receipt['decision'][key] == value


def test_duplicate_identifiers_leave_previous_revision_intact():
    accepted, rejected = materialize(ROWS, [ROWS[0], dict(ROWS[0], operation='remove')], allow_remove=True)
    assert sorted(row['id'] for row in accepted) == sorted(row['id'] for row in ROWS)
    assert [item['reason'] for item in rejected] == ['ambiguous_identifier', 'ambiguous_identifier']


def test_invalid_supplier_value_is_quarantined_at_its_row():
    accepted, rejected = materialize([], [dict(ROWS[0], action=None), *ROWS[1:]], allow_remove=False)
    assert {row['id'] for row in accepted} == {row['id'] for row in ROWS[1:]}
    assert len(rejected) == 1
    assert rejected[0]['row'] == 1
    assert rejected[0]['reason'].startswith('action:')


def test_temporal_window_is_half_open():
    effective, _ = materialize([], [dict(row, ends=QUERY['at']) for row in ROWS], allow_remove=False)
    assert len(effective) == len(ROWS)
    assert run(effective, QUERY, UPSTREAM, AT) == run([], QUERY, UPSTREAM, AT)


def test_delta_withdrawal_removes_only_its_object():
    baseline, _ = materialize([], ROWS, allow_remove=False)
    removed = ROWS[0]['id']
    accepted, rejected = materialize(baseline, [{'id': removed, 'operation': 'remove'}], allow_remove=True)
    assert [row['id'] for row in accepted] == sorted(row['id'] for row in baseline if row['id'] != removed)
    unchanged, duplicate = materialize(accepted, [{'id': removed, 'operation': 'remove'}], allow_remove=True)
    assert rejected == []
    assert duplicate[0]['reason'] == 'unknown_withdrawal'
    assert unchanged == accepted


def test_disabled_action_never_releases_a_partial_answer():
    rows, request, upstream = deepcopy((ROWS, QUERY, UPSTREAM))
    rows[0]["enabled"] = False
    decision = inspect(rows, request, upstream, AT)['decision']
    assert decision["items"] == []
    assert decision["action"] == "manual_queue"
