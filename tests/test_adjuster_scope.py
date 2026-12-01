from copy import deepcopy

from coldclaims.adjuster_scope.service import inspect, materialize, run
from coldclaims.runtime import instant


ROWS = [{'id': 'north-desk',
  'actor': 'desk-4',
  'team': 'north',
  'manual': 'cargo',
  'permission': 'allow',
  'minimum': 1,
  'maximum': 5},
 {'id': 'other-desk',
  'actor': 'desk-8',
  'team': 'south',
  'manual': 'cargo-south',
  'permission': 'allow',
  'minimum': 1,
  'maximum': 5}]
UPSTREAM = {'manual_editions': {'items': ['north-a-1'],
                     'reasons': {},
                     'sections': {'north-a-1': {'id': 'north-a-1',
                                                'manual': 'cargo',
                                                'section': 'temp-report',
                                                'team': 'north',
                                                'version': 1,
                                                'state': 'live',
                                                'text': 'Keep the temperature report for spoiled '
                                                        'freight for 24 hours.',
                                                'action': 'preserve_sensor_export'}},
                     'suppressed': 1,
                     'actor': 'desk-4',
                     'team': 'north',
                     'terms': ['temperature', 'report', 'spoiled', 'freight']}}
QUERY = {'actor': 'desk-4',
 'team': 'north',
 'thread': 'case-a',
 'question': 'how long for temperature report',
 'at': '2026-12-01T08:00:00Z'}
AT = instant(QUERY['at'])
EXPECTED = {'items': ['north-a-1']}


def test_current_adjuster_scope_decision_matches_reference():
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
    accepted, rejected = materialize([], [dict(ROWS[0], actor=None), *ROWS[1:]], allow_remove=False)
    assert {row['id'] for row in accepted} == {row['id'] for row in ROWS[1:]}
    assert len(rejected) == 1
    assert rejected[0]['row'] == 1
    assert rejected[0]['reason'].startswith('actor:')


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


def test_permission_deny_precedes_positive_grant():
    rows, request, upstream = deepcopy((ROWS, QUERY, UPSTREAM))
    rows.append(dict(rows[0],id="denied",permission="deny"))
    decision = inspect(rows, request, upstream, AT)['decision']
    assert decision["items"] == []
    assert decision["visibility"] == "no_visible_evidence"
