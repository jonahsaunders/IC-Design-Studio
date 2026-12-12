"""Revision safety and actual plan/measurement plumbing without a solver."""
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

from icstudio import amplifier_explore as screen, design_health as health, design_library as blocks
from icstudio import engineering_design as engineering, model, studio_graph, test_plans, two_stage_opamp
from tests.test_studio import circuit, job
from tests.test_two_stage_opamp import technology


class HealthTests(unittest.TestCase):
    def test_revision_and_local_errors(self):
        p,_ = circuit()
        cid = p['top']
        local = health.scan(p,cid)
        assessment = studio_graph.assess(p,[])
        def report():
            return health.assemble(p,cid,assessment,local,matrix={},saved=False,busy=True)
        self.assertIn('Blocked', {r['state'] for r in report()['rows']})
        p['waivers'].append(dict(reason='test only'))
        self.assertIn('Stale', {r['state'] for r in report()['rows']})
        p['name'] += ' edited'
        with self.assertRaisesRegex(ValueError,'Refresh'):
            report()
        with self.assertRaisesRegex(ValueError,'cancelled'):
            health.scan(p,cid,lambda:True)
        with patch.object(model,'erc',side_effect=ValueError('required checker unavailable')):
            issue = health.scan(p,cid)['items'][0]
            self.assertEqual(issue['state'],'Blocked')
            self.assertIn('unavailable',issue['detail'])

    def test_escaped_readable_report_and_separate_digests(self):
        p,_ = circuit()
        p['name'] = '<script>alert(1)</script>'
        r = health.assemble(p,p['top'],studio_graph.assess(p,[]))
        self.assertIn('External',{row['state'] for row in r['rows']})
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td)/'review.html'
            health.save(dest,r)
            html = dest.read_text(encoding='utf-8')
            self.assertNotIn('<script>',html)
            self.assertIn('&lt;script&gt;',html)
            with self.assertRaisesRegex(ValueError,'separate'):
                health.save(dest,r,dest)
            f = dest.with_suffix('.json')
            health.save(f,r)
            record = json.loads(f.read_bytes())
            self.assertEqual(model.digest(record['health']),record['sha256'])

    def test_process_scope_and_four_connected_benches(self):
        p,cid,_ = two_stage_opamp.reference(technology())
        findings = health.scan(p,cid)
        self.assertEqual([i['state'] for i in findings['items'] if i['area'].startswith('Electrical')],['Clear']*4)
        report = health.assemble(p,cid,studio_graph.assess(p,[]),findings)
        process = [r for r in report['rows'] if r['area']=='Process']
        self.assertGreaterEqual(len(process),8)
        self.assertFalse(any(r['state']=='Blocked' for r in process))
        self.assertIn('Extraction',{r['area'] for r in report['rows']})
        p['pdk']['package_lock']['revision'] = 'other'
        report = health.assemble(p,cid,studio_graph.assess(p,[]))
        self.assertTrue(all(r['state']=='Blocked' for r in report['rows'] if r['area']=='Process'))

    def test_uart_blockers_revision_and_unapplied_drafts(self):
        from icstudio.digital_examples import uart_project
        p = uart_project(sky26e=True)
        record = dict(identity=health.stamp(p),cid=p['top'],steps=[('RTL','Passed','One local test')],
                      blockers=['Missing GDS'],commit='a'*40)
        def rows(draft=False):
            return health.assemble(p,p['top'],studio_graph.assess(p,[]),uart=record,draft=draft)['rows']
        self.assertTrue(any(r['detail']=='Missing GDS' and r['state']=='Blocked' for r in rows()))
        self.assertFalse(any(r['state']=='Passed' for r in rows(draft=True)))
        self.assertIn('Unapplied source edits',{r['subject'] for r in rows(draft=True)})
        p['revision']+=1
        self.assertIn('Stale',{r['state'] for r in rows()})
        self.assertFalse(any(r['state']=='Passed' for r in rows()))

    def test_template_validates_content_interface_and_fresh_identity(self):
        p,cid,_ = two_stage_opamp.reference(technology())
        original = model.digest(p)
        with tempfile.TemporaryDirectory() as td:
            f = Path(td)/'pair.icblock'
            manifest = blocks.save(f,p)
            a,copy = blocks.read(f)
            self.assertEqual(a,manifest)
            self.assertNotEqual(p['id'],copy['id'])
            self.assertNotEqual(blocks.read(f)[1]['id'],copy['id'])
            self.assertEqual(copy['test_plans'],p['test_plans'])
            self.assertFalse(copy['waivers'])
            self.assertEqual(model.digest(p),original)
            data = json.loads(f.read_bytes())
            data['block']['manifest']['interfaces'] = []
            f.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,'changed'):
                blocks.read(f)
            data['sha256'] = model.digest(data['block'])
            f.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,'Interface'):
                blocks.read(f)

    def test_incremental_search_never_drops_truncated_or_backspaced_matches(self):
        p,_ = circuit()
        c = p['cells'][0]
        for i in range(500):
            c['devices'].append(dict(c['devices'][0],id=str(i),name='Input'+str(i)))
        finder = engineering.ProjectSearch(p)
        self.assertEqual(len(finder.find('Input')[0]),200)
        self.assertEqual(finder.find('input499 device')[0][0][1],(c['id'],'Device','499'))
        self.assertEqual(finder.find('input')[1],500)
        self.assertEqual(finder.find('')[1],len(engineering.search_index(p)))


class ExplorationTests(unittest.TestCase):
    def setUp(self):
        self.p,self.cid,_ = two_stage_opamp.reference(technology())
        self.plan = self.p['test_plans'][0]

    def test_baseline_plus_grid_is_bounded_isolated_and_cancellable(self):
        p,cid = self.p,self.cid
        before = model.digest(p)
        pts = screen.coordinates(p,cid,'1u 1000n 1.1u','4u, 5u')
        self.assertEqual(pts[0],('1u','5u'))
        self.assertEqual(len(pts),4)
        trials = screen.variants(p,cid,pts)
        for trial in trials:
            a,b,refs = screen.inputs(trial['project'],cid)
            self.assertEqual((a,b),(trial['length'],trial['bias']))
            self.assertEqual([r['value'] for r in refs],[b]*4)
            self.assertEqual(trial['project']['test_plans'],p['test_plans'])
        self.assertEqual(len({t['signature'] for t in trials}),4)
        self.assertEqual(model.digest(p),before)
        for val in ('0','-1u','', '1u 2u 3u 4u 5u 6u 7u'):
            with self.assertRaises(ValueError):
                screen.coordinates(p,cid,val,'3u 4u 5u')
        with self.assertRaisesRegex(ValueError,'cancelled'):
            screen.variants(p,cid,pts,cancelled=lambda:True)
        screen.inputs(p,cid)[2][1]['value']='7u'
        with self.assertRaisesRegex(ValueError,'Match'):
            screen.inputs(p,cid)

    def run_data(self):
        pts = screen.coordinates(self.p,self.cid,'1u','4u,6u')
        trials = screen.variants(self.p,self.cid,pts)
        with patch('icstudio.pdks.model_lines',return_value=[]):
            jobs,names = screen.jobs(trials,self.cid,self.plan,lambda *args:dict(job(*args),executable='ngspice'))
        self.assertEqual(len(names),12)
        rows = []
        for i,j in enumerate(jobs):
            self.assertNotEqual(j['case']['plan_id'],self.plan['id'])
            metrics = dict(static_power=[100e-6,85e-6,105e-6][i//4],
                           unity_frequency=[1e6,1e6,1.5e6][i//4])
            values = dict(specifications=[],measurements=[])
            for x in test_plans.requirements(j):
                name = x['name']
                values['measurements' if x.get('measurement') else 'specifications'].append(
                    dict(name=name,status='PASS',value=metrics.get(name,1.)))
            rows.append(dict(id=model.uid(),state='Complete',job=j,result=dict(project_id=self.p['id'],
                        design_hash=model.design_digest(j['project']),case=model.clone(j['case']),**values)))
        return trials,rows

    def test_recommendations_require_valid_complete_feasible_results(self):
        trials,rows = self.run_data()
        data = screen.evaluate(trials,rows)
        self.assertEqual(screen.rank(data),[1,2])
        self.assertEqual(screen.recommendation(data,'Lowest power')[0],1)
        self.assertEqual(screen.recommendation(data,'Highest unity frequency')[0],2)
        rows[4]['result']['specifications'][0]['status'] = 'FAIL'
        rows[8]['state'] = 'Cancelled'
        data = screen.evaluate(trials,rows)
        self.assertEqual(screen.rank(data),[0])
        self.assertTrue(data[1]['failures'])
        self.assertIn('error',data[2])
        rows[0]['result']['specifications'][0]['status'] = 'FAIL'
        self.assertIsNone(screen.recommendation(screen.evaluate(trials,rows),'Lowest power')[0])

    def test_discard_wrong_group_stale_input_mutated_results_and_duplicates(self):
        trials,rows = self.run_data()
        rows[4]['job']['case']['group'] = 'another'
        rows[4]['result']['case']['group'] = 'another'
        self.assertIn('error',screen.evaluate(trials,rows)[1])
        rows[4]['result']['design_hash'] = 'corrupted'
        self.assertIn('error',screen.evaluate(trials,rows)[1])
        with self.assertRaises(ValueError):
            screen.measured(trials[0],[rows[0]]*4)
        trials[0]['project']['name'] += ' edited'
        with self.assertRaisesRegex(ValueError,'changed'):
            screen.evaluate(trials,rows)
