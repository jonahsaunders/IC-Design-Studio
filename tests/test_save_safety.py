"""Saving must keep access rights, follow project links and preserve the chosen name."""
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtWidgets import QApplication, QMessageBox

from icstudio import recovery
from icstudio.model import atomic_write, example, load_project, save_project
from icstudio.save_names import with_extension


def mode(path):
    return stat.S_IMODE(Path(path).stat().st_mode)


@unittest.skipIf(os.name == 'nt', 'POSIX permissions')
class PermissionTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.addCleanup(os.umask, os.umask(0o022))

    def test_new_file_uses_the_ordinary_umask(self):
        save_project(example(), self.root/'new.icproj')
        self.assertEqual(mode(self.root/'new.icproj'), 0o644)

    def test_existing_access_is_preserved(self):
        for access in (0o664, 0o600, 0o640):
            path = self.root/f'{access:o}.icproj'
            path.write_text('old')
            path.chmod(access)
            save_project(example(), path)
            self.assertEqual(mode(path), access)

    def test_recovery_and_private_files_stay_private(self):
        path = recovery.write(example(), self.root)
        for item in self.root.iterdir():
            self.assertEqual(mode(item), 0o600, item.name)
        path.chmod(0o644)
        atomic_write(path, 'x', private=True)
        self.assertEqual(mode(path), 0o600)

    def test_failed_save_leaves_no_temporary_file(self):
        path = self.root/'a.icproj'
        path.write_text('old')
        with patch('icstudio.model.os.replace', side_effect=OSError('interrupted')), self.assertRaises(OSError):
            atomic_write(path, 'new')
        self.assertEqual([p.name for p in self.root.iterdir()], ['a.icproj'])
        self.assertEqual(path.read_text(), 'old')

    def test_link_keeps_pointing_to_the_updated_project(self):
        (self.root/'shared').mkdir()
        target, link = self.root/'shared'/'amp.icproj', self.root/'amp.icproj'
        save_project(example('empty'), target)
        link.symlink_to(target)
        p = example('inverter')
        save_project(p, link)
        self.assertTrue(link.is_symlink())
        self.assertEqual(load_project(target)['id'], p['id'])


class NameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def test_version_numbers_stay_in_the_name(self):
        name = lambda text, suffix='.icproj', **kw: with_extension(None, self.root/text, suffix, **kw).name
        self.assertEqual(name('amp v1.2'), 'amp v1.2.icproj')
        self.assertEqual(name('amp v1.3'), 'amp v1.3.icproj')
        self.assertEqual(name('amp.ICPROJ'), 'amp.ICPROJ')
        self.assertEqual(name('project.icstudio', other=('.icstudio',)), 'project.icproj')
        self.assertEqual(name('net.s2p', '.s3p', other=('.s2p',)), 'net.s3p')

    def test_changed_name_needs_its_own_confirmation(self):
        (self.root/'amp.icproj').write_text('keep')
        with patch.object(QMessageBox, 'question', return_value=QMessageBox.No) as ask:
            self.assertIsNone(with_extension(None, self.root/'amp', '.icproj'))
            self.assertEqual(ask.call_count, 1)
            self.assertIsNotNone(with_extension(None, self.root/'amp.icproj', '.icproj'))
            self.assertEqual(ask.call_count, 1)
        with patch.object(QMessageBox, 'question', return_value=QMessageBox.Yes):
            self.assertEqual(with_extension(None, self.root/'amp', '.icproj'), self.root/'amp.icproj')


if __name__ == '__main__':
    unittest.main()
