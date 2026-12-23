"""Preview repairs for process-deck findings on isolated copies."""
import tempfile
import unittest
from pathlib import Path

from icstudio.layout import kdb, polygon, rect
from icstudio.layout_repair import RECHECK, measure, measure_open, preview, preview_open
from icstudio.physical import connectivity
from icstudio.model import clone, design_digest, uid
from icstudio.verification_navigation import collect
from tests.repair_cases import MARKERS, cases, cell_of, write_report
from tests.test_silicon import technology


class DeckRepairs(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.data = cases(technology())
        self.cid = self.data['cid']

    def findings(self, project, rows):
        folder = Path(self.folder.name) / uid()
        write_report(folder, cell_of(project, self.cid)['name'], rows)
        return collect(project, self.cid, folder)

    def applied(self, project, repair):
        changed = clone(project)
        shapes = cell_of(changed, self.cid)['shapes']
        shapes[shapes.index(repair['original'])] = repair['proposed']
        return changed

    def test_every_marker_of_one_gap_gives_the_same_checked_move(self):
        case = self.data['spacing']
        before = design_digest(case['project'])
        proposals = []
        for issue in self.findings(case['project'], MARKERS['spacing']):
            marker = measure(case['project'], issue)
            self.assertEqual((marker['code'], marker['measured_nm'], marker['minimum_nm']), ('SPACE', 70, 140))
            self.assertEqual(marker['object'], '')
            repair = preview(case['project'], self.cid, issue)
            self.assertEqual(repair['origin'], before)
            self.assertEqual(repair['recheck'], RECHECK)
            proposals.append((repair['original']['id'], repair['proposed']['points']))
        self.assertEqual(proposals, [(case['added'][0], [[-1500, 810], [-500, 1110]])] * 4)
        self.assertEqual(design_digest(case['project']), before)

    def test_width_changes_one_shape_and_meets_the_deck_limit(self):
        case = self.data['width']
        issue = self.findings(case['project'], MARKERS['width'])[0]
        repair = preview(case['project'], self.cid, issue)
        after = self.applied(case['project'], repair)
        old, new = (cell_of(p, self.cid)['shapes'] for p in (case['project'], after))
        self.assertEqual([a['id'] for a, b in zip(old, new) if a != b], case['added'])
        self.assertTrue(kdb().Region(polygon(repair['proposed'])).width_check(140).is_empty())

    def test_a_middle_neighbour_moves_neither_into_the_next_violation(self):
        case = self.data['three']
        moved = {preview(case['project'], self.cid, i)['original']['id'] for i in self.findings(case['project'], MARKERS['three'])}
        self.assertEqual(moved, {case['added'][0], case['added'][2]})

    def test_a_blocked_edit_respects_the_other_deck_limits(self):
        case = self.data['width']
        cell = cell_of(case['project'], self.cid)
        # 150 nm away on both sides: legal now, too close after either edge grows.
        for y in (1250, 550):
            cell['shapes'].append(rect(self.data['layer'], 3000, y, 1000, 300))
        issue = self.findings(case['project'], MARKERS['width'])[0]
        with self.assertRaisesRegex(ValueError, 'another layout finding'):
            preview(case['project'], self.cid, issue)

    def test_stale_locked_unsupported_and_unlocated_findings_are_refused(self):
        case = self.data['spacing']
        project = case['project']
        issue = self.findings(project, MARKERS['spacing'])[3]
        with self.assertRaisesRegex(ValueError, 'Unlock'):
            preview(project, self.cid, issue, {self.data['layer']})
        with self.assertRaisesRegex(ValueError, 'Open the cell'):
            preview(project, 'other', issue)
        edited = clone(project)
        cell_of(edited, self.cid)['shapes'].append(rect(self.data['layer'], 9000, 0, 400, 400))
        with self.assertRaisesRegex(ValueError, 'another revision'):
            preview(edited, self.cid, issue)
        other = self.findings(project, ['Metal2 minimum area < 2704 (met2.6)\t680,180,699,300'])[0]
        with self.assertRaisesRegex(ValueError, 'no reviewed repair'):
            preview(project, self.cid, other)
        empty = self.findings(project, ['Metal1 spacing < 28 (met1.2)\t2000,2000,2010,2010'])[0]
        with self.assertRaisesRegex(ValueError, 'do not reproduce'):
            preview(project, self.cid, empty)

    def test_a_marker_across_two_gaps_is_ambiguous(self):
        case = self.data['three']
        # One box across the middle square touches both of its gaps.
        issue = self.findings(case['project'], ['Metal1 spacing < 28 (met1.2)\t680,200,792,280'])[0]
        with self.assertRaisesRegex(ValueError, '2 edge pairs'):
            preview(case['project'], self.cid, issue)

    def test_generated_routes_are_never_moved(self):
        case = self.data['spacing']
        cell_of(case['project'], self.cid)['shapes'][-1]['generated_route'] = True
        issue = self.findings(case['project'], MARKERS['spacing'])[3]
        with self.assertRaisesRegex(ValueError, 'Edit its owner'):
            preview(case['project'], self.cid, issue)


class OpenRepairs(unittest.TestCase):
    def setUp(self):
        self.data = cases(technology())
        self.cid = self.data['cid']

    def finding(self, project, net='Y'):
        return {'code': 'NETGEN.NET', 'message': 'Net ' + net, 'net': net, 'cell_id': self.cid, 'object': '',
                'source': 'lvs/lvs.json', 'source_design_hash': design_digest(project)}

    def codes(self, project):
        return sorted(i['code'] for i in connectivity(project, self.cid)['issues'])

    def test_a_cut_is_patched_across_the_gap_and_nothing_else_changes(self):
        case = self.data['cut']
        project = case['project']
        before = design_digest(project)
        marker = measure_open(project, self.cid, self.finding(project))
        self.assertEqual((marker['bbox'], marker['disconnected_groups']), (case['gap'], 2))
        repair = preview_open(project, self.cid, self.finding(project))
        added = repair['proposed']
        self.assertEqual((added['width'], added['points'], added['layer'], added['net']),
                         (340, [[1650, 2830], [1650, 3770]], self.data['layer'], 'Y'))
        self.assertIsNone(repair['original'])
        self.assertEqual(repair['recheck'], RECHECK)
        self.assertEqual(design_digest(project), before)
        fixed = clone(project)
        cell_of(fixed, self.cid)['shapes'].append(added)
        self.assertEqual(self.codes(project), ['LVS.OPEN'])
        self.assertEqual(self.codes(fixed), [])

    def test_the_route_goes_around_another_net(self):
        project = self.data['cut']['project']
        blocker = rect(self.data['layer'], 1200, 3200, 900, 150)
        cell_of(project, self.cid)['shapes'].append(blocker)
        added = preview_open(project, self.cid, self.finding(project))['proposed']
        self.assertGreater(len(added['points']), 2)
        spacing = kdb().Region(polygon(added)).separation_check(kdb().Region(polygon(blocker)), 140)
        self.assertTrue(spacing.is_empty())

    def test_a_removed_route_is_reconnected_and_a_stranded_label_is_reported(self):
        project = self.data['open']['project']
        repair = preview_open(project, self.cid, self.finding(project))
        self.assertEqual(repair['proposed']['layer'], self.data['layer'])
        self.assertIn('Y port label is on no conductor', repair['recheck'])
        self.assertIn(RECHECK, repair['recheck'])

    def test_locked_layers_move_the_route_to_another_shared_layer_or_refuse(self):
        project = self.data['cut']['project']
        repair = preview_open(project, self.cid, self.finding(project), {self.data['layer']})
        self.assertNotEqual(repair['proposed']['layer'], self.data['layer'])
        every = {layer['name'] for layer in project['pdk']['layers']}
        with self.assertRaisesRegex(ValueError, 'Unlock'):
            preview_open(project, self.cid, self.finding(project), every)

    def test_stale_connected_and_shared_cells_are_refused(self):
        project = self.data['cut']['project']
        issue = self.finding(project)
        edited = clone(project)
        cell_of(edited, self.cid)['shapes'].append(rect(self.data['layer'], 9000, 0, 400, 400))
        with self.assertRaisesRegex(ValueError, 'another revision'):
            preview_open(edited, self.cid, issue)
        with self.assertRaisesRegex(ValueError, 'no gap'):
            preview_open(project, self.cid, self.finding(project, 'A'))
        with self.assertRaisesRegex(ValueError, 'Open the cell'):
            preview_open(project, 'other', issue)
        top = project['cells'][0]
        self.assertNotEqual(top['id'], self.cid)
        top['layout_instances'] = [{'id': uid(), 'name': 'U1', 'cell': self.cid, 'x': 50000, 'y': 0, 'rotation': 0}]
        with self.assertRaisesRegex(ValueError, 'parent instances'):
            preview_open(project, self.cid, self.finding(project))

    def test_an_enclosed_end_has_no_automatic_route(self):
        project = self.data['cut']['project']
        shapes = cell_of(project, self.cid)['shapes']
        # Walls on metal 1 and local interconnect separate the two halves.
        names = {(layer['gds'], layer['datatype']): layer['name'] for layer in project['pdk']['layers']}
        for pair in ((67, 20), (68, 20)):
            shapes.append(rect(names[pair], -20000, 3200, 40000, 200))
            shapes.append(rect(names[pair], -20000, -3000, 40000, 200))
            shapes.append(rect(names[pair], -20000, 9000, 40000, 200))
            for x in (-20000, 19800):
                shapes.append(rect(names[pair], x, -3000, 200, 12200))
        with self.assertRaisesRegex(ValueError, 'No checked repair'):
            preview_open(project, self.cid, self.finding(project))


if __name__ == '__main__':
    unittest.main()
