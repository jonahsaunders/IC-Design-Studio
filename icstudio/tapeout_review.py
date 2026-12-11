"""Read-only SKY 26e checks shared by the command line and desktop.

The receipt detects drift. Its provenance must be confirmed against the
original Actions run by the reviewer. No receipt confers shuttle acceptance.
"""
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET
import zipfile

from . import tapeout

PRECHECKS = {
    'Magic DRC', 'KLayout FEOL', 'KLayout BEOL', 'KLayout offgrid',
    'KLayout pin label overlapping drawing', 'KLayout zero area', 'KLayout Checks',
    'Pin check', 'Boundary check', 'Power pin check', 'Layer check', 'Cell name check',
    'urpm/nwell check', 'Analog pin check', 'Verilog syntax check',
}
PINS = {'ena', 'clk', 'rst_n', 'VGND', 'VPWR'} | {
    f'{bus}[{bit}]' for bit in range(8) for bus in ('ui_in', 'uo_out', 'uio_in', 'uio_out', 'uio_oe')
}
SUB = 'tt_submission/tt_submission/'
JOBS = {'harden', 'precheck', 'gate-level-test'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def current_source(project, package, cell_id=None):
    manifest = tapeout.verify_package(package)
    with zipfile.ZipFile(package) as archive:
        metadata = json.loads(archive.read('info.yaml'))['project']
        top = metadata['top_module']
        expected = tapeout.prepare(project, cell_id=cell_id, top=top, title=metadata['title'],
                                   author=metadata['author'], description=metadata['description'])
        reference = tapeout.verify_package(io.BytesIO(expected))
        # Preserve the exact original export format. Never ignore changes
        # to arbitrary workflows or to the captured design.
        key = '.github/workflows/gds.yaml'
        legacy = tapeout._sha(tapeout._SOURCE_WORKFLOW_V1.encode('ascii'))
        if manifest['sha256'][key] == legacy:
            reference['sha256'][key] = legacy
        require(reference == manifest,
                'Stale package. Re-export this cell and run the current UART workflow.')
        return manifest, tapeout._sha(archive.read(tapeout.MANIFEST)), top


def junit(path, required):
    raw = path.read_bytes()
    require(len(raw) <= 4_000_000 and b'<!' not in raw and b'\0' not in raw, 'Unsupported results XML.')
    root = ET.fromstring(raw)
    require(root.tag in ('testsuite', 'testsuites'), 'Expected a JUnit suite.')
    cases = list(root.iter('testcase'))
    names = {case.get('name') for case in cases}
    for element in root.iter():
        require(element.tag not in {'error', 'failure', 'skipped'},
                'JUnit recorded ' + element.tag + ' in ' + path.parent.name)
        if element.tag in ('testsuites', 'testsuite'):
            require(all(int(element.get(k, 0)) == 0 for k in ('failures', 'errors', 'skipped')),
                    'Unsuccessful suite ' + path.parent.name)
            require(int(element.get('tests', len(list(element.iter('testcase'))))) ==
                    len(list(element.iter('testcase'))), 'Incomplete JUnit suite.')
    require(len(names) == len(cases) and names == required,
            'Unexpected or incomplete tests. Missing ' + ', '.join(sorted(required - names)))
    return sorted(names)


CORNERS = {f'{rc}_{pvt}' for rc in ('min', 'nom', 'max')
           for pvt in ('ss_100C_1v60', 'tt_025C_1v80', 'ff_n40C_1v95')}
ELECTRICAL = {'design__max_' + name + '_violation__count' for name in ('slew', 'cap', 'fanout')}
COUNTS = ELECTRICAL | {
    'magic__drc_error__count', 'design__lvs_error__count', 'route__drc_errors',
    'timing__setup_vio__count', 'timing__hold_vio__count',
    'antenna__violating__nets', 'antenna__violating__pins', 'design__power_grid_violation__count',
    'design__power_grid_violation__count__net:VPWR', 'design__power_grid_violation__count__net:VGND',
}
SLACK = {'timing__' + mode + '__ws' for mode in ('setup', 'hold')}


def timings(path, observed=None):
    rows, problems = {}, []
    with path.open(encoding='utf-8', newline='') as stream:
        for line in csv.reader(stream):
            if not line:
                continue
            key = line[0]
            kind = key.split('__corner:')[0]
            if kind not in COUNTS | SLACK | {'timing__setup__wns', 'timing__hold__wns'}:
                continue
            require(len(line) == 2 and key not in rows, 'Invalid metric ' + key)
            value = float(line[1])
            require(math.isfinite(value), 'Nonfinite metric ' + key)
            if kind.endswith(('__ws', '__wns')):
                if value < 0:
                    problems.append(f'Negative slack for {key} ({value:.6g} ns)')
            elif value != 0:
                problems.append(f'{key} is {value:g}')
            rows[key] = value
    required = {base + '__corner:' + c for c in CORNERS for base in SLACK | ELECTRICAL}
    missing = (COUNTS | SLACK | required) - rows.keys()
    if missing:
        problems.append('Missing final metrics ' + ', '.join(sorted(missing)))
    if observed is not None:
        observed.update(rows)
    require(not problems, '. '.join(problems))
    return rows


def stream_check(path, top):
    import klayout.db as db
    layout = db.Layout()
    layout.read(str(path))
    roots = list(layout.top_cells())
    require(len(roots) == 1 and roots[0].name == top, 'Unexpected GDS root cell.')
    cell = roots[0]
    require(any(True for _ in cell.each_inst()), 'No mapped cell hierarchy in the stream.')
    for child in layout.each_cell():
        require(not child.is_empty() and not child.is_ghost_cell(), 'Empty GDS cell ' + child.name)
    box = cell.bbox()
    bounds = [v * layout.dbu for v in (box.left, box.bottom, box.right, box.top)]
    require(all(abs(a-b) < 0.001 for a, b in zip(bounds, (0, 0, 161, 111.52))),
            f'Unexpected 1x1 stream bounds in micrometres {bounds}')
    labels = {shape.text.string for layer in layout.layer_indexes()
              for shape in cell.shapes(layer).each() if shape.is_text()}
    if 'VDPWR' in labels:
        labels.add('VPWR')
    require(PINS <= labels, 'Missing GDS pin labels ' + ', '.join(sorted(PINS - labels)))
    placements = []
    for inst in cell.each_inst():
        bbox = inst.bbox()
        placements.append([inst.cell.name, *[v * layout.dbu for v in
                            (bbox.left, bbox.bottom, bbox.right, bbox.top)]])
        if len(placements) >= 10000:
            break
    pins = [[shape.text.string, shape.text.x*layout.dbu, shape.text.y*layout.dbu]
            for layer in layout.layer_indexes() for shape in cell.shapes(layer).each()
            if shape.is_text() and shape.text.string in PINS | {'VDPWR'}]
    return dict(top=top, bounds_um=bounds, cells=layout.cells(), required_labels=len(PINS),
                placements_um=placements, labels_um=pins)


def review(project, package, evidence, cell_id=None):
    """Return every independently observable blocker, even for failed upstream jobs."""
    report = dict(schema=1, kind='sky26e-uart-review', checks={}, blockers=[],
                  status='blocked', shuttle_acceptance='not_run')
    checks = report['checks']

    def check(name, operation):
        try:
            value = operation()
        except (ValueError, TypeError, KeyError, IndexError, AttributeError, OSError, RuntimeError,
                ImportError, ET.ParseError, csv.Error, zipfile.BadZipFile) as exc:
            report['blockers'].append(f'{name} — {exc}')
            return None
        checks[name] = value
        return value

    root = Path(evidence).resolve()
    def read(name):
        path = root / name
        require(path.is_file() and path.resolve().is_relative_to(root), 'Missing ' + name)
        return path

    def decode(name):
        value = json.loads(read(name).read_bytes())
        require(isinstance(value, dict), 'Invalid ' + name)
        return value

    def validate():
        manifest, digest, top = current_source(project, package, cell_id)
        receipt = decode('receipt.json')
        require(receipt['schema'] == 1 and receipt['manifest'] == digest, 'Receipt belongs to a different export.')
        require(re.fullmatch(r'[\w.-]+/[\w.-]+', receipt['repository']) and
                re.fullmatch(r'[0-9a-f]{40}', receipt['commit']) and str(receipt['run']).isdigit()
                and str(receipt['attempt']).isdigit(), 'Invalid workflow identity.')
        url = f"https://github.com/{receipt['repository']}/actions/runs/{receipt['run']}"
        report.update(workflow=url, attempt=receipt['attempt'], commit=receipt['commit'],
                      project=manifest['project'], profile=manifest['profile'], manifest=digest)
        files = receipt['files']
        require(isinstance(files, dict) and 0 < len(files) <= 2048, 'Invalid receipt inventory.')
        inventory = {p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
        require(inventory == set(files) | {'receipt.json'} and 'receipt.json' not in files,
                'Receipt inventory differs from the extracted artifact.')
        for path, checksum in files.items():
            require(sha(read(path)) == checksum, 'Evidence checksum changed for ' + path)
        for name, expected in manifest['sha256'].items():
            if name == 'info.yaml' or name.startswith('src/'):
                require(files.get('tt_submission/' + name) == expected, 'Hardened inputs differ for ' + name)
        identity = decode(SUB + 'commit_id.json')
        require(identity['commit'] == receipt['commit'] and identity['workflow_url'] == url,
                'Hardening and report collection identify different runs.')
        return dict(top=top, jobs=receipt['jobs'], files=len(files),
                    path_reports=manifest['sha256']['.github/workflows/gds.yaml'] ==
                    tapeout._sha(tapeout._WORKFLOW.encode('ascii')))

    source = check('source', validate)
    if not source:
        return report
    top = source['top']

    def process():
        pdk = decode(SUB + 'pdk.json')
        require(pdk['PDK'] == 'sky130A' and pdk['PDK_VERSION'] == tapeout.HARDENING_PDK and
                pdk['FLOW_VERSION'] == tapeout.LIBRELANE, 'Hardening PDK or LibreLane revision differs.')
        return pdk

    def extracted():
        netlist = read(SUB + top + '.v').read_text(encoding='utf-8')
        require(re.search(r'\bmodule\s+' + re.escape(top) + r'\s*\(', netlist)
                and 'sky130_fd_sc_hd__' in netlist, 'Missing mapped SKY130 HD top.')
        lef = read(SUB + top + '.lef').read_text(encoding='utf-8')
        require(re.search(r'\bMACRO\s+' + re.escape(top) + r'\b', lef), 'Incorrect LEF macro.')
        parasitics = list((root / SUB).glob('*.spef'))
        require({p.name for p in parasitics} == {f'{top}.{rc}.spef' for rc in ('min', 'nom', 'max')},
                'Missing or unexpected SPEF. Require min, nom and max.')
        for file in parasitics:
            with file.open('rb') as stream:
                header = stream.read(4096)
            require(re.search(rb'\*DESIGN\s+"' + top.encode() + rb'"', header),
                    'Wrong SPEF design in ' + file.name)
        return sorted(file.name for file in parasitics)

    jobs = source['jobs']
    if not isinstance(jobs, dict) or jobs != dict.fromkeys(JOBS, 'success'):
        report['blockers'].append('Required workflow jobs did not all succeed.')
    check('hardening', process)
    check('stream', lambda: stream_check(read(SUB + top + '.gds'), top))
    check('extraction', extracted)
    observed = {}
    timing = check('timing', lambda: timings(read(SUB + 'stats/metrics.csv'), observed))
    if timing is None and observed:
        report['diagnostic_metrics'] = observed
    if source['path_reports'] and any(k.startswith(('timing__setup__ws__corner:', 'timing__hold__ws__corner:')) for k in observed):
        from .timing_paths import read_paths
        traces = {}
        result = check('paths', lambda: read_paths(read, CORNERS, observed, traces))
        if result is None and traces:
            report['diagnostic_paths'] = traces
    for name in ('rtl_test_results', 'gatelevel_test_results', 'precheck_reports'):
        required = PRECHECKS if name == 'precheck_reports' else {'frames_reset_enable'}
        check(name, lambda: junit(read(name + '/results.xml'), required))
    if not report['blockers']:
        report['status'] = 'reviewed'
    return report
