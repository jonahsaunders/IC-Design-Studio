"""Compare immutable jobs and rank only measured one-variable trials."""
import math

from .case_tuning import available, get_target, measured, preview
from .model import digest, scalar


def differences(left, right):
    def fields(row):
        job = row['job']
        project = job['project']
        result = row.get('result') or {}
        out = {'Revision': project['revision'], 'Engine': job['engine'],
               'Engine build': result.get('engine_hash'), 'PDK': project['pdk']['name'],
               'PDK contents': digest(project['pdk'])}
        for group, data in (('Analysis', job['settings']), ('Variable', project.get('parameters', {})),
                            ('Condition', job.get('case', {}).get('labels', {}))):
            for key, value in data.items():
                out[group + ' / ' + key] = value
        for b in project.get('testbenches', []):
            if b['id'] == job['settings'].get('testbench'):
                for name, value in b.items():
                    out['Fixture / ' + name] = value
        for cell in project['cells']:
            for d in cell['devices']:
                for key in ('kind', 'model', 'model_ref', 'value', 'params', 'source', 'parameters',
                            'model_params', 'nets', 'native_spice', 'cell'):
                    if key in d:
                        out[' / '.join((cell['name'], d['name'], key))] = d[key]
        return out
    a, b = fields(left), fields(right)
    return [(k, a.get(k), b.get(k)) for k in sorted(a.keys() | b.keys()) if a.get(k) != b.get(k)]


def probes(baseline, prepare, selected):
    """Bound exploratory work. Never enqueue it without explicit user action."""
    if not 1 <= len(selected) <= 8:
        raise ValueError('Select one to eight parameters for sensitivity analysis.')
    valid = {(cid, key) for cid, key, _ in available(baseline['job'])}
    jobs, skipped = [], []
    for cid, key in selected:
        if (cid, key) not in valid:
            raise ValueError('Parameter is absent from the saved fixture.')
        value = get_target(baseline['job']['project'], cid, key)
        if not value:
            skipped.append(key + ' is zero. Enter an absolute trial value.')
            continue
        for factor in (0.95, 1.05):
            try:
                job = preview(baseline, cid, key, value * factor, prepare)
            except (ValueError, ArithmeticError) as exc:
                skipped.append(key + ' · ' + str(exc))
                continue
            job['tuning']['screen'] = True
            jobs.append(job)
    return jobs, skipped


def margin(measure, definition):
    value = measure.get('value')
    if not isinstance(value, (int, float)) or not math.isfinite(value):
        return None
    actual = measure.get('margin')
    if isinstance(actual, (int, float)) and math.isfinite(actual):
        return actual
    bounds = []
    for key, sign in [('min', 1), ('max', -1)]:
        limit = definition.get(key, measure.get(key))
        if limit not in ('', None):
            bounds.append(sign * (value - scalar(limit)))
    return min(bounds) if bounds else None


def ranked(baseline, definition, trials):
    before = margin(measured(baseline, definition), definition)
    rows = []
    for row in trials:
        edit = row['job'].get('tuning', {})
        if edit.get('baseline') != baseline['id']:
            continue
        result = measured(row, definition) if row['state'] == 'Complete' else {}
        after = margin(result, definition)
        change = None if before is None or after is None else after - before
        rows.append(dict(run=row, change=change, value=result.get('value'),
                         status=result.get('status', row['state']), edit=edit))
    return sorted(rows, key=lambda item: (item['change'] is None, -(item['change'] or 0)))
