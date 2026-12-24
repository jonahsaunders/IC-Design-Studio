"""Locate both ends of saved extracted capacitors in the real inspector window."""
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from icstudio.lab_inspection import couplings
from icstudio.layout import rect
from icstudio.model import clone, device, digest, example, file_digest, uid, validate

DECK = ('.subckt stage in out\nR1 in sense 1k\nC1 sense out 3f\nC2 out sense 1f\n.ends\n'
        '.subckt top a b\nX1 a m stage\nX2 m b stage\nC9 a b 5f\nC10 a a_80_1366# 2f\nC11 b 0 1f\n.ends top\n')


class ExtractedProbe(unittest.TestCase):
    def setUp(self):
        from icstudio.gui import Studio
        self.app = QApplication.instance() or QApplication([])
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        deck = Path(self.folder.name) / 'parasitics/extracted.spice'
        deck.parent.mkdir()
        deck.write_text(DECK)
        self.deck = deck
        p = example('empty')
        top = p['cells'][0]
        top.update(name='top', ports=['a', 'b'])
        stage = {'id': uid(), 'name': 'stage', 'ports': ['in', 'out'],
                 'devices': [device('R', 'R1', nets={'p': 'in', 'n': 'sense'}), device('R', 'R2', nets={'p': 'sense', 'n': 'out'})],
                 'shapes': [rect('metal1', 0, 0, 500, 500, net='sense')]}
        p['cells'].append(stage)
        top['devices'] = [device('X', 'X1', cell=stage['id'], nets={'in': 'a', 'out': 'm'}),
                          device('X', 'X2', cell=stage['id'], nets={'in': 'm', 'out': 'b'})]
        top['shapes'] = [rect('metal1', 0, 0, 500, 500, net='a')]
        validate(p)
        self.stage = stage
        report = {'cell_id': top['id'], 'stages': [], 'provenance': {'files': {'parasitics/extracted.spice': file_digest(deck)}}}
        self.row = {'id': 'run-1', 'job': {'project': p, 'cell': top['id']},
                    'result': {'evidence_directory': self.folder.name, 'silicon_report': report}}
        from isolated_settings import isolate_settings
        isolate_settings()
        self.studio = Studio(recover=False)
        self.studio.maybe_save = lambda: True
        self.addCleanup(self.studio.close)

    def open(self):
        before = digest(self.row)
        couplings(self.studio, self.row)
        window = self.studio.parasitic_review
        for _ in range(200):
            if window.pairs or 'Verifying' not in window.label.text():
                break
            QTest.qWait(10)
        self.assertEqual(digest(self.row), before)
        return window

    def pick(self, window, name, *nodes):
        index = next(i for i, r in enumerate(window.rows) if r[0] == name and set(nodes) <= set(r[1:3]))
        window.table.selectRow(index)
        return window.pairs[index]

    def test_repeated_subcircuit_offers_each_instance_without_choosing(self):
        w = self.open()
        self.assertIn('4 of 4 pairs', w.label.text())
        pair = self.pick(w, 'stage', 'sense')
        self.assertAlmostEqual(pair['capacitance_fF'], 4)
        w.end.setCurrentIndex(next(i for i in (0, 1) if w.end.itemData(i)['node'] == 'sense'))
        self.assertEqual((w.view.net, w.view.cell['id']), ('sense', self.stage['id']))
        self.assertIsNone(w.endpoint['instance_path'])
        self.assertIn('shared by 2 instances', w.label.text())
        w.place.setCurrentIndex(2)
        self.assertEqual(w.endpoint['instance_path'], ['X2'])
        self.assertIn('in X2', w.label.text())
        self.assertEqual((w.endpoint['run'], w.endpoint['extraction_sha256']), ('run-1', file_digest(self.deck)))

    def test_both_ends_and_unmapped_ends_clear_the_old_highlight(self):
        w = self.open()
        self.pick(w, 'top', 'a', 'b')
        self.assertEqual(w.view.net, 'a')
        w.end.setFocus()
        QTest.keyClick(w.end, Qt.Key_Down)
        self.assertEqual(w.endpoint['node'], 'b')
        self.pick(w, 'top', 'a_80_1366#')
        self.assertEqual(w.endpoint['node'], 'a')
        w.end.setCurrentIndex(next(i for i in (0, 1) if w.end.itemData(i)['node'] != 'a'))
        self.assertEqual((w.view.net, w.endpoint), ('', None))
        self.assertIn('extractor generated', w.label.text())
        self.pick(w, 'top', '0')
        w.end.setCurrentIndex(next(i for i in (0, 1) if w.end.itemData(i)['node'] == '0'))
        self.assertEqual((w.view.net, w.endpoint), ('', None))

    def test_endpoint_opens_in_the_matching_design_only(self):
        w = self.open()
        self.pick(w, 'stage', 'sense')
        w.end.setCurrentIndex(next(i for i in (0, 1) if w.end.itemData(i)['node'] == 'sense'))
        errors = []
        self.studio.error = lambda e: errors.append(str(e))
        w.live.click()
        self.assertIn('Open the project', errors.pop())
        # A real run saves the project as the editor holds it.
        self.studio.set_project(clone(self.row['job']['project']))
        w.close()
        self.row['job']['project'] = clone(self.studio.project)
        w = self.open()
        self.pick(w, 'stage', 'sense')
        w.end.setCurrentIndex(next(i for i in (0, 1) if w.end.itemData(i)['node'] == 'sense'))
        w.live.click()
        self.assertEqual((self.studio.cid, self.studio.net, self.studio.current_mode, errors), (self.stage['id'], 'sense', 'layout', []))
        self.studio.commit(lambda p: p['cells'][1]['devices'][0].update(value='3k'), 'Edit')
        self.studio.net = ''
        w.live.click()
        self.assertIn('design changed', errors.pop())
        self.assertEqual(self.studio.net, '')

    def test_changed_extraction_shows_no_pairs(self):
        self.deck.write_text(DECK + '* edited\n')
        w = self.open()
        self.assertEqual(w.pairs, [])
        self.assertIn('changed extraction', w.label.text())


if __name__ == '__main__':
    unittest.main()
