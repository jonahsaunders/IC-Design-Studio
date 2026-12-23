"""Measured checkpoints for the UART and the two analog design sequences."""
import json
import math
from pathlib import Path

from .model import clone, design_digest, file_digest, uid

ADC_COUNT = 16
ADC_BIN = 3
ADC_STRIDE = 8
ADC_PERIODS = {'nominal': 1e-6, 'fast': 2e-9}
PVT_CASES = (
    ('nominal', 27, 1.8),
    ('ss', 85, 1.62),
    ('ff', 85, 1.8),
)


def _digital_capture(project, rows, stage, *, extracted=False, upstream=None):
    from .digital_design import config
    from .digital_identity import current
    from .student_hub import captured

    for row in reversed(rows):
        if row.get('state') != 'Complete':
            continue
        if row['job']['project']['id'] != project['id']:
            continue
        result = row.get('result', {}).get('digital_result', {})
        if result.get('stage') != stage:
            continue
        job, stored, evidence = captured(row)
        data = stored['digital_result']
        if job['cell'] != project['top'] or not current(
                data, config(project), job['settings']['simulator']):
            continue
        previous = job['settings'].get('upstream', {})
        if upstream and Path(previous.get('root', '')).resolve() != Path(upstream).resolve():
            continue
        if stage == 'timing':
            corners = data.get('timing', {}).get('corners', [])
            if not corners or any((c.get('parasitics') == 'extracted SPEF') != extracted
                                  for c in corners):
                continue
        return data, evidence
    qualifier = 'extracted ' if extracted else ''
    raise ValueError(f'Capture a current {qualifier}{stage} result in Digital design.')


def _timing_evidence(data, *, closing=False):
    report = data['timing']
    if report['unconstrained'] or report['incomplete_reasons'] or not report['corners']:
        raise ValueError('Resolve the reported constraint or timing diagnostics.')
    if closing and report['status'] != 'PASS':
        raise ValueError('Close extracted setup, hold and electrical checks before submitting.')
    readout = {}
    for kind in ('setup', 'hold'):
        paths = [p for p in report['paths'] if p['check'] == kind]
        if not paths:
            raise ValueError('Capture both setup and hold paths before checking.')
        worst = min(paths, key=lambda path: path['slack_ns'])
        readout[kind] = {key: worst[key] for key in
                         ('startpoint', 'endpoint', 'slack_ns', 'scenario')}
    return readout


def _source_words(config):
    lines = [line.partition('#')[0].split() for source in config['files']
             if source['role'] == 'constraint' for line in source['text'].splitlines()]
    return [line for line in lines if line]


def check_uart(project, rows, stage):
    from .digital_design import config
    from .digital_examples import uart_project
    from .digital_identity import fingerprints

    current = config(project)
    reference = config(uart_project())
    if not current or fingerprints(current)['simulation'] != fingerprints(reference)['simulation']:
        raise ValueError('Restore the original UART RTL, simulation inputs and testbench.')
    if current.get('platform', {}).get('name') != 'sky130hd':
        raise ValueError('Choose the SKY130 HD platform in Digital design.')

    if stage == 'map':
        simulation, sim_evidence = _digital_capture(project, rows, 'simulate')
        log = Path(sim_evidence['run']) / simulation['artifacts']['log']['path']
        if 'UART checks passed: reset, start/data/stop bits and idle' not in log.read_text(encoding='utf-8'):
            raise ValueError('Run the original UART behavioral testbench through its final assertion.')
        mapped, mapped_evidence = _digital_capture(project, rows, 'mapped')
        proof, proof_evidence = _digital_capture(
            project, rows, 'equivalence', upstream=mapped_evidence['run'])
        if not mapped.get('mapped') or mapped['statistics']['cells'] <= 0 or proof.get('verdict') != 'PASS':
            raise ValueError('Complete technology mapping and prove equivalence on that mapped netlist.')
        return dict(sequence_summary=f"{mapped['statistics']['cells']} SKY130 HD cells; UART equivalence passed.",
                    captures=[sim_evidence, mapped_evidence, proof_evidence])

    if _source_words(current) != _source_words(reference) or current.get('constraints'):
        raise ValueError('Restore the original 10 ns clock and 1 ns I/O budgets in the raw SDC.')
    data, baseline = _digital_capture(project, rows, 'timing')
    before = _timing_evidence(data)
    if stage == 'timing':
        return dict(sequence_summary=f"Pre-layout slack: setup {before['setup']['slack_ns']:.3g} ns, "
                    f"hold {before['hold']['slack_ns']:.3g} ns.", timing=before, captures=[baseline])

    finished, finish = _digital_capture(project, rows, 'finish')
    artifacts = finished['artifacts']
    if 'gds' not in artifacts or 'spef' not in artifacts:
        raise ValueError('Finish must capture both GDS and routed SPEF.')
    data, routed = _digital_capture(project, rows, 'timing', extracted=True, upstream=finish['run'])
    after = _timing_evidence(data, closing=True)
    proof, proof_evidence = _digital_capture(project, rows, 'equivalence', upstream=finish['run'])
    if proof.get('verdict') != 'PASS':
        raise ValueError('Prove equivalence on the physical netlist from Finish.')
    return dict(sequence_summary=f"Extracted slack: setup {after['setup']['slack_ns']:.3g} ns, "
                f"hold {after['hold']['slack_ns']:.3g} ns; physical equivalence passed.",
                timing=dict(before=before, after=after), captures=[baseline, finish, routed, proof_evidence])


def adc_case(project, name):
    p = clone(project)
    period = ADC_PERIODS[name]
    interval = period * ADC_STRIDE
    frequency = ADC_BIN / (ADC_COUNT * interval)
    rise = period / 40
    devices = {d['name']: d for d in p['cells'][0]['devices']}
    # Track for one clock at the end of each conversion interval. Leave the
    # voltage on Chold for the binary-search quantizer to read in the hold phase.
    waveform = {
        'Vin': f'SIN(0.9 0.76 {frequency:.12g} 0 0 10.89)',
        'Vtrack': (f'PULSE(0 1.8 {interval-period:.12g} {rise:.12g} {rise:.12g} '
                   f'{period-2*rise:.12g} {interval:.12g})'),
    }
    for label, value in waveform.items():
        devices[label]['native_spice']['parameters']['waveform'] = value
    p['analysis'].update(type='tran', step=period/32,
                         stop=(ADC_COUNT*ADC_STRIDE + 1)*period)
    return p


def adc_project():
    from .model import device, validate
    from .sar_example import primitive, sar_project

    p = sar_project()
    cell = p['cells'][0]
    cell['name'] = 'sar_sample_and_hold'
    cell['devices'] = [d for d in cell['devices'] if d['name'] in ('Ssample', 'Chold')]
    for name, net, x, y in (('Vin', 'vin', 30, 100), ('Vtrack', 'track', 100, 280)):
        source = primitive(name, {'p': net, 'n': '0'}, '', x, y, parameters={'waveform': 'DC 0'})
        source['native_spice']['tokens'][-1] = dict(kind='parameter', value='waveform')
        # The primitive uses a literal separator before the waveform token.
        source['native_spice']['tokens'].insert(-1, dict(kind='literal', value=' '))
        cell['devices'].append(source)
    cell['devices'].append(device('R', 'Rleak', 520, 100, value='10G', nets={'p':'held', 'n':'0'}))
    p['cells'] = [cell]
    p.pop('mixed_signal')
    p.pop('digital_cell')
    p['name'] = 'Student lab · SAR dynamic performance'
    return validate(adc_case(p, 'nominal'))


def adc_record(result, name):
    from .student_hub import at

    period = ADC_PERIODS[name]
    cycle_ends = [i*ADC_STRIDE*period for i in range(1, ADC_COUNT+1)]
    values = [at(result, 'held', (i*ADC_STRIDE + .125)*period)
              for i in range(1, ADC_COUNT+1)]
    codes = []
    for held in values:
        code = 0
        for bit in (8, 4, 2, 1):
            trial = code | bit
            if held >= 1.8*trial/16:
                code = trial
        codes.append(code)
    reading = dict(**spectrum(codes), held_volts=values)
    if 'vin' in result.get('traces', {}):
        # The switch opens at the middle of the falling track edge.
        aperture = [at(result, 'vin', end-period/80) for end in cycle_ends]
        reading['acquisition_rms_mv'] = 1000*math.sqrt(
            sum((held-signal)**2 for held,signal in zip(values,aperture,strict=True))/ADC_COUNT)
    return reading


def spectrum(codes):
    if len(codes) != ADC_COUNT or any(type(v) is not int or not 0 <= v <= 15 for v in codes):
        raise ValueError('Collect sixteen in-range SAR codes.')
    centered = [v - sum(codes)/ADC_COUNT for v in codes]
    power = []
    for k in range(1, ADC_COUNT//2 + 1):
        components = [sum(v * fn(math.tau*k*n/ADC_COUNT) for n, v in enumerate(centered))
                      for fn in (math.cos, math.sin)]
        factor = 1 if k == ADC_COUNT//2 else 2
        power.append(factor * sum(v*v for v in components) / ADC_COUNT**2)
    signal = power[ADC_BIN - 1]
    residual = sum(v for k, v in enumerate(power, 1) if k != ADC_BIN)
    if signal <= 1e-12 or residual <= 1e-12:
        raise ValueError('The code record has no measurable fundamental or residual.')
    sndr = 10*math.log10(signal / residual)
    return dict(codes=codes, bin_power=power, sndr_db=sndr, enob=(sndr-1.76)/6.02)


def _pvt_variant(project, name):
    from .student_analog import _get_bench, _cell, _named

    p = clone(project)
    bench = _get_bench(p, 'opamp_ac')
    core = _cell(p, bench['dut_cell'])
    if name == 'reduced':
        for label in ('CC1', 'CC2'):
            _named(core, label)['model_params'].update(w='17', l='17')
    return p


def pvt_project(technology=None):
    from .student_analog import _cell, _get_bench, _named, project
    from .model import validate

    p = _pvt_variant(project('opamp', technology), 'reduced')
    fixture = _cell(p, _get_bench(p, 'opamp_ac')['bench_cell'])
    _named(fixture, 'CL')['value'] = '1p'
    p['name'] = 'Student lab · Amplifier PVT'
    return validate(p)


def prepare_experiment(project, experiment, tools):
    base = design_digest(project)
    from .run_environment import stamp
    from .spice_program import find_ngspice
    from .test_plans import prepare

    exe = find_ngspice(tools.get('ngspice', ''))
    if not exe or not Path(exe).is_file():
        raise ValueError('Select native ngspice in Engine setup.')
    path = str(Path(exe).resolve())

    def prepare_job(settings, engine, p, cell):
        settings['executable'] = path
        job = dict(project=p, engine=engine, settings=settings, cell=cell, executable=path)
        job['environment'] = stamp(job)
        return job

    if experiment == 'adc':
        jobs = []
        for name in ADC_PERIODS:
            p = adc_case(project, name)
            job = prepare_job(clone(p['analysis']), 'ngspice', p, p['top'])
            job['student_sequence'] = dict(experiment=experiment, base=base, variant=name)
            jobs.append(job)
        return jobs

    from .student_analog import _fixture
    _fixture(project, 'opamp')
    jobs = []
    for variant in ('reduced', 'design'):
        p = _pvt_variant(project, variant)
        entry = next(e for plan in p['test_plans'] for e in plan['entries'] if e['name']=='opamp_ac')
        for corner, temp, voltage in PVT_CASES:
            plan = dict(id=uid(), name='Student amplifier phase margin', variables={}, entries=[entry],
                        corners=[corner], voltages=[voltage], temperatures=[temp], compare_layout=False)
            job, = prepare(p, plan, prepare_job)
            job['student_sequence'] = dict(experiment=experiment, base=base, variant=variant)
            jobs.append(job)
    return jobs


def _captures(project, rows, experiment):
    from .job_store import read_result
    from .student_hub import captured

    base = design_digest(project)
    out = []
    for row in rows:
        tag = row['job'].get('student_sequence', {})
        if (row.get('state') == 'Complete' and row['job']['project']['id'] == project['id']
                and tag.get('experiment') == experiment and tag.get('base') == base):
            if experiment == 'adc':
                job, result, evidence = captured(row)
            else:
                root = Path(row['path'])
                inputs, outputs = root/'input.json', root/'result.json'
                job = json.loads(inputs.read_text(encoding='utf-8'))
                result = read_result(outputs, project['id'])
                from .student_analog import _get_bench
                bench = _get_bench(job['project'], 'opamp_ac')
                if (job['settings'].get('testbench') != bench['id']
                        or result.get('testbench_id') != bench['id']
                        or result.get('settings') != bench['analysis']):
                    raise ValueError('Use the captured loop-gain testbench for this PVT check.')
                evidence = dict(run=str(root), input_sha256=file_digest(inputs),
                                result_sha256=file_digest(outputs))
            if job.get('student_sequence') != tag:
                raise ValueError('The captured experiment does not match this checkpoint.')
            out.append((job, result, evidence))
    return out


def check_experiment(project, rows, experiment, *, require_improvement=True):
    runs = _captures(project, rows, experiment)
    if experiment == 'adc':
        readings = {}
        for job, result, evidence in runs:
            name = job['student_sequence']['variant']
            if design_digest(job['project']) != design_digest(adc_case(project, name)):
                raise ValueError('The SAR capture does not match the declared stimulus and clock.')
            readings[name] = dict(**adc_record(result, name), **evidence)
        if readings.keys() != ADC_PERIODS.keys():
            raise ValueError('Complete both SAR clock cases for the current project.')
        nominal, fast = readings['nominal'], readings['fast']
        return dict(sequence_summary=f"Measured SNDR {nominal['sndr_db']:.2f} dB → {fast['sndr_db']:.2f} dB; "
                    f"ENOB {nominal['enob']:.2f} → {fast['enob']:.2f} bits.",
                    sequence_measurements=readings)

    readings = {}
    for job, result, evidence in runs:
        if not job.get('case') or job['settings']['type'] != 'testbench':
            raise ValueError('Use the declared amplifier PVT testbench.')
        conditions = job['case']['labels']
        variant = job['student_sequence']['variant']
        key = (variant, conditions['corner'], conditions['temperature'], conditions['voltage'])
        figures = {m['name']: m['value'] for m in result.get('measurements', {}).get('measurements', [])}
        phase, unity = (figures.get(k) for k in ('phase_margin', 'unity_frequency'))
        if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in (phase, unity)) or unity <= 0:
            raise ValueError(f'Missing phase margin or a falling unity crossing for {key}.')
        readings[key] = dict(variant=variant, **conditions, phase_margin_deg=phase,
                             unity_frequency_hz=unity, meets_phase_target=phase>=45, **evidence)
    expected = {(variant, *case) for variant in ('reduced', 'design') for case in PVT_CASES}
    if set(readings) != expected:
        raise ValueError('Complete every declared amplifier case for the current project.')
    worst = min((r for r in readings.values() if r['variant'] == 'reduced'),
                key=lambda r: r['phase_margin_deg'])
    condition = tuple(worst[k] for k in ('corner', 'temperature', 'voltage'))
    fixed = readings[('design', *condition)]
    if require_improvement and fixed['phase_margin_deg'] <= worst['phase_margin_deg'] + .1:
        raise ValueError('Revise compensation to improve phase margin at the weakest baseline case.')
    return dict(sequence_summary=f"Lowest reduced-compensation margin at {condition[0]}, "
                f"{condition[1]:g} °C, {condition[2]:g} V: {worst['phase_margin_deg']:.1f}° → "
                f"{fixed['phase_margin_deg']:.1f}° in the edited design.",
                sequence_measurements=list(readings.values()))
