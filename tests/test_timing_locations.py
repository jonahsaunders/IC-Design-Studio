"""Tell apart timing steps that use the same standard cell."""
import copy
import json
import unittest
from pathlib import Path

from icstudio.studio_timing import check_map, identity, locate, resolve, split_pin

ARCHIVE = Path(__file__).resolve().parents[1] / 'docs/validation/sky26e-uart-paths-2026-12-11.json'
MASTER = 'sky130_fd_sc_hd__dfxtp_2'


class TimingLocations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads(ARCHIVE.read_text(encoding='utf-8'))
        steps = [s for corner in cls.report['checks']['paths'].values() for kind in ('setup', 'hold') for s in corner[kind]['steps']]
        cls.first, cls.second = (next(s for s in steps if s['pin'] == pin) for pin in ('_121_/D', '_125_/D'))

    def setUp(self):
        # Synthetic positions. The archive keeps no instance placements.
        self.boxes = [[10.0, 20.0, 18.28, 22.72], [30.0, 20.0, 38.28, 22.72]]
        self.placements = [[MASTER, *b] for b in self.boxes] + [['sky130_fd_sc_hd__inv_2', 0, 0, 1.38, 2.72]]
        self.build = identity(self.report)
        self.map = {'schema': 1, 'kind': 'studio-timing-placements', 'units': 'um', 'identity': dict(self.build),
                    'instances': [dict(path=p, master=MASTER, orientation=o, bounds=b, terminals=['CLK', 'D', 'Q'])
                                  for p, o, b in (('_121_', 'N', self.boxes[0]), ('_125_', 'FS', self.boxes[1]))]}

    def find(self, stage, mapping=None, **options):
        options.setdefault('build', self.build)
        return locate(stage, options.pop('labels', []), options.pop('placements', self.placements), mapping, **options)

    def test_archived_steps_share_a_master_and_stay_approximate_without_a_map(self):
        self.assertEqual((self.first['cell'], self.second['cell']), (MASTER, MASTER))
        for stage in (self.first, self.second):
            found = self.find(stage)
            self.assertEqual((found['state'], found['instance'], found['boxes']), ('candidates', None, self.boxes))
            self.assertIn('no instance placement map', found['reason'])

    def test_a_map_of_the_same_build_separates_them(self):
        for stage, path, box in ((self.first, '_121_', self.boxes[0]), (self.second, '_125_', self.boxes[1])):
            found = self.find(stage, self.map)
            self.assertEqual((found['state'], found['instance']['path'], found['boxes']), ('exact', path, [box]))
        self.assertEqual(found['instance']['orientation'], 'FS')

    def test_another_build_is_never_used(self):
        for key in self.build:
            changed = copy.deepcopy(self.map)
            changed['identity'][key] = 'other'
            with self.subTest(key):
                found = self.find(self.first, changed)
                self.assertEqual((found['state'], len(found['boxes'])), ('candidates', 2))
                self.assertIn('another build', found['reason'])
        self.assertEqual(self.find(self.first, self.map, build=None)['state'], 'candidates')

    def test_disagreement_with_timing_or_the_final_layout_is_not_exact(self):
        def edit(**values):
            changed = copy.deepcopy(self.map)
            changed['instances'][0].update(values)
            return changed
        duplicate = copy.deepcopy(self.map)
        duplicate['instances'].append(copy.deepcopy(duplicate['instances'][0]))
        for mapping, words in ((edit(master='sky130_fd_sc_hd__dfxtp_1'), 'timing reports'), (edit(terminals=['Q']), 'no terminal D'),
                               (edit(path='_999_'), 'no instance _121_'), (edit(bounds=[11.0, 20.0, 19.28, 22.72]), 'final layout'),
                               (duplicate, '2 times')):
            with self.subTest(words):
                found = self.find(self.first, mapping)
                self.assertEqual((found['state'], found['instance']), ('candidates', None))
                self.assertIn(words, found['reason'])
        gone = self.find(self.first, self.map, placements=[])
        self.assertEqual((gone['state'], gone['boxes']), ('missing', []))

    def test_escaped_and_hierarchical_names(self):
        self.assertEqual(split_pin('clk'), ('', 'clk'))
        self.assertEqual(split_pin('core/u1/D'), ('core/u1', 'D'))
        self.assertEqual(split_pin(r'data\[3\]$_DFF_P_/Q'), ('data[3]$_DFF_P_', 'Q'))
        self.assertEqual(split_pin(r'core\/u1/D'), ('core/u1', 'D'))
        self.map['instances'][0]['path'] = r'\data[3]$_DFF_P_ '
        self.assertEqual(self.find({**self.first, 'pin': r'data\[3\]$_DFF_P_/D'}, self.map)['state'], 'exact')
        # Two spellings of one plain name are a collision, not a choice.
        self.map['instances'][0]['path'], self.map['instances'][1]['path'] = 'core/u1', r'core\/u1'
        self.assertIn('2 times', self.find({**self.first, 'pin': 'core/u1/D'}, self.map)['reason'])

    def test_top_pins_use_labels_only(self):
        stage = {'pin': 'clk', 'cell': 'in'}
        self.assertEqual(self.find(stage, self.map, labels=[['clk', 1, 2]])['state'], 'port')
        for labels in ([], [['clk', 1, 2], ['clk', 3, 4]]):
            found = self.find(stage, self.map, labels=labels)
            self.assertEqual((found['state'], found['boxes']), ('missing', []))
        self.assertEqual(resolve(self.first, [], self.placements), (None, self.boxes))

    def test_invalid_maps_are_rejected(self):
        check_map(self.map)
        def changed(fn):
            m = copy.deepcopy(self.map)
            fn(m)
            return m
        bad = [None, {}, changed(lambda m: m.update(schema=2)), changed(lambda m: m.update(units='nm')), changed(lambda m: m.update(instances=[])),
               changed(lambda m: m['identity'].pop('commit')), changed(lambda m: m['identity'].update(commit='')),
               changed(lambda m: m['instances'][0].update(orientation='R45')), changed(lambda m: m['instances'][0].update(bounds=[1, 2, 0, 3])),
               changed(lambda m: m['instances'][0].update(bounds=[1, 2, float('nan'), 3])), changed(lambda m: m['instances'][0].pop('terminals'))]
        for i, mapping in enumerate(bad):
            with self.subTest(i), self.assertRaises(ValueError):
                check_map(mapping)
        with self.assertRaises(ValueError):
            identity({'commit': 'a'})

    def test_lookup_never_changes_its_evidence(self):
        before = json.dumps([self.report, self.map, self.placements])
        self.find(self.first, self.map)
        self.assertEqual(json.dumps([self.report, self.map, self.placements]), before)


if __name__ == '__main__':
    unittest.main()
