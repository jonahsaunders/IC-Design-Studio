"""Compare retained testbench histories and reduce scalar measurements by condition."""
from dataclasses import dataclass,field
from statistics import fmean
from .calculator_family import coordinates
from .model import design_digest,digest,scalar
from .test_plans import operating_points,requirements


@dataclass
class Point:
    test:tuple
    labels:dict
    job:dict
    run:object=None

    @property
    def key(self):
        return self.test,tuple(sorted(self.labels.items()))


@dataclass
class History:
    name:str
    points:dict=field(default_factory=dict)
    planned:bool=False


def histories(rows,project_id,fixture):
    result={}
    for row in rows:
        job=row['job'];p=job['project'];bench=job['settings'].get('testbench')
        if p['id']!=project_id or job['cell']!=fixture or not bench:continue
        case=job.get('case') or {}
        planned=case.get('kind')=='test_plan'
        rev=p.get('revision','?')
        if planned:
            group=case['group'];name=case.get('plan_name',row['name'])+f' · rev {rev} · '+group[:8]
            test=(bench,case['entry_id']);labels=coordinates(case['labels'])
        else:
            identity=(row.get('result') or {}).get('design_hash') or design_digest(p)
            group=('fixture',rev,identity);name=f'Fixture · rev {rev} · '+identity[:8]
            saved=next(t for t in p['testbenches'] if t['id']==bench)['analysis']
            test=(bench,'');labels=coordinates({'corner':saved.get('corner','nominal'),'temperature':scalar(saved.get('temperature',27))})
        history=result.setdefault(group,History(name))
        point=Point(test,labels,job,row)
        history.points[point.key]=point
    for history in result.values():
        sample=next(iter(history.points.values()))
        p=sample.job['project'];case=sample.job.get('case') or {}
        if case.get('kind')!='test_plan':continue
        plan=next((t for t in p.get('test_plans',[]) if t['id']==case['plan_id']),None)
        if not plan or digest(plan)!=case.get('plan_hash'):continue
        history.planned=True
        stats=plan.get('statistics') or {}
        originals={point.test:point.job for point in history.points.values()}
        for entry,corner,temp,supply,load in operating_points(plan):
            bench=entry['settings'].get('testbench');test=(bench,entry['id'])
            if entry['cell']!=fixture or not bench:continue
            cond={'corner':corner,'temperature':scalar(temp) if temp is not None else None,
                  'voltage':scalar(supply) if supply is not None else None}
            if load is not None:cond.update(sweep=plan['sweep']['variable'],sweep_value=scalar(load))
            job=originals.get(test) or {**sample.job,'settings':entry['settings'],'engine':entry['engine']}
            for trial in range(1,stats.get('count',1)+1):
                if stats:cond.update(trial=trial,seed=stats['seed'])
                point=Point(test,coordinates(cond),job)
                history.points.setdefault(point.key,point)
    return list(result.values())


def measures(point):
    result=(point.run or {}).get('result') or {}
    banks=[result.get('specifications',[]),(result.get('measurements') or {}).get('measurements',[])]
    values={}
    for spec in requirements(point.job):
        name=spec['name'];is_measure=bool(spec.get('measurement'))
        actual=next((s for s in banks[int(is_measure)] if s.get('name')==name),{})
        state=point.run['state'] if point.run else 'Not run'
        value=None
        if state=='Complete':
            value=actual.get('value')
            raw=actual.get('status','Unavailable')
            state={'passed':'Pass','PASS':'Pass','failed':'Fail','FAIL':'Fail','ERROR':'Error'}.get(raw,raw)
            if value is None and state=='Fail':state='Error'
        values[(name,is_measure)]=(spec,value,state,actual.get('error',''))
    return values


def label_text(labels):
    return ', '.join(f'{key}={value:g}' if isinstance(value,(int,float)) else f'{key}={value}'
                     for key,value in labels.items()) or 'Nominal'


def reduce_points(points,metric,xaxis,reduction):
    groups={}
    for p in points:
        if xaxis not in p.labels:continue
        groups.setdefault(p.labels[xaxis],[]).append(p)
    out=[]
    for x,members in sorted(groups.items()):
        observed=[];details=[]
        for point in members:
            if metric[1]=='expression':
                from .wavecalc import evaluate,display_unit
                state=point.run['state'] if point.run else 'Not run'
                record=({},None,state,'')
                if state=='Complete':
                    try:
                        wave=evaluate(metric[0],point.run.get('result') or {})
                        if wave.x is not None:raise ValueError('Choose a scalar measurement.')
                        record=({'unit':display_unit(metric[0],wave)},wave.real_values()[0],'Pass','')
                    except (ValueError,ArithmeticError) as exc:record=({},None,'Error',str(exc))
            else:record=measures(point).get(metric)
            spec,value,state,error=record if record else ({},None,'Unavailable','')
            if isinstance(value,(int,float)) and state in ('Pass','Fail'):
                observed.append((value,point,spec.get('unit',''),spec.get('definition')))
            details.append((point,value,state,error))
        result=None;winners=[];unit=''
        if len({(r[2],r[3]) for r in observed})>1:
            status='Definitions differ'
        else:
            status='Complete' if len(observed)==len(members) else f'Partial · {len(observed)}/{len(members)}'
            if observed:
                values=[r[0] for r in observed];unit=observed[0][2]
                result={'Maximum':max,'Minimum':min,'Mean':fmean}[reduction](values)
                winners=[r[1] for r in observed if r[0]==result] if reduction!='Mean' else []
        out.append(dict(x=x,value=result,unit=unit,winners=winners,details=details,status=status))
    return out


def semantic(spec):
    return {k:v for k,v in spec.items() if k not in ('name','min','max','definition','save','plot')}


def compared_points(left,right):
    # Align a renamed plan entry by its saved analysis when this identity is unique.
    def index(hist):
        per_bench={}
        for p in hist.points.values():per_bench.setdefault(p.test[0],set()).add(p.test[1])
        return per_bench
    il,ir=index(left),index(right)
    def key(p):
        bench,entry=p.test
        return (bench,entry if max(len(il.get(bench,())),len(ir.get(bench,())))>1 else ''),tuple(sorted(p.labels.items()))
    a={key(p):p for p in left.points.values()};b={key(p):p for p in right.points.values()}
    for k in dict.fromkeys([*a,*b]):
        before,after=a.get(k),b.get(k)
        bm=measures(before) if before else {};am=measures(after) if after else {}
        for metric in dict.fromkeys([*bm,*am]) or [('',False)]:
            old=bm.get(metric,({},None,'Missing',''));new=am.get(metric,({},None,'Missing',''))
            s,v,st,_=old;t,w,tt,_=new
            same=bool(s and t and semantic(s)==semantic(t))
            delta=w-v if same and v is not None and w is not None else None
            change=('Added' if not s else 'Removed' if not t else 'Definition changed' if not same else
                    'Limits changed' if any(s.get(k)!=t.get(k) for k in ('min','max')) else '')
            yield dict(before=before,after=after,metric=metric[0],old=old,new=new,delta=delta,change=change)


def snapshot_changes(left,right):
    if not left or not right or not left.run or not right.run:return []
    def fields(point):
        j=point.job;p=j['project'];b=next(t for t in p['testbenches'] if t['id']==point.test[0])
        source=(point.run.get('result') or {})
        values={'Engine':j.get('engine'),'Engine build':source.get('engine_hash'),'PDK':p.get('pdk',{}).get('name'),
                'PDK contents':source.get('pdk_hash') or digest(p.get('pdk',{})),
                'Model corner':b.get('analysis',{}).get('corner','nominal')}
        for k,v in b.get('analysis',{}).items():values['Analysis / '+k]=v
        for k,v in p.get('parameters',{}).items():values['Variable / '+k]=v
        for k in ('probes','initial_conditions','implementation_view','physical_extraction'):
            if k in b:values['Setup / '+k]=b[k]
        by_id={c['id']:c for c in p['cells']};visited=set()
        def visit(cid):
            if cid in visited or cid not in by_id:return
            visited.add(cid);cell=by_id[cid]
            for d in cell.get('devices',[]):
                for k in ('kind','model','value','params','parameters','model_params','source','nets','native_spice','cell'):
                    if k not in d:continue
                    field=cell['name']+' / '+d['name']+' / '+k
                    if isinstance(d[k],dict):
                        for param,val in d[k].items():values[field+' / '+param]=val
                    else:values[field]=d[k]
                if d.get('cell'):visit(d['cell'])
        visit(b['bench_cell']);visit(b['dut_cell'])
        return values
    a,b=fields(left),fields(right)
    return [(k,a.get(k),b.get(k)) for k in sorted(a.keys()|b.keys()) if a.get(k)!=b.get(k)]
