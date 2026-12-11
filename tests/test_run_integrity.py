"""SIM-23/25, EXP-03/09/16 and WAV-06. Exercise real built-in transients."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from icstudio import case_tuning, job_store, model, run_archive, run_insights
from icstudio import simulation, specifications, test_plans, verification_service


def capture(settings, engine, project, cell):
    return dict(settings=settings, engine=engine, project=project, cell=cell)


def run(job):
    result = simulation.run(job['project'], job['cell'], job['settings'])
    specifications.attach(job, result)
    return dict(id=model.uid(), name='RC', job=job, state='Complete', result=result)


def fixture():
    p = model.example('rc')
    c = p['cells'][0]
    p['parameters'] = {'Cap':'1n', 'Load':'10k'}
    c['devices'][1]['value'] = '{Load}'
    c['devices'][2]['value'] = '{Cap}'
    c['specifications'] = [dict(name='Output', expression='final(V("vout"))', unit='V', max='1.3')]
    p['simulation_setups'] = [dict(name='Step', cell=c['id'], engine='builtin', settings=model.clone(p['analysis']))]
    plan = dict(id='rc', name='RC loads', entries=test_plans.sources(p), corners=['nominal'],
                temperatures=[27], voltages=[], sweep=dict(variable='Cap',values=['1n','2n']))
    p['test_plans'] = [plan]
    return model.validate(p), plan


class RestoreTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.p = p = model.example('rc')
        self.folder = self.root / p['id'] / 'first'
        self.folder.mkdir(parents=True)
        self.path = self.folder / 'result.json'
        self.job = capture(p['analysis'], 'builtin', p, p['top'])
        self.result = run(self.job)['result']
        self.write('input.json', self.job)
        self.write('result.json', self.result)
        self.write('run.json', dict(order=1, name='First', summary=run_archive.header(self.job)))
        job_store.state(self.folder,'complete')

    def write(self, file, value):
        (self.folder / file).write_text(json.dumps(value), encoding='utf-8')

    def read(self):
        return job_store.read_result(self.path, self.p['id'])

    def test_new_receipts_protect_both_files(self):
        self.assertEqual(self.read(), self.result)
        self.write('input.json', dict(self.job, engine='ngspice'))
        with self.assertRaisesRegex(ValueError,'input changed'):
            self.read()
        self.write('input.json', self.job)
        self.result['traces']['vout'][5] += 1
        self.write('result.json', self.result)
        with self.assertRaisesRegex(ValueError,'result changed'):
            self.read()

    def test_legacy_runs_reject_swaps_and_malformed_data(self):
        self.write('status.json', dict(status='complete'))
        self.assertEqual(self.read(), self.result)
        other = simulation.run(self.p, self.p['top'], dict(self.p['analysis'], stop='50u'))
        for label, data in [
                ('swapped', other),
                ('truncated', dict(self.result, traces={'vout':[1.0]})),
                ('nonfinite', dict(self.result, x=[float('nan')] * len(self.result['x']))),
                ('grid', dict(other, settings=self.job['settings'])),
                ('process', dict(self.result, pdk_hash='0'*64))]:
            self.write('result.json', data)
            with self.subTest(label=label), self.assertRaises(ValueError):
                self.read()

    def test_require_completion_and_defer_waveforms(self):
        rows, errors = run_archive.restore(self.root, self.p['id'])
        self.assertFalse(errors)
        self.assertNotIn('job', rows[0])
        self.assertNotIn('result', rows[0])
        with patch.object(job_store,'read_result',wraps=job_store.read_result) as reader:
            self.assertEqual(rows[0]['summary']['analysis'],'tran')
            reader.assert_not_called()
            self.assertEqual(rows[0].get('result'), self.result)
            self.assertEqual(rows[0]['result'], self.result)
            reader.assert_called_once()
        (self.folder / 'status.json').unlink()
        with self.assertRaisesRegex(ValueError, 'completion record'):
            self.read()
        self.assertEqual(job_store.read_result(self.path, self.p['id'], False), self.result)

    def test_corruption_is_visible_and_interruption_is_not_a_pass(self):
        rows, _ = run_archive.restore(self.root, self.p['id'])
        self.write('result.json', {})
        self.assertIsNone(rows[0].get('result'))
        self.assertEqual(rows[0]['state'], 'Failed')
        self.assertIn('changed', rows[0]['log'])
        job_store.state(self.folder,'running')
        rows, _ = run_archive.restore(self.root, self.p['id'])
        self.assertEqual(rows[0]['state'],'Interrupted')
        self.assertIsNone(rows[0].get('result'))

    def test_large_plan_index_skips_payloads_and_reports_damaged_input(self):
        project, plan = fixture()
        job = test_plans.prepare(project, plan, capture)[0]
        summary = run_archive.header(job)
        rows = [run_archive.SavedRun(id=str(i), path=self.folder, summary=summary, state='Complete')
                for i in range(2000)]
        with patch.object(Path, 'read_text', side_effect=AssertionError('eager read')):
            self.assertTrue(all(run_archive.case_index(r)['plan_id'] == 'rc' for r in rows))
            self.assertFalse(test_plans.matrix(rows, 'unrelated')['rows'])
        self.write('input.json', {})
        result = test_plans.matrix(rows[:1], job['case']['group'])
        self.assertEqual(next(iter(result['rows'][0]['values'].values()))['status'], 'ERROR')
        self.assertIn('Cannot restore input', rows[0]['log'])

    def test_all_builtin_modes(self):
        for mode in ('op','dc','ac','noise','tran'):
            job = dict(self.job, settings=dict(self.p['analysis'], type=mode))
            with self.subTest(mode=mode):
                run_archive.validate_analog(job, run(job)['result'])


class IterationTests(unittest.TestCase):
    def setUp(self):
        self.p, self.plan = fixture()

    def rows(self, selected=None):
        return [run(job) for job in test_plans.iter_prepare(self.p, self.plan, capture, selected=selected)]

    def test_partial_selection_retains_failed_baseline(self):
        def matrix(rows):
            return test_plans.matrix(rows, rows[0]['job']['case']['group'])
        old = matrix(self.rows())
        selected = matrix(self.rows({2}))
        result = test_plans.compare(selected, old)
        self.assertEqual(len(result['conditions']),2)
        missing = result['rows'][0]['values'][old['conditions'][0]]
        self.assertEqual((missing['status'], missing['baseline_status']), ('NOT RUN','FAIL'))
        self.assertIsNone(missing['run_id'])
        self.assertNotIn('delta',missing)
        self.assertEqual(len(selected['conditions']),1)

    def test_plan_application_is_undoable_and_retains_failed_corner(self):
        source = self.rows()[0]
        trial = run(case_tuning.preview(source, self.p['top'], '@Cap', '3n', capture))
        history = model.History(self.p)
        history.commit(lambda p:case_tuning.apply(p, trial))
        changed = history.project
        rerun = [run(j) for j in test_plans.prepare(changed, changed['test_plans'][0], capture)]
        self.assertEqual([r['result']['specifications'][0]['status'] for r in rerun], ['FAIL','PASS','PASS'])
        self.assertEqual(trial['result']['traces'], rerun[-1]['result']['traces'])
        history.undo()
        self.assertEqual(history.project['test_plans'], self.p['test_plans'])
        self.assertEqual(history.project['parameters'], self.p['parameters'])

    def test_paired_coordinates_and_default_override(self):
        self.plan['sweep'] = dict(mode='paired',axes=[
            dict(variable='Cap',values=['1n','2n']),dict(variable='Load',values=['10k','20k'])])
        base = self.rows()[1]
        trial = run(case_tuning.preview(base,self.p['top'],'@Cap','3n',capture))
        case_tuning.apply(self.p,trial)
        rows = self.rows()
        self.assertEqual(len(rows),3)
        self.assertEqual(model.scalar(rows[2]['job']['project']['parameters']['Load']),20000)
        self.assertEqual(rows[2]['result']['traces'],trial['result']['traces'])
        self.plan.pop('sweep')
        self.plan['variables'] = {'Cap':'2n'}
        trial = run(case_tuning.preview(self.rows()[0],self.p['top'],'@Cap','4n',capture))
        case_tuning.apply(self.p,trial)
        self.assertEqual(model.scalar(self.plan['variables']['Cap']),4e-9)

    def test_verify_keeps_all_cases_and_prioritizes_the_failure(self):
        self.plan['sweep']['values'].reverse()
        original = self.rows()
        trial = run(case_tuning.preview(original[1], self.p['top'], '@Cap', '3n', capture))
        case_tuning.apply(self.p, trial)
        jobs = verification_service.verify_trial(self.p, trial['job']['tuning'], original[1], original, capture)
        self.assertEqual([j['case']['index'] for j in jobs], [2, 1, 3])
        self.assertEqual(len({j['case']['group'] for j in jobs}), 1)
        self.assertEqual(run(jobs[-1])['result']['traces'], trial['result']['traces'])

    def test_reviewed_project_edit_rejects_stale_and_copy_only_changes(self):
        from icstudio.project_operations import install_technology, layout_extent
        candidate = model.clone(self.p)
        candidate['pdk']['name'] = 'Reviewed PDK'
        source = model.digest(self.p)
        with self.assertRaisesRegex(ValueError, 'separate'):
            install_technology(self.p, (source, candidate, True))
        history = model.History(self.p)
        history.commit(lambda p:install_technology(p, (source, candidate, False)))
        self.assertEqual(history.project['pdk']['name'], 'Reviewed PDK')
        with self.assertRaisesRegex(ValueError, 'changed'):
            install_technology(history.project, (source, candidate, False))
        history.undo()
        self.assertEqual(history.project['pdk'], self.p['pdk'])
        self.assertEqual(layout_extent({'shapes':[{'points':[[0,0],[3000,4000]]}]}), 12)

    def test_extracted_preview_keeps_schematic_plan_preference(self):
        edit = dict(plan_id=self.plan['id'], extracted=True, plan_hash=model.digest(dict(self.plan, compare_layout=True)))
        self.assertIs(case_tuning.saved_plan(self.p, edit), self.plan)
        self.assertFalse(self.plan.get('compare_layout'))
        self.plan['temperatures'] = [50]
        with self.assertRaisesRegex(ValueError, 'changed'):
            case_tuning.saved_plan(self.p, edit)

    def test_measured_ranking_and_staleness(self):
        base = self.rows()[0]
        definition, = test_plans.requirements(base['job'])
        jobs, skipped = run_insights.probes(base,capture,[(self.p['top'],'@Cap')])
        self.assertFalse(skipped)
        trials = [run(j) for j in jobs]
        result = run_insights.ranked(base,definition,trials)
        self.assertGreater(result[0]['change'],0)
        self.assertLess(result[1]['change'],0)
        self.assertIn('Variable / Cap',[item[0] for item in run_insights.differences(base,trials[0])])
        self.assertIn('Current',verification_service.readings(base,self.p)[0])
        self.p['revision'] += 1
        self.assertIn('STALE',verification_service.readings(base,self.p)[0])
        with self.assertRaises(ValueError):
            case_tuning.apply(self.p,trials[0])
