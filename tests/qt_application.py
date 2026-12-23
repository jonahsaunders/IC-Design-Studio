"""One application object for every test that shares the discovery process.

Qt allows a single application per process. A QCoreApplication created by an
event-loop test makes the first later QWidget abort Python, which hides every
remaining test. Always create the widget-capable kind.
"""
import os


def application():
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])
