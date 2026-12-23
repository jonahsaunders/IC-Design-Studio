"""Opening the workflow panel must move the keyboard there, even during its check."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests.qt_application import application


class WorkflowFocusTests(unittest.TestCase):
    def test_escape_works_while_an_edit_is_being_checked(self):
        app = application()
        from PySide6.QtCore import QEvent, QSettings, QStandardPaths, Qt
        from PySide6.QtTest import QTest
        from icstudio.gui import Studio
        from icstudio.model import load_project
        example = Path(__file__).resolve().parents[1]/'examples'/'inverter_delay.icproj'
        with tempfile.TemporaryDirectory() as folder:
            settings = QSettings(os.path.join(folder, 'settings.ini'), QSettings.IniFormat)
            with (patch('icstudio.gui.QSettings', return_value=settings),
                  patch.object(QStandardPaths, 'writableLocation', return_value=folder)):
                studio = Studio(recover=False)
                studio.maybe_save = lambda: True
                studio.set_project(load_project(example))
                studio.show()
                QTest.qWait(200)
                studio.schematic.setFocus()
                studio.commit(lambda p: p.update(name='Edited'))
                guide = studio.design_workflow()
                self.assertFalse(guide.next_action.isEnabled())
                focused = app.focusWidget()
                self.assertTrue(guide.isAncestorOf(focused))
                QTest.keyClick(focused, Qt.Key_Escape)
                self.assertTrue(studio.workflow_dock.isHidden())

                studio.commit(lambda p: p.update(name='Edited again'))
                guide = studio.design_workflow()
                for _ in range(100):
                    if guide.next_action.isEnabled():
                        break
                    QTest.qWait(50)
                self.assertIs(app.focusWidget(), guide.next_action)
                studio.close()
                studio.deleteLater()
                app.sendPostedEvents(None, QEvent.DeferredDelete)


if __name__ == '__main__':
    unittest.main()
