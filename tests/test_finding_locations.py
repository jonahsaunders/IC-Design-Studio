"""Map saved verification reports without dropping or guessing a finding."""
import json
import tempfile
import unittest
from pathlib import Path

from icstudio.layout import rect
from icstudio.model import example, uid
from icstudio.physical import connectivity
from icstudio.verification_navigation import FINDING_LIMIT, collect
from tests.repair_cases import MARKERS, cases, cell_of, write_report
from tests.test_silicon import technology


class FindingLocations(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.data = cases(technology())
        self.cid = self.data['cid']

    def report(self, name, rows=None, **options):
        project = self.data[name]['project']
        folder = Path(self.folder.name) / uid()
        write_report(folder, cell_of(project, self.cid)['name'], MARKERS[name] if rows is None else rows, **options)
        return collect(project, self.cid, folder)

    def test_faults_change_only_the_intended_shapes(self):
        from icstudio.model import design_digest
        clean = cell_of(self.data['clean']['project'], self.cid)['shapes']
        self.assertEqual(design_digest(self.data['clean']['project']), self.data['digest'])
        for name in ('spacing', 'width', 'three'):
            shapes = cell_of(self.data[name]['project'], self.cid)['shapes']
            self.assertEqual(shapes[:len(clean)], clean)
            self.assertEqual([s['id'] for s in shapes[len(clean):]], self.data[name]['added'])
        opened = self.data['open']
        self.assertEqual(len(cell_of(opened['project'], self.cid)['shapes']), len(clean) - opened['removed'])
        self.assertEqual([i['net'] for i in connectivity(opened['project'], self.cid)['issues'] if i['code'] == 'LVS.OPEN'], ['Y'])

    def test_real_magic_rows_use_nanometres_and_the_rule_layer(self):
        found = self.report('spacing')
        self.assertEqual([i['bbox'] for i in found][0], [-1640, 600, -1500, 670])
        self.assertEqual({i['message'] for i in found}, {'Metal1 spacing < 140 nm (met1.2)'})
        self.assertEqual({i['rule_text'] for i in found}, {'Metal1 spacing < 28 (met1.2)'})
        by = {s['id']: s for s in cell_of(self.data['spacing']['project'], self.cid)['shapes']}
        for issue in found:
            self.assertEqual({by[i]['layer'] for i in issue['objects']}, {self.data['layer']})
        self.assertEqual(found[3]['object'], self.data['spacing']['added'][0])
        self.assertEqual(found[3]['resolution'], 'exact')

    def test_several_shapes_are_candidates_and_never_one_object(self):
        issue = self.report('spacing')[1]
        self.assertGreater(len(issue['objects']), 1)
        self.assertEqual((issue['object'], issue['resolution']), ('', 'candidates'))

    def test_a_micron_limit_is_read_and_a_wrong_scale_is_not_trusted(self):
        row = MARKERS['width'][0]
        self.assertEqual(self.report('width', [row.replace('< 28 ', '< 0.14um ')])[0]['minimum_nm'], 140)
        wrong = self.report('width', [row], scale='0.01')[0]
        self.assertNotIn('minimum_nm', wrong)
        self.assertEqual(wrong['message'], 'Metal1 width < 28 (met1.1)')

    def test_unreadable_rows_stay_visible(self):
        good = MARKERS['width'][0]
        for row, scale in ((good, 'bad'), (good, 'nan'), (good, '-1'), (good, '0'), ('Metal1 width\t1,2,3', '0.005'),
                           ('Metal1 width\t9,9,1,1', '0.005'), ('Metal1 width', '0.005'), ('a\tb\t1,2,3,4', '0.005')):
            with self.subTest(row=row, scale=scale):
                found = self.report('width', [row, good] if scale == '0.005' else [row], scale=scale)
                self.assertEqual(found[0]['code'], 'MAGIC.UNREADABLE')
                self.assertEqual(found[0]['resolution'], 'unresolved')
                self.assertNotIn('bbox', found[0])
                if scale == '0.005':
                    self.assertEqual(found[1]['code'], 'MAGIC.DRC')

    def test_a_count_without_rows_and_a_long_report_say_so(self):
        self.assertEqual(self.report('clean'), [])
        self.assertIn('counted 3 violations', self.report('clean', [], count=3)[0]['message'])
        found = self.report('width', MARKERS['width'] * (FINDING_LIMIT + 7))
        self.assertEqual(len(found), FINDING_LIMIT + 1)
        self.assertTrue(any(i['code'] == 'MAGIC.LIMIT' and i['message'].startswith('7 more') for i in found))

    def test_a_shape_inside_a_placed_cell_is_not_blamed_on_its_neighbour(self):
        p = example('empty')
        top = p['cells'][0]
        child = {'id': uid(), 'name': 'child', 'ports': [], 'devices': [], 'shapes': [rect('metal1', 0, 0, 100, 100)]}
        p['cells'].append(child)
        top['shapes'] = [rect('metal1', 1000, 0, 100, 100)]
        top['layout_instances'] = [{'id': uid(), 'name': 'U1', 'cell': child['id'], 'x': 900, 'y': 0, 'rotation': 0}]
        write_report(self.folder.name, top['name'], ['Some rule\t180,0,220,20'])
        issue = collect(p, top['id'], self.folder.name)[0]
        self.assertEqual((issue['object'], issue['resolution']), ('', 'candidates'))
        self.assertEqual([i['object'] for i in issue['instances']], [child['shapes'][0]['id']])

    def test_open_net_maps_and_a_damaged_comparison_is_reported(self):
        p = self.data['open']['project']
        folder = Path(self.folder.name) / 'lvs'
        folder.mkdir()
        name = cell_of(p, self.cid)['name']
        # Rows retained from Netgen 1.5.300 for this open, reduced to the net fields.
        (folder / 'lvs.json').write_text(json.dumps([{'name': [name, name], 'badnets': [
            [[['Y', []]], [['Y', []]]], [[['(no matching net)', []]], [['a_80_1366#', []]]], [[['ghost', []]], [['x', []]]]]}]))
        found = collect(p, self.cid, self.folder.name)
        self.assertEqual([(i.get('net', ''), i['resolution']) for i in found], [('Y', 'exact'), ('', 'unresolved'), ('', 'unresolved')])
        for text in ('{truncated', '{}', '[{"name": ["%s"], "badnets": 4}]' % name, '[7]'):
            (folder / 'lvs.json').write_text(text)
            self.assertEqual([i['code'] for i in collect(p, self.cid, self.folder.name)], ['NETGEN.UNREADABLE'], text)


if __name__ == '__main__':
    unittest.main()
