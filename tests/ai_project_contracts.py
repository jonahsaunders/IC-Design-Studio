"""Project investigations, evidence scope and reviewed circuit topology."""
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest

from icstudio import ai_cell_review as review
from icstudio.ai_review_agents import document_finding
from icstudio.ai_schematic_edits import propose
from icstudio.ai_workspace import Investigations
from icstudio.model import clone, design_digest, example, load_project, validate


class ProjectWorkspaceContracts(unittest.TestCase):
    def test_close_reopen_and_concurrent_writers(self):
        with tempfile.TemporaryDirectory() as path:
            a = Investigations(path,'a')
            key, version = a.save(None,0,'Startup',dict(revision=3),('turn',{'question':'Peak?'}))
            b = Investigations(path,'a')
            self.assertEqual(b.load(key)['state'],{'revision':3})
            b.save(key,version,'Startup',dict(revision=4))
            with self.assertRaisesRegex(ValueError,'another window'):
                a.save(key,version,'Overwrite',{})
            self.assertEqual(b.history(key),[('turn',{'question':'Peak?'})])
            self.assertFalse(Investigations(path,'b').list())
            with self.assertRaises(ValueError):
                Investigations(path,'b').load(key)

    def test_transistor_branch_diff_erc_and_atomic_rejection(self):
        p=validate(example())
        c=p['cells'][0]
        ctx=SimpleNamespace(project=p,cell=c,cid=c['id'],selection=[d['id'] for d in c['devices']],net='')
        origin=design_digest(p)
        ops=[dict(op='net',name='bias'),dict(op='place',name='MSTART',symbol='primitive/NMOS',
              pins=dict(d='vout',g='bias',s='0',b='0')),dict(op='set',part='MSTART',field='params.w',value='4u'),
              dict(op='add',kind='R',value='80k',p='vin',n='bias')]
        _,proposal=propose(ctx,json.dumps(dict(summary='Add startup branch',changes=ops)))
        self.assertEqual(design_digest(p),origin)
        self.assertEqual(proposal.checks,([],[]))
        self.assertIn('MSTART',proposal.details())
        variant=clone(p)
        proposal.apply(variant)
        validate(variant)
        mos=next(d for d in variant['cells'][0]['devices'] if d['name']=='MSTART')
        self.assertEqual(mos['nets'],ops[1]['pins'])
        self.assertEqual(mos['params']['w'],'4u')
        for bad in [dict(op='net',name='vin'),dict(op='connect',part='MSTART',pin='b',net='unlisted')]:
            with self.assertRaises(ValueError):
                propose(ctx,json.dumps(dict(summary='',changes=ops+[bad])))
            self.assertEqual(design_digest(p),origin)

    def test_pdk_symbol_and_qualified_plan_coverage(self):
        p=load_project(Path(__file__).resolve().parents[1]/'examples/gf180-banba/banba.icproj')
        c=next(c for c in p['cells'] if c['name']=='banba_core')
        selected=c['devices'][0]
        ctx=SimpleNamespace(project=p,cell=c,cid=c['id'],selection=[selected['id']],net='')
        key=selected['model_ref']['device']
        op=dict(op='place',symbol='pdk/'+key,name='MTEST',pins=selected['nets'])
        _,proposal=propose(ctx,json.dumps(dict(summary='Add PDK mirror',changes=[op])))
        self.assertEqual(proposal.after['devices'][-1]['model_ref'],selected['model_ref'])
        plan=p['test_plans'][0]
        jobs=review.test_plans.prepare(p,plan,lambda settings,engine,project,cell:
                    dict(settings=settings,engine=engine,project=project,cell=cell))
        row=dict(id='one',name='Recorded corner',state='Complete',job=jobs[0],result={})
        omissions = review.cell_review(p,c['id'],[row])['findings']
        self.assertTrue(any(r['source']=='Measurement' and r['status']=='Unchecked' and r.get('run')=='one' for r in omissions))
        missing=lambda rows:[r for r in review.cell_review(p,c['id'],rows)['findings'] if r['source']=='Plan coverage' and r['status']=='Unchecked']
        self.assertEqual(len(missing([row])),len(jobs)-1)
        row['job']['case']['plan_hash']='stale'
        self.assertEqual(len(missing([row])),len(jobs))

    def test_procedure_revision_drift_and_judged_reference(self):
        p=example()
        p['simulation_setups']=[dict(name='Transient',cell=p['top'],engine='builtin',settings=p['analysis'])]
        recipe=dict(steps=list(review.procedure_steps(p)),output='vout',supply='V1')
        prepared=lambda settings,engine,project,cell:dict(settings=settings,engine=engine,project=project,cell=cell)
        jobs,names=review.prepare_procedure(p,recipe,prepared)
        self.assertEqual(names,['Transient'])
        p['simulation_setups'][0]['settings']={**p['analysis'],'stop':'3m'}
        with self.assertRaisesRegex(ValueError,'changed'):
            review.prepare_procedure(p,recipe,prepared)
        rows=[]
        for t,v in ((0,1.0),(100,1.1)):
            job={**jobs[0],'settings':dict(type='op',temperature=t),'case':dict(plan_hash='a',entry_id='op',labels=dict(temperature=t,corner='tt'))}
            rows.append(dict(id=str(t),name='OP',job=job,state='Complete',result=dict(traces={'out':[v]},operating_currents={'Vin':-.01})))
        data=review.reference_summary(rows,'OUT','vin')
        self.assertAlmostEqual(data['temperature_drift'][0]['endpoint_drift_V_per_C'],.001)
        self.assertEqual(data['runs'][0]['current_A'],-.01)
        reference=dict(source='PDK manual',page='12',excerpt='Connect the bulk to VSS.',pin='M1/b',cell='c',design='rev')
        fence=chr(96)*3
        finding=document_finding(fence+'finding\n'+json.dumps(dict(claim='Check body bias',quote='bulk to VSS',confidence='high'))+'\n'+fence,reference)
        self.assertEqual((finding['pin'],finding['page']),('M1/b','12'))
        self.assertEqual(document_finding('uncited',reference)['status'],'Unchecked')
