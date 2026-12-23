"""Revision-aware design dependencies and exact coverage for the desktop and automation."""
from collections import defaultdict, deque
from .model import design_digest, digest, scalar
from .run_archive import case_index
from .test_plans import case_count, condition_key, operating_points, validate_plans
from .workflow_status import state, run_state, requirement_state
from . import plan_sweeps


def index(items):
    return {item['id']:item for item in items}


def delta(a,b):
    return {k for k in a.keys() | b.keys() if k not in a or k not in b or a[k]!=b[k]}


def impact(before,after):
    """Return a conservative impact set. It is never used to relabel stale runs."""
    if before['id']!=after['id']:
        raise ValueError('Select a baseline from this project.')
    old,new=index(before['cells']),index(after['cells'])
    parents=defaultdict(set)
    for cell in [*old.values(),*new.values()]:
        for instance in cell['devices']+cell.get('layout_instances',[]):
            if instance.get('cell'):
                parents[instance['cell']].add(cell['id'])
    global_edits=delta(before,after)-{'revision','modified','created','name','cells','testbenches','test_plans'}
    affected=set(new) if global_edits else set()
    edits=[]
    for field in sorted(global_edits):
        edits.append(dict(kind='Project',name=field,cell=None,device=None,fields=[field]))
    layout=set()
    for cid in sorted(delta(old,new)):
        a,b=old.get(cid,{}),new.get(cid,{})
        affected.add(cid)
        name=(b or a)['name']
        fields=delta(a,b)-{'devices'}
        if fields:
            edits.append(dict(kind='Cell',cell=cid,device=None,name=name,fields=sorted(fields)))
        if fields & {'shapes','layout_instances','layout_texts','analog_constraints','pdk_layouts'}:
            layout.add(cid)
        previous,current=index(a.get('devices',[])),index(b.get('devices',[]))
        for key in sorted(delta(previous,current)):
            l,r=previous.get(key,{}),current.get(key,{})
            changed=delta(l,r)
            if changed-{'x','y','rotation','mirror'} and (b.get('shapes') or b.get('layout_instances')):
                layout.add(cid)
            edits.append(dict(kind='Removed' if not r else 'Added' if not l else 'Device',
                name=name+' / '+(r or l)['name'],cell=cid,device=key,fields=sorted(changed)))
    todo=deque(affected)
    while todo:
        for parent in parents[todo.popleft()]-affected:
            affected.add(parent)
            todo.append(parent)
    benches=index(after.get('testbenches',[]))
    prior_benches=index(before.get('testbenches',[]))
    tests=delta(prior_benches,benches)
    for k in sorted(tests):
        a,b=prior_benches.get(k,{}),benches.get(k,{})
        edits.append(dict(kind='Bench',cell=b.get('bench_cell'),device=None,name=(b or a)['name'],fields=sorted(delta(a,b))))
    tests.update(k for k,v in benches.items() if {v['bench_cell'],v['dut_cell']} & affected)
    plans=index(after.get('test_plans',[]))
    prior_plans=index(before.get('test_plans',[]))
    changed_plans=delta(prior_plans,plans)
    for k in sorted(changed_plans):
        a,b=prior_plans.get(k,{}),plans.get(k,{})
        edits.append(dict(kind='Plan',cell=None,device=None,name=(b or a)['name'],fields=sorted(delta(a,b))))
    changed_plans.update(k for k,plan in plans.items() if any(e['cell'] in affected or
                         e['settings'].get('testbench') in tests for e in plan['entries']))
    return dict(before=design_digest(before),after=design_digest(after),edits=edits,
                cells=sorted(affected),layout=sorted(layout),tests=sorted(tests),plans=sorted(changed_plans))


def conditions(plan):
    stats=plan.get('statistics')
    for trial in range(1,stats['count']+1) if stats else [None]:
        for entry,corner,temp,voltage,point in operating_points(plan):
            labels=dict(corner=corner,temperature=scalar(temp) if temp is not None else None,
                        voltage=scalar(voltage) if voltage is not None else None)
            if entry['engine']!='digital':
                labels.update(plan_sweeps.labels(plan,point))
            if stats:
                labels.update(trial=trial,seed=stats['seed'])
            yield entry['id'],condition_key(labels)


def grouped(rows):
    """Scan small headers. Only open full input/result files for the requested group."""
    groups=defaultdict(dict)
    for row in rows:
        case=case_index(row) or {}
        if case.get('kind')=='test_plan' and case.get('group') and case.get('plan_id'):
            groups[case['plan_id']].setdefault(case['group'],[]).append(row)
    return groups


def scope(groups,physical):
    """A schematic group and a layout comparison may share the same saved plan ID."""
    def extracted(row):
        header=row.get('summary')
        if header and header.get('analysis'):
            return header['analysis']=='silicon'
        return (row.get('job') or {}).get('settings',{}).get('type')=='silicon'
    # Never split a mixed or damaged group into two apparently complete cases.
    return {group:items for group,items in groups.items() if extracted(items[0])==physical}


def coverage(project,plan,groups,current_hash=None):
    if not plan:
        return state('Not run','Choose a saved verification plan')
    try:
        validate_plans({**project,'test_plans':[plan]})
        expected=list(conditions(plan))
        if len(expected)!=case_count(plan) or len(set(expected))!=len(expected):
            return state('Blocked','Duplicate or ambiguous operating points. Review the plan.')
    except (ValueError,KeyError,TypeError) as exc:
        return state('Blocked',str(exc))
    groups=scope(groups,bool(plan.get('compare_layout')))
    if not groups:
        return state('Not run',f'{len(expected)} cases have no saved run')
    group=next(reversed(groups))
    meta=dict(group=group,plan_id=plan['id'])
    stamp=current_hash or design_digest(project)
    signature=digest(plan)
    latest={}
    for row in groups[group]:
        if row['state'] in ('Queued','Running','Stopping'):
            return state('Running',f"{sum(r['state']=='Complete' for r in groups[group])} of {len(expected)} finished",
                         run_id=row['id'],**meta)
    for row in groups[group]:
        job=row.get('job') or {}
        case=job.get('case',{})
        doc=job.get('project',{})
        if (doc.get('id')!=project['id'] or case.get('group')!=group or case.get('plan_id')!=plan['id']
                or case.get('kind')!='test_plan'):
            return state('Blocked','Saved job identity is missing or inconsistent',**meta)
        saved=next((p for p in doc.get('test_plans',[]) if p['id']==plan['id']),None)
        recorded=case.get('plan_hash') or (digest(saved) if saved else None)
        if bool(job.get('settings',{}).get('type')=='silicon')!=bool(plan.get('compare_layout')):
            return state('Blocked','Inconsistent verification scope in this group',**meta)
        if case.get('base_design_hash')!=stamp or recorded!=signature:
            return state('Stale','Design, plan or extraction settings changed',**meta)
        try:
            key=(case['entry_id'],condition_key(case['labels']))
            hash(key)
        except (KeyError,AttributeError,TypeError):
            return state('Blocked','Missing or malformed operating conditions',**meta)
        latest[key]=row
    if set(latest)-set(expected):
        return state('Blocked','Unexpected operating conditions in this group',**meta)
    errors=[]
    for row in latest.values():
        issue=run_state(row)
        if issue:
            errors.append(issue)
        else:
            result=row['result']
            if (result.get('project_id')!=project['id'] or
                    result.get('design_hash')!=design_digest(row['job']['project']) or
                    result.get('case',row['job']['case'])!=row['job']['case']):
                return state('Blocked','Saved result belongs to different inputs',run_id=row['id'],**meta)
    for name in ('Running','Failed','Blocked'):
        issue=next((r for r in errors if r['status']==name),None)
        if issue:
            return {**issue,**meta}
    missing=[i for i,k in enumerate(expected,1) if k not in latest]
    if missing:
        return state('Blocked',f'{len(latest)} of {len(expected)} conditions retained',missing=missing,**meta)
    answer=requirement_state(list(latest.values()),group)
    if answer['status']=='Passed':
        answer['detail']=f'{len(expected)} of {len(expected)} cases passed every saved requirement'
    return {**answer,**meta}


def bench_status(project,bench,rows,current_hash=None,physical=False):
    from .workflow_status import bench_status as evaluate
    kind='silicon' if physical else 'testbench'
    relevant=[r for r in rows if not r.get('summary') or
              (r['summary'].get('analysis')==kind and not r['summary'].get('case'))]
    return evaluate(project,bench,relevant,current_hash,physical)


def plan_status(project,plan,rows,current_hash=None):
    return coverage(project,plan,grouped(rows).get(plan['id'],{}) if plan else {},current_hash)


def assess(project,rows,baseline=None):
    groups=grouped(rows)
    stamp=design_digest(project)
    changes=impact(baseline,project) if baseline else None
    checks=[]
    comparisons=[]
    for p in project.get('test_plans',[]):
        history=groups.get(p['id'],{})
        result=coverage(project,p,history,stamp)
        affected=changes is None or p['id'] in changes['plans']
        checks.append(dict(result,id=p['id'],name=p['name'],cases=case_count(p),affected=affected,
                           extracted=bool(p.get('compare_layout'))))
        alternate=not p.get('compare_layout')
        if scope(history,alternate):
            variant=dict(p,compare_layout=alternate)
            check=coverage(project,variant,history,stamp)
            comparisons.append(dict(check,id=p['id'],name=p['name'],cases=case_count(p),affected=affected,
                                    extracted=alternate,alternate=True))
    return dict(schema=1,project=project['id'],name=project['name'],revision=project['revision'],
                design=stamp,process=project['pdk']['name'],changes=changes,plans=checks,comparisons=comparisons,
                manufacturing='External acceptance required')


def prepare_changed(project,report,prepare,ids=None):
    """Prepare every affected plan before submitting any. Never pool partial groups."""
    from .test_plans import prepare as expand,MAX_INTERACTIVE_CASES
    if report['design']!=design_digest(project):
        raise ValueError('Design changed during review. Refresh the impact assessment.')
    plans=index(project.get('test_plans',[]))
    selected=[r for r in report['plans'] if (r['affected'] if ids is None else r['id'] in ids)
              and r['status'] not in ('Passed','Running')]
    if not selected:
        raise ValueError('No pending affected plan. Choose a plan explicitly to verify another scope.')
    if sum(case_count(plans[r['id']]) for r in selected)>MAX_INTERACTIVE_CASES:
        raise ValueError('Use a resumable campaign for more than 200 cases.')
    jobs=[]
    for row in selected:
        for job in expand(project,plans[row['id']],prepare):
            if message:=job.get('preparation_error') or job['settings'].get('physical_blocked_reason'):
                raise ValueError(message)
            jobs.append(job)
    return jobs


def diagnosis(project,rows,report,selected):
    """Build a local draft only for measured results in the selected revision and group."""
    from .test_plans import requirements,recorded_requirement
    if report['design']!=design_digest(project):
        raise ValueError('Refresh this revision before requesting an explanation.')
    group=selected.get('group')
    if selected['status'] not in ('Passed','Failed') or not group:
        raise ValueError('Choose a current, measured result.')
    ident=selected.get('run_id')
    matches=grouped(rows).get(selected['id'],{}).get(group,[])
    row=next((r for r in matches if r['id']==ident),None) if ident else next(iter(matches),None)
    if not row or run_state(row):
        raise ValueError('Open the run log to resolve the execution error before interpreting measurements.')
    job,result=row['job'],row['result']
    case=job['case']
    if (case['base_design_hash']!=report['design'] or result.get('project_id')!=project['id'] or
            result.get('design_hash')!=design_digest(job['project'])):
        raise ValueError('Evidence identity changed.')
    values=[]
    for rule in requirements(job):
        if selected.get('requirement') and rule['name']!=selected['requirement']:
            continue
        actual=recorded_requirement(rule,result) or {}
        if actual.get('status') in ('PASS','FAIL','failed','passed'):
            values.append(f"{rule['name']} = {actual.get('value','')} {rule.get('unit','')} ({actual['status']})")
    if not values:
        raise ValueError('No measured evidence for this selection.')
    return row,(f"Explain run {row['id']} from revision {project['revision']}, group {group}, "
        f"test {case['test_name']}, conditions {case['labels']}. Captured outcomes: "+', '.join(values[:8])+
        '. Cite the measured values. Distinguish observations from hypotheses and propose one controlled follow-up. '
        'Do not infer signoff or change the design.')
