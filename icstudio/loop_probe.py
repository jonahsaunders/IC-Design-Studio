"""Single-loop return ratio from voltage and current injection at one terminal."""
import cmath
import math
from .analog_diagnostics import loop_report
from .engines import parse_raw
from .model import NET, clone, design_digest, digest, file_digest, now, scalar
from .rf_network import fixture_text, ngspice_job, run_fixture


def terminals(project, cell):
    parts = next(c['devices'] for c in project['cells'] if c['id'] == cell)
    return [(d['id'], pin, f"{d['name']} / {pin}  ({net})")
            for d in parts if not d.get('native_spice') and not d.get('array')
            for pin,net in d['nets'].items() if net != '0' and NET.fullmatch(net)]


def validate_settings(project,cell,settings):
    if (settings['device'], settings['pin']) not in {(d,p) for d,p,_ in terminals(project,cell)}:
        raise ValueError('Select a connected schematic terminal on a single feedback loop.')
    if not 0 < scalar(settings['start']) < scalar(settings['stop']) or not 2 <= int(settings['points']) <= 1000:
        raise ValueError('Use increasing positive frequencies and 2–1,000 points per decade.')
    scalar(settings.get('minimum_margin',45))
    if scalar(settings['temperature'])<=-273.15:raise ValueError('Use a temperature above absolute zero.')


def prepare(project, cell, settings, configured=''):
    validate_settings(project,cell,settings)
    return ngspice_job(project, cell, {**settings,'type':'loop_probe'}, configured)


def return_ratio(a, b):
    """T = (Y12 + Y21)/(Y11 + Y22). The common determinant cancels."""
    v1,v2,i1,i2 = a
    w1,w2,j1,j2 = b
    determinant=v1*w2-w1*v2
    if abs(determinant)<=1e-12*(abs(v1*w2)+abs(w1*v2)):
        raise ValueError('The two probe responses are singular. Select another feedback branch.')
    numerator = j1*v1-i1*w1 + i2*w2-j2*v2
    denominator = i1*w2-j1*v2 + j2*v1-i2*w1
    scale = abs(i1*w2)+abs(j1*v2)+abs(j2*v1)+abs(i2*w1)
    if abs(denominator) <= 1e-12*scale:
        raise ValueError('The probe is singular at this frequency. Select another branch on the loop.')
    return numerator/denominator


def run(job, directory, progress):
    project,cell,s = job['project'],job['cell'],job['settings']
    validate_settings(project,cell,s)
    circuit = clone(project)
    fixture = next(c for c in circuit['cells'] if c['id']==cell)
    device = next(d for d in fixture['devices'] if d['id']==s['device'])
    net = device['nets'][s['pin']]
    original = fixture_text(project,cell,s,directory)
    if 'icslp_' in original.casefold():
        raise ValueError('The loop probe requires the reserved icslp_ name prefix.')
    device['nets'][s['pin']] = 'icslp_port'
    text = fixture_text(circuit,cell,s,directory)
    if 'icslp_port' not in text.casefold():
        raise ValueError('The selected terminal could not be located in the generated circuit.')
    vectors=[f'v({net.lower()})','v(icslp_port)','i(vicslp_a)','i(vicslp_b)']
    samples=[]; files={}; logs=[]; x=None
    for index,(mode,voltage,current) in enumerate([('base',0,0),('series',1,0),('shunt',0,1)]):
        progress(index/3, 'Loop probe · '+mode)
        deck = (text+f'Vicslp_a icslp_mid {net} DC 0 AC {voltage}\n'
                f'Vicslp_b icslp_mid icslp_port DC 0\nIicslp_in 0 icslp_mid DC 0 AC {current}\n'
                +'.save '+' '.join(vectors)+f'\n.ac dec {int(s["points"])} {scalar(s["start"])} {scalar(s["stop"])}\n.end\n')
        source,raw,log=run_fixture(job,directory,deck,'loop-'+mode)
        names,rows,is_complex=parse_raw(raw)
        names=[name.casefold() for name in names]
        freq=[r[0].real for r in rows]
        if not is_complex or (x is not None and freq!=x):
            raise ValueError('Loop injections need matching complex frequency sweeps.')
        x=freq
        indices=[names.index(n) for n in vectors]
        samples.append([[row[i] for i in indices] for row in rows])
        files.update({source.name:file_digest(source),raw.name:file_digest(raw)});logs.append(log)
    gains=[]
    for base,series,shunt in zip(*samples):
        gains.append(return_ratio([v-z for v,z in zip(series,base)], [v-z for v,z in zip(shunt,base)]))
    magnitude=[abs(v) for v in gains];angles=[math.degrees(cmath.phase(v)) for v in gains]
    diagnostics=loop_report({'settings':{'type':'ac'},'x':x,'traces':{'T':magnitude,'unit':[1]*len(x)},
                             'phase':{'T':angles,'unit':[0]*len(x)}},'T','unit')
    diagnostics['scope']='Two-port return ratio at the selected single-loop terminal.'
    minimum=scalar(s.get('minimum_margin',45))
    measured=min((c['phase_margin_deg'] for c in diagnostics['unity_crossings']),default=None)
    measurement=dict(name='Minimum phase margin',unit='deg',value=measured)
    if measured is None:measurement.update(status='ERROR',error='No measured unity crossing in the frequency interval.')
    else:measurement.update(status='passed' if measured>=minimum else 'failed',margin=measured-minimum)
    return dict(schema=1,created=now(),engine='ngspice · loop probe',engine_hash=file_digest(job['executable']),
                project_id=project['id'],cell_id=cell,revision=project['revision'],design_hash=design_digest(project),
                pdk_hash=digest(project['pdk']),rule_hash=digest(project['pdk']['layers']),settings=s,
                x=x,x_label='Frequency (Hz)',plot_unit='dB',traces={'Loop gain':[20*math.log10(v) for v in magnitude]},
                phase={'Loop gain':angles},diagnostics=diagnostics,measurements={'measurements':[measurement]},
                probe_artifacts=files,log='\n'.join(logs),warnings=[])
