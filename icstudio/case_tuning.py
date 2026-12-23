"""Preview a parameter edit on one captured operating condition."""
from .analog_optimizer import get_target, set_target, targets
from .model import clone, design_digest, digest, scalar, validate
from . import plan_sweeps


def available(job):
    p=job['project']
    cells=[job['cell']]
    bench=next((b for b in p.get('testbenches',[]) if b['id']==job['settings'].get('testbench')), {})
    for key in ('bench_cell','dut_cell'):
        cid=bench.get(key)
        if cid and cid not in cells:cells.append(cid)
    names={c['id']:c['name'] for c in p['cells']}
    for cid in cells:
        for target in targets(p,cid):
            if cid!=cells[0] and target.startswith('@'):continue
            yield cid,target,target[1:] if target.startswith('@') else names[cid]+' / '+target


def preview(row,cid,target,value,prepare):
    original=row['job'];p=clone(original['project']);value=scalar(value)
    if (cid,target) not in {(cell,key) for cell,key,_ in available(original)}:
        raise ValueError('Select a parameter in this captured fixture or DUT.')
    set_target(p,cid,target,value);validate(p)
    job=prepare(clone(original['settings']),original['engine'],p,original['cell'])
    if job['settings'].get('type')=='testbench':job['settings']['executable']=job['executable']
    job['tuning']={'baseline':row['id'],'cell':cid,'target':target,'value':value,
                   'source':original.get('case',{}).get('base_design_hash',design_digest(original['project'])),
                   'condition':clone(original.get('case',{}).get('labels',{}))}
    case = original.get('case', {})
    if case.get('kind') == 'test_plan':
        job['tuning'].update(plan_id=case['plan_id'], plan_hash=case['plan_hash'],
                             group=case['group'], entry=case['entry_id'],
                             extracted=original['settings']['type'] == 'silicon')
    return job


def saved_plan(project, edit):
    if not edit.get('plan_id'):
        return None
    plan = next((v for v in project.get('test_plans', []) if v['id'] == edit['plan_id']), None)
    effective = dict(plan, compare_layout=True) if plan and edit.get('extracted') else plan
    if not plan or digest(effective) != edit['plan_hash']:
        raise ValueError('The saved test plan changed. Run it again before applying this trial.')
    return plan


def plan_change(plan, edit):
    """Keep every existing point, including each paired coordinate."""
    key = edit['target']
    if not plan:
        return ''
    if not key.startswith('@'):
        entry = next((e for e in plan['entries'] if e['id'] == edit.get('entry')), {})
        if plan.get('voltages') and key == entry.get('supply') and entry.get('cell') == edit['cell']:
            raise ValueError('The plan sets this supply. Edit its voltage list to change the test.')
        return ''
    name = key[1:]
    axes = plan_sweeps.axes(plan)
    axis = next((a for a in axes if a['variable'] == name), None)
    value = edit['value']
    if axis is None:
        if name in plan.get('variables', {}):
            plan['variables'][name] = str(value)
            return 'Update the saved plan override for ' + name
        return ''
    if plan['sweep'].get('mode') == 'paired':
        point = dict(plan_sweeps.coordinates(edit['condition']))
        point[name] = value
        names = [a['variable'] for a in axes]
        if set(names) != set(point):
            raise ValueError('The paired operating point is incomplete.')
        pair = tuple(point[n] for n in names)
        if pair in zip(*(map(scalar, a['values']) for a in axes)):
            return 'Use the existing paired point'
        for a in axes:
            a['values'].append(str(point[a['variable']]))
        return 'Append the tested pair and keep all original pairs'
    if value in map(scalar, axis['values']):
        return 'Use the existing sweep value'
    axis['values'].append(str(value))
    return 'Add the tested value across all combinations of the other axes'


def apply(project, trial, *, include_plan=True):
    edit = trial['job']['tuning']
    if (trial['state'] != 'Complete' or ('path' in trial and not trial.get('result'))
            or design_digest(project) != edit['source']):
        raise ValueError('Applying a tune needs a completed trial and the original design revision.')
    import math
    if not math.isclose(get_target(trial['job']['project'], edit['cell'], edit['target']), edit['value'], rel_tol=1e-11):
        raise ValueError('The saved trial no longer contains the tested parameter value.')
    candidate = clone(project)
    set_target(candidate, edit['cell'], edit['target'], edit['value'])
    if include_plan:
        plan_change(saved_plan(candidate, edit), edit)
    validate(candidate)
    # Callers can retain a reference to the selected plan while applying.
    if include_plan and edit.get('plan_id'):
        original = saved_plan(project, edit)
        index = project['test_plans'].index(original)
        original.update(candidate['test_plans'][index])
        candidate['test_plans'][index] = original
    project.update(candidate)


def measured(row,definition):
    from .test_plans import recorded_requirement
    return recorded_requirement(definition,row.get('result') or {}) or {}


def loop_wave(job,wave,definition):
    """Reconstruct the measured return ratio using the captured fixture definition."""
    from math import log10
    from .analog_diagnostics import loop_report
    if definition.get('kind')=='loop_probe':
        return wave
    if definition.get('kind') not in ('phase_margin','unity_frequency'):return None
    bench=next((b for b in job['project'].get('testbenches',[]) if b['id']==job['settings'].get('testbench')), {})
    config=bench.get('analysis',{}).get('diagnostic',{})
    if config.get('kind')!='loop':return None
    signals={name.casefold():name for name in wave.get('traces',{})}
    a,b=(signals.get(config[key].casefold()) for key in ('numerator','denominator'))
    if not a or not b:raise ValueError('The saved waveform lacks one of the loop-probe signals.')
    diagnostics=loop_report({**wave,'settings':{'type':'ac'}},a,b,config['sign'])
    data=[20*log10(u/v) for u,v in zip(wave['traces'][a],wave['traces'][b])]
    return {**wave,'traces':{'Loop gain':data},'plot_unit':'dB','diagnostics':diagnostics}
