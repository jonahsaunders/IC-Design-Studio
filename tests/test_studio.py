"""Public API, run identity and experiment regressions."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from icstudio import model,studio_graph as graph,studio_experiment as exp,studio_api as api,test_plans


def circuit():
    p=model.example('rc')
    p['cells'][0]['specifications']=[dict(name='Output',expression='final(V("vout"))',min='0',max='2',unit='V')]
    p['simulation_setups']=[dict(name='Transient',cell=p['top'],engine='builtin',settings=model.clone(p['analysis']))]
    plan=dict(id=model.uid(),name='Regression',entries=test_plans.sources(p),
              corners=['nominal'],temperatures=[27],voltages=[])
    p['test_plans']=[plan]
    return model.validate(p),plan


def job(settings,engine,p,cid):
    return dict(settings=settings,engine=engine,project=p,cell=cid)


def row(j):
    return dict(job=j,id=model.uid(),state='Complete',result=dict(project_id=j['project']['id'],
        design_hash=model.design_digest(j['project']),settings=j['settings'],traces=dict(vout=[0.,1.]),x=[0.,1.],
        specifications=[dict(name='Output',status='PASS',value=1.)]))


class StudioTests(unittest.TestCase):
    def test_dependencies_and_preparation(self):
        p,plan=circuit()
        old=model.clone(p)
        p['cells'][0]['devices'][1]['value']='4k'
        p['revision']+=1
        changes=graph.assess(p,[],old)
        self.assertEqual(changes['changes']['plans'],[plan['id']])
        self.assertEqual(changes['changes']['edits'][0]['fields'],['value'])
        self.assertEqual(len(graph.prepare_changed(p,changes,job)),1)
        self.assertRaises(ValueError,graph.prepare_changed,old,changes,job)
        self.assertRaises(ValueError,graph.prepare_changed,p,graph.assess(p,[],p),job)
        parent=dict(id='parent',name='top',devices=[dict(cell=p['top'],id='a',name='X1')])
        p['cells'].append(parent)
        old['cells'].append(parent)
        self.assertIn('parent',graph.impact(old,p)['cells'])

    def test_coverage_and_revision(self):
        p,plan=circuit()
        p['parameters']={'a':'1','b':'2'}
        plan['sweep']=dict(axes=[dict(variable='a',values=[1,2]),dict(variable='b',values=[3,4])])
        rows=[row(j) for j in test_plans.prepare(p,plan,job)]
        def status():
            return graph.plan_status(p,plan,rows)['status']
        self.assertEqual(len(rows),4)
        self.assertEqual(status(),'Passed')
        self.assertEqual(graph.plan_status(p,plan,rows[1:])['status'],'Blocked')
        rows[0]['result']['specifications'][0]['status']='FAIL'
        self.assertEqual(status(),'Failed')
        rows[0]['result']['design_hash']='wrong'
        self.assertEqual(status(),'Blocked')
        p['revision']+=1
        self.assertEqual(status(),'Stale')

    def test_lazy_history(self):
        p,plan=circuit()
        class Cold(dict):
            def get(self,k,*args):
                if k in ('job','result'):
                    raise AssertionError('Read unrelated history')
                return super().get(k,*args)
        rows=[Cold(summary=dict(analysis='op',case={})) for _ in range(2000)]
        self.assertEqual(graph.assess(p,rows)['plans'][0]['status'],'Not run')
        self.assertEqual(graph.bench_status(p,dict(id='x'),rows)['status'],'Not run')

    def test_measured_choices(self):
        p,plan=circuit()
        before=model.clone(p)
        drafts=exp.drafts(p,p['top'],['R1.value','C1.value'],[-10,10],'builtin',job)
        self.assertEqual(p,before)
        t=drafts[1]
        self.assertEqual(t['values'][0],9000)
        t['input']=model.digest(t['job'])
        r=row(t['job'])
        goals=[('final(V("vout"))','Max')]
        self.assertEqual(exp.objectives(r,t,goals),[1.])
        self.assertRaises(ValueError,exp.objectives,r,t,[('V("vout")','Max')])
        r['result']['design_hash']='incorrect'
        self.assertRaises(ValueError,exp.objectives,r,t,goals)
        scores={0:[1.,2.],1:[2.,3.],2:[0.,3.]}
        self.assertEqual(exp.frontier(scores,['Max','Min']),{0,1})
        self.assertEqual(exp.candidate(p,drafts,1,scores),t['design'])
        self.assertRaises(ValueError,exp.candidate,p,drafts,1,{1:[0.]})
        p['revision']+=1
        self.assertRaises(ValueError,exp.candidate,p,drafts,1,scores)

    def test_review_round_trip(self):
        p,plan=circuit()
        rows=[row(j) for j in test_plans.prepare(p,plan,job)]
        self.assertRaises(ValueError,api.snapshot,p,rows,decision='Reviewed')
        packet=api.snapshot(p,rows,reviewer='A',decision='Reviewed',notes='<script>unsafe</script>')
        self.assertNotIn('<script>',api.render(packet))
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'check.json'
            api.write(path,packet)
            self.assertEqual(api.read(path),packet['report'])
            self.assertEqual(api.reproduce(api.read(path),api.snapshot(p,rows)['report']),[])
            other=model.clone(rows)
            other[0]['result']['traces']['vout'][1]=.98
            self.assertEqual(api.reproduce(api.read(path),api.snapshot(p,other)['report']),['evidence'])
            current=graph.assess(p,[])
            self.assertEqual(api.compare(api.read(path),current)[0][-1],'Regression')
            path.write_text(path.read_text().replace('Reviewed','Changes requested'))
            self.assertRaises(ValueError,api.read,path)
            target=path.with_suffix('.icproj')
            model.save_project(p,target)
            self.assertEqual(api.main([str(target),'--out',str(path),'--require-pass']),1)
            self.assertEqual(api.main([str(target),'--out',str(path),'--require-extracted']),1)

    def test_timing_reference_and_pin_scope(self):
        from icstudio.studio_timing import compare,resolve
        ref=dict(kind='sky26e-uart-review',schema=1,profile='test',checks=dict(source=dict(top='uart'),
                 hardening=dict(pdk='a'),paths=dict(ff=dict(setup=dict(slack_ns=.02),hold=dict(slack_ns=.01),
                 power=dict(total_w=.0001)))))
        now=model.clone(ref)
        now['checks']['paths']['ff']['hold']['slack_ns']=.009
        change=compare(ref,now,['ff','ss'])
        self.assertAlmostEqual(change[0][2],-1.)
        self.assertEqual(change[0][-1],'Hold')
        self.assertEqual(change[1][-1],'Incomplete')
        now['checks']['hardening']['pdk']='b'
        self.assertRaises(ValueError,compare,ref,now,['ff'])
        stage=dict(pin='clk',cell='inv')
        self.assertEqual(resolve(stage,[['clk',0,0]],[]),(0,[]))
        self.assertEqual(resolve(stage,[],[['inv',1,2,3,4]]),(None,[[1,2,3,4]]))

    def test_separate_scopes_and_measured_diagnosis(self):
        p,plan=circuit()
        rows=[row(j) for j in test_plans.prepare(p,plan,job)]
        report=graph.assess(p,rows)
        selected,question=graph.diagnosis(p,rows,report,report['plans'][0])
        self.assertIn(selected['id'],question)
        self.assertIn('Output',question)
        bad=model.clone(rows[0])
        bad['job']['settings']['type']='silicon'
        bad['job']['case']['group']='other'
        scoped=graph.assess(p,rows+[bad])
        self.assertEqual(scoped['plans'][0]['status'],'Passed')
        self.assertNotEqual(scoped['comparisons'][0]['status'],'Passed')
        p['revision']+=1
        self.assertRaises(ValueError,graph.diagnosis,p,rows,report,report['plans'][0])

    def test_complex_solver_vector_names(self):
        from icstudio.rf_network import scattering_columns
        self.assertEqual(scattering_columns(['frequency','v(s_1_1)','s_2_2','S_2_1','v(S_1_2)'],2),[1,4,3,2])
        self.assertRaises(ValueError,scattering_columns,['frequency','S_1_1','v(s_1_1)'],1)
        self.assertRaises(ValueError,scattering_columns,['frequency','v(in)','v(s_1_1)'],2)
