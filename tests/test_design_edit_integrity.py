"""Editing, checking and exchange must keep the circuit a user drew."""
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from icstudio import capture_ops, design_ops, editor_ops, interchange, layout, simulation, wiring
from icstudio.model import clone, device, erc, example, uid, validate


def network(rnd, wired):
    """A random resistor network that is wider than the symbol coordinate limit."""
    p = example('empty')
    c = p['cells'][0]
    c['devices'] = [device('V', 'V1', 0, 0, nets={'p': 'n0', 'n': '0'}, value='1.2')]
    nets = ['0']+[f'n{i}' for i in range(5)]
    for i in range(1, 5):
        c['devices'].append(device('R', f'Rb{i}', i*200, 0, nets={'p': f'n{i-1}', 'n': f'n{i}'}, value=f'{rnd.randint(1, 9)}k'))
    for i in range(6):
        a, b = rnd.sample(nets, 2)
        c['devices'].append(device('R', f'R{i}', i*200, 300, nets={'p': a, 'n': b}, value=f'{rnd.randint(1, 9)}k'))
    if wired:
        wiring.migrate(c, p)
    return validate(p)


def voltages(p):
    result = simulation.run(p, p['top'], {**p['analysis'], 'type': 'op'})
    return {name: values[0] for name, values in result['traces'].items()}


class CellExtractionTests(unittest.TestCase):
    def test_operating_point_is_unchanged(self):
        rnd = random.Random(3)
        moved = 0
        for case in range(30):
            p = network(rnd, case % 2)
            before = voltages(p)
            resistors = [d for d in p['cells'][0]['devices'] if d['kind'] == 'R']
            capture_ops.make_cell(p, p['top'], [d['id'] for d in rnd.sample(resistors, 3)], 'block')
            validate(p)
            after = voltages(p)
            for name in before.keys() & after.keys():
                self.assertAlmostEqual(after[name], before[name], places=9, msg=f'case {case} net {name}')
            self.assertTrue({'n0', '0'} & {*after, '0'})
            moved += next(d for d in p['cells'][0]['devices'] if d['kind'] == 'X')['y'] > 400
        self.assertGreater(moved, 0, 'The wide-selection path was not exercised')


class FlattenTests(unittest.TestCase):
    def test_array_with_internal_nets(self):
        p = example('empty')
        c = p['cells'][0]
        leaf = dict(id=uid(), name='leaf', ports=[], devices=[], shapes=[layout.rect('metal1', 0, 0, 500, 500, net='a')])
        p['cells'].append(leaf)
        instance = dict(id=uid(), name='I0', cell=leaf['id'], x=0, y=0, nx=2, ny=1, a=[1000, 0], b=[0, 0])
        c['layout_instances'] = [instance]
        validate(p)
        editor_ops.flatten_instances(p, c['id'], [instance['id']])
        self.assertEqual({s['net'] for s in c['shapes']}, {'I0[0][0]/a', 'I0[1][0]/a'})
        self.assertFalse(c['layout_instances'])

    def test_long_paths_stay_distinct_and_valid(self):
        names = {editor_ops.flattened_net('I[0,%d]/' % i+'x'*140) for i in range(3)}
        self.assertEqual(len(names), 3)
        self.assertTrue(all(len(name) <= 128 for name in names))


class CheckTests(unittest.TestCase):
    def test_off_grid_hole_is_reported(self):
        p = example('empty')
        shape = layout.rect('metal1', 0, 0, 5000, 5000)
        shape.update(kind='polygon', points=[[0, 0], [0, 5000], [5000, 5000], [5000, 0]],
                     holes=[[[2000, 2000], [3000, 2000], [3000, 3000], [2000, 3000]]])
        p['cells'][0]['shapes'] = [shape]
        self.assertEqual(layout.drc(p, p['top']), [])
        shape['holes'][0][0] = [2001, 2000]
        self.assertIn('GRID', {i['code'] for i in layout.drc(p, p['top'])})

    def test_linked_instance_counts_as_layout(self):
        p = example('inverter')
        c = p['cells'][0]
        nmos = next(d for d in c['devices'] if d['kind'] == 'NMOS')
        leaf = dict(id=uid(), name='leaf', ports=[], devices=[], shapes=[])
        p['cells'].append(leaf)
        c['layout_instances'] = [dict(id=uid(), name='I0', cell=leaf['id'], x=0, y=0, device_id=nmos['id'])]
        self.assertNotIn(nmos['id'], {i['object'] for i in layout.mapping_audit(p, c['id'])})

    def test_reserved_ground_name(self):
        p = example('empty')
        c = p['cells'][0]
        c['devices'] = [device('V', 'V1', nets={'p': 'in', 'n': '0'}),
                        device('R', 'R1', nets={'p': 'in', 'n': 'GND'}), device('R', 'R2', nets={'p': 'GND', 'n': '0'})]
        codes = lambda: [i['code'] for i in erc(p)]
        self.assertEqual(codes().count('ERC.GROUND.NAME'), 1)
        # A child port called GND is safe while the parent connects it to net 0.
        child = dict(id=uid(), name='divider', ports=['IN', 'GND'], shapes=[],
                     devices=[device('R', 'RA', nets={'p': 'IN', 'n': 'GND'})])
        p['cells'].append(child)
        c['devices'] = [c['devices'][0], device('X', 'X1', cell=child['id'], nets={'IN': 'in', 'GND': '0'})]
        self.assertNotIn('ERC.GROUND.NAME', codes())
        c['devices'][1]['nets']['GND'] = 'sense'
        c['devices'].append(device('R', 'RS', nets={'p': 'sense', 'n': '0'}))
        self.assertIn('ERC.GROUND.NAME', codes())


class ExportTests(unittest.TestCase):
    def test_shared_spice_name_is_explained(self):
        p = example('empty')
        p['cells'][0]['devices'] = [device('R', 'A', nets={'p': 'x', 'n': '0'}), device('R', 'R_A', nets={'p': 'x', 'n': '0'})]
        with self.assertRaisesRegex(ValueError, 'A and R_A would share the SPICE name R_A'):
            interchange.spice(p)

    def bus_project(self):
        p = example('empty')
        child = dict(id=uid(), name='term', ports=['d[1:0]'], shapes=[], devices=[
            device('R', 'R0', nets={'p': 'd[0]', 'n': '0'}), device('R', 'R1', nets={'p': 'd[1]', 'n': '0'})])
        p['cells'].append(child)
        p['cells'][0]['devices'] = [device('X', 'X1', cell=child['id'], nets={'d[1:0]': 'a,b'}),
                                    device('R', 'RA', nets={'p': 'a', 'n': 'b'})]
        return validate(p)

    def test_verilog_connects_each_bus_bit(self):
        p = self.bus_project()
        text = design_ops.verilog(p)
        self.assertIn(r'module term(\d[1] , \d[0] );', text)
        self.assertIn(r'.\d[1] (a), .\d[0] (b)', text)
        if compiler := shutil.which('iverilog'):
            with tempfile.TemporaryDirectory() as folder:
                source = Path(folder)/'design.v'
                source.write_text(text)
                run = subprocess.run([compiler, '-g2012', '-Wall', '-o', str(source.with_suffix('.out')), str(source)],
                                     capture_output=True, text=True)
                self.assertEqual(run.returncode, 0, run.stderr)

    def test_verilog_rejects_connections_it_cannot_express(self):
        p = self.bus_project()
        p['global_nets'] = ['VDD']
        for cell in p['cells']:
            cell['devices'].append(device('R', 'RV', nets={'p': 'VDD', 'n': '0'}))
        with self.assertRaisesRegex(ValueError, 'no global nets'):
            design_ops.verilog(validate(clone(p)))


if __name__ == '__main__':
    unittest.main()
