"""Measured comparisons and reversible paired-device layout changes."""
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from icstudio import engineering_design as design, engineering_metrics as metrics, model


class AnalysisTests(unittest.TestCase):
    def test_worst_respects_failures_and_coverage(self):
        cells = {0:dict(status='PASS',margin=1),1:dict(status='FAIL',margin=-4),2:dict(status='NOT RUN')}
        self.assertEqual(metrics.worst(cells),1)
        self.assertEqual(metrics.worst({0:cells[0],2:cells[2]}),2)
        self.assertIsNone(metrics.worst({}))

    def test_complex_stability_and_delay(self):
        s={'S11':[[0,0]]*2,'S12':[[.05,0]]*2,'S21':[[2,0],[0,-2]],'S22':[[0,0]]*2}
        wave=dict(x=[1e6,2e6],rf_network=dict(matrices={'S':s}))
        first,second=metrics.two_port(wave)
        self.assertAlmostEqual(first[1],6.0205999,places=5)
        self.assertAlmostEqual(second[2],5.05)
        self.assertEqual(first[-1],'Stable')
        self.assertAlmostEqual(second[-2],250e-9,places=14)
        s['S12'][0]=[0,0]
        self.assertEqual(metrics.two_port(wave)[0][-1],'Undefined')
        del s['S22']
        with self.assertRaises(ValueError):
            metrics.two_port(wave)

    def test_bridge_timeline(self):
        wave=dict(mixed_signal=dict(samples=[dict(inputs={},outputs={'q':i},edge=i,time=2*i) for i in [0,1]]),
                  x=[0,2,4],traces={'v':[0,2,0]})
        rows=metrics.transitions(wave,1.0)
        self.assertEqual([r[0] for r in rows],[1,2,3])
        self.assertEqual(rows[1][2],'q')

    def test_histograms_separate_trials_and_failures(self):
        data=[]
        for temp in (0,27):
            for i in (1,2,3):
                labels=dict(entry_id='x',trial=i,seed=99,corner='ss',temperature=temp,voltage=1.8)
                specs=[dict(name=k,status='PASS' if i!=2 else 'FAIL',value=v) for k,v in [('a',i),('b',-i)]]
                data.append(dict(state='Complete',name='AC',labels=json.dumps(labels),
                                 summary=json.dumps(dict(requirements=specs))))
        groups,failures=metrics.distributions(data)
        self.assertEqual((len(groups),len(failures)),(4,2))
        self.assertAlmostEqual(groups[0]['correlations'][0][1],-1)
        self.assertEqual(sum(groups[0]['bins']),3)
        with self.assertRaises(ValueError):
            metrics.distributions(data+[data[0]])

    def test_only_verified_parasitics(self):
        with TemporaryDirectory() as tmp:
            key='parasitics/extracted.spice'
            path=Path(tmp)/key
            path.parent.mkdir()
            path.write_text('.subckt dut a b\nC1 a b 3f\nC2 b a 1f\nR1 b 0 900\n.ends dut\n')
            result=dict(evidence_directory=tmp,silicon_report=dict(provenance=dict(files={key:model.file_digest(path)})))
            self.assertAlmostEqual(metrics.parasitics(result)[0][-1],4.)
            path.write_text('')
            with self.assertRaises(ValueError):
                metrics.parasitics(result)


class CapacitorRecordTests(unittest.TestCase):
    def result(self, text, normalization=None):
        folder=TemporaryDirectory();self.addCleanup(folder.cleanup)
        base=Path(folder.name)/'parasitics';base.mkdir()
        (base/'extracted.spice').write_text(text)
        files={'parasitics/extracted.spice':model.file_digest(base/'extracted.spice')}
        if normalization is not None:
            (base/'rc-normalization.json').write_text(json.dumps(normalization))
            files['parasitics/rc-normalization.json']=model.file_digest(base/'rc-normalization.json')
        return dict(evidence_directory=folder.name,silicon_report=dict(provenance=dict(files=files)))

    HIERARCHY=('.subckt stage in out\nR1 in sense 1k\nC1 sense out 3f\nC2 out sense 1f\n.ends\n'
               '.subckt other in out\nC1 sense out 2f\n.ends\n'
               '.subckt top a b vss\nX1 a m stage\nX2 m b stage m=1\nX3 a b other\nC9 a vss 5f\n.ends top\n')

    def test_scopes_stay_separate_and_reversed_pairs_add(self):
        r=metrics.capacitor_records(self.result(self.HIERARCHY))
        rows={p['subcircuit']:p for p in r['pairs']}
        self.assertAlmostEqual(rows['stage']['capacitance_fF'],4)
        self.assertAlmostEqual(rows['other']['capacitance_fF'],2)
        self.assertEqual((rows['stage']['instance_paths'],rows['stage']['resolution']),([['X1'],['X2']],'candidates'))
        self.assertEqual((rows['other']['instance_paths'],rows['other']['resolution']),([['X3']],'exact'))
        self.assertEqual((rows['top']['instance_paths'],rows['top']['resolution']),([[]],'exact'))
        self.assertAlmostEqual(r['total_fF'],11)

    def test_flattened_and_generated_names_stay_unresolved(self):
        text='.subckt top a b\nC1 a X1/sense 3f\nC2 a b 1f\nC3 b a_80_1366# 2f\n.ends\n'
        r=metrics.capacitor_records(self.result(text,{'physical_hierarchy':{'flattened':True}}))
        states={p['endpoints'][0]['node']+' '+p['endpoints'][1]['node']:p['resolution'] for p in r['pairs']}
        self.assertEqual(states,{'X1/sense a':'unresolved','a b':'exact','a_80_1366# b':'unresolved'})
        hidden=next(p for p in r['pairs'] if p['endpoints'][0]['node']=='X1/sense')
        self.assertIn('flattened',hidden['endpoints'][0]['reason'])

    def test_display_limit_keeps_totals_and_changed_evidence_is_rejected(self):
        result=self.result(self.HIERARCHY,{'physical_hierarchy':{'flattened':False}})
        full,short=metrics.capacitor_records(result),metrics.capacitor_records(result,1)
        self.assertEqual((short['total_fF'],short['pair_count'],len(short['pairs'])),(full['total_fF'],3,1))
        self.assertEqual([(p['subcircuit'],p['capacitance_fF']) for p in full['pairs']],
                         [(row[0],row[3]) for row in metrics.parasitics(result)])
        path=Path(result['evidence_directory'])/'parasitics/rc-normalization.json'
        path.write_text('{"physical_hierarchy":{"flattened":true}}')
        with self.assertRaisesRegex(ValueError,'changed extraction'):metrics.capacitor_records(result)
        (Path(result['evidence_directory'])/'parasitics/extracted.spice').write_text(self.HIERARCHY+'* edited\n')
        with self.assertRaisesRegex(ValueError,'changed extraction'):metrics.capacitor_records(result)


class GeometryTests(unittest.TestCase):
    def test_arrange_unit_order_and_constraints(self):
        from icstudio.parametric import install
        from icstudio.analog_constraints import footprint,findings
        p=model.example('empty')
        c=p['cells'][0]
        c['devices']=[model.device('R','R'+str(i),value='1k',nets={'p':'a'+str(i),'n':'b'+str(i)}) for i in range(4)]
        for i,d in enumerate(c['devices']):
            install(p,c['id'],d['id'],dict(x=i*50000,width=1000))
        original=model.digest(p)
        groups=[['R0','R1'],['R2','R3']]
        for pattern,expected in [('Common centroid',['R0','R2','R3','R1']), ('Interdigitated',['R0','R2','R1','R3'])]:
            q,order=design.placement(p,c['id'],groups,50000,pattern)
            self.assertEqual(order,expected)
            actual=sorted(c['devices'],key=lambda d:footprint(q,c['id'],d['id'])[2][0])
            self.assertEqual([d['name'] for d in actual],expected)
            self.assertFalse(findings(q,c['id']))
        with self.assertRaises(ValueError):
            design.placement(p,c['id'],groups,1,'Common centroid')
        self.assertEqual(model.digest(p),original)

    def test_real_matched_pair_preserves_identity_routes_and_undo(self):
        from tests.test_two_stage_opamp import technology
        from icstudio.two_stage_opamp import reference, generate_layout
        from icstudio.physical import connectivity
        p,cid,_=reference(technology())
        generate_layout(p,cid)
        original=model.design_digest(p)
        q=design.pair_trial(p,cid,'1.1u')
        self.assertEqual(model.design_digest(p), original)
        self.assertFalse(connectivity(q,cid)['issues'])
        self.assertEqual(q['testbenches'],p['testbenches'])
        def prepare(settings,engine,project,cell):
            return dict(settings=settings,engine=engine,cell=cell,project=project,executable='test')
        jobs=design.nominal(q,cid,p['test_plans'][0],prepare)
        self.assertEqual(len(jobs),4)
        self.assertTrue(all(j['case']['labels']['voltage']==1.8 for j in jobs))
        history=model.History(p)
        install=lambda doc:design.install(doc,original,q,model.design_digest(q))
        history.commit(install,'Pair')
        with self.assertRaises(ValueError):
            install(history.project)
        history.undo()
        self.assertEqual(history.project['cells'],p['cells'])
