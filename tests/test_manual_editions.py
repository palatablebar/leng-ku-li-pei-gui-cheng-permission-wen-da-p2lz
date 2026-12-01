from copy import deepcopy

from coldclaims.manual_editions.service import inspect, materialize, run
from coldclaims.runtime import instant


ROWS = [{'id': 'north-a-1',
  'manual': 'cargo',
  'section': 'temp-report',
  'team': 'north',
  'version': 1,
  'state': 'live',
  'text': 'Keep the temperature report for spoiled freight for 24 hours.',
  'action': 'preserve_sensor_export'},
 {'id': 'south-a-1',
  'manual': 'cargo-south',
  'section': 'temp-report',
  'team': 'south',
  'version': 1,
  'state': 'live',
  'text': 'For spoiled freight send the temperature report to the south desk.',
  'action': 'escalate_south'},
 {'id': 'north-z-1',
  'manual': 'fleet',
  'section': 'late-truck',
  'team': 'north',
  'version': 1,
  'state': 'withdrawn',
  'text': 'A temperature report for truck delays is optional.',
  'action': 'ignore_sensor_export'}]
UPSTREAM = {'claim_dialogue': {'items': ['temperature', 'report', 'spoiled', 'freight'],
                    'reasons': {},
                    'actor': 'desk-4',
                    'topic': 'spoiled freight',
                    'team': 'north',
                    'question': 'how long for temperature report'}}
QUERY = {'actor': 'desk-4',
 'team': 'north',
 'thread': 'case-a',
 'question': 'how long for temperature report',
 'at': '2026-12-01T08:00:00Z'}
AT = instant(QUERY['at'])
EXPECTED = {'items': ['north-a-1']}


def test_current_manual_editions_decision_matches_reference():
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
    accepted, rejected = materialize([], [dict(ROWS[0], manual=None), *ROWS[1:]], allow_remove=False)
    assert {row['id'] for row in accepted} == {row['id'] for row in ROWS[1:]}
    assert len(rejected) == 1
    assert rejected[0]['row'] == 1
    assert rejected[0]['reason'].startswith('manual:')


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


def test_withdrawal_tombstone_does_not_resurrect_an_older_clause():
    rows, request, upstream = deepcopy((ROWS, QUERY, UPSTREAM))
    rows.append(dict(rows[0], id="updated", version=2, state="withdrawn"))
    decision = inspect(rows, request, upstream, AT)['decision']
    assert decision["items"] == []
    assert decision["suppressed"] == 2
