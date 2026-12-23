"""Numerical and persistence checks shared by source and packaged desktops."""
from pathlib import Path
from tempfile import TemporaryDirectory
from .model import clone, digest, load_project, save_project
from .simulation import run


def exercise(project):
    original = digest(project)
    trial = clone(project)
    cell = next(c for c in trial['cells'] if c['id'] == trial['top'])
    resistor = next(d for d in cell['devices'] if d['name'] == 'R1')
    if resistor['value'] != '10k':
        raise ValueError('Unexpected starting value for R1')
    resistor['value'] = '20k'
    with TemporaryDirectory(prefix='Studio Complete ') as folder:
        path = Path(folder) / 'Slower edge.icproj'
        save_project(trial, path)
        restored = load_project(path)
    if digest(restored) != digest(trial) or digest(project) != original:
        raise ValueError('Reopened project or original example changed')

    def voltage(design):
        results = run(design, design['top'], design['analysis'])
        index = min(range(len(results['x'])), key=lambda i: abs(results['x'][i] - 12e-6))
        if abs(results['x'][index] - 12e-6) > 1e-9:
            raise ValueError('No sample ten microseconds after the first input edge')
        return results['traces']['vout'][index]

    first, second = voltage(project), voltage(restored)
    if not (1.10 < first < 1.18 and .67 < second < .75):
        raise ValueError(f'Unexpected RC response at 12 us: {first}, {second}')
    return dict(seconds=12e-6, baseline_volts=first, reopened_volts=second,
                original_sha256=original, edited_sha256=digest(restored))
