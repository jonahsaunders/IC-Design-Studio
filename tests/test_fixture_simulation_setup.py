import copy
import csv
import os
from pathlib import Path
import tempfile
import unittest

from icstudio.model import load_project,validate
from icstudio.testbenches import measure,simulate,spice_testbench
from icstudio.test_plans import iter_prepare,condition_key,matrix
from icstudio.simulation_setup import associated,variable_names
from icstudio.delay_reference import compare_csv

EXAMPLE=Path(__file__).resolve().parents[1]/'examples'/'inverter_delay.icproj'


def capture(settings,engine,project,cell):
    return dict(project=project,settings=settings,engine=engine,cell=cell,executable='')


class FixtureSetupTests(unittest.TestCase):
    def setUp(self):
        self.p=load_project(EXAMPLE)
        self.b=self.p['testbenches'][0]
        self.plan=self.p['test_plans'][0]

    def test_single_fixture_and_enabled_analyses(self):
        self.assertEqual(associated(self.p,self.b['dut_cell']),associated(self.p,self.b['bench_cell']))
        self.assertEqual([b['name'] for b in associated(self.p,self.b['dut_cell']) if b.get('setup_enabled',True)],['inverter_transient'])
        self.assertEqual(variable_names(self.p,self.b['bench_cell']),['CL'])

    def test_preview_subset_matches_full_expansion_and_preserves_inputs(self):
        original=copy.deepcopy(self.p)
        all_jobs=list(iter_prepare(self.p,self.plan,capture,group='group'))
        subset=list(iter_prepare(self.p,self.plan,capture,group='group',selected={2}))
        self.assertEqual(subset,[all_jobs[1]])
        self.assertEqual([j['project']['parameters']['CL'] for j in all_jobs],['10f','20f','40f'])
        self.assertEqual(self.p,original)
        self.assertEqual(len({condition_key(j['case']['labels']) for j in all_jobs}),3)
        data=matrix([dict(job=j,id=str(i),state='Queued') for i,j in enumerate(all_jobs)],'group')
        self.assertEqual(len(data['conditions']),3)
        self.assertIn('tPLH',{row['name'] for row in data['rows']})
        self.assertIn('vout',{row['name'] for row in data['rows']})

    def test_edge_thresholds_and_missing_cycles(self):
        wave={'x':list(range(10)),'settings':{'type':'tran'},'traces':{'vin':[0,2,2,0,0,2,2,0,0,0],
                'vout':[2,2,0,0,2,2,0,0,0,2]}}
        self.b['analysis'].update(stop=9,step=1)
        self.b['measurements'][0]['target_threshold']='1.5'
        first,second=measure(wave,self.b,self.p)['measurements'][:2]
        self.assertAlmostEqual(first['trigger_time'],6.55)
        self.assertAlmostEqual(first['target_time'],8.75)
        self.assertAlmostEqual(second['value'],1.1)
        self.b['measurements'][0]['edge_number']=3
        missing=measure(wave,self.b,self.p)['measurements'][0]
        self.assertEqual(missing['status'],'failed');self.assertNotIn('value',missing)
        self.b['measurements'][0]['edge_number']=0
        with self.assertRaisesRegex(ValueError,'edge number'):validate(self.p)

    def test_reference_remeasures_both_inputs_and_checks_units_and_window(self):
        spec={**self.b['measurements'][1],'edge_number':1}
        self.b['analysis']['stop']=4
        wave={'x':[0,1,2,3,4],'traces':{'vin':[0,2,2,0,0],'vout':[2,2,0,0,2]},'settings':{'type':'tran'}}
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'reference.csv'
            with path.open('w',newline='') as f:
                w=csv.writer(f);w.writerow(['time_s','vin','vout'])
                w.writerows(zip(wave['x'],wave['traces']['vin'],[2,2,1,0,2]))
            _,ref,delta=compare_csv(path,self.p,self.b,spec,wave)
            self.assertAlmostEqual(ref['target_time'],2.1);self.assertAlmostEqual(delta,-.55)
            path.write_text('time_s,vin,vout\n2,1,2\n3,2,1\n')
            with self.assertRaisesRegex(ValueError,'window'):compare_csv(path,self.p,self.b,spec,wave)

    def test_expression_capture_and_output_limits(self):
        self.b['outputs']=[dict(name='supply',expression='I("VDD")',unit='A',save=True,plot=True,max='1')]
        validate(self.p)
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIn('i(vdd)',spice_testbench(self.p,self.b,tmp).lower())
        wave={'x':[0,1,2],'traces':{'vin':[0,1,2],'vout':[2,1,0]},'currents':{'vdd':[0,2,0]},'settings':{'type':'tran'}}
        out=measure(wave,self.b,self.p)['measurements'][-1]
        self.assertEqual((out['status'],out['maximum']),('failed',2))
        self.b['outputs'][0]['save']=False
        with self.assertRaisesRegex(ValueError,'Enable Save'):validate(self.p)

    @unittest.skipUnless(os.environ.get('ICSTUDIO_TEST_NGSPICE'),'requires ngspice')
    def test_inverter_load_sweep_in_ngspice(self):
        values=[]
        for job in iter_prepare(self.p,self.plan,capture):
            project=job['project'];bench=project['testbenches'][0]
            with tempfile.TemporaryDirectory() as tmp:
                r=simulate(project,bench,os.environ['ICSTUDIO_TEST_NGSPICE'],tmp)
            self.assertEqual(r['measurements']['status'],'passed')
            delays=r['measurements']['measurements'][:2]
            for m in delays:self.assertGreater(m['target_time'],m['trigger_time'])
            values.append([m['value'] for m in delays])
        for series in zip(*values):self.assertLess(series[0],series[1]);self.assertLess(series[1],series[2])


if __name__=='__main__':unittest.main()
