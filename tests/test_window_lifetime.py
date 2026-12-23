"""Deferred view updates must not run after their project window has closed."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import QSettings, QStandardPaths
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
import shiboken6


class WindowLifetimeTests(unittest.TestCase):
    def test_close_during_a_pending_fit(self):
        from icstudio.gui import Studio
        app = QApplication.instance() or QApplication([])
        errors = []
        with tempfile.TemporaryDirectory() as folder:
            settings = QSettings(str(Path(folder)/'settings.ini'), QSettings.IniFormat)
            with (patch('icstudio.gui.QSettings', return_value=settings),
                  patch.object(QStandardPaths, 'writableLocation', return_value=folder),
                  patch.object(sys, 'excepthook', lambda kind, value, trace: errors.append(str(value)))):
                studio = Studio(recover=False)
                studio.show()
                QTest.qWait(50)
                studio.mode_combo.setCurrentIndex(1)
                studio.refresh(True)
                studio.resize(studio.width()+40, studio.height()+40)  # Queue a toolbar update as well.
                if queue := getattr(studio, '_recovery_queue', None):
                    queue.shutdown()
                shiboken6.delete(studio)
                QTest.qWait(150)
            settings.sync()
        self.assertEqual(errors, [])
        self.assertIsNotNone(app)


if __name__ == '__main__':
    unittest.main()
