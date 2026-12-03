"""Expand independent or paired axes while preserving legacy single-axis plans."""
from itertools import product
from math import prod
from .model import scalar


def axes(plan):
    sweep = plan.get('sweep') or {}
    return sweep.get('axes', [sweep] if sweep else [])


def count(plan):
    sizes = [len(axis['values']) for axis in axes(plan)]
    if not sizes:
        return 1
    return sizes[0] if plan['sweep'].get('mode') == 'paired' else prod(sizes)


def validate(project, sweep, limit):
    if not isinstance(sweep, dict):
        raise ValueError('A sweep needs named design variables.')
    multi = 'axes' in sweep
    mode = sweep.get('mode', 'independent')
    rows = sweep.get('axes', [sweep])
    if mode not in ('paired', 'independent') or not isinstance(rows, list) or not rows:
        raise ValueError('Choose independent or paired sweeps and enter at least one axis.')
    if multi and ('variable' in sweep or 'values' in sweep):
        raise ValueError('Use one sweep representation per plan.')
    names = set()
    columns = []
    for axis in rows:
        name = axis.get('variable') if isinstance(axis, dict) else None
        if not isinstance(name,str) or name not in project.get('parameters', {}) or name in names:
            raise ValueError('Choose a different existing design variable for each sweep axis.')
        names.add(name)
        values = axis.get('values')
        if not isinstance(values, list) or not 1 <= len(values) <= limit:
            raise ValueError('Enter a bounded list of sweep values.')
        column = tuple(map(scalar, values))
        if mode == 'independent' and len(set(column)) != len(column):
            raise ValueError('Independent sweep values must be distinct.')
        columns.append(column)
    if mode == 'paired':
        if len({len(c) for c in columns}) != 1:
            raise ValueError('Each paired variable needs the same number of values.')
        if len(set(zip(*columns))) != len(columns[0]):
            raise ValueError('Each paired operating point must be distinct.')


def points(plan):
    sweep = plan.get('sweep') or {}
    if 'axes' not in sweep:
        yield from sweep.get('values') or [None]
        return
    rows = axes(plan)
    combine = zip if sweep.get('mode') == 'paired' else product
    for values in combine(*(axis['values'] for axis in rows)):
        yield dict(zip((axis['variable'] for axis in rows), values))


def bindings(plan, point):
    if point is None:
        return {}
    return point if isinstance(point, dict) else {plan['sweep']['variable']: point}


def labels(plan, point):
    values = {name: scalar(value) for name, value in bindings(plan, point).items()}
    if len(values) == 1:
        name, value = next(iter(values.items()))
        return {'sweep': name, 'sweep_value': value}
    return {'sweep_coordinates': values} if values else {}


def coordinates(labels):
    if 'sweep' in labels:
        return {labels['sweep']: labels['sweep_value']}
    return labels.get('sweep_coordinates', {})
