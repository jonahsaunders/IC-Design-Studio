"""Preview a parameter edit on one captured operating condition."""
from .analog_optimizer import get_target, set_target, targets
from .model import clone, design_digest, scalar, validate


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
    return job


def apply(project,trial):
    edit=trial['job']['tuning']
    if trial['state']!='Complete' or design_digest(project)!=edit['source']:
        raise ValueError('Applying a tune needs a completed trial and the original design revision.')
    set_target(project,edit['cell'],edit['target'],edit['value'])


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
