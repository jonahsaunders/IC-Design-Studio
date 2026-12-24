"""Open one exact net occurrence in the live editor, or change nothing."""
import os
import unittest

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from icstudio.model import clone, design_digest
from tests.isolated_settings import isolate_settings
from tests.test_vector_cross_probe import RepeatedNetTests


class OccurrenceNavigation(unittest.TestCase):
    def setUp(self):
        from icstudio.gui import Studio
        self.app = QApplication.instance() or QApplication([])
        isolate_settings()
        source = RepeatedNetTests('test_each_copy_resolves_only_itself')
        source.setUp()
        self.d = source
        self.w = w = Studio(recover=False)
        w.maybe_save = lambda: True
        self.addCleanup(w.close)
        w.resize(1300, 850)
        w.show()
        w.set_project(source.p)
        w.cid = source.root
        w.refresh(True)
        self.design = design_digest(w.project)

    def view(self):
        c = self.w.schematic
        return (self.w.cid, list(self.w.selection), self.w.current_mode, list(self.w._capture_stack), c.scale, QPointF(c.offset),
                self.w.breadcrumb.text(), clone(self.w.project))

    def test_same_named_nets_have_distinct_breadcrumbs(self):
        w, texts = self.w, []
        for path in ([self.d.x1['id']], [self.d.x2['id']], [self.d.deep['id'], self.d.inner['id']]):
            row = w.go_to_net('sense', path, design=self.design)
            self.assertEqual((w.cid, w.net, row['path']), (self.d.child['id'], 'sense', path))
            self.assertTrue(w.breadcrumb.isVisible())
            texts.append(w.breadcrumb.text())
        for text, name in zip(texts, ('X1 · child', 'X2 · child', 'XP · parent  /  XI · child')):
            self.assertTrue(text.endswith(name), text)

    def test_array_member_is_named_and_leaving_returns_to_the_instance(self):
        w = self.w
        w.go_to_net('sense', [self.d.bank['id']], [0])
        self.assertIn('XB[0] · child', w.breadcrumb.text())
        w.capture_leave()
        self.assertEqual((w.cid, w.selection), (self.d.root, [self.d.bank['id']]))
        w.go_to_net('sense', [self.d.x1['id']])
        self.assertNotIn('[0]', w.breadcrumb.text())

    def test_failed_jumps_leave_the_editor_untouched(self):
        w = self.w
        w.select([self.d.x1['id']])
        w.schematic.scale = 1.37
        before = self.view()
        for net, path, options, words in (('sense', [self.d.bank['id']], {}, '2 occurrences'),
                                          ('mid', [self.d.x1['id']], {}, 'No net mid'), ('sense', ['gone'], {}, 'no longer exists'),
                                          ('sense', [self.d.x1['id']], {'design': 'old'}, 'design changed')):
            with self.subTest(words), self.assertRaisesRegex(ValueError, words):
                w.go_to_net(net, path, **options)
            self.assertEqual(self.view(), before)

    def test_an_edit_or_undo_after_the_result_blocks_the_jump(self):
        w = self.w
        w.commit(lambda p: p['cells'][0]['devices'][-1].update(value='2k'), 'Change load')
        with self.assertRaisesRegex(ValueError, 'design changed'):
            w.go_to_net('sense', [self.d.x1['id']], design=self.design)
        self.assertEqual(w.cid, self.d.root)
        # Undo creates a new revision, so saved results stay bound to the old one.
        w.undo()
        with self.assertRaisesRegex(ValueError, 'design changed'):
            w.go_to_net('sense', [self.d.x1['id']], design=self.design)
        self.assertEqual(w.go_to_net('sense', [self.d.x1['id']], design=design_digest(w.project))['signal'], 'X1/sense')

    def test_keyboard_opens_a_typed_net_from_the_cross_probe_window(self):
        w = self.w
        w.open_cross_probe()
        dialog = w._cross_probe
        dialog.mode.setCurrentIndex(1)
        dialog.net.lineEdit().selectAll()
        QTest.keyClicks(dialog.net.lineEdit(), 'X2/sense')
        self.assertEqual(len(dialog.state['rows']), 1)
        dialog.table.selectRow(0)
        dialog.act('schematic')
        self.assertTrue(w.breadcrumb.text().endswith('X2 · child'))
        dialog.close()


if __name__ == '__main__':
    unittest.main()
