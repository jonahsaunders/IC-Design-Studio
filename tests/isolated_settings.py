"""Keep desktop tests out of the settings of the person or computer running them.

XDG_CONFIG_HOME redirects Qt settings on Linux only. On Windows and macOS every
script would otherwise share one real store, so the last view, panels and window
left by one test would change the next one.
"""
import atexit
import os
import shutil
import tempfile

from PySide6.QtCore import QSettings


def isolate_settings():
    folder = os.environ.get('XDG_CONFIG_HOME')
    if not folder:
        folder = tempfile.mkdtemp(prefix='icstudio-settings-')
        atexit.register(shutil.rmtree, folder, ignore_errors=True)
    QSettings.setDefaultFormat(QSettings.IniFormat)
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, folder)
