"""Synthetic records only. No participant or licensed result is represented here."""
import copy
import io
import json
import random
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from scripts.score_workflow_trials import main, score

GOOD = dict(engineering=True, faults_detected=True, no_false_pass=True, no_lost_edit=True)


def trials(studio=100, reference=100, release='0.24.0', job='layout', tool='klayout-magic', evaluator='E1', designs=''):
    """Twelve attempts per tool: six participants, two pairs, alternating order."""
    rows = []
    for person in range(6):
        for pair in range(2):
            for side, seconds in (('studio', studio), (tool, reference)):
                own = side == 'studio'
                rows.append(dict(
                    id=f'{release}-{job}-{tool}-{person}-{pair}-{side}', release=release, job=job, participant=f'P{person}',
                    evaluator=evaluator, pair=f'{designs or release}-D{person}{pair}', variant='A' if own == (pair == 0) else 'B', reference=tool, tool=side,
                    version=release if own else '1.0', build='a' * 64 if own else 'build-1', order=1 if own == (pair == 0) else 2,
                    conditions=dict(timeout_seconds=1000, corners='tt'), outcome='complete', seconds=seconds, assisted=False,
                    checks=dict(GOOD), evidence='synthetic', rehearsal=False))
    return rows


def run(rows):
    return score(dict(schema=1, kind='studio-workflow-trials', attempts=rows))


def own(rows):
    return [r for r in rows if r['tool'] == 'studio']


class WorkflowTrials(unittest.TestCase):
    def one(self, rows):
        report = run(rows)
        self.assertEqual(len(report['results']), 1)
        return report['results'][0]

    def failed(self, result):
        return [g['name'] for g in result['gates'] if not g['passed']]

    def test_thresholds_include_equality_and_exclude_just_beyond(self):
        for seconds, parity, lead in ((75, True, True), (75.001, True, False), (110, True, False), (110.001, False, False)):
            with self.subTest(seconds):
                r = self.one(trials(studio=seconds))
                self.assertEqual((r['parity'], r['meets_lead_ratio'], r['errors']), (parity, lead, []))
        # 0.33 / 0.30 is 1.1 exactly, although the floating-point quotient is larger.
        self.assertTrue(self.one(trials(studio=.33, reference=.30))['parity'])

    def test_a_faster_wrong_answer_fails(self):
        for name in GOOD:
            with self.subTest(name):
                rows = trials(studio=1)
                own(rows)[0]['checks'][name] = False
                r = self.one(rows)
                self.assertFalse(r['parity'] or r['meets_lead_ratio'])
                self.assertEqual((r['studio']['unassisted_successes'], r['studio']['quality_failures']), (11, 1))
                self.assertEqual(r['ratio']['pairs'], 11)

    def test_help_timeouts_and_failures_stay_in_the_denominator(self):
        rows = trials(studio=50)
        a, b, c = own(rows)[:3]
        a['assisted'] = True
        self.assertTrue(self.one(rows)['studio']['unassisted_successes'] == 11)
        b.update(outcome='timeout', seconds=None)
        c.update(outcome='abandoned', seconds=20)
        r = self.one(rows)
        self.assertEqual({k: r['studio'][k] for k in ('attempts', 'unassisted_successes', 'assisted', 'timeouts', 'failed_or_abandoned')},
                         dict(attempts=12, unassisted_successes=9, assisted=1, timeouts=1, failed_or_abandoned=1))
        self.assertIn('at least 11 unassisted Studio successes', self.failed(r))
        self.assertIn('no fewer successes than the reference', self.failed(r))

    def test_one_failure_is_allowed_only_if_the_reference_is_not_better(self):
        rows = trials()
        own(rows)[0].update(outcome='failed')
        self.assertEqual(self.failed(self.one(rows)), ['no fewer successes than the reference', 'median time ratio at most 0.75'])
        next(r for r in rows if r['tool'] != 'studio').update(outcome='failed')
        self.assertTrue(self.one(rows)['parity'])

    def test_bad_records_cannot_manufacture_a_win(self):
        def change(fn, index=0):
            rows = trials(studio=10)
            fn(rows, own(rows)[index])
            return rows
        cases = {
            'positive number': change(lambda rows, r: r.update(seconds=0)), 'after the timeout': change(lambda rows, r: r.update(seconds=1001)),
            'duplicate id': change(lambda rows, r: r.update(id=rows[5]['id'])), 'no studio attempt': change(lambda rows, r: rows.remove(r)),
            'second studio attempt': change(lambda rows, r: rows.append({**copy.deepcopy(r), 'id': 'retry'})),
            'different conditions': change(lambda rows, r: r['conditions'].update(corners='ss')),
            'same design variant': change(lambda rows, r: r.update(variant='B')), 'SHA-256': change(lambda rows, r: r.update(build='latest')),
            'different builds': change(lambda rows, r: r.update(build='b' * 64)), 'evaluator is': change(lambda rows, r: r.update(evaluator='P0')),
            'evidence is missing': change(lambda rows, r: r.update(evidence='')), 'four checks': change(lambda rows, r: r['checks'].pop('no_lost_edit')),
            'found 5 participants': [r for r in trials(studio=10) if r['participant'] != 'P0'],
        }
        swapped = trials(studio=10)
        for r in swapped:
            r['order'] = 1 if r['tool'] == 'studio' else 2
        cases['start once with each tool'] = swapped
        for words, rows in cases.items():
            with self.subTest(words):
                r = self.one(rows)
                self.assertTrue(any(words in e for e in r['errors']), r['errors'])
                self.assertFalse(r['parity'] or r['meets_lead_ratio'])
                self.assertIn('valid records', self.failed(r))

    def test_rehearsals_are_counted_but_never_scored(self):
        practice = [{**r, 'rehearsal': True, 'seconds': 1} for r in trials()]
        report = run(practice + trials(studio=120))
        self.assertEqual((report['attempts'], report['rehearsals_excluded']), (24, 24))
        self.assertFalse(report['results'][0]['parity'])
        self.assertEqual(run(practice)['results'], [])
        with self.assertRaisesRegex(ValueError, 'rehearsal'):
            run([{k: v for k, v in r.items() if k != 'rehearsal'} for r in trials()])

    def test_a_lead_needs_two_fresh_independent_releases(self):
        first = trials(studio=70)
        def shown(second):
            return run(first + second)['leads'][0]['demonstrated']
        self.assertFalse(run(first)['leads'][0]['demonstrated'])
        self.assertTrue(shown(trials(studio=70, release='0.25.0', evaluator='E2')))
        self.assertFalse(shown(trials(studio=70, release='0.25.0', evaluator='E1')))
        self.assertFalse(shown(trials(studio=70, release='0.25.0', evaluator='E2', designs='0.24.0')))
        self.assertFalse(shown(trials(studio=80, release='0.25.0', evaluator='E2')))

    def test_jobs_and_comparators_are_separate_and_cadence_stays_unmeasured(self):
        report = run(trials(studio=50) + trials(studio=200, job='amplifier'))
        self.assertEqual([(r['job'], r['parity']) for r in report['results']], [('amplifier', False), ('layout', True)])
        self.assertEqual(report['cadence'], 'unmeasured')
        broken = trials(tool='cadence-virtuoso')
        broken.pop()
        self.assertEqual(run(broken)['cadence'], 'unmeasured')
        self.assertEqual(run(trials(tool='cadence-virtuoso'))['cadence'], 'measured')

    def test_result_does_not_depend_on_record_order(self):
        rows = trials(studio=90)
        expected = run(rows)
        random.Random(4).shuffle(rows)
        self.assertEqual(run(rows), expected)

    def test_command_reports_the_failed_gate(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'trials.json'
            path.write_text(json.dumps(dict(schema=1, kind='studio-workflow-trials', attempts=trials(studio=150))))
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(main([str(path)]), 0)
            self.assertIn('parity NOT MET', out.getvalue())
            self.assertIn('FAIL · median time ratio at most 1.10 · 1.5000 over 12 pair(s)', out.getvalue())
            path.write_text('{}')
            with redirect_stderr(io.StringIO()):
                self.assertEqual(main([str(path)]), 2)


if __name__ == '__main__':
    unittest.main()
