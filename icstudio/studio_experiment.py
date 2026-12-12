"""Bounded local experiments with two independent objectives and immutable inputs."""
import math
from . import model


def drafts(project,cid,targets,percentages,engine,prepare):
    from .analog_optimizer import get_target,set_target
    if not 1<=len(targets)<=2 or len(set(targets))!=len(targets):
        raise ValueError('Choose one parameter or two different parameters to scale together.')
    offsets=[model.scalar(x) for x in percentages]
    if not 1<=len(offsets)<=12 or len(set(offsets))!=len(offsets) or any(
            not -100<x<=500 or x==0 for x in offsets):
        raise ValueError('Give 1–12 distinct nonzero changes above −100% and at most +500%. Baseline is automatic.')
    values=[get_target(project,cid,t) for t in targets]
    if any(x==0 for x in values):
        raise ValueError('A zero parameter cannot be scaled. Use an absolute sweep in Optimizer.')
    analysis=project['analysis']
    if engine not in ('builtin','ngspice') or analysis['type'] not in ('op','tran','dc','noise','ac'):
        raise ValueError('Choose an analog operating point, transient, DC, noise or AC analysis.')
    # Preserve the unmodified baseline including expressions and parameter overrides.
    result=[]
    for offset in [0,*offsets]:
        p=model.clone(project)
        if offset:
            for target,value in zip(targets,values):
                set_target(p,cid,target,value*(1+offset/100))
        model.validate(p)
        job=prepare(model.clone(analysis),engine,model.clone(p),cid)
        if reason:=job.get('preparation_error') or job['settings'].get('physical_blocked_reason'):
            raise ValueError(reason)
        if model.design_digest(job['project'])!=model.design_digest(p):
            raise ValueError('Simulation preparation changed the candidate.')
        result.append(dict(job=job,design=p,offset=offset,stamp=model.design_digest(p),
                           values=[get_target(p,cid,t) for t in targets]))
    return result


def objectives(row,trial,goals):
    from . import wavecalc
    if row['state']!='Complete':
        raise ValueError(row['state'])
    job=row.get('job') or {}
    result=row.get('result') or {}
    if (model.digest(job)!=trial['input'] or result.get('project_id')!=trial['design']['id'] or
            result.get('design_hash')!=trial['stamp'] or model.design_digest(job['project'])!=trial['stamp']):
        raise ValueError('The run does not match this candidate.')
    if any(spec.get('status')!='PASS' for spec in result.get('specifications',[])):
        raise ValueError('A saved requirement failed or is missing.')
    metrics=[]
    for expression,direction in goals:
        signal=wavecalc.evaluate(expression,result)
        values=signal.real_values()
        if signal.x is not None or len(values)!=1 or not math.isfinite(values[0]):
            raise ValueError('Every objective must return a finite scalar.')
        metrics.append(values[0])
    return metrics


def frontier(scores,directions):
    """Indices of non-dominated trials. Every score is a complete, finite vector."""
    if not directions or any(d not in ('Min','Max') for d in directions):
        raise ValueError('Set a direction for each objective.')
    valid={}
    for i,score in scores.items():
        if len(score)!=len(directions) or not all(math.isfinite(v) for v in score):
            raise ValueError('Incomplete measurements.')
        valid[i]=[v if d=='Min' else -v for v,d in zip(score,directions)]
    return {i for i,a in valid.items() if not any(
        a!=b and all(y<=x for x,y in zip(a,b)) for b in valid.values())}


def candidate(project,trials,index,scores):
    if not 0<index<len(trials) or index not in scores or 0 not in scores:
        raise ValueError('Select a measured candidate with a valid baseline.')
    if model.design_digest(project)!=trials[0]['stamp'] or model.design_digest(trials[index]['design'])!=trials[index]['stamp']:
        raise ValueError('The design changed. Repeat the experiment before applying.')
    from .studio_graph import impact
    selected=trials[index]['design']
    changes=impact(project,selected)
    if changes['layout'] or any(c['id'] in changes['cells'] and
             (c.get('shapes') or c.get('layout_instances')) for c in project['cells']):
        raise ValueError('Affected layout must be reconciled. Review the change in the layout ECO tool.')
    return selected
