"""Release exercises that can run without a display or external solver."""
from pathlib import Path
import io
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from icstudio import digital_runtime, first_waveform, studio_tour
from icstudio.model import load_project, digest
from scripts.build_digital_runtime import pack_filesystem


class CompleteDesktopTests(unittest.TestCase):
    def test_rc_reopens_and_exhibits_the_expected_time_constant(self):
        project = load_project(Path(__file__).resolve().parents[1]/'examples/rc.icproj')
        before = digest(project)
        record = first_waveform.exercise(project)
        self.assertEqual(digest(project), before)
        self.assertLess(record['reopened_volts'], record['baseline_volts'])
        self.assertNotEqual(record['original_sha256'], record['edited_sha256'])

    def test_packaging_records_unpacked_file_sizes_and_preserves_contents(self):
        with tempfile.TemporaryDirectory() as folder:
            src, dest = Path(folder)/'root.tar', Path(folder)/'runtime.tar.gz'
            with tarfile.open(src, 'w') as archive:
                member = tarfile.TarInfo('opt/tool')
                member.size = 3
                archive.addfile(member, io.BytesIO(b'abc'))
            self.assertEqual(pack_filesystem(src, dest), 3)
            with tarfile.open(dest) as archive:
                self.assertEqual(archive.extractfile('opt/tool').read(), b'abc')
            with patch.object(digital_runtime, 'state_root', return_value=Path(folder)/'new'), \
                 patch.object(digital_runtime, 'manifest', return_value={'unpacked_bytes': 3}):
                self.assertEqual(digital_runtime.setup_space()['unpacked'], 3)
                self.assertFalse((Path(folder)/'new').exists())
        with patch.object(digital_runtime, 'manifest', return_value={'bytes': 123}):
            self.assertIsNone(digital_runtime.setup_space())

    def test_tour_uses_installed_captures(self):
        self.assertEqual(sum(row[0] for row in studio_tour.SCENES), 75)
        for index in range(len(studio_tour.SCENES)):
            self.assertTrue(studio_tour.capture(index).is_file())
