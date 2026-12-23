"""Build placement maps from a synthetic routed DEF and its matching stream.

All geometry here is a labelled fixture. No real routed DEF is part of the repository.
"""
import copy
import json
import tempfile
import unittest
from pathlib import Path

import klayout.db as db

from icstudio import tapeout, tapeout_review
from icstudio import timing_placements as placements
from icstudio.studio_timing import locate
from icstudio.tapeout_review import SUB, sha

TOP = tapeout.DEFAULT_TOP
FLOP, INV, TAP = 'sky130_fd_sc_hd__dfxtp_2', 'sky130_fd_sc_hd__inv_2', 'sky130_fd_sc_hd__tapvpwrvgnd_1'
SIZES = {FLOP: (8280, 2720), INV: (1380, 2720), TAP: (460, 2720)}
# Instance, master, lower left corner of the placed outline in nm, orientation.
ROWS = [('_121_', FLOP, 10120, 19040, 'N'), ('_125_', FLOP, 30360, 21760, 'FS'), ('core/state[0]', FLOP, 50600, 24480, 'S'),
        ('u1', INV, 10120, 40800, 'FN'), ('u2', INV, 20240, 40800, 'W'), ('u3', INV, 30360, 40800, 'E'),
        ('u4', INV, 40480, 40800, 'FW'), ('u5', INV, 50600, 40800, 'FE'), ('tap_1', TAP, 60720, 40800, 'N')]


def def_name(name):
    return name.replace('[', r'\[').replace(']', r'\]')


def routed_def(rows=ROWS, units=1000, top=TOP, nets=None):
    scale = units / 1000
    nets = nets if nets is not None else ['- n1 ( PIN clk ) ( _121_ CLK ) ( _125_ CLK ) + USE SIGNAL + ROUTED met1 ( 100 200 ) ( * 400 )',
                                          r'- n2 ( core/state\[0\] D ) ( u1 Y ) ( u2 A ) ( u3 A ) ( u4 A ) ( u5 A ) + USE SIGNAL']
    lines = ['VERSION 5.8 ;', 'DIVIDERCHAR "/" ;', 'BUSBITCHARS "[]" ;', f'DESIGN {top} ;', f'UNITS DISTANCE MICRONS {units} ;',
             f'DIEAREA ( 0 0 ) ( {161000 * scale:.0f} {111520 * scale:.0f} ) ;', f'COMPONENTS {len(rows)} ;']
    lines += [f'- {def_name(n)} {m} + SOURCE TIMING + PLACED ( {x * scale:.0f} {y * scale:.0f} ) {o} ;' for n, m, x, y, o in rows]
    lines += ['END COMPONENTS', f'NETS {len(nets)} ;', *[n + ' ;' for n in nets], 'END NETS', 'END DESIGN']
    return '\n'.join(lines) + '\n'


def lef():
    out = ['VERSION 5.8 ;', 'UNITS', ' DATABASE MICRONS 1000 ;', 'END UNITS']
    for name, (w, h) in SIZES.items():
        out += [f'MACRO {name}', ' CLASS CORE ;', ' ORIGIN 0 0 ;', f' SIZE {w / 1000} BY {h / 1000} ;', ' SYMMETRY X Y R90 ;', f'END {name}']
    return '\n'.join(out + ['END LIBRARY']) + '\n'


class TimingPlacements(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.root, self.final = self.home / 'evidence', self.home / 'logs/runs/wokwi/final'
        self.write(self.home / 'cells.lef', lef())
        self.gds = self.home / 'fixture.gds'
        self.stream(self.gds)
        self.netlist = f'module {TOP} (clk);\n  input clk;\n  assign x = y;\n' + ''.join(
            f' {m} {chr(92) + n if "[" in n else n} ({", ".join("." + t + "(w)" for t in (("CLK", "D", "Q") if m == FLOP else ("A", "Y")))});\n'
            for n, m, *_ in ROWS if m != TAP) + f' {TAP} tap_1 ();\nendmodule\n'
        self.place()

    @staticmethod
    def write(path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data if isinstance(data, bytes) else data.encode())
        return path

    def stream(self, path):
        """Let KLayout read the DEF with its own reader, then add cell geometry and pins."""
        options = db.LoadLayoutOptions()
        options.lefdef_config.lef_files = [str(self.home / 'cells.lef')]
        options.lefdef_config.read_lef_with_def = False
        source = self.write(self.home / 'reader.def', routed_def(nets=[]))
        layout = db.Layout()
        layout.read(str(source), options)
        out = db.Layout()
        out.dbu = .001
        top, cells = out.create_cell(TOP), {}
        for name, (w, h) in SIZES.items():
            c = cells[name] = out.create_cell(name)
            c.shapes(out.layer(236, 0)).insert(db.Box(0, 0, w, h))
            # Real cells reach past their outline, and not equally on every side.
            c.shapes(out.layer(64, 20)).insert(db.Box(-190, 1305, w + 190, h + 190))
        for inst in layout.top_cell().each_inst():
            if inst.cell.name in cells:
                top.insert(db.CellInstArray(cells[inst.cell.name].cell_index(), inst.trans))
        self.assertEqual(sum(1 for _ in top.each_inst()), len(ROWS))
        pins = top.shapes(out.layer(71, 5))
        for i, name in enumerate(sorted(tapeout_review.PINS)):
            pins.insert(db.Text(name, 1000 + 500 * i, 500))
        top.shapes(out.layer(235, 4)).insert(db.Box(0, 0, 161000, 111520))
        out.write(str(path))

    def place(self, **changes):
        """Write one reviewed run and the build logs that belong to it."""
        self.receipt = dict(schema=1, run='234', attempt='1', repository='owner/uart', commit='1' * 40, manifest='2' * 64)
        workflow = 'https://github.com/owner/uart/actions/runs/234'
        commit = json.dumps(dict(commit='1' * 40, workflow_url=workflow))
        for path, data in ((self.root / SUB / f'{TOP}.gds', self.gds.read_bytes()), (self.root / SUB / f'{TOP}.v', self.netlist),
                           (self.root / SUB / 'commit_id.json', commit), (self.final / f'gds/{TOP}.gds', self.gds.read_bytes()),
                           (self.final / f'nl/{TOP}.nl.v', self.netlist), (self.final / 'commit_id.json', commit)):
            self.write(path, data)
        self.routed = self.write(self.final / f'def/{TOP}.def', routed_def())
        self.bind()
        self.report = dict(commit='1' * 40, manifest='2' * 64, workflow=workflow, attempt='1', checks=dict(source=dict(top=TOP)))

    def bind(self):
        self.receipt['files'] = {p.relative_to(self.root).as_posix(): sha(p) for p in self.root.rglob('*')
                                 if p.is_file() and p.name != 'receipt.json'}
        self.write(self.root / 'receipt.json', json.dumps(self.receipt))

    def build(self, text=None):
        if text is not None:
            self.routed.write_text(text)
        return placements.build_map(self.report, self.root, self.routed)

    def refuse(self, words, text=None):
        with self.assertRaisesRegex(ValueError, words):
            self.build(text)

    def test_every_orientation_agrees_with_an_independent_def_reader(self):
        before = {p: p.read_bytes() for p in self.home.rglob('*') if p.is_file()}
        mapping = self.build()
        self.assertEqual({r['path']: r['orientation'] for r in mapping['instances']}, {n: o for n, m, _, _, o in ROWS if m != TAP})
        self.assertEqual((mapping['producer']['binding'], mapping['producer']['unconnected']), ('final folder', 1))
        self.assertEqual({p: p.read_bytes() for p in before}, before)
        row = next(r for r in mapping['instances'] if r['path'] == '_121_')
        self.assertEqual((row['bounds'], row['terminals']), ([9.93, 19.04, 18.59, 21.95], ['CLK', 'D', 'Q']))

    def test_timing_steps_of_one_cell_type_resolve_to_their_own_instance(self):
        mapping = self.build()
        stream = tapeout_review.stream_check(self.root / SUB / f'{TOP}.gds', TOP)
        build = mapping['identity']
        seen = []
        for path in ('_121_', '_125_', 'core/state[0]'):
            stage = dict(pin=def_name(path) + '/D', cell=FLOP)
            found = locate(stage, stream['labels_um'], stream['placements_um'], mapping, build)
            self.assertEqual((found['state'], found['instance']['path']), ('exact', path), found['reason'])
            seen.append(tuple(found['instance']['bounds']))
            self.assertEqual(locate(stage, [], stream['placements_um'])['state'], 'candidates')
        self.assertEqual(len(set(seen)), 3)

    def test_units_are_converted_and_must_match_the_stream(self):
        fine = self.build(routed_def(units=2000))
        coarse = self.build(routed_def(units=1000))
        self.assertEqual(fine['instances'], coarse['instances'])
        self.refuse('does not confirm', routed_def().replace('MICRONS 1000', 'MICRONS 2000'))
        self.refuse('off the final layout grid', routed_def().replace('MICRONS 1000', 'MICRONS 3000'))
        self.refuse('one distance unit', routed_def().replace('UNITS', '# UNITS'))

    def test_def_that_disagrees_with_the_netlist_or_stream_is_refused(self):
        def edit(index, **values):
            rows = [list(r) for r in ROWS]
            for k, v in values.items():
                rows[index]['name master x y orientation'.split().index(k)] = v
            return routed_def(rows)
        self.refuse('does not confirm _121_', edit(0, x=10580))
        self.refuse('does not confirm _121_', edit(0, orientation='FN'))
        self.refuse('lists _121_ as', edit(0, master=INV))
        self.refuse('no placement for _121_', edit(0, name='other').replace('( _121_ CLK )', ''))
        self.refuse('share one position', edit(1, x=ROWS[0][2], y=ROWS[0][3], orientation='N'))
        self.refuse('lists an instance twice', edit(1, name='_121_').replace('( _125_ CLK )', ''))
        self.refuse('terminal of _121_', routed_def(nets=['- n ( _121_ SCD )']))
        self.refuse('unknown instance', routed_def(nets=['- n ( ghost D )']))
        self.refuse('states 9 records', routed_def().replace('- u1 ' + INV, '# - u1 ' + INV))
        self.refuse('no single supported placement', routed_def().replace('+ PLACED ( 10120 19040 ) N', '+ UNPLACED'))
        self.refuse('describes other', routed_def(top='other'))

    def test_files_of_another_run_are_refused(self):
        for name in (f'gds/{TOP}.gds', f'nl/{TOP}.nl.v', 'commit_id.json'):
            with self.subTest(name):
                path = self.final / name
                kept = path.read_bytes()
                path.write_bytes(kept + b'\n')
                self.refuse('not next to the reviewed')
                path.unlink()
                self.refuse('not next to the reviewed')
                path.write_bytes(kept)
        for key in ('commit', 'manifest', 'attempt', 'workflow'):
            with self.subTest(key):
                report = copy.deepcopy(self.report)
                report[key] = 'other'
                with self.assertRaisesRegex(ValueError, 'another review'):
                    placements.build_map(report, self.root, self.routed)
        self.routed.unlink()
        self.refuse('Missing routed DEF')
        (self.root / SUB / f'{TOP}.gds').write_bytes(b'changed')
        self.refuse('Evidence checksum changed')

    def test_a_def_inside_the_evidence_needs_its_receipt_entry(self):
        self.routed = self.write(self.root / f'placement/{TOP}.def', routed_def())
        self.refuse('receipt does not cover')
        self.bind()
        self.assertEqual(self.build()['producer']['binding'], 'receipt')
        self.refuse('receipt does not cover', routed_def() + '\n')

    def test_saved_maps_reload_and_edits_or_swaps_are_refused(self):
        mapping = self.build()
        path = self.home / 'map.json'

        def load(value, report=None):
            path.write_text(json.dumps(value))
            return placements.load_map(path, report or self.report, self.root)
        self.assertEqual(load(mapping), mapping)
        edited = copy.deepcopy(mapping)
        a, b = edited['instances'][:2]
        a['bounds'], b['bounds'] = b['bounds'], a['bounds']
        with self.assertRaisesRegex(ValueError, 'edited'):
            load(edited)
        with self.assertRaisesRegex(ValueError, 'another build'):
            load(mapping, {**self.report, 'attempt': '2'})
        self.receipt['files'][SUB + TOP + '.gds'] = '0' * 64
        self.write(self.root / 'receipt.json', json.dumps(self.receipt))
        with self.assertRaisesRegex(ValueError, 'different layout'):
            load(mapping)

    def test_command_writes_a_map_that_loads(self):
        out = self.home / 'out.json'
        review = self.write(self.home / 'review.json', json.dumps(self.report))
        placements.main([str(review), str(self.root), str(self.routed), str(out)])
        self.assertEqual(placements.load_map(out, self.report, self.root), self.build())


if __name__ == '__main__':
    unittest.main()
