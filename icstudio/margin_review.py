"""Recheck one measured point after a manual edit, and compare it honestly.

The saved point and the new run must share the test, condition, requirement,
engine, models, bench and stimulus. Any other difference makes the pair 'not
comparable', so a changed test can never look like a better circuit.
"""
from .model import design_digest, digest
from .run_insights import differences, margin

# Sources are stimulus wherever they are placed.
STIMULUS = ('V', 'I')


def plan_of(project, case):
    """Return the saved plan if it still matches the one that produced case."""
    plan = next((p for p in project.get('test_plans', []) if p['id'] == case.get('plan_id')), None)
    if plan is None:
        raise ValueError('The test plan of this point was deleted.')
    for effective in (plan, {**plan, 'compare_layout': True}, {**plan, 'compare_layout': False}):
        if digest(effective) == case['plan_hash']:
            return effective
    raise ValueError('The saved test plan changed. Run the plan again to get a new starting point.')


def recheck(row, project, prepare):
    """Prepare the same plan point for the open design. Never changes either project."""
    from .test_plans import iter_prepare
    case = row['job'].get('case', {})
    if case.get('kind') != 'test_plan':
        raise ValueError('Choose a point from a saved test plan.')
    if row['job']['project']['id'] != project['id']:
        raise ValueError('Open the project of this saved run first.')
    if case['base_design_hash'] == design_digest(project):
        raise ValueError('The design has not changed since this point was measured.')
    jobs = list(iter_prepare(project, plan_of(project, case), prepare, selected={case['index']}))
    if len(jobs) != 1 or jobs[0]['case']['entry_id'] != case['entry_id'] or jobs[0]['case']['labels'] != case['labels']:
        raise ValueError('The plan no longer has this exact test and condition.')
    job = jobs[0]
    message = job.get('preparation_error') or job['settings'].get('physical_blocked_reason')
    if message:
        raise ValueError(message)
    # A single point is not a plan run, so it stays out of the coverage matrix.
    job['case']['kind'] = 'recheck'
    job['recheck'] = {'baseline': row['id'], 'source': design_digest(project), 'revision': project['revision']}
    return job


def engine_identity(row):
    """Identify the programs, model files and application code behind a result."""
    result = row['result']
    app = (row['job'].get('environment') or {}).get('workflow_hash')
    report = result.get('silicon_report')
    if not report:
        return digest([result['engine_hash'], app]) if result.get('engine_hash') else None
    evidence = next((s.get('evidence', {}) for s in report.get('stages', []) if s['name'] == 'preflight'), {})
    tools = {name: tool.get('sha256') and [tool['sha256'], tool.get('version_sha256')] for name, tool in evidence.get('tools', {}).items()}
    if not tools or not all(tools.values()):
        return None
    return digest([tools, evidence.get('assets'), app])


def _bench_cells(job):
    p, settings = job['project'], job['settings']
    bench = next((b for b in p.get('testbenches', []) if b['id'] == settings.get('testbench')), None)
    by = {c['id']: c['name'] for c in p['cells']}
    return {by.get(bench['bench_cell'])} if bench else set()


def _uses(job, variable):
    """True if a project variable reaches the bench, its analysis or a source."""
    import json
    import re
    p = job['project']
    bench = _bench_cells(job)
    parts = [job['settings'], next((b for b in p.get('testbenches', []) if b['id'] == job['settings'].get('testbench')), {})]
    parts += [d for c in p['cells'] for d in c['devices'] if c['name'] in bench or d['kind'] in STIMULUS]
    return bool(re.search(r'(?<![\w.])' + re.escape(variable) + r'(?![\w.])', json.dumps(parts)))


def changes(before, after):
    """Split captured differences into design edits and changes to the test itself."""
    design, test = [], []
    kinds = {}
    for row in (before, after):
        for c in row['job']['project']['cells']:
            for d in c['devices']:
                kinds.setdefault((c['name'], d['name']), set()).add(d['kind'])
    bench = _bench_cells(before['job']) | _bench_cells(after['job'])
    for key, old, new in differences(before, after):
        if key in ('Revision', 'Engine build', 'Analysis / tools', 'Analysis / executable'):
            continue  # engine_identity compares the programs by content, not path.
        parts = key.split(' / ')
        device = kinds.get(tuple(parts[:2])) if len(parts) == 3 else None
        if parts[0] == 'Variable' and not any(_uses(row['job'], parts[1]) for row in (before, after)):
            design.append((key, old, new))
        elif device and parts[0] not in bench and not device & set(STIMULUS):
            design.append((key, old, new))
        else:
            test.append((key, old, new))
    def geometry(row):
        return {c['name']: digest([c.get('shapes', []), c.get('layout_instances', [])]) for c in row['job']['project']['cells']}
    a, b = geometry(before), geometry(after)
    design += [(name + ' / layout', 'saved geometry', 'edited geometry') for name in sorted(a.keys() | b.keys()) if a.get(name) != b.get(name)]
    return design, test


def compare_point(before, after, definition):
    """Compare one requirement. state is 'fixed', 'improved', 'worse', 'unchanged',
    'broken', 'waiting' or 'not comparable'. Only the first two are improvements."""
    from .test_plans import recorded_requirement, requirements
    result = dict(state='not comparable', before=None, after=None, delta=None, before_status='', after_status='',
                  design=[], reasons=[])
    if after['state'] in ('Queued', 'Running', 'Stopping'):
        return {**result, 'state': 'waiting'}
    reasons = result['reasons']
    for title, row in (('saved point', before), ('recheck', after)):
        if row['state'] != 'Complete' or not row.get('result'):
            reasons.append(f"The {title} did not finish. {row.get('log', '')[-200:]}".strip())
    if reasons:
        return result
    old, new = before['job'], after['job']
    if new.get('recheck', {}).get('baseline') != before['id']:
        reasons.append('The new run is not a recheck of this point.')
    for key, title in (('entry_id', 'test'), ('labels', 'operating condition'), ('plan_hash', 'test plan'), ('variables', 'plan variables')):
        if old['case'].get(key) != new['case'].get(key):
            reasons.append('The ' + title + ' differs.')
    for title, job in (('saved point', old), ('recheck', new)):
        if definition.get('definition') not in {r['definition'] for r in requirements(job)}:
            reasons.append(f'The {title} does not have this exact requirement.')
    engines = [engine_identity(row) for row in (before, after)]
    if None in engines:
        reasons.append('An engine build is not recorded.')
    elif engines[0] != engines[1]:
        reasons.append('The simulator, layout tools, model files or IC Design Studio version changed.')
    result['design'], test = changes(before, after)
    reasons += ['The test itself changed: ' + key + '.' for key, _, _ in test[:5]]
    a, b = ((recorded_requirement(definition, row['result']) or {}) for row in (before, after))
    result.update(before_status=a.get('status', 'missing'), after_status=b.get('status', 'missing'),
                  before=margin(a, definition), after=margin(b, definition))
    if {result['before_status'], result['after_status']} - {'passed', 'failed'}:
        reasons.append('A measurement is missing or failed to evaluate.')
    elif not definition.get('check') and None in (result['before'], result['after']):
        reasons.append('This requirement has no numeric limit to compare.')
    if reasons:
        return result
    # A pass/fail check such as DRC has no margin, only its two results.
    delta = 0 if definition.get('check') else result['after'] - result['before']
    result['delta'] = None if definition.get('check') else delta
    if a['status'] != b['status']:
        result['state'] = 'fixed' if b['status'] == 'passed' else 'broken'
    else:
        result['state'] = 'improved' if delta > 0 else 'worse' if delta < 0 else 'unchanged'
    return result


def requirement_nets(job, definition):
    """Return the saved net names a requirement measures, without duplicates."""
    import ast
    names = []
    if definition.get('expression'):
        for node in ast.walk(ast.parse(definition['expression'], mode='eval')):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'V':
                names += [a.value for a in node.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
    names += [definition[k] for k in ('node', 'input', 'output') if isinstance(definition.get(k), str) and definition[k]]
    return list(dict.fromkeys(n for n in names if n != '0'))


def locate_net(job, name):
    """Find where a saved flat net lives, preferring the cell under test.

    A flat name is one electrical net that can pass through several cells. Return
    the occurrence in the tested cell if there is exactly one, otherwise the
    highest cell that holds it. Raise if the name is unknown or not unique.
    """
    from .cross_probe import _net_rows
    p = job['project']
    bench = next((b for b in p.get('testbenches', []) if b['id'] == job['settings'].get('testbench')), None)
    root = bench['bench_cell'] if bench else job['cell']
    rows = [r for r in _net_rows(p, root) if r['signal'].casefold() == name.casefold()]
    if not rows:
        raise ValueError(f'The saved design has no net {name}.')
    if len({r['signal'] for r in rows}) != 1:
        raise ValueError(f'Several nets are spelled {name} with different capitals. Find the net in the schematic.')
    inside = [r for r in rows if bench and r['cell'] == bench['dut_cell']]
    if len(inside) != 1:
        depth = min(len(r['path']) for r in rows)
        inside = [r for r in rows if len(r['path']) == depth]
    if len(inside) != 1:
        raise ValueError(f'{len(inside)} instances share {name}. Find the net in Cross-probe hierarchy.')
    row = inside[0]
    members = {r['device_id']: r['index'] for r in row.get('array_path', [])}
    return dict(root=root, net=row['net'], path=row['path'], indices=[members.get(d) for d in row['path']], name=row['name'])
