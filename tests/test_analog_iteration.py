"""EXP-03/05/09, SIM-09 and reviewed PDK migration regressions."""
import json
import os
from pathlib import Path
import tempfile
import unittest

from icstudio import case_tuning, loop_probe, matched_pair, test_plans
from icstudio.calculator_family import coordinates
from icstudio.campaign_statistics import report
from icstudio.lifecycle import replacement
from icstudio.model import clone, digest, example, validate
from icstudio.pdk_switch import CORE_MOS, mapping_groups, suggested_model, switch_preview

ROOT=Path(__file__).resolve().parents[1]
ENGINE=os.environ.get('ICSTUDIO_TEST_NGSPICE')


def technology(name):
    root=ROOT/'icstudio/assets/pdks'/name
    manifest=json.loads((root/'package.json').read_text(encoding='utf-8'))
    return dict(manifest['technology'],package_root=str(root),package_lock={k:manifest[k] for k in ('id','revision','files')})


def capture(settings,engine,project,cid):
    return dict(settings=settings,engine=engine,project=project,cell=cid,executable='')


def swept():
    p=example('rc');p['parameters']={'Cload':'1p','Rload':'1k'}
    p['simulation_setups']=[dict(name='Step',cell=p['top'],engine='builtin',settings=clone(p['analysis']))]
    axes=[{'variable':'Cload','values':['1p','2p']},{'variable':'Rload','values':['2k','4k']}]
    plan=dict(id='verify',name='Loads',entries=test_plans.sources(p),corners=['nominal'],
              temperatures=[27],voltages=[],sweep={'mode':'paired','axes':axes})
    p['test_plans']=[plan];return validate(p),plan


def port_inverter():
    project=example('inverter');source=technology('sky130A');target=technology('gf180mcuC')
    project['pdk']=source
    cell=project['cells'][0]
    for i,d in enumerate(cell['devices']):
        if d['kind'] in ('NMOS','PMOS'):
            key=CORE_MOS['sky130A'][int(d['kind']=='PMOS')]
            cell['devices'][i]=replacement(source,d,key,use_target_defaults=True)[0]
    validate(project)
    mapping={group:suggested_model(project,target,group,choices) for group,_,choices in mapping_groups(project,target)}
    before=digest(project)
    candidate,changes,_=switch_preview(project,target,mapping,True)
    assert digest(project)==before
    return project,candidate,changes


class AnalogIterationTests(unittest.TestCase):
    def test_sweep_identity_and_partial_campaign(self):
        p,plan=swept()
        jobs=test_plans.prepare(p,plan,capture)
        self.assertEqual(len(jobs),2)
        self.assertEqual(jobs[1]['project']['parameters'],{'Cload':'2p','Rload':'4k'})
        self.assertEqual(p['parameters']['Rload'],'1k')
        labels=jobs[1]['case']['labels']
        self.assertEqual(coordinates(labels)['variable Cload'],2e-12)
        self.assertIn('Rload=4000',test_plans.condition_name(test_plans.condition_key(labels)))
        plan['statistics']={'count':2,'seed':17,'kind':'correlated'}
        rows=[dict(labels={**j['case']['labels'],'trial':1,'seed':17},entry_id=j['case']['entry_id'],
                   state='Complete',summary={'requirements':[{'status':'PASS'}]}) for j in jobs]
        stats=report(plan,rows);self.assertEqual(len(stats['pvt']),2)
        self.assertEqual(stats['joint']['unresolved'],1)
        self.assertIsNone(stats['joint']['pass_fraction'])
        del plan['statistics'];plan['sweep']['mode']='independent'
        self.assertEqual(len(test_plans.prepare(p,plan,capture)),4)
        self.assertEqual(len(list(test_plans.iter_prepare(p,plan,capture,selected={3}))),1)

    def test_paired_validation(self):
        p,plan=swept();axes=plan['sweep']['axes']
        axes[1]['values']=['3k','3k'];test_plans.validate_plans(p)
        axes[0]['values']=['1p','1p']
        with self.assertRaisesRegex(ValueError,'distinct'):test_plans.validate_plans(p)
        axes[1]['values'].append('4k')
        with self.assertRaisesRegex(ValueError,'same number'):test_plans.validate_plans(p)

    def test_preview_then_apply_only_to_matching_revision(self):
        p,plan=swept();baseline=test_plans.prepare(p,plan,capture)[1]
        saved={'id':'baseline','job':baseline};before=digest(baseline)
        job=case_tuning.preview(saved,p['top'],'@Cload','3p',capture)
        self.assertEqual(digest(baseline),before)
        self.assertEqual(job['project']['parameters']['Rload'],'4k')
        trial={'state':'Complete','job':job}
        with self.assertRaisesRegex(ValueError,'original design'):case_tuning.apply({**p,'revision':999},trial)
        case_tuning.apply(p,trial)
        self.assertEqual(float(p['parameters']['Cload']),3e-12)
        self.assertEqual(p['parameters']['Rload'],'1k')

    def test_loaded_two_port_formula(self):
        # Admittance matrix with reverse feedthrough and complex loading.
        a,b,c,d=1+1j,complex(.1,-.05),complex(200,-35),2-.2j
        def response(v,w):return v,w,a*v+b*w,c*v+d*w
        value=loop_probe.return_ratio(response(1,2j),response(.5j,1))
        self.assertAlmostEqual(abs(value-(b+c)/(a+d)),0,places=10)
        with self.assertRaisesRegex(ValueError,'singular'):
            loop_probe.return_ratio((0,0,0,0),(0,0,0,0))

    def test_port_keeps_instance_ids_and_terminal_nets(self):
        p,q,changes=port_inverter()
        self.assertEqual(len(changes),2)
        self.assertEqual([(d['id'],d['nets']) for d in p['cells'][0]['devices']],
                         [(d['id'],d['nets']) for d in q['cells'][0]['devices']])
        self.assertEqual(q['pdk']['package_lock']['id'],'gf180mcuC')

    def test_port_retains_reviewed_pvt_axes(self):
        p,plan=swept();target=technology('gf180mcuC')
        plan['corners']=['nominal','slow']
        from icstudio.pdk_switch import target_corners
        slow=next(name for name in target_corners(target) if name in ('slow','ss'))
        candidate,_,_=switch_preview(p,target,{},corner_mapping={'nominal':'nominal','slow':slow})
        self.assertEqual(candidate['test_plans'][0]['corners'],['nominal',slow])
        self.assertEqual(candidate['test_plans'][0]['sweep'],plan['sweep'])
        self.assertEqual(p['test_plans'][0]['corners'],['nominal','slow'])

    @unittest.skipUnless(ENGINE,'Set ICSTUDIO_TEST_NGSPICE to run with real process models.')
    def test_ported_inverter_switches_on_both_pdks(self):
        from icstudio.engines import run_ngspice
        p,q,_=port_inverter()
        for project in (p,q):
            with tempfile.TemporaryDirectory() as folder:
                settings=dict(type='dc',source='V1',dc_start='0',dc_stop='1.8',dc_step='.1',temperature=27,corner='nominal')
                result=run_ngspice(project,project['top'],settings,ENGINE,folder)
                wave=result['traces']['vout']
                self.assertGreater(wave[0],1.7);self.assertLess(wave[-1],.1)

    @unittest.skipUnless(ENGINE,'Set ICSTUDIO_TEST_NGSPICE to run statistical model replay.')
    def test_pair_replay_and_symmetric_control(self):
        p=example('empty');p['pdk']=technology('gf180mcuC')
        def run(mode,seed):
            job=matched_pair.prepare(p,p['top'],mode,seed,1,ENGINE)
            with tempfile.TemporaryDirectory() as folder:
                result=matched_pair.run(job,Path(folder),lambda *_:None)
                matched_pair.verify(result,job,Path(folder))
                return result['matched_pair']['trials'][0]
        a=run('Mismatch only',101);b=run('Mismatch only',101)
        self.assertEqual(a['imbalance_A'],b['imbalance_A'])
        self.assertGreater(abs(a['offset_V']),1e-6)
        self.assertLess(abs(run('Process only',101)['offset_V']),1e-8)

    @unittest.skipUnless(ENGINE,'Set ICSTUDIO_TEST_NGSPICE to run the SKY130 loop probe.')
    def test_sky130_feedback_probe_in_a_plan(self):
        from icstudio.two_stage_opamp import reference
        p,_,_=reference(technology('sky130A'))
        fixture=next(c for c in p['cells'] if c['name']=='opamp_op_fixture')
        dut=next(d for d in fixture['devices'] if d['kind']=='X')
        s=dict(type='loop_probe',device=dut['id'],pin='INN',start=1,stop='100meg',points=36,temperature=27,corner='nominal',minimum_margin=60)
        p.setdefault('simulation_setups',[]).append(dict(name='Feedback probe',cell=fixture['id'],engine='ngspice',settings=s))
        entry=next(e for e in test_plans.sources(p) if e['name']=='Feedback probe')
        plan=dict(id='probe',name='Loop stability',temperatures=[27],corners=['nominal'],entries=[entry],voltages=[])
        job=test_plans.prepare(p,plan,lambda s,e,p,c:loop_probe.prepare(p,c,s,ENGINE))[0]
        with tempfile.TemporaryDirectory() as directory:
            result=loop_probe.run(job,Path(directory),lambda *_:None)
        crossing,=result['diagnostics']['unity_crossings']
        self.assertTrue(4.5e6<crossing['frequency_Hz']<4.8e6)
        self.assertTrue(57<crossing['phase_margin_deg']<60)
        requirement,=test_plans.requirements(job)
        self.assertEqual(test_plans.recorded_requirement(requirement,result)['status'],'failed')
