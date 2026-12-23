"""Prove a desktop layout repair with real Magic and Netgen runs, then re-read the evidence.

    python tests/gui_repair_verification.py run --package PDK --magic MAGIC --netgen NETGEN --output NEW_FOLDER
    python tests/gui_repair_verification.py check FOLDER

Each case starts from a clean layout, adds one known fault, and repairs it through the
reviewed desktop preview. Magic DRC and Netgen LVS run on the clean, faulty, repaired,
undone and redone layout. check uses no Studio repair code and no saved verdict: it reads
the reports, KLayout geometry and extracted netlists again. PDK is a prepared SKY130A
adapter folder that contains package.json.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

STATES = ('clean', 'fault', 'repaired', 'undone', 'redone')
FILES = ('report.json', 'input.icproj', 'layout.gds', 'schematic.spice', 'drc/findings.tsv', 'drc/console.log',
         'lvs/lvs.log', 'lvs-extraction/extracted.spice')
# Expected results live here, not in the evidence. Lengths are nanometres.
CASES = {
    'inverter-spacing': dict(layout='inverter', kind='spacing', layer='met1.drawing', gds=(68, 20), rule='met1.2', minimum=140,
                             box=[-1500, 740, -500, 1040]),
    'inverter-open': dict(layout='inverter', kind='open', layer='met1.drawing', gds=(68, 20), net='Y',
                          box=[1400, 3000, 1900, 3600], sides=[[1650, 2900], [1650, 3700]]),
    'amplifier-spacing': dict(layout='amplifier', kind='spacing', layer='met2.drawing', gds=(69, 20), rule='met2.2', minimum=140,
                              box=[19770, -10000, 20770, -9000]),
    'amplifier-open': dict(layout='amplifier', kind='open', layer='met2.drawing', gds=(69, 20), net='OUT',
                           box=[127200, -8000, 127800, -7400], sides=[[127500, -8300], [127500, -7100]]),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


# Evidence check -----------------------------------------------------------------------------

def devices(text, top):
    """Return the extracted devices of the top circuit, ignoring order, names and source/drain swaps."""
    text = re.sub(r'\n\s*\+', ' ', text)
    body = re.search(r'(?ims)^\s*\.subckt\s+' + re.escape(top) + r'\s+([^\n]*)\n(.*?)^\s*\.ends', text)
    require(body, 'The extracted netlist has no circuit ' + top)
    rows = []
    for line in body[2].splitlines():
        words = line.split()
        if not words or words[0].startswith('*'):
            continue
        plain = [w for w in words[1:] if '=' not in w]
        nets, model = plain[:-1], plain[-1]
        if 'fet' in model and len(nets) == 4:
            nets = [*sorted((nets[0], nets[2])), nets[1], nets[3]]
        size = sorted(w for w in words[1:] if re.match(r'(?i)(w|l|m|mf|nf)=', w))
        rows.append((words[0][0].upper(), model, tuple(nets), tuple(size)))
    return sorted(body[1].split()), sorted(rows)


class Stream:
    """The verified cell of one stream, read by KLayout alone."""
    def __init__(self, path, name):
        import klayout.db as db
        self.db = db
        self.layout = layout = db.Layout()
        layout.read(str(path))
        self.top = layout.cell(name)
        require(self.top is not None and not self.top.is_empty(), 'The verified stream has no cell ' + name)
        self.nm = layout.dbu * 1000
        self.labels = sorted((c.shape().text.string, str((c.trans() * c.shape().text).trans.disp), str(layout.get_info(i)))
                             for i in layout.layer_indexes() for c in self._texts(i))

    def _texts(self, index):
        cursor = self.top.begin_shapes_rec(index)
        cursor.shape_flags = self.db.Shapes.STexts
        while not cursor.at_end():
            yield cursor
            cursor.next()

    def region(self, key):
        index = self.layout.find_layer(*key)
        return self.db.Region() if index is None else self.db.Region(self.top.begin_shapes_rec(index)).merged()

    def layers(self):
        return {(i.layer, i.datatype) for i in self.layout.layer_infos()}

    def box(self, values):
        return self.db.Box(*[round(v / self.nm) for v in values])

    def difference(self, other):
        """Return {layer: changed region} between two streams."""
        out = {}
        for key in self.layers() | other.layers():
            change = self.region(key) ^ other.region(key)
            if not change.is_empty():
                out[key] = change
        return out

    def too_close(self, key, minimum, box):
        near = self.region(key).space_check(round(minimum / self.nm))
        return sum(1 for pair in near.each() if pair.bbox().touches(self.box(box)))

    def joined(self, key, points):
        """True if one drawn polygon covers both points."""
        spots = [self.db.Region(self.db.Box(*[round(v / self.nm) for v in (x - 5, y - 5, x + 5, y + 5)])) for x, y in points]
        for polygon in self.region(key).each():
            region = self.db.Region(polygon)
            hits = [not (region & s).is_empty() for s in spots]
            if any(hits):
                return all(hits)
        return False


def read_state(folder, expected):
    folder = Path(folder)
    require(set(expected) == set(FILES), 'The evidence list is incomplete.')
    for name in FILES:
        require((folder / name).is_file(), f'Missing {folder.name}/{name}')
        require(sha(folder / name) == expected[name], f'Changed after the run: {folder.name}/{name}')
    report = json.loads((folder / 'report.json').read_bytes())
    stages = {s['name']: s for s in report['stages']}
    require({'preflight', 'layout_export', 'drc', 'lvs_extraction', 'lvs', 'integrity'} <= set(stages), folder.name + ' did not run every stage.')
    for name in ('preflight', 'layout_export', 'lvs_extraction', 'integrity'):
        require(stages[name]['status'] == 'passed', f"{folder.name} stopped at {name}: {stages[name].get('error', '')}")
    recorded = stages['integrity']['evidence']['files']
    for name in ('input.icproj', 'layout.gds', 'schematic.spice', 'drc/console.log', 'lvs/lvs.log', 'lvs-extraction/extracted.spice'):
        require(recorded.get(name) == expected[name], f'{folder.name}/{name} is not the file that was verified.')
    from icstudio.model import design_digest, load_project
    require(design_digest(load_project(folder / 'input.icproj')) == report['design_hash'], folder.name + ' reports another design.')
    console = (folder / 'drc/console.log').read_text(encoding='utf-8')
    counts, scales = (re.findall(r'(?m)^STUDIO_' + k + r' ([0-9.eE+-]+)$', console) for k in ('DRC_COUNT', 'MAGIC_SCALE'))
    require(len(counts) == len(scales) == 1, folder.name + ' has no single DRC count and scale.')
    rows = [line.split('\t') for line in (folder / 'drc/findings.tsv').read_text(encoding='utf-8').splitlines() if line.strip()]
    require(bool(rows) == bool(int(counts[0])), folder.name + ' has a DRC count that disagrees with its findings.')
    findings = [(row[0], [float(v) * float(scales[0]) * 1000 for v in row[1].split(',')]) for row in rows]
    drc = 'failed' if int(counts[0]) else 'passed'
    log = (folder / 'lvs/lvs.log').read_text(encoding='utf-8', errors='replace')
    unique = bool(re.search(r'(?m)^Final result: Circuits match uniquely\.\s*$', log)) and 'Property errors were found' not in log
    lvs = 'passed' if unique else 'failed'
    require(stages['drc']['status'] == drc and stages['lvs']['status'] == lvs, folder.name + ' has a verdict that its own logs do not support.')
    preflight = stages['preflight']['evidence']
    # The comments name the design revision, which every edit changes.
    lines = (folder / 'schematic.spice').read_text(encoding='utf-8').splitlines()
    circuit = hashlib.sha256('\n'.join(v for v in lines if v.strip() and not v.startswith('*')).encode()).hexdigest()
    return dict(name=folder.name, report=report, drc=drc, lvs=lvs, findings=findings, stream=Stream(folder / 'layout.gds', report['cell_name']),
                netlist=devices((folder / 'lvs-extraction/extracted.spice').read_text(encoding='utf-8'), report['cell_name']),
                tools={**{k: v['sha256'] for k, v in preflight['tools'].items()}, 'style': report['magic_drc_style'],
                       'deck': sorted(preflight['assets'].values()), 'schematic': circuit, 'cell': report['cell_name']})


def judge_case(folder, name, record):
    want = CASES[name]
    require(list(record['states']) == list(STATES), f'{name} does not have all five states.')
    states = {s: read_state(Path(folder) / name / s, record['states'][s]) for s in STATES}
    clean, fault, repaired, undone, redone = (states[s] for s in STATES)
    for state in states.values():
        require(state['tools'] == clean['tools'], f"{name}/{state['name']} used other tools, rules or schematic.")
        require(state['stream'].labels == clean['stream'].labels, f"{name}/{state['name']} changed a label or port.")
    passed = ('passed', 'passed')
    broken = ('failed', 'passed') if want['kind'] == 'spacing' else ('passed', 'failed')
    for state, verdict in ((clean, passed), (fault, broken), (repaired, passed), (undone, broken), (redone, passed)):
        require((state['drc'], state['lvs']) == verdict, f"{name}/{state['name']} gave DRC {state['drc']} and LVS {state['lvs']}.")
    # The seeded fault is the only change, and the repair changes only the previewed area.
    key, box = tuple(want['gds']), want['box']
    seeded = clean['stream'].difference(fault['stream'])
    require(set(seeded) == {key} and seeded[key].bbox().inside(clean['stream'].box(box)), f'{name} fault is not the described one.')
    fixed = fault['stream'].difference(repaired['stream'])
    require(set(fixed) == {key} and fixed[key].bbox().inside(clean['stream'].box(record['preview'])),
            f'{name} repair changed geometry outside its preview.')
    require(not fault['stream'].difference(undone['stream']), f'{name} undo did not restore the drawing.')
    require(not repaired['stream'].difference(redone['stream']), f'{name} redo did not restore the repair.')
    for state in (repaired, redone):
        require(state['netlist'] == clean['netlist'], f"{name}/{state['name']} extracts another circuit.")
    # A second reader confirms the cause, not only the verdict.
    if want['kind'] == 'spacing':
        for state in (fault, undone):
            hits = [r for r, b in state['findings'] if '(' + want['rule'] + ')' in r and
                    not (b[2] < box[0] - 200 or b[0] > box[2] + 200 or b[3] < box[1] - 200 or b[1] > box[3] + 200)]
            require(hits and len(hits) == len(state['findings']), f"{name}/{state['name']} reports another rule or place.")
        close = [s['stream'].too_close(key, want['minimum'], box) for s in (clean, fault, repaired, undone, redone)]
        require(close[0] == close[2] == close[4] == 0 and close[1] == close[3] > 0, f'KLayout measures other spacing in {name}: {close}')
    else:
        joined = [s['stream'].joined(key, want['sides']) for s in (clean, fault, repaired, undone, redone)]
        require(joined == [True, False, True, False, True], f'KLayout finds other connections in {name}: {joined}')
        for state in (fault, undone):
            require(state['netlist'] != clean['netlist'], f"{name}/{state['name']} still extracts the clean circuit.")
    return dict(case=name, devices=len(clean['netlist'][1]), findings=len(fault['findings']),
                tools={k: clean['tools'][k] for k in ('magic', 'netgen', 'style')})


def judge(folder):
    """Re-read one evidence folder. Raises on the first thing that does not hold."""
    folder = Path(folder)
    manifest = json.loads((folder / 'manifest.json').read_bytes())
    require(manifest.get('schema') == 1 and manifest.get('kind') == 'studio-repair-verification', 'Choose a repair verification folder.')
    require(manifest['cases'] and set(manifest['cases']) <= set(CASES), 'Unknown repair case.')
    return dict(status='passed', cases=[judge_case(folder, n, r) for n, r in manifest['cases'].items()],
                missing=sorted(set(CASES) - set(manifest['cases'])),
                scope='SKY130A layout DRC and LVS of generated layouts with one seeded fault each. No density, antenna, '
                      'simulation, installed-app or fabrication acceptance.')


def challenge(folder):
    """Damage copies of one case and require the check to notice."""
    folder = Path(folder)
    manifest = json.loads((folder / 'manifest.json').read_bytes())
    name = next(iter(manifest['cases']))
    refused = {}

    def attempt(title, damage):
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / 'evidence'
            shutil.copytree(folder / name, copy / name)
            data = dict(manifest, cases={name: json.loads(json.dumps(manifest['cases'][name]))})
            damage(copy / name, data['cases'][name])
            (copy / 'manifest.json').write_text(json.dumps(data), encoding='utf-8')
            try:
                judge(copy)
            except ValueError as exc:
                refused[title] = str(exc)
            else:
                raise AssertionError('The check accepted: ' + title)

    def changed_input(case, record):
        path = case / 'repaired/input.icproj'
        path.write_bytes(path.read_bytes().replace(b'"revision"', b'"revision" ', 1))
        record['states']['repaired']['input.icproj'] = sha(path)

    def swapped(case, record):
        # A clean result copied over the faulty one, with its checksums.
        shutil.rmtree(case / 'fault')
        shutil.copytree(case / 'clean', case / 'fault')
        record['states']['fault'] = dict(record['states']['clean'])
    attempt('removed report', lambda case, record: (case / 'repaired/report.json').unlink())
    attempt('changed input', changed_input)
    attempt('clean result in place of the fault', swapped)
    return refused


# Desktop driver -----------------------------------------------------------------------------

def technology(folder):
    root = Path(folder).resolve()
    package = json.loads((root / 'package.json').read_text(encoding='utf-8'))
    out = package['technology']
    out.update(package_root=str(root), package_lock={k: package[k] for k in ('id', 'revision', 'files')})
    return out


def clean_layout(kind, tech):
    if kind == 'inverter':
        from icstudio.sky130_layout import generate_inverter, reference_project
        p, cid = reference_project(tech)
        generate_inverter(p, cid)
    else:
        from icstudio.two_stage_opamp import generate_layout, reference
        p, cid, _ = reference(tech)
        generate_layout(p, cid)
    return p, cid


def seed(project, cid, want):
    from icstudio.layout import rect
    from icstudio.physical import erase
    cell = next(c for c in project['cells'] if c['id'] == cid)
    left, bottom, right, top = want['box']
    if want['kind'] == 'spacing':
        cell['shapes'].append(rect(want['layer'], left, bottom, right - left, top - bottom))
    else:
        erase(cell, want['layer'], want['box'])


class Driver:
    def __init__(self, args):
        from PySide6.QtCore import QSettings
        from PySide6.QtTest import QTest
        from PySide6.QtWidgets import QApplication
        from unittest.mock import patch
        from icstudio.gui import Studio
        self.args, self.wait_ms, self.app = args, QTest.qWait, QApplication.instance() or QApplication([])
        self.out = Path(args.output).resolve()
        require(not self.out.exists() or not any(self.out.iterdir()), 'Choose a new or empty output folder.')
        self.out.mkdir(parents=True, exist_ok=True)
        self.profile = tempfile.TemporaryDirectory()
        settings = QSettings(str(Path(self.profile.name) / 'settings.ini'), QSettings.IniFormat)
        settings.setFallbacksEnabled(False)
        settings.setValue('onboarding/show', False)
        with patch('icstudio.gui.QSettings', return_value=settings), \
                patch('icstudio.gui.QStandardPaths.writableLocation', return_value=self.profile.name):
            self.studio = Studio(recover=False)
        self.errors = []
        self.studio.maybe_save = lambda: True
        self.studio.error = lambda message: self.errors.append(str(message))
        self.studio.show()

    def wait(self, predicate, seconds, title):
        end = time.monotonic() + seconds
        while not predicate():
            require(not self.errors, f'{title}: ' + ' '.join(self.errors))
            require(time.monotonic() < end, f'{title} did not finish in {seconds} seconds.')
            self.wait_ms(20)

    def verify(self, case, state):
        """Run the desktop DRC/LVS job on the open design and keep its files."""
        from icstudio.hierarchical_flow import native_subcircuit
        from icstudio.layout_verification import reference
        s = self.studio
        s.start_job({'type': 'silicon', 'verification_mode': 'drc_lvs', 'lvs_extractor': 'magic', 'drc_engine': 'magic',
                     'reference': reference(native_subcircuit(s.project, s.cid), s.cell['name']), 'physical_toolchain': 'custom',
                     'tools': {'magic': str(Path(self.args.magic).resolve()), 'netgen': str(Path(self.args.netgen).resolve())}})
        self.wait(lambda: not s.run_manager.busy, self.args.timeout, f'{case} {state}')
        row = s.run_manager.rows[-1]
        require(row['state'] == 'Complete', f"{case} {state}: {row.get('log', '')[-400:]}")
        source, target = Path(row['result']['evidence_directory']), self.out / case / state
        for name in FILES:
            (target / name).parent.mkdir(parents=True, exist_ok=True)
            if (source / name).is_file():
                shutil.copyfile(source / name, target / name)
        self.record['states'][state] = {name: sha(target / name) for name in FILES if (target / name).is_file()}
        return row['result']['physical_result']['issues']

    def repair(self, want, issues):
        """Preview and apply the first repair that the desktop offers for the seeded fault."""
        left, bottom, right, top = want['box']
        notes = []
        for issue in issues:
            if want['kind'] == 'open':
                if issue.get('net') != want['net']:
                    continue
            elif '(' + want['rule'] + ')' not in issue['message'] or not issue.get('bbox'):
                continue
            panel = self.studio.ask_layout(issue)
            require(panel, 'The desktop called a new finding stale.')
            tools = panel.layout_tools
            # Large layouts are measured in the background before the repair button appears.
            self.wait(lambda: tools.pending is None, 120, 'Connectivity')
            if tools.fix_button.isHidden():
                notes.append(tools.problem or issue['message'][:120])
                continue
            tools.fix_button.click()
            self.wait(lambda: tools.geometry_windows or tools.pending is None, 120, 'Preview')
            if not tools.geometry_windows:
                notes.append(tools.problem or panel.status.text())
                continue
            dialog = tools.geometry_windows[-1]
            before = self.studio.project['revision']
            summary = dialog.summary.text()
            dialog.apply.click()
            self.wait(lambda: self.studio.project['revision'] != before, 30, 'Apply')
            return summary
        raise ValueError('The desktop offered no repair. ' + ' | '.join(notes))

    def run(self, name):
        from icstudio.model import clone
        want, s = CASES[name], self.studio
        self.record = dict(states={}, preview=None)
        p, cid = clean_layout(want['layout'], self.tech)
        s.set_project(p)
        s.cid = cid
        s.refresh(True)
        s.activate_circuit_view(1)
        self.verify(name, 'clean')
        s.commit(lambda q: seed(q, cid, want), 'Add a known fault')
        issues = self.verify(name, 'fault')
        faulty = {v['id']: clone(v) for v in s.cell['shapes']}
        self.record['summary'] = self.repair(want, issues)
        fixed = {v['id']: v for v in s.cell['shapes']}
        # A path is stored as its centre line.
        points = [(x + d, y + d) for key in faulty.keys() | fixed.keys() if faulty.get(key) != fixed.get(key)
                  for v in (faulty.get(key), fixed.get(key)) if v for x, y in v['points']
                  for d in (-v.get('width', 0) / 2, v.get('width', 0) / 2)]
        self.record['preview'] = [min(q[0] for q in points), min(q[1] for q in points), max(q[0] for q in points), max(q[1] for q in points)]
        self.verify(name, 'repaired')
        s.undo()
        self.verify(name, 'undone')
        s.redo()
        self.verify(name, 'redone')
        return self.record

    def close(self):
        self.studio.close()
        self.app.processEvents()
        self.profile.cleanup()


def run(args):
    from icstudio import __version__
    driver = Driver(args)
    try:
        driver.tech = technology(args.package)
        manifest = dict(schema=1, kind='studio-repair-verification', studio=__version__, cases={})
        for name in args.case or CASES:
            start = time.monotonic()
            manifest['cases'][name] = driver.run(name)
            print(f'{name} · 5 runs · {time.monotonic() - start:.0f} s', flush=True)
        (driver.out / 'manifest.json').write_text(json.dumps(manifest, indent=1), encoding='utf-8')
    finally:
        driver.close()
    result = judge(driver.out)
    result['refused_challenges'] = challenge(driver.out)
    (driver.out / 'result.json').write_text(json.dumps(result, indent=1), encoding='utf-8')
    return result


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='command', required=True)
    runner = commands.add_parser('run', help='repair seeded faults in the desktop with real tools')
    for name, text in (('package', 'prepared SKY130A adapter folder'), ('magic', 'Magic executable'), ('netgen', 'Netgen executable'),
                       ('output', 'new folder for the evidence')):
        runner.add_argument('--' + name, required=True, help=text)
    runner.add_argument('--case', action='append', choices=list(CASES), help='run only this case; repeat for more')
    runner.add_argument('--timeout', type=int, default=300, help='seconds allowed for one verification')
    checker = commands.add_parser('check', help='re-read an evidence folder without running tools')
    checker.add_argument('folder')
    args = parser.parse_args(arguments)
    if args.command == 'run':
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        result = run(args)
    else:
        result = {**judge(args.folder), 'refused_challenges': challenge(args.folder)}
    print(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
