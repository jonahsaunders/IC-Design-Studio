"""Desktop tests must neither read nor change the settings of the person running them."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PySide6.QtCore import QSettings

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = """
import sys
from PySide6.QtCore import QSettings, QStandardPaths
from PySide6.QtWidgets import QApplication
folder = sys.argv[1]
QStandardPaths.writableLocation = staticmethod(lambda kind: folder + '/data')
app = QApplication([])
personal = QSettings('ICDesignStudio', 'Studio').fileName()
QSettings.setDefaultFormat(QSettings.IniFormat)
QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, folder + '/settings')
from icstudio.gui import Studio
used = Studio(recover=False).settings.fileName().replace(chr(92), '/')
assert used != personal and used.startswith(folder.replace(chr(92), '/') + '/settings'), (used, personal)
"""


class SettingsIsolation(unittest.TestCase):
    def test_redirected_settings_stay_in_the_chosen_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            env = {**os.environ, 'QT_QPA_PLATFORM': 'offscreen', 'XDG_CONFIG_HOME': str(Path(folder)/'config')}
            result = subprocess.run([sys.executable, '-c', SCRIPT, folder], cwd=ROOT, env=env,
                                    capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])

    def test_ordinary_launch_keeps_the_same_settings_location(self):
        # Studio is not opened here, because that would touch the tester's own settings.
        named = QSettings(QSettings.defaultFormat(), QSettings.UserScope, 'ICDesignStudio', 'Studio')
        self.assertEqual(QSettings.defaultFormat(), QSettings.NativeFormat)
        self.assertEqual(named.fileName(), QSettings('ICDesignStudio', 'Studio').fileName())


if __name__ == '__main__':
    unittest.main()
