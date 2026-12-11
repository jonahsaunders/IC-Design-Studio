"""Recheck archived full-PVT two-stage results without executing the design."""
import itertools
import json
import math
from pathlib import Path

from .analog_debug import comparison_rows
from .model import clone, design_digest, digest, file_digest

CONDITIONS = set(itertools.product(('nominal', 'ss', 'ff'), (0, 27, 85), (1.62, 1.8, 1.98)))
BENCHES = {'opamp_op', 'opamp_ac', 'opamp_noise', 'opamp_startup'}
PHASES = ('initial', 'after-eco')
STAGES = {'drc', 'lvs', 'capacitance_extraction', 'integrity'}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def matrix(cases):
    """Require each exact bench/condition pair once, including its original index."""
    seen, indices = set(), set()
    for row in cases:
        point = row['condition']
        seen.add((row['testbench'], (point['corner'], point['temperature'], point['voltage'])))
        indices.add(row['index'])
    expected = set(itertools.product(BENCHES, CONDITIONS))
    require(seen == expected and len(cases) == len(expected) and indices == set(range(1, len(expected)+1)),
            'Expected 108 distinct operating points across the four testbenches.')


def review(directory, active_hash=None):
    """Reject missing or mixed phase, design, tool, deck and measurement evidence."""
    root = Path(directory).resolve()
    def read(folder, name, expected=None):
        path = (folder / name).resolve()
        require(path.is_relative_to(folder) and path.is_file(), 'Missing or invalid artifact ' + str(name))
        payload = path.read_bytes()
        if expected is not None:
            import hashlib
            require(hashlib.sha256(payload).hexdigest() == expected, 'Modified artifact ' + str(path.relative_to(root)))
        return json.loads(payload)

    summary = read(root, 'summary.json')
    report = read(root, 'report.json', summary['full_report_sha256'])
    require(report['status'] == summary['status'] == 'passed', report.get('error') or 'Incomplete qualification.')
    require(report['extraction'] == 'rc' and report['implementation_integrity'] == dict(status='passed', changed=[]),
            'Expected an unchanged RC qualification implementation.')
    require(report['process_lock']['id'] == 'sky130A', 'Not the SKY130A reference.')
    require(report['eco']['device_ids_preserved'] and report['eco']['requirements_preserved'],
            'The edit did not preserve device identity and requirements.')
    require([phase['name'] for phase in report['phases']] == list(PHASES) and
            [phase['name'] for phase in summary['phases']] == list(PHASES), 'Missing before/after ECO evidence.')
    result = dict(status='reviewed', acceptance='not_run', process=report['process_lock'],
                  active_phase=None, phases=[], scope=report['scope'])
    for phase, compact in zip(report['phases'], summary['phases']):
        name = phase['name']
        base = (root / name).resolve()
        require(base.is_relative_to(root) and phase['status'] == 'passed', 'Unverified phase ' + name)
        design = read(base, 'design.icproj')
        require(digest(design) == phase['design_hash'] and
                digest(design['testbenches']) == report['requirements_sha256'], 'Wrong phase design or requirements.')
        if active_hash == phase['design_hash']:
            result['active_phase'] = name
        lock = design['pdk']['package_lock']
        require({key:lock[key] for key in ('id', 'revision')} == report['process_lock'], 'Process lock mismatch.')
        physical = read(base, 'physical/report.json', compact['physical']['sha256'])
        require(physical['status'] == 'passed' and physical['design_hash'] == design_digest(design)
                and physical['physical_extraction']['mode'] == 'rc', 'Physical results belong to a different design.')
        stages = {s['name']:s['status'] for s in physical['stages']}
        require(all(stages.get(k) == 'passed' for k in STAGES), 'DRC, LVS, RC extraction or integrity failed.')
        hashes = physical['provenance']['files']
        require({'layout.gds', 'schematic.spice', 'parasitics/extracted.spice'} <= hashes.keys(),
                'Missing layout, schematic or extracted circuit.')
        for path, expected in hashes.items():
            artifact = (base / 'physical' / path).resolve()
            require(artifact.is_relative_to(base) and artifact.is_file() and file_digest(artifact) == expected,
                    'Physical file changed in ' + name + ' · ' + path)
        matrix(phase['cases'])
        benches = {t['name']:t for t in design['testbenches']}
        require(set(benches) == BENCHES, 'Unexpected reference testbench set.')
        ranges = {}
        for row in phase['cases']:
            require(row['status'] == 'passed', 'Failed PVT point ' + str(row['index']))
            bench = benches[row['testbench']]
            # Reconstruct the exact design used by qualify_two_stage_opamp,
            # including its per-case voltage override in the bench schematic.
            case = clone(design)
            point = row['condition']
            saved = next(t for t in case['testbenches'] if t['id'] == bench['id'])
            saved['analysis'].update(corner=point['corner'], temperature=point['temperature'])
            fixture = next(c for c in case['cells'] if c['id'] == bench['bench_cell'])
            supply = next(d for d in fixture['devices'] if d['name'] == 'VDD')
            supply['value'] = str(point['voltage'])
            fingerprint = design_digest(case)
            signals = []
            for side, stage in [('schematic', 'schematic_simulation'), ('post-layout', 'post_layout_simulation')]:
                entry = row['waveforms'][side]
                relative = Path('cases') / f"{row['index']:04d}" / side / 'result.json'
                require(Path(entry['path']) == Path(name) / relative and entry['sha256'], 'Mismatched waveform path.')
                wave = read(base, relative, entry['sha256'])
                require(wave['design_hash'] == fingerprint, 'Wrong design or supply voltage at ' + str(point))
                require(wave['settings']['corner'] == row['condition']['corner'] and
                        wave['settings']['temperature'] == row['condition']['temperature'],
                        'Temperature or model corner does not match the captured waveform.')
                require(wave['testbench_id'] == bench['id'] and wave['measurements']['status'] == 'passed' and
                        all(s['status'] == 'PASS' for s in wave.get('specifications', [])), 'Invalid waveform measurements.')
                signals.append(dict(name=stage, evidence=dict(measurements=wave['measurements']['measurements'],
                                                              specifications=wave.get('specifications', []))))
            metrics = comparison_rows(dict(stages=signals))
            require(metrics and metrics == row['requirements'], 'Saved comparison differs from measured data.')
            for metric in metrics:
                require(all(math.isfinite(metric[k]) for k in ('before','after','delta')), 'Missing measured value.')
                k = (row['testbench'], metric['kind'], metric['name'], metric['unit'])
                if k not in ranges or abs(metric['delta']) > abs(ranges[k]['delta']):
                    ranges[k] = dict(metric, testbench=row['testbench'], condition=row['condition'])
        result['phases'].append(dict(name=name, cases=len(phase['cases']), largest_changes=list(ranges.values())))
    return result


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args(argv)
    try:
        print(json.dumps(review(args.directory), indent=2, allow_nan=False))
    except (OSError, ValueError, TypeError, KeyError, StopIteration) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
