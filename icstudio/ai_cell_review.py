"""Run Studio checks and compare saved observations with planned PVT conditions."""
import itertools
from math import isfinite

from . import ai_investigation, test_plans
from .analog_debug import contexts
from .model import clone, design_digest, digest, erc


def contains(project, root, cell):
    return root == cell or any(c['cell_id'] == cell for c in contexts(project,root))


def conditions(plan):
    for trial in range(1,(plan.get('statistics') or {}).get('count',1)+1):
        for entry in plan['entries']:
            cases = [('RTL',None,None)] if entry['engine']=='digital' else itertools.product(
                plan['corners'],plan['temperatures'],plan.get('voltages') or [None])
            for corner,temp,supply in cases:
                yield entry, dict(corner=corner,temperature=temp,voltage=supply,trial=trial)


def cell_review(project, cid, rows):
    from .layout import drc
    design = design_digest(project)
    cell = next(c for c in project['cells'] if c['id']==cid)
    findings = []
    def finding(source,status,title,**anchor):
        findings.append(dict(source=source,status=status,title=title,**anchor))
    for source,checker in [('ERC',erc),('Layout DRC',drc)]:
        if source=='Layout DRC' and not (cell['shapes'] or cell.get('layout_instances')):
            finding(source,'Unchecked','No layout geometry',cell=cid)
            continue
        try:
            issues = checker(project,cid)
        except (ImportError, OSError, ValueError, RuntimeError) as exc:
            finding(source,'Unchecked',str(exc),cell=cid)
            continue
        for issue in issues:
            finding(source,issue['severity'],issue['message'],marker=issue,cell=issue.get('cell_id',cid))
        if not issues:
            finding(source,'Pass','No findings from Studio’s '+source+' check',cell=cid)
    observed = {}
    run_count = 0
    for row in rows:
        job = row['job']
        if job['project']['id'] != project['id']:
            continue
        case = job.get('case',{})
        if (case.get('base_design_hash') or design_digest(job['project'])) != design or not contains(project,job['cell'],cid):
            continue
        run_count += 1
        if 'plan_hash' in case and 'index' in case:
            key = case['plan_hash'],case['index']
            if key not in observed or row['state']=='Complete':
                observed[key] = row
        if row['state'] != 'Complete':
            finding('Simulator',row['state'],row['name'],run=row['id'],cell=cid)
            continue
        checks = ai_investigation.checks(row)
        expected = test_plans.requirements(job)
        measured = {tuple(check['identity']) for check in checks}
        for definition in expected:
            category = 'measurement' if definition.get('measurement') else 'specification'
            if (category,definition['definition']) not in measured:
                actual = test_plans.recorded_requirement(definition,row.get('result') or {})
                finding('Measurement',(actual or {}).get('status','Unchecked'),definition['name'],run=row['id'],cell=cid,
                        value=(actual or {}).get('value'),unit=definition.get('unit',''),
                        conditions=ai_investigation.conditions(job))
        if not expected and not checks:
            finding('Measurement','Unchecked','No measured requirements in the saved run',run=row['id'],cell=cid)
        for check in checks:
            a = check['actual']
            finding('Measurement',str(a.get('status','Unchecked')),check['definition']['name'],
                    run=row['id'],cell=cid,measurement=check['definition']['name'],value=a.get('value'),
                    limits={k:check['definition'][k] for k in ('min','max') if check['definition'].get(k) is not None},
                    unit=check['definition'].get('unit',''),conditions=ai_investigation.conditions(job))
    if not run_count:
        finding('Simulator','Unchecked','No saved runs for this design revision and cell',cell=cid)
    plans = 0
    for plan in project.get('test_plans',[]):
        relevant = {e['id'] for e in plan['entries'] if contains(project,e['cell'],cid)}
        if not relevant:
            continue
        plans += 1
        ph = digest(plan)
        for index,(entry,labels) in enumerate(conditions(plan),1):
            if entry['id'] not in relevant:
                continue
            row = observed.get((ph,index))
            if row is None or row['state']!='Complete':
                finding('Plan coverage','Unchecked',plan['name']+' / '+entry['name'],cell=cid,
                        plan=plan['id'],case=index,conditions=labels)
            else:
                finding('Plan coverage','Checked',plan['name']+' / '+entry['name'],cell=cid,
                        plan=plan['id'],case=index,conditions=labels,run=row['id'])
    if not plans:
        finding('Plan coverage','Unchecked','No saved test plan covers this cell',cell=cid)
    return dict(project=project['id'],revision=project['revision'],design=design,cell=cid,name=cell['name'],findings=findings)


def procedure_steps(project):
    steps = {}
    for setup in project.get('simulation_setups',[]):
        key = 'setup:'+digest(setup)
        steps[key] = ('Setup · '+setup['name'],setup)
    for plan in project.get('test_plans',[]):
        steps['plan:'+plan['id']+':'+digest(plan)] = ('Plan · '+plan['name'],plan)
    return steps


def prepare_procedure(project,procedure,prepare):
    available = procedure_steps(project)
    steps = list(dict.fromkeys(procedure['steps']))
    missing = [key for key in steps if key not in available]
    if missing:
        raise ValueError('A saved setup or plan changed. Review the procedure and select its tests again.')
    count = sum(test_plans.case_count(available[k][1]) if k.startswith('plan:') else 1 for k in steps)
    if not 1 <= count <= test_plans.MAX_INTERACTIVE_CASES:
        raise ValueError('Select 1–200 cases here. Larger test plans use Studio’s campaign runner.')
    jobs, names = [], []
    for key in steps:
        label, step = available[key]
        if key.startswith('plan:'):
            for job in test_plans.prepare(project,step,prepare):
                jobs.append(job)
                names.append(job['case']['test_name']+' · '+str(job['case']['labels']))
        else:
            jobs.append(prepare(clone(step['settings']),step['engine'],clone(project),step['cell']))
            names.append(step['name'])
    return jobs,names


def reference_readings(row,net,supply):
    """Produce only quantities present in this result and name the signal used."""
    result = row.get('result') or {}
    def values(table,name):
        return next((v for k,v in table.items() if k.casefold()==name.casefold()),None)
    v = values(result.get('traces',{}),net)
    data = dict(run=row['id'],name=row['name'],state=row['state'],conditions=ai_investigation.conditions(row['job']))
    data['measurements'] = [check['actual'] for check in ai_investigation.checks(row)]
    if not v:
        data['unchecked'] = 'No saved voltage trace for '+net
        return data
    data.update(output=net,final_V=v[-1],minimum_V=min(v),maximum_V=max(v))
    current = values(result.get('operating_currents',{}),supply)
    if current is not None:
        data['current_A'] = current
        data['current_source'] = supply
    else:
        data['current_unchecked'] = 'No operating current for '+supply
    settings = (ai_investigation.bench_for(row['job']) or {}).get('analysis',row['job']['settings'])
    x = result.get('x',[])
    if settings.get('type')=='dc' and str(settings.get('source') or settings.get('dc_source','')).casefold()==supply.casefold() and len(x)==len(v) and x[-1]!=x[0]:
        data['endpoint_line_sensitivity_V_per_V'] = (v[-1]-v[0])/(x[-1]-x[0])
    return data


def reference_summary(rows,net,supply):
    readings = [reference_readings(row,net,supply) for row in rows]
    groups = {}
    for row,reading in zip(rows,readings):
        job = row['job']
        case = job.get('case',{})
        if not case.get('plan_hash') or 'final_V' not in reading:
            continue
        labels = case.get('labels',{})
        group = (case['plan_hash'],case.get('entry_id'),labels.get('corner'),labels.get('voltage'),labels.get('trial'))
        if isinstance(labels.get('temperature'),(int,float)):
            groups.setdefault(group,{})[labels['temperature']] = reading['final_V']
    drifts = []
    for group, points in groups.items():
        if len(points)>1:
            low, high = min(points),max(points)
            drift = (points[high]-points[low])/(high-low)
            if isfinite(drift):
                drifts.append(dict(plan_hash=group[0],entry=group[1],corner=group[2],supply=group[3],trial=group[4],
                                   span_C=[low,high],endpoint_drift_V_per_C=drift))
    return dict(runs=readings,temperature_drift=drifts)
