"""A bounded nominal screen of a matched input pair and four external IREFs."""
from itertools import product
from math import isclose, isfinite

from . import engineering_design as design
from .model import clone, design_digest, digest, scalar, uid, validate

# Minimize power, maximize bandwidth. Limits from the saved benches are hard constraints.
OBJECTIVES = ('static_power', 'unity_frequency')
BENCHES = {'opamp_op', 'opamp_ac', 'opamp_noise', 'opamp_startup'}
MAX_TRIALS = 12


def inputs(project, cid):
    cells = {c['id']: c for c in project['cells']}
    cell = cells[cid]
    pair = [d for d in cell['devices'] if d['name'] in ('M1', 'M2')]
    if (not cell.get('opamp_reference') or {d['name'] for d in pair} != {'M1', 'M2'}
            or len(pair) != 2 or any(d['kind'] != 'NMOS' for d in pair)):
        raise ValueError('Open the two-stage SKY130A reference with its matched input pair.')
    tests = [b for b in project.get('testbenches', []) if b['dut_cell'] == cid]
    if len(tests) != 4 or {t['name'] for t in tests} != BENCHES or len({t['bench_cell'] for t in tests}) != 4:
        raise ValueError('Use the four distinct operating point, AC, noise and startup benches.')
    refs = []
    for test in tests:
        devices = cells[test['bench_cell']]['devices']
        sources = [d for d in devices if d['name'] == 'IREF']
        instances = [d for d in devices if d['id'] == test['dut_instance'] and d.get('cell') == cid]
        if (len(sources) != 1 or sources[0]['kind'] != 'I' or len(instances) != 1
                or sources[0].get('source', {}).get('type') != 'dc'
                or sources[0]['nets'].get('n') != instances[0]['nets'].get('IBIAS')
                or sources[0]['nets'].get('p') != instances[0]['nets'].get('VDD')):
            raise ValueError('Restore the DC IREF from VDD to IBIAS in ' + test['name'])
        refs.append(sources[0])
    length, bias = pair[0]['params']['l'], refs[0]['value']
    if not isclose(scalar(length), scalar(pair[1]['params']['l'])) or any(
            not isclose(scalar(bias), scalar(r['value'])) for r in refs):
        raise ValueError('Match both starting lengths and the four starting IREF values first.')
    return length, bias, refs


def axis(text):
    values = []
    for token in text.replace(',', ' ').split():
        number = scalar(token)
        if not isfinite(number) or number <= 0:
            raise ValueError('Use positive channel lengths and currents.')
        if not any(isclose(number, scalar(x)) for x in values):
            values.append(token)
        if len(values) > MAX_TRIALS:
            raise ValueError('Reduce the number of trial values.')
    if not values:
        raise ValueError('Enter at least one length and one reference current.')
    return values


def coordinates(project, cid, lengths, currents):
    length, bias, _ = inputs(project, cid)
    points = [(length, bias)]
    for l, b in product(axis(lengths), axis(currents)):
        if not (isclose(scalar(l), scalar(length)) and isclose(scalar(b), scalar(bias))):
            points.append((l, b))
    if not 1 < len(points) <= MAX_TRIALS + 1:
        raise ValueError('Choose 1 to 12 different trial pairs in addition to the baseline.')
    return points


def variants(project, cid, points, locked=(), cancelled=lambda: False):
    """Regenerate geometry once per length. Never edit the source or relax requirements."""
    start, old_bias, _ = inputs(project, cid)
    cached = {scalar(start): project}
    output = []
    for length, bias in points:
        if cancelled():
            raise ValueError('Screen cancelled before queueing.')
        key = scalar(length)
        if key not in cached:
            cached[key] = design.pair_trial(project, cid, length, locked)
        trial = clone(cached[key])
        if not isclose(scalar(bias), scalar(old_bias)):
            for source in inputs(trial, cid)[2]:
                source['value'] = bias
            ref = next(c for c in trial['cells'] if c['id'] == cid)['opamp_reference']
            ref.update(bias_A=scalar(bias), startup_scope=(
                f'VDD ramp with ideal external reference current {bias} A. Bias generator excluded.'))
        validate(trial)
        if trial['testbenches'] != project['testbenches'] or trial['test_plans'] != project['test_plans']:
            raise ValueError('A trial changed measurement definitions.')
        output.append(dict(length=length, bias=bias, project=trial, signature=design_digest(trial)))
    return output


def jobs(trials, cid, plan, prepare):
    # A separate plan ID prevents a nominal search from displacing a saved PVT group.
    work, names = [], []
    for index, trial in enumerate(trials):
        cfg = dict(plan, id=uid(), name='Nominal screen · ' + plan['name'])
        batch = design.nominal(trial['project'], cid, cfg, prepare)
        if len(batch) != 4 or any(j.get('preparation_error') for j in batch):
            raise ValueError('Could not prepare the four nominal jobs for every trial.')
        title = 'Baseline' if index == 0 else f"L {trial['length']} · IREF {trial['bias']}"
        for job in batch:
            length, bias, _ = inputs(job['project'], cid)
            if (not isclose(scalar(length), scalar(trial['length']))
                    or not isclose(scalar(bias), scalar(trial['bias']))):
                raise ValueError('A plan or process override masks the selected trial.')
            names.append(title + ' · ' + job['case']['test_name'])
            work.append(job)
    return work, names


def measured(trial, rows):
    if len(rows) != 4 or len({r['id'] for r in rows}) != 4:
        raise ValueError('Four different recorded runs are required.')
    if design_digest(trial['project']) != trial['signature']:
        raise ValueError('Trial changed after preparation.')
    groups, entries, benches = set(), set(), set()
    expected = {b['id'] for b in trial['project']['testbenches'] if b['name'] in BENCHES}
    for row in rows:
        job = row.get('job') or {}
        case = job.get('case') or {}
        result = row.get('result') or {}
        if (row['state'] != 'Complete' or case.get('base_design_hash') != trial['signature']
                or result.get('project_id') != trial['project']['id']
                or result.get('design_hash') != design_digest(job['project'])
                or result.get('case') != case or not case.get('group') or not case.get('entry_id')):
            raise ValueError('Missing, failed or changed nominal input or result.')
        groups.add(case['group'])
        entries.add(case['entry_id'])
        benches.add(job['settings'].get('testbench'))
    if len(groups) != 1 or len(entries) != 4 or len(benches) != 4 or not benches.issubset(expected):
        raise ValueError('Expected all four benches from one run group.')


def score(cases):
    metrics = []
    for spec, value in cases:
        number = value.get('value')
        if (value.get('status') not in ('PASS', 'FAIL') or type(number) not in (float, int)
                or not isfinite(number)):
            raise ValueError('Incomplete nominal measurements.')
        metrics.append(dict(name=spec['name'], unit=spec['unit'], value=number, state=value['status'],
                            run=value['run_id'], delta=value['delta'], regressed=value['regressed']))
    targets = {}
    for name in OBJECTIVES:
        found = [m for m in metrics if m['name'] == name]
        if len(found) != 1 or found[0]['value'] <= 0:
            raise ValueError('Require a single positive measurement for ' + name)
        targets[name] = found[0]['value']
    return dict(metrics=metrics, failures=[m['name'] for m in metrics if m['state'] == 'FAIL'],
                power=targets['static_power'], frequency=targets['unity_frequency'])


def rank(data):
    """Compare feasible candidates with the baseline and each other. Incomplete trials stay visible."""
    feasible = [r for r in data if not r.get('error') and not r['failures']]
    for r in data:
        r['pareto'] = False
    for r in feasible:
        r['pareto'] = not any(other['power'] <= r['power'] and other['frequency'] >= r['frequency']
                              and (other['power'] < r['power'] or other['frequency'] > r['frequency'])
                              for other in feasible)
    return [r['index'] for r in feasible if r['pareto']]


def evaluate(trials, rows):
    if not trials or len(rows) != 4 * len(trials):
        raise ValueError('The nominal screen is incomplete.')
    measured(trials[0], rows[:4])
    data = []
    for i, trial in enumerate(trials):
        batch = rows[4*i:4*i+4]
        item = dict(index=i, length=trial['length'], bias=trial['bias'], design=trial['signature'],
                    runs=[r['id'] for r in batch])
        try:
            measured(trial, batch)
            item.update(score(design.compare_pair(rows[:4] + batch)))
            item['result_hashes'] = [digest(r['result']) for r in batch]
        except (ValueError, KeyError, TypeError) as exc:
            if not i:
                raise ValueError('Inspect the incomplete baseline. ' + str(exc)) from exc
            item['error'] = str(exc)
        data.append(item)
    rank(data)
    return data


def recommendation(data, goal):
    eligible = [r for r in data if r['pareto']]
    if not eligible:
        return None, 'No feasible point. Inspect failed limits and unresolved runs before trying new values.'
    if goal == 'Lowest power':
        key = lambda r: (r['power'], -r['frequency'], r['index'])
    elif goal == 'Highest unity frequency':
        key = lambda r: (-r['frequency'], r['power'], r['index'])
    else:
        raise ValueError('Select an objective.')
    best = min(eligible, key=key)
    base = data[0]
    def change(field):
        return f"{best[field]/base[field]-1:+.1%}"
    label = 'Keep the baseline' if not best['index'] else f"Try L = {best['length']} m and IREF = {best['bias']} A"
    return best['index'], (label + f". Power {change('power')}, unity frequency {change('frequency')} "
                           'relative to baseline. Check all corners and extraction before deciding.')
