"""Preview repairs for process-deck findings on isolated copies."""
import tempfile
import unittest
from pathlib import Path

from icstudio.layout import kdb, polygon, rect
from icstudio.layout_repair import RECHECK, measure, preview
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


if __name__ == '__main__':
    unittest.main()
