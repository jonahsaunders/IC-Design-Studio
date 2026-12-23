"""The repair checker must reject every way a verdict could be wrong.

The reports here are labelled fixtures. Only gui_repair_verification.py run, with real
Magic and Netgen, produces physical evidence.
"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from icstudio.interchange import export_layout
from icstudio.layout import rect
from icstudio.layout_repair import preview, preview_open
from icstudio.model import clone, design_digest, file_digest, save_project
from icstudio.physical import connectivity
from icstudio.verification_navigation import collect
from tests import gui_repair_verification as proof
from tests.repair_cases import MARKERS, cell_of, write_report
from tests.test_two_stage_opamp import technology

NETLIST = ('* fixture\n.subckt custom_inverter A Y VPWR VGND\nX0 Y A VGND VGND sky130_fd_pr__nfet_01v8 ad=0.8 w=1 l=0.15\n'
           'X1 {drain} A VPWR VPWR sky130_fd_pr__pfet_01v8 ad=1.6 w=2 l=0.15\n.ends\n')
MATCH = 'Final result: Circuits match uniquely.\n'


class RepairEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.source = Path(folder.name) / 'evidence'
        manifest = dict(schema=1, kind='studio-repair-verification', studio='fixture', cases={})
        for name in ('inverter-spacing', 'inverter-open'):
            want = proof.CASES[name]
            clean, cid = proof.clean_layout('inverter', technology())
            fault = clone(clean)
            fault['revision'] += 1
            proof.seed(fault, cid, want)
            repaired = clone(fault)
            repaired['revision'] += 1
            shapes = cell_of(repaired, cid)['shapes']
            if want['kind'] == 'spacing':
                with tempfile.TemporaryDirectory() as tmp:
                    write_report(tmp, 'custom_inverter', MARKERS['spacing'])
                    edit = preview(fault, cid, collect(fault, cid, tmp)[1])
                shapes[shapes.index(edit['original'])] = edit['proposed']
                box = [-1500, 740, -500, 1110]
            else:
                edit = preview_open(fault, cid, next(i for i in connectivity(fault, cid)['issues'] if i['code'] == 'LVS.OPEN'))
                shapes.append(edit['proposed'])
                box = [1480, 2660, 1820, 3940]
            record = manifest['cases'][name] = dict(states={}, preview=box)
            for state, project in zip(proof.STATES, (clean, fault, repaired, fault, repaired)):
                record['states'][state] = cls.write(cls.source / name / state, project, cid, want,
                                                    state in ('fault', 'undone'))
        (cls.source / 'manifest.json').write_text(json.dumps(manifest))

    @staticmethod
    def write(folder, project, cid, want, broken):
        spacing, opened = broken and want['kind'] == 'spacing', broken and want['kind'] == 'open'
        for part in ('drc', 'lvs', 'lvs-extraction'):
            (folder / part).mkdir(parents=True, exist_ok=True)
        save_project(project, folder / 'input.icproj')
        export_layout(project, folder / 'layout.gds')
        rows = MARKERS['spacing'] if spacing else []
        texts = {'schematic.spice': f"* revision {project['revision']}\n" + NETLIST.format(drain='Y'),
                 'drc/findings.tsv': ''.join(r + '\n' for r in rows),
                 'drc/console.log': f'STUDIO_DRC_COUNT {len(rows)}\nSTUDIO_MAGIC_SCALE 0.005\n',
                 'lvs/lvs.log': 'Final result: Netlists do not match.\n' if opened else MATCH,
                 'lvs-extraction/extracted.spice': NETLIST.format(drain='a_1_2#' if opened else 'Y')}
        for name, text in texts.items():
            (folder / name).write_text(text)
        files = {n: file_digest(folder / n) for n in proof.FILES if n not in ('report.json', 'drc/findings.tsv')}
        stages = [dict(name='preflight', status='passed', evidence=dict(assets={'deck': 'd' * 64}, tools={
                      'magic': dict(path='/m', sha256='a' * 64), 'netgen': dict(path='/n', sha256='b' * 64)})),
                  dict(name='layout_export', status='passed'), dict(name='drc', status='failed' if spacing else 'passed'),
                  dict(name='lvs_extraction', status='passed'), dict(name='lvs', status='failed' if opened else 'passed'),
                  dict(name='integrity', status='passed', evidence=dict(files=files))]
        report = dict(cell_name='custom_inverter', design_hash=design_digest(project), magic_drc_style='drc(full)', stages=stages)
        (folder / 'report.json').write_text(json.dumps(report))
        return {n: file_digest(folder / n) for n in proof.FILES}

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name) / 'evidence'
        shutil.copytree(self.source, self.root)
        self.manifest = json.loads((self.root / 'manifest.json').read_text())

    def rebind(self, case, state, name, text=None, report=None):
        """Change one file and every checksum that covers it, as a careful forger would."""
        folder = self.root / case / state
        if text is not None:
            (folder / name).write_text(text)
        data = json.loads((folder / 'report.json').read_text())
        recorded = data['stages'][-1]['evidence']['files']
        if name in recorded:
            recorded[name] = file_digest(folder / name)
        if report:
            report(data)
        (folder / 'report.json').write_text(json.dumps(data))
        self.manifest['cases'][case]['states'][state] = {n: file_digest(folder / n) for n in proof.FILES}
        self.save()

    def save(self):
        (self.root / 'manifest.json').write_text(json.dumps(self.manifest))

    def refuse(self, words):
        with self.assertRaisesRegex(ValueError, words):
            proof.judge(self.root)

    def edit_layout(self, case, state, change):
        from icstudio.model import load_project
        folder = self.root / case / state
        project = load_project(folder / 'input.icproj')
        change(next(c for c in project['cells'] if c['name'] == 'custom_inverter'))
        save_project(project, folder / 'input.icproj')
        export_layout(project, folder / 'layout.gds')
        self.rebind(case, state, 'layout.gds')
        self.rebind(case, state, 'input.icproj', report=lambda r: r.update(design_hash=design_digest(project)))

    def test_complete_fixture_is_accepted_and_missing_cases_are_named(self):
        result = proof.judge(self.root)
        self.assertEqual([c['case'] for c in result['cases']], ['inverter-spacing', 'inverter-open'])
        self.assertEqual(result['missing'], ['amplifier-open', 'amplifier-spacing'])
        self.assertIn('No density', result['scope'])
        self.assertEqual(len(proof.challenge(self.root)), 3)

    def test_missing_and_changed_files(self):
        for name in proof.FILES:
            with self.subTest(name):
                path = self.root / 'inverter-spacing/repaired' / name
                kept = path.read_bytes()
                path.unlink()
                self.refuse('Missing repaired/' + name)
                path.write_bytes(kept + b'\n')
                self.refuse('Changed after the run')
                path.write_bytes(kept)
        del self.manifest['cases']['inverter-open']['states']['undone']
        self.save()
        self.refuse('all five states')

    def test_verdicts_must_follow_from_the_logs(self):
        self.rebind('inverter-spacing', 'repaired', 'drc/console.log', 'STUDIO_DRC_COUNT 1\nSTUDIO_MAGIC_SCALE 0.005\n')
        self.refuse('disagrees with its findings')
        self.rebind('inverter-spacing', 'repaired', 'drc/console.log', 'STUDIO_MAGIC_SCALE 0.005\n')
        self.refuse('no single DRC count')
        self.setUp()
        for text in ('Final result: Netlists do not match.\n', MATCH + 'Property errors were found.\n', ''):
            self.rebind('inverter-open', 'repaired', 'lvs/lvs.log', text)
            self.refuse('own logs do not support')
        # A repair that still fails, reported honestly, is not a pass either.
        self.rebind('inverter-open', 'repaired', 'lvs/lvs.log', report=lambda r: r['stages'][4].update(status='failed'))
        self.refuse('gave DRC passed and LVS failed')

    def test_other_rules_places_tools_and_designs(self):
        moved = MARKERS['spacing'][0].replace('-328,120,-300,134', '9000,9000,9010,9010') + '\n'
        other = MARKERS['width'][0] + '\n'
        for text in (moved, other, MARKERS['spacing'][0] + '\n' + other):
            self.rebind('inverter-spacing', 'fault', 'drc/findings.tsv', text)
            self.refuse('another rule or place')
        self.setUp()
        self.rebind('inverter-spacing', 'repaired', 'report.json',
                    report=lambda r: r['stages'][0]['evidence']['tools']['magic'].update(sha256='c' * 64))
        self.refuse('used other tools')
        self.setUp()
        self.rebind('inverter-spacing', 'repaired', 'report.json', report=lambda r: r.update(design_hash='0' * 64))
        self.refuse('reports another design')
        self.setUp()
        self.rebind('inverter-open', 'repaired', 'schematic.spice', NETLIST.format(drain='A'))
        self.refuse('used other tools, rules or schematic')
        self.setUp()
        self.rebind('inverter-open', 'repaired', 'lvs-extraction/extracted.spice', NETLIST.format(drain='VPWR'))
        self.refuse('extracts another circuit')

    def test_extra_geometry_and_incomplete_undo(self):
        layer = proof.CASES['inverter-open']['layer']

        def add(cell):
            cell['shapes'].append(rect(layer, 6000, 6000, 1000, 1000))
        for state, words in (('fault', 'not the described one'), ('repaired', 'outside its preview'),
                             ('undone', 'undo did not restore'), ('redone', 'redo did not restore')):
            with self.subTest(state):
                self.setUp()
                self.edit_layout('inverter-open', state, add)
                self.refuse(words)

    def test_repair_must_really_fix_the_cause(self):
        # Reports claim a clean result, but the drawing still has the fault.
        for case, words in (('inverter-spacing', 'KLayout measures other spacing'), ('inverter-open', 'KLayout finds other connections')):
            with self.subTest(case):
                self.setUp()

                def undo_most(cell):
                    if case == 'inverter-open':
                        cell['shapes'][-1]['points'][-1][1] -= 700  # The new route stops short.
                    else:
                        shape = next(s for s in cell['shapes'] if [-1500, 810] in s['points'])
                        shape['points'] = [[x, y - 40] for x, y in shape['points']]  # 100 nm, not 140.
                for state in ('repaired', 'redone'):
                    self.edit_layout(case, state, undo_most)
                self.refuse(words)

    def test_commands_explain_themselves(self):
        script = Path(proof.__file__)
        shown = subprocess.run([sys.executable, str(script), '--help'], capture_output=True, text=True, timeout=60)
        self.assertEqual(shown.returncode, 0, shown.stderr)
        self.assertIn('--package PDK --magic MAGIC --netgen NETGEN', shown.stdout)
        checked = subprocess.run([sys.executable, str(script), 'check', str(self.root)], capture_output=True, text=True, timeout=120)
        self.assertEqual(checked.returncode, 0, checked.stderr)
        self.assertEqual(json.loads(checked.stdout)['status'], 'passed')


if __name__ == '__main__':
    unittest.main()
