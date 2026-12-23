"""Scoped design checks and a portable, revision-specific review of outstanding work."""
from collections import Counter
from html import escape
import json
from pathlib import Path

from . import model
from .digital_design import config

SCHEMA = 'icstudio.design-health.v1'
SCOPE = ('Local engineering review. Geometry checks use editor rules. A package match or an '
         'archived result cannot establish process qualification or shuttle acceptance.')


def stamp(project):
    return (project['id'], model.design_digest(project), model.digest(project.get('waivers', [])))


def process_rows(project, matrix):
    """Match a device by process, package revision and symbol. Preserve partial statuses."""
    package = project['pdk'].get('package_lock') or {}
    catalog = project['pdk'].get('simulation', {}).get('catalog', {})
    devices = matrix['device_requirements'].get(package.get('id'), {})
    output = []
    for cell in project['cells']:
        for device in cell['devices']:
            ref = device.get('model_ref')
            if not ref:
                continue
            key = ref.get('device', '')
            binding = catalog.get(key)
            row = devices.get(key)
            if (not package.get('id') or not package.get('revision') or ref.get('pdk') != package['id']
                    or ref.get('revision') != package['revision']):
                state, detail = 'Blocked', 'Device and selected process package differ.'
            elif not binding or binding.get('unavailable'):
                state, detail = 'Blocked', 'The selected model is unavailable.'
            elif row is None:
                state, detail = 'Unknown', 'No requirement in the bundled process matrix.'
            else:
                state, detail = row['status'], row.get('remaining') or 'Inspect the recorded conditions.'
            output.append(dict(state=state, area='Process', subject=cell['name']+' / '+device['name'],
                               detail=key+' · '+detail, action='device', cell=cell['id'], object=device['id']))
    return output


def scan(project, cid, cancelled=lambda: False):
    """Run one isolated editor check at a time. A missing tool leaves a visible blocker."""
    from . import layout, analog_constraints
    cells = {c['id']: c for c in project['cells']}
    dut = cells[cid]
    items = []
    checks = []
    if dut['devices'] or not config(project, cid):
        # A hierarchical DUT can rely on the bench for its ground and supply.
        roots = [t['bench_cell'] for t in project.get('testbenches', []) if t['dut_cell']==cid]
        if roots:
            for root in dict.fromkeys(roots):
                checks.append(('Electrical / '+cells[root]['name'], lambda p, _, key=root: model.erc(p,key)))
        else:
            checks.append(('Electrical', model.erc))
    if dut.get('shapes') or dut.get('layout_instances'):
        checks.extend([('Geometry', layout.drc), ('Mapping', layout.mapping_audit)])
    if dut.get('analog_constraints'):
        checks.append(('Matching', analog_constraints.findings))
    for area, check in checks:
        if cancelled():
            raise ValueError('Check cancelled.')
        try:
            findings = check(project, cid)
        except Exception as exc:
            items.append(dict(area=area, state='Blocked', subject=dut['name'], detail=str(exc),
                              cell=cid, action='inspect'))
            continue
        if not findings:
            items.append(dict(area=area, state='Clear', subject=dut['name'],
                              detail='No local findings in this check.', cell=cid, action='inspect'))
        for issue in findings:
            owner = cells.get(issue.get('cell_id'), dut)
            items.append(dict(area=area, state=issue['severity'].title(), subject=owner['name'],
                              detail=issue['code']+' · '+issue['message'], cell=owner['id'],
                              object=issue.get('object'), net=issue.get('net'), bbox=issue.get('bbox'),
                              path=issue.get('path', []), action='issue'))
    if cancelled():
        raise ValueError('Check cancelled.')
    return dict(identity=stamp(project), cid=cid, items=items)


def assemble(project, cid, assessment, local=None, uart=None, matrix=None, *, saved=True, busy=False, draft=False):
    from . import tapeout
    from .getting_started import resource_root
    cell = next(c for c in project['cells'] if c['id'] == cid)
    digital = config(project, cid)
    identity = stamp(project)
    if assessment['project'] != identity[0] or assessment['design'] != identity[1]:
        raise ValueError('Refresh verification after editing the design.')
    rows = []
    def add(area, state, subject, detail, action, **context):
        rows.append(dict(area=area, state=state, subject=subject, detail=detail, action=action, **context))

    if not saved:
        add('Project', 'Pending', project['name'], 'Save your current changes before sharing.', 'save')
    if busy:
        add('Simulation', 'Running', 'Queue', 'Wait for the current jobs to finish.', 'Overview')
    if local and local['identity'] == identity and local['cid'] == cid:
        rows.extend(local['items'])
    elif cell['devices'] or not digital or cell['shapes'] or cell.get('layout_instances'):
        add('Local checks', 'Stale' if local else 'Not run', cell['name'],
            'Run electrical and available geometry checks for the active cell.', 'scan')
    if cell.get('opamp_reference') and not cell.get('opamp_layout'):
        add('Layout', 'Pending', cell['name'], 'Generate and inspect the linked amplifier layout.', 'generate')
    if matrix is None:
        path = resource_root() / 'docs' / 'qualification' / 'pdk-matrix.json'
        try:
            matrix = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            matrix = {}
    if matrix.get('schema') != 6 or not isinstance(matrix.get('device_requirements'), dict):
        add('Process', 'Blocked', 'Qualification matrix', 'Missing or unsupported qualification record.', 'Technology')
    else:
        rows.extend(process_rows(project, matrix))
    plans = assessment['plans'] + assessment.get('comparisons', [])
    if not plans and not digital:
        add('Verification', 'Not run', 'Saved requirements', 'Create a test plan with measurable limits.', 'plans')
    for plan in plans:
        subject = plan['name'] + (' · extracted' if plan['extracted'] else ' · schematic / RTL')
        detail = plan['detail'] if plan['status'] != 'Failed' or plan.get('requirement') else 'Inspect the failed run.'
        add('Verification', plan['status'], subject, f"{plan['cases']} cases · {detail}", 'plan',
            plan=plan['id'], extracted=plan['extracted'], group=plan.get('group'))
    amplifiers = {c['id'] for c in project['cells'] if c.get('opamp_reference')}
    benches = {b['id'] for b in project.get('testbenches', []) if b['dut_cell'] in amplifiers}
    if benches:
        for plan in project.get('test_plans', []):
            if not any(e['settings'].get('testbench') in benches for e in plan['entries']):
                continue
            if not any(row['id'] == plan['id'] and row['extracted'] for row in plans):
                add('Extraction', 'Not run', plan['name'], 'Run the extracted comparison with matching layout and process files.',
                    'extraction', plan=plan['id'])
    if digital:
        if draft:
            add('Digital', 'Blocked', 'Unapplied source edits',
                'Review the open RTL draft. Apply or discard it before using saved handoff evidence.', 'digital')
        elif digital.get('top') == 'uart_tx':
            try:
                tapeout.uart_inputs(project, cid)
                add('Digital', 'Available', 'SKY 26e UART source', 'Inspect RTL and export the matching source ZIP.', 'source')
            except ValueError as exc:
                add('Digital', 'Blocked', 'UART source', str(exc), 'digital')
            if uart and uart['identity'] == identity and uart['cid'] == cid:
                if uart['blockers']:
                    for problem in uart['blockers']:
                        add('Handoff', 'Blocked', 'Local evidence review', problem, 'uart')
                else:
                    add('Handoff', 'Review', 'Workflow origin',
                        'Confirm the workflow and source commit in Actions. '+uart['commit'], 'uart')
                for title, status, value in uart['steps']:
                    add('Handoff', status, title, value, 'uart')
            else:
                add('Handoff', 'Stale' if uart else 'Not run', 'RTL, mapped simulation, GDS and timing',
                    'Review a fresh source package and its downloaded evidence.', 'uart')
        else:
            add('Digital', 'Review', digital.get('top') or cell['name'], 'Open the digital flow to check implementation.', 'digital')
    add('Manufacturing', 'External', 'Downstream acceptance', 'An independent decision is required for the exact submission.', 'limits')
    return dict(format=SCHEMA, design=identity[1], project=identity[0], revision=project['revision'],
                waivers=identity[2], scope=SCOPE, cell=cid, name=project['name'], process=project['pdk']['name'],
                matrix=matrix.get('as_of'), rows=rows)


def render(data):
    """Export plain text fields only. No executable markup, raw worker logs or design files."""
    def table_row(row):
        return '<tr>' + ''.join('<td>'+escape(str(row[k]))+'</td>' for k in ('area','state','subject','detail')) + '</tr>'
    stats = Counter(r['state'] for r in data['rows'])
    counts = ' · '.join(f'{k} {v}' for k,v in sorted(stats.items()))
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><title>Studio design health</title>'
            '<style>body{font:16px system-ui;color:#1d3041;margin:4%}td,th{padding:.6rem;text-align:left;'
            'vertical-align:top;border-bottom:1px solid #bdcbd0}th{background:#e1f3ef}code,td{overflow-wrap:anywhere}'
            'table{width:100%;border-collapse:collapse}tr{break-inside:avoid}</style>'
            '<h1>'+escape(data['name'])+'</h1><p>'+escape(data['process'])+' · Revision '+str(data['revision'])+
            '</p><code>'+escape(data['design'])+'</code><p>'+escape(SCOPE)+'</p><p>'+escape(counts)+
            '</p><table><thead><tr><th>Area</th><th>State</th><th>Item</th><th>Next step or finding</th></tr></thead>'
            '<tbody>'+''.join(table_row(r) for r in data['rows'])+'</tbody></table></html>')


def save(path, data, active_path=None):
    path = Path(path)
    if active_path and path.resolve() == Path(active_path).resolve():
        raise ValueError('Choose a separate report file.')
    if path.suffix.lower() == '.html':
        content = render(data)
    elif path.suffix.lower() == '.json':
        content = json.dumps(dict(health=data, sha256=model.digest(data)), indent=2, allow_nan=False)
    else:
        raise ValueError('Choose an HTML or JSON filename.')
    model.atomic_write(path, content)
