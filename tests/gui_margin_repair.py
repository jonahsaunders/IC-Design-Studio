"""Follow the worst matrix point to its net, edit by hand and recheck it with real ngspice."""
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PySide6.QtCore import QSettings, QStandardPaths
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from icstudio.model import clone, load_project


@unittest.skipUnless(os.environ.get('ICSTUDIO_TEST_NGSPICE'), 'Set ICSTUDIO_TEST_NGSPICE to run the real simulator.')
class MarginRepair(unittest.TestCase):
    def setUp(self):
        from icstudio.gui import Studio
        self.app = QApplication.instance() or QApplication([])
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        QSettings.setDefaultFormat(QSettings.IniFormat)
        QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, self.folder.name)
        locate = QStandardPaths.writableLocation
        QStandardPaths.writableLocation = staticmethod(lambda kind: str(Path(self.folder.name) / str(kind.value)))
        self.addCleanup(setattr, QStandardPaths, 'writableLocation', locate)
        w = self.w = Studio(recover=False)
        w.maybe_save = lambda: True
        self.addCleanup(self.app.processEvents)
        self.addCleanup(w.close)
        w.live_check.setChecked(False)
        w.settings.setValue('engine/ngspice', os.environ['ICSTUDIO_TEST_NGSPICE'])
        p = load_project(ROOT / 'examples/inverter_delay.icproj')
        # The slowest load fails this limit; the other two pass it.
        p['testbenches'][0]['measurements'][0]['max'] = '1n'
        w.set_project(p)
        self.delays = self.run_plan()
        self.limit(sorted(self.delays.values()))
        self.run_plan()
        self.pick_worst()

    def limit(self, delays):
        p = clone(self.w.project)
        p['revision'] += 1
        p['testbenches'][0]['measurements'][0]['max'] = str((delays[-1] + delays[-2]) / 2)
        self.w.set_project(p)

    def wait(self, predicate):
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            self.app.processEvents()
            if predicate():
                return
            QTest.qWait(30)
        self.fail([(r['state'], r.get('log', '')[-300:]) for r in self.w.run_manager.rows])

    def run_plan(self):
        space = self.space = self.w.open_analog_workspace()
        count = len(self.w.run_manager.rows)
        space.run()
        self.wait(lambda: len(self.w.run_manager.rows) == count + 3 and not self.w.run_manager.busy)
        rows = self.w.run_manager.rows[count:]
        self.assertEqual({r['state'] for r in rows}, {'Complete'}, [r['log'][-300:] for r in rows])
        space.refresh()
        return {r['id']: next(m['value'] for m in r['result']['measurements']['measurements'] if m['name'] == 'tPLH') for r in rows}

    def pick_worst(self):
        self.space.tabs.setCurrentIndex(1)
        self.space.worst_point()
        self.space.open_run()
        self.review = self.space.point_review

    def settle(self):
        """Wait for the short pause Studio groups edits in."""
        updates = []
        self.w.session.updated.connect(lambda *_: updates.append(1))
        self.wait(lambda: updates)

    def width(self, factor):
        """Edit both transistors as a user would, through one undoable change."""
        def edit(p):
            for d in next(c for c in p['cells'] if c['name'] == 'inverter')['devices']:
                d['params']['w'] = str(factor * 1e-6)
        self.w.commit(edit, 'Resize inverter')
        self.settle()

    def test_worst_margin_to_net_to_measured_improvement(self):
        w, review = self.w, self.review
        self.assertEqual(review.definition['name'], 'tPLH')
        self.assertFalse(review.recheck.isEnabled())
        review.nets.setCurrentText('vout')
        review.show_net.click()
        self.assertEqual((w.cell['name'], w.net), ('inverter', 'OUT'))
        self.assertIn('XDUT', w.breadcrumb.text())

        rows = len(w.run_manager.rows)
        matrix = clone(self.space.data)
        self.width(20)
        self.assertFalse(review.show_net.isEnabled())
        self.assertIn('design changed', review.status.text())
        review.recheck.click()
        self.assertEqual(len(w.run_manager.rows), rows + 1, self.space.note.text())
        self.wait(lambda: not w.run_manager.busy)
        text = review.status.text()
        self.assertEqual(review.comparison['state'], 'fixed', text)
        self.assertIn('MP1 / params', text)
        self.assertGreater(review.comparison['delta'], 0)
        self.assertTrue(review.overlay.isEnabled())
        review.overlay.click()
        self.assertTrue(review.inspector.plot.compare)
        self.space.refresh()
        self.assertEqual(self.space.data, matrix)

        # An edit after the recheck is stated; a worse design is never called better.
        self.width(0.5)
        self.assertIn('changed again', review.status.text())
        review.recheck.click()
        self.wait(lambda: not w.run_manager.busy)
        self.assertEqual(review.comparison['state'], 'worse', review.status.text())

        w.undo()
        self.settle()
        self.assertIn('changed again', review.status.text())

        # Reopening the point restores the latest recheck.
        self.space.detail_key = None
        self.space.open_run()
        self.assertEqual(self.space.point_review.comparison['state'], 'worse')

        # The same holds after the project is opened again from saved runs.
        baseline = self.space.point_review.baseline['id']
        self.space.close()
        w.set_project(clone(w.project))
        self.wait(lambda: any(r['id'] == baseline for r in w.run_manager.rows))
        self.space = w.open_analog_workspace()
        self.pick_worst()
        self.assertEqual((self.review.baseline['id'], self.review.comparison['state']), (baseline, 'worse'))

    def test_an_edit_while_running_and_an_easier_load_are_never_improvements(self):
        w, review = self.w, self.review
        self.width(20)
        review.recheck.click()
        self.assertFalse(review.recheck.isEnabled())
        self.width(21)
        self.wait(lambda: not w.run_manager.busy)
        self.assertIn('changed again', review.status.text())
        self.assertEqual(review.run['job']['recheck']['revision'], w.project['revision'] - 1)

        w.commit(lambda p: next(c for c in p['cells'] if c['name'] == 'tb_inverter')['devices'][3].update(value='1f'), 'Lighter load')
        self.settle()
        review.recheck.click()
        self.wait(lambda: not w.run_manager.busy)
        self.assertEqual(review.comparison['state'], 'not comparable')
        self.assertIn('The test itself changed: tb_inverter / CL / value', review.status.text())
        self.assertFalse(review.overlay.isEnabled())


if __name__ == '__main__':
    unittest.main()
