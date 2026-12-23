"""GF180MCU-C 3.3 V NMOS matched-pair offset benchmark (EXP-05, SIM-22)."""
from pathlib import Path
from statistics import mean, stdev
import math
from .engines import execute, ngspice_command, parse_raw
from .model import atomic_write, design_digest, digest, file_digest, now
from .rf_network import ngspice_job
from .spice_program import runtime_environment


MODELS = {
    'design.ngspice':'7e222f050318388f37543a64fbd0be55cc15e4b93f57501a09f7c159c4c9e561',
    'sm141064.ngspice':'c08ee93073665b6c1f43a3523bb38d5b561bcee2b7e056a927175f5da8e96ba9',
    'sm141064.spice':'69a7ab877344a6d477fdd11440457f64e7ad88a624504a737a161da463de8bc8',
}
MODES={'Process only':(1,0),'Mismatch only':(0,1),'Process and mismatch':(1,1)}


def validate(technology,mode,seed,trials):
    lock=technology.get('package_lock',{})
    if lock.get('id')!='gf180mcuC':
        raise ValueError('Open a GF180MCU-C project to run its matched-pair reference fixture.')
    if mode not in MODES or type(seed)!=int or type(trials)!=int or not 1<=seed<=2**31-trials or not 1<=trials<=512:
        raise ValueError('Choose a variation mode, a positive 31-bit starting seed and 1–512 trials.')
    root=Path(technology['package_root'])
    for name,expected in MODELS.items():
        rel='libs.tech/ngspice/'+name
        if lock.get('files',{}).get(rel)!=expected or file_digest(root/rel)!=expected:
            raise ValueError('This matched-pair reference requires the recorded GF180 model revision: '+name)
    return root/'libs.tech/ngspice'


def prepare(project,cell,mode,seed,trials,configured=''):
    validate(project['pdk'],mode,seed,trials)
    return ngspice_job(project,cell,dict(type='matched_pair',mode=mode,seed=seed,trials=trials),configured)


def deck(mode,seed):
    process,mismatch=MODES[mode]
    return f'''GF180 matched 10 um / 1 um NMOS differential pair at 27 C
.option seed={seed}
.include design.ngspice
.lib sm141064.ngspice statistical
.param sw_stat_global={process} sw_stat_mismatch={mismatch}
.temp 27
VD1 d1 0 1.65
VD2 d2 0 1.65
V1 g1 0 1.2
VDIFF g2 g1 0
IT s 0 20u
Xa d1 g1 s 0 nfet_03v3 w=10u l=1u
Xb d2 g2 s 0 nfet_03v3 w=10u l=1u
.dc VDIFF -20m 20m .2m
.save i(VD1) i(VD2) v(s)
.end
'''


def observation(names,rows):
    first,second,source=[names.index(n) for n in ('i(vd1)','i(vd2)','v(s)')]
    x=[r[0] for r in rows];y=[r[first]-r[second] for r in rows]
    for i in range(1,len(y)):
        if y[i-1]<=0<=y[i] and y[i]!=y[i-1]:
            offset=x[i-1]-y[i-1]*(x[i]-x[i-1])/(y[i]-y[i-1])
            middle=min(range(len(x)),key=lambda j:abs(x[j]))
            slope=(y[i]-y[i-1])/(x[i]-x[i-1])
            return offset,rows[middle][source],slope,x,y
    raise ValueError('No balanced drain-current crossing in the captured ±20 mV interval.')


def run(job,directory,progress):
    p,s=job['project'],job['settings'];technology=p['pdk']
    root=validate(technology,s['mode'],s['seed'],s['trials'])
    directory=Path(directory).resolve()
    for name,expected in MODELS.items():
        dest=directory/name;atomic_write(dest,(root/name).read_bytes())
        if file_digest(dest)!=expected:raise ValueError('Model changed while capturing '+name)
    values=[];trials=[];slopes=[];grid=None
    for i in range(s['trials']):
        seed=s['seed']+i
        progress(i/s['trials'],f'Matched pair · trial {i+1} of {s["trials"]}')
        stem=f'pair-{seed}';source=directory/(stem+'.cir');raw=directory/(stem+'.raw')
        atomic_write(source,deck(s['mode'],seed))
        log=execute(ngspice_command(p,job['executable'],raw,source),directory,env=runtime_environment(job['executable']))
        atomic_write(directory/(stem+'.log'),log)
        names,rows,_=parse_raw(raw)
        offset,bias,gm,grid,imbalance=observation(names,rows)
        trials.append(dict(seed=seed,offset_V=offset,source_V=bias,imbalance_A=imbalance,
                           deck_sha256=file_digest(source),raw_sha256=file_digest(raw)))
        values.append(offset);slopes.append(gm)
    # First-order pair mismatch from the separate Vth and mobility coefficients
    # in GF180 fets_mm. Effective dimensions are in micrometres.
    sigma=math.hypot(.007148, .007008*10e-6/mean(slopes))/math.sqrt((1-.15)*(10+.10))
    result=dict(schema=1,created=now(),engine='ngspice · GF180 matched pair',engine_hash=file_digest(job['executable']),
                project_id=p['id'],revision=p['revision'],design_hash=design_digest(p),pdk_hash=digest(technology),
                rule_hash=digest(technology['layers']),cell_id=job['cell'],settings=s,warnings=[],log='',
                x=[t['seed'] for t in trials],x_label='Trial seed',plot_unit='V',traces={'Input offset':values},
                matched_pair=dict(trials=trials,mode=s['mode'],bias_sweep_V=grid,models=MODELS,
                                  mean_V=mean(values),sample_sigma_V=stdev(values) if len(values)>1 else None,
                                  reference_mismatch_sigma_V=sigma if s['mode']!='Process only' else 0.0))
    progress(1,'Matched-pair measurements complete')
    return result


def verify(result,job,folder):
    s=job['settings'];record=result['matched_pair']
    if result['settings']!=s or record['models']!=MODELS or len(record['trials'])!=s['trials']:
        raise ValueError('Matched-pair run identity changed.')
    if any(file_digest(folder/name)!=sha for name,sha in MODELS.items()):
        raise ValueError('Matched-pair model inputs changed.')
    for i,row in enumerate(record['trials']):
        stem='pair-'+str(s['seed']+i)
        if (row['seed']!=s['seed']+i or file_digest(folder/(stem+'.raw'))!=row['raw_sha256']
                or file_digest(folder/(stem+'.cir'))!=row['deck_sha256']):
            raise ValueError('Matched-pair trial artifacts changed.')
