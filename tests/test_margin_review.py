"""A changed test must never look like a better circuit."""
import unittest
from pathlib import Path
from unittest.mock import patch

from icstudio import margin_review as review
from icstudio.model import clone, design_digest, load_project
from icstudio.run_archive import header
from icstudio.test_plans import iter_prepare, matrix, requirements

EXAMPLE = Path(__file__).resolve().parents[1] / 'examples/inverter_delay.icproj'


def prepare(settings, engine, project, cell):
    return dict(project=clone(project), cell=cell, settings=clone(settings), engine=engine, executable='/engines/ngspice')


class PointReview(unittest.TestCase):
    def setUp(self):
        p = self.p = load_project(EXAMPLE)
        p['testbenches'][0]['measurements'][0]['max'] = '100p'
        self.plan = p['test_plans'][0]
        self.dut = next(c for c in p['cells'] if c['name'] == 'inverter')
        self.jobs = list(iter_prepare(p, self.plan, prepare))
        self.before = self.done(self.jobs[1], 150e-12, 'base')
        self.definition = next(r for r in requirements(self.jobs[1]) if r['name'] == 'tPLH')

    def done(self, job, value, key, status=None, engine='e' * 64):
        measured = dict(name='tPLH', value=value, status=status or ('passed' if value <= 100e-12 else 'failed'))
        return dict(id=key, name=key, state='Complete', log='', job=job, result=dict(engine_hash=engine, measurements=[measured]))

    def edited(self, fn=None):
        p = clone(self.p)
        p['revision'] += 1
        cells = {c['name']: c for c in p['cells']}
        (fn or (lambda p, cells: cells['inverter']['devices'][0]['params'].update(w='4u')))(p, cells)
        return p

    def run_again(self, project, value, **options):
        return self.done(review.recheck(self.before, project, prepare), value, 'again', **options)

    def test_recheck_runs_the_same_point_and_stays_out_of_the_matrix(self):
        project = self.edited()
        before = design_digest(project)
        job = review.recheck(self.before, project, prepare)
        self.assertEqual((job['case']['index'], job['case']['labels']), (self.jobs[1]['case']['index'], self.jobs[1]['case']['labels']))
        self.assertEqual(design_digest(project), before)
        self.assertEqual(header(job)['recheck'], 'base')
        self.assertNotIn('recheck', header(self.jobs[1]))
        self.assertEqual(matrix([self.done(job, 1e-12, 'x')], job['case']['group'])['rows'], [])

    def test_a_design_edit_is_compared_by_margin(self):
        for value, state in ((80e-12, 'fixed'), (120e-12, 'improved'), (150e-12, 'unchanged'), (200e-12, 'worse')):
            with self.subTest(state):
                r = review.compare_point(self.before, self.run_again(self.edited(), value), self.definition)
                self.assertEqual((r['state'], r['reasons']), (state, []))
                self.assertAlmostEqual(r['delta'], 150e-12 - value)
                self.assertEqual([k for k, _, _ in r['design']], ['inverter / MP1 / params'])
        self.before['result']['measurements'][0].update(value=90e-12, status='passed')
        self.assertEqual(review.compare_point(self.before, self.run_again(self.edited(), 130e-12), self.definition)['state'], 'broken')

    def test_layout_edits_are_listed(self):
        project = self.edited(lambda p, cells: cells['inverter']['shapes'].append(
            dict(id='s1', kind='rect', layer=p['pdk']['layers'][0]['name'], points=[[0, 0], [500, 500]], net='', device_id='')))
        r = review.compare_point(self.before, self.run_again(project, 120e-12), self.definition)
        self.assertEqual((r['state'], [k for k, _, _ in r['design']]), ('improved', ['inverter / layout']))

    def test_an_easier_test_is_never_an_improvement(self):
        def bench(p, cells):
            return cells['tb_inverter']['devices']
        edits = {
            'load': lambda p, cells: bench(p, cells)[3].update(value='1f'),
            'supply': lambda p, cells: bench(p, cells)[1].update(value='3.3'),
            'analysis': lambda p, cells: p['testbenches'][0]['analysis'].update(step='100p'),
            'limit': lambda p, cells: p['testbenches'][0]['measurements'][0].update(max='1n'),
            'source inside the design': lambda p, cells: cells['inverter']['devices'].append(
                {**clone(bench(p, cells)[1]), 'id': 'vx', 'name': 'VX', 'net_labels': {}, 'nets': {'p': cells['inverter']['ports'][0], 'n': '0'}}),
            'model': lambda p, cells: p['pdk'].update(name='other'),
        }
        for name, edit in edits.items():
            with self.subTest(name):
                r = review.compare_point(self.before, self.run_again(self.edited(edit), 1e-12), self.definition)
                self.assertEqual(r['state'], 'not comparable')
                self.assertIsNone(r['delta'])
                self.assertTrue(r['reasons'])

    def test_a_variable_counts_as_test_only_if_the_bench_uses_it(self):
        self.p['parameters']['WP'] = '2u'
        self.jobs = list(iter_prepare(self.p, self.plan, prepare))
        self.before = self.done(self.jobs[1], 150e-12, 'base')
        r = review.compare_point(self.before, self.run_again(self.edited(lambda p, c: p['parameters'].update(WP='3u')), 120e-12), self.definition)
        self.assertEqual((r['state'], [k for k, _, _ in r['design']]), ('improved', ['Variable / WP']))
        self.assertTrue(review._uses(self.jobs[1], 'CL'))

    def test_other_engines_conditions_and_unfinished_runs_are_not_comparable(self):
        again = self.run_again(self.edited(), 1e-12)
        cases = {'engine': self.run_again(self.edited(), 1e-12, engine='f' * 64), 'no engine': self.run_again(self.edited(), 1e-12, engine=''),
                 'failed': {**again, 'state': 'Failed', 'log': 'no convergence'}, 'no value': self.run_again(self.edited(), None, status='error')}
        other = clone(again)
        other['job']['case']['labels']['temperature'] = 85
        unrelated = clone(again)
        unrelated['job']['recheck']['baseline'] = 'another'
        cases.update(condition=other, unrelated=unrelated)
        for name, row in cases.items():
            with self.subTest(name):
                self.assertEqual(review.compare_point(self.before, row, self.definition)['state'], 'not comparable')
        self.assertEqual(review.compare_point(self.before, {**again, 'state': 'Running'}, self.definition)['state'], 'waiting')

    def test_physical_tools_are_compared_by_content(self):
        def physical(job, key, drc, magic='a' * 64, path='/one/magic', app='app', findings=0):
            stages = [dict(name='preflight', status='passed', evidence=dict(assets={'m': 'b' * 64}, connection_findings=findings,
                                                                            tools={'magic': dict(path=path, sha256=magic)})),
                      dict(name='drc', status=drc)]
            return dict(id=key, name=key, state='Complete', log='', job={**job, 'environment': {'workflow_hash': app}},
                        result=dict(engine_hash=key, silicon_report=dict(stages=stages)))
        check = dict(name='drc', stage='drc', check=True, definition='drc')
        again = review.recheck(self.before, self.edited(), prepare)
        old = physical(self.jobs[1], 'base', 'failed')
        with patch('icstudio.test_plans.requirements', lambda job: [check]):
            r = review.compare_point(old, physical(again, 'x', 'passed', path='/two/magic', findings=3), check)
            self.assertEqual((r['state'], r['delta'], r['reasons']), ('fixed', None, []))
            self.assertEqual(review.compare_point(old, physical(again, 'x', 'failed'), check)['state'], 'unchanged')
            for change in (dict(magic='c' * 64), dict(magic=''), dict(app='newer')):
                self.assertEqual(review.compare_point(old, physical(again, 'x', 'passed', **change), check)['state'], 'not comparable')

    def test_recheck_refuses_an_unchanged_design_or_changed_plan(self):
        with self.assertRaisesRegex(ValueError, 'not changed'):
            review.recheck(self.before, self.p, prepare)
        with self.assertRaisesRegex(ValueError, 'plan changed'):
            review.recheck(self.before, self.edited(lambda p, c: p['test_plans'][0].update(temperatures=[85])), prepare)
        with self.assertRaisesRegex(ValueError, 'deleted'):
            review.recheck(self.before, self.edited(lambda p, c: p['test_plans'].clear()), prepare)
        with self.assertRaisesRegex(ValueError, 'project of this saved run'):
            review.recheck(self.before, self.edited(lambda p, c: p.update(id='elsewhere')), prepare)

    def test_measured_net_is_found_in_the_cell_under_test(self):
        self.assertEqual(review.requirement_nets(self.jobs[1], self.definition), ['vout', 'vin'])
        self.assertEqual(review.requirement_nets(self.jobs[1], dict(expression="ymax(dB(V('vout'))) - V('0')")), ['vout'])
        spot = review.locate_net(self.jobs[1], 'VOUT')
        bench = next(c for c in self.p['cells'] if c['name'] == 'tb_inverter')
        self.assertEqual((spot['root'], spot['path'], spot['indices']), (bench['id'], [bench['devices'][0]['id']], [None]))
        self.assertIn(spot['net'], self.dut['ports'])
        with self.assertRaisesRegex(ValueError, 'no net'):
            review.locate_net(self.jobs[1], 'absent')


if __name__ == '__main__':
    unittest.main()
