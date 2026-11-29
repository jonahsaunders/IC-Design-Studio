import json
import math
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from icstudio.history_analysis import histories,reduce_points,compared_points,snapshot_changes
from icstudio.import_mapping import read
from icstudio.model import digest,load_project
from icstudio.test_plans import iter_prepare
from icstudio.timing_editor import decode,expression,threshold,crossing_markers
from icstudio.wavecalc import evaluate

ROOT=Path(__file__).resolve().parents[1]


class MeasurementReview(unittest.TestCase):
    def test_same_crossings_in_preview_and_scalar(self):
        data=dict(x=list(range(9)),settings={'type':'tran'},design_variables={'supply':2},
                  traces={'a':[0,2,2,0,0,2,2,0,0],'b':[2,2,0,0,2,2,0,0,2],'rail':[2]*9})
        levels=[threshold(50,'% of variable','supply'),threshold(50,'% of rail','rail')]
        expr=expression('Propagation delay',['a','b'],levels,['Rising','Falling'],[2,1])
        self.assertEqual(decode(expr)[3],[2,-1])
        points=crossing_markers(expr,data)
        self.assertEqual(points,[('a',4.5,1),('b',5.5,1)])
        self.assertEqual(evaluate(expr,data).values,[points[1][1]-points[0][1]])
        for kind in ('Rise time','Fall time'):
            expr=expression(kind,['a','a'],['0.2','1.8'],[],[1,1])
            pts=crossing_markers(expr,data)
            self.assertAlmostEqual(evaluate(expr,data).values[0],pts[1][1]-pts[0][1])
        self.assertIsNone(decode('mean(V("a"))'))

    def test_histories_reduce_missing_failed_and_changed_conditions(self):
        project=load_project(ROOT/'examples'/'inverter_delay.icproj')
        plan=project['test_plans'][0];plan['temperatures']=[0,80]
        bench=project['testbenches'][0];base=bench['bench_cell']
        capture=lambda s,e,p,c:dict(settings=s,engine=e,project=p,cell=c,executable='')
        def campaign(p,group):
            out=[]
            for j in iter_prepare(p,p['test_plans'][0],capture,group):
                case=j['case'];n=case['index'];v=float(n)
                out.append(dict(id=group+str(n),name='Run '+str(n),state='Complete',job=j,
                                result={'x':[0,1],'measurements':{'measurements':[dict(name='tPHL',value=v,status='passed')]}}))
            return out
        old=campaign(project,'old')
        newer=deepcopy(project);newer['revision']+=1
        newer['testbenches'][0]['measurements'][1]['max']='2n'
        newer['cells'][0]['devices'][0]['params']['w']='3u'
        new=campaign(newer,'new');new[0]['state']='Failed';new[1]['result']['measurements']['measurements'][0].update(value=8,status='failed')
        del new[-1]
        left,right=histories(old+new,project['id'],base)
        self.assertTrue(right.planned);self.assertEqual(len(right.points),6)
        results=reduce_points(right.points.values(),('tPHL',True),'variable CL','Maximum')
        self.assertEqual([r['status'] for r in results],['Partial · 1/2','Complete','Partial · 1/2'])
        self.assertEqual(results[1]['winners'][0].run['id'],'new2')
        self.assertEqual({d[2] for d in results[2]['details']},{'Pass','Not run'})
        self.assertAlmostEqual(reduce_points(right.points.values(),('tPHL',True),'temperature','Mean')[0]['value'],5.5)
        diff=next(d for d in compared_points(left,right) if d['metric']=='tPHL' and d['after'].run and d['after'].run['id']=='new2')
        self.assertEqual((diff['delta'],diff['old'][2],diff['new'][2]),(6,'Pass','Fail'))
        self.assertTrue(any(key.endswith('params / w') for key,_,_ in snapshot_changes(diff['before'],diff['after'])))
        new[1]['job']['project']['testbenches'][0]['measurements'][1]['threshold']='0.45'
        left,right=histories(old+new,project['id'],base)
        changed=next(d for d in compared_points(left,right) if d['metric']=='tPHL' and d['after'].run and d['after'].run['id']=='new2')
        self.assertIsNone(changed['delta'])

    def test_mapping_reordered_headers_units_and_phase(self):
        cfg={'axis':'f','kind':'Frequency','unit':'MHz','columns':[
            dict(column='mag',signal='out',unit='mV',role='Magnitude'),
            dict(column='angle',signal='out',unit='mV',role='Phase (°)')]}
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'samples.csv'
            path.write_text('f,mag,angle\n1,250,-90\n2,500,-45\n')
            first=read(path,cfg)
            path.write_text('angle,unused,mag,f\n-90,a,250,1\n-45,b,500,2\n')
            second=read(path,cfg)
            self.assertEqual(first['traces'],second['traces']);self.assertEqual(second['x'],[1e6,2e6])
            self.assertEqual(second['traces']['out'],[.25,.5])
            degrees=evaluate('phase_deg(trace("out"))',second).values
            for actual,expected in zip(degrees,[-90,-45],strict=True):self.assertAlmostEqual(actual,expected,places=12)
            cfg['columns'].pop();magnitude=read(path,cfg)
            self.assertEqual(evaluate('max(trace("out"))',magnitude).values,[.5])
            with self.assertRaisesRegex(ValueError,'Phase is unavailable'):
                evaluate('group_delay(trace("out")/2)',magnitude)
            from icstudio.calculator_charts import make_chart
            with self.assertRaisesRegex(ValueError,'needs phase'):make_chart(magnitude,'Polar','trace("out")')
            path.write_text('Load (fF),out ()\n10,1\n20,2\n')
            load=read(path)
            self.assertAlmostEqual(load['x'][0],1e-14,places=26)
            self.assertEqual(load['x_label'],'Load (F)')
            self.assertEqual(load['trace_units']['out'],(0,0,0))
            path.write_text('f,changed\n1,10\n2,20\n')
            with self.assertRaisesRegex(ValueError,'Missing mapped column'):read(path,cfg)
