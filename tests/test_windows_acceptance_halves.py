"""Two Windows machines must still add up to every installed check."""
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import unittest

from scripts import merge_windows_acceptance as merge
from scripts.overlay_evidence import extended, overlay

ROOT = Path(__file__).resolve().parents[1]
COMMIT = 'c' * 40
FIRST = ['verify_packaged_vga', 'verify_frozen_physical', 'verify_frozen_mim', 'qualify_installed_sky130_mim_public_drc',
         'qualify_installed_sky130_mim_electrical', 'verify_installed_mim', 'qualify_installed_sky130_esd',
         'qualify_installed_sky130_esd', 'qualify_installed_sky130_pw2dn', 'verify_frozen_ihp_cmim',
         'verify_frozen_device_classes']
SECOND = ['verify_frozen_ihp_resistors', 'verify_frozen_ihp_guard_corner', 'verify_frozen_metal_resistors',
          'qualify_installed_sky130_metal_resistors', 'verify_installed_metal_resistors',
          'verify_frozen_metal_parallel', 'qualify_installed_metal_parallel', 'verify_installed_metal_parallel']


class ScriptTests(unittest.TestCase):
    def setUp(self):
        self.text = (ROOT/'scripts/verify_windows.ps1').read_text(encoding='utf-8')
        checks = self.text.split("$record = @{status='passed'", 1)[0]
        self.common, rest = checks.split("\nif ($Part -ne 'second') {\n", 1)
        self.first, rest = rest.split("\n}\nif ($Part -ne 'first') {\n", 1)
        self.second, self.after = rest.split('\n}\n$shortcut = ', 1)

    def test_each_check_is_in_exactly_one_half_and_none_is_lost(self):
        for block, expected in ((self.first, FIRST), (self.second, SECOND)):
            lines = block.splitlines()
            self.assertEqual(re.findall(r'^python scripts/(\w+)\.py', block, re.M), expected)
            for index, line in enumerate(lines):
                if line.startswith('python '):
                    self.assertTrue(lines[index+1].startswith('if ($LASTEXITCODE -ne 0) { throw '), line)
        for shared in (self.common, self.after):
            self.assertNotIn('python scripts/', shared)

    def test_installation_display_and_uninstall_checks_run_on_both_machines(self):
        for text in ("foreach ($scale in @('1','1.5','2'))", '--release-test', 'Installed executable is missing.'):
            self.assertIn(text, self.common)
        for text in ('unins000.exe', 'Start menu shortcut is missing.', 'Project association command is incorrect.',
                     'Uninstall left the application executable behind.', 'Installer changed during acceptance execution.'):
            self.assertIn(text, self.after)

    def test_merger_requires_everything_each_half_writes(self):
        record = self.text.split("$record = @{status='passed'", 1)[1]
        first, second = record.split("if ($Part -ne 'first') {", 1)
        for part, checks, results in (('first', self.first, first), ('second', self.second, second)):
            written = {Path(name).parts[0] for name in re.findall(r'--out(?:put)? "\$evidence/([^"]+)"', checks)}
            self.assertEqual(written, set(merge.EVIDENCE[part]))
            self.assertEqual(re.findall(r'^        (\w+)=\(Get-Content ', results, re.M), list(merge.CHECKS[part]))

    def test_workflow_runs_both_halves_and_joins_them_before_release_files(self):
        text = (ROOT/'.github/workflows/build-desktop.yml').read_text(encoding='utf-8')
        job, payload = text.split('\n  installed-acceptance:\n', 1)[1].split('\n  windows-release-payload:\n', 1)
        self.assertEqual(re.findall(r'- \{os: ([\w.-]+), part: (\w+), label:', job),
                         [('ubuntu-24.04', 'all'), ('windows-2022', 'first'), ('windows-2022', 'second')])
        self.assertIn('WINDOWS_ACCEPTANCE_PART: ${{ matrix.part }}', job)
        self.assertIn('timeout-minutes: 360', job)
        for name in re.findall(r'^          name: (.+)$', job, re.M):
            if 'desktop-candidate' not in name and not name.startswith('release-') and 'storage' not in name.lower():
                self.assertTrue(name.endswith('${{ matrix.label }}'), name)
        self.assertLess(payload.index('merge_windows_acceptance.py'), payload.index('prepare_release_payload.py'))


class MergeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.folders = {part: self.half(part) for part in ('first', 'second')}

    def half(self, part):
        folder = self.root/part
        for name in merge.EVIDENCE[part]:
            path = folder/name if name.endswith('.json') else folder/name/'verification.json'
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({'made': name}))
        (folder/'install.log').write_text(part)
        record = dict(part=part, status='passed', version='0.24.0', commit=COMMIT, installer='Setup.exe',
                      installer_sha256='a'*64, installed=True, shortcuts=True, association=True, dpi=[100, 150, 200],
                      simulation=True, uninstalled=True, signing='not configured',
                      probes=[{'scale': s, 'status': 'passed', 'machine': part} for s in ('1', '1.5', '2')],
                      **{name: {'status': 'PASS', 'check': name} for name in merge.CHECKS[part]})
        self.write(folder, part, record)
        return folder

    def write(self, folder, part, record):
        # Windows PowerShell can write a byte-order mark.
        (folder/f'windows-release-{part}.json').write_text(json.dumps(record), encoding='utf-8-sig')

    def edit(self, part, /, **changes):
        path = self.folders[part]/f'windows-release-{part}.json'
        record = json.loads(path.read_text(encoding='utf-8-sig')); record.update(changes)
        self.write(self.folders[part], part, {k: v for k, v in record.items() if v is not None})

    def merge(self):
        return merge.merge(self.folders['first'], self.folders['second'], COMMIT)

    def rejects(self, message):
        with self.assertRaisesRegex(ValueError, message):
            self.merge()
        self.assertFalse((self.folders['first']/'windows-release.json').exists())

    def test_two_passes_make_one_complete_record_with_all_evidence(self):
        record = self.merge()
        self.assertEqual(json.loads((self.folders['first']/'windows-release.json').read_text()), record)
        self.assertEqual({name for part in merge.CHECKS.values() for name in part} - set(record), set())
        self.assertNotIn('part', record)
        for name in (*merge.EVIDENCE['first'], *merge.EVIDENCE['second'], 'install.log', 'second-install.log',
                     'windows-release-first.json', 'second-windows-release-second.json'):
            self.assertTrue((self.folders['first']/name).exists(), name)
        self.assertEqual((self.folders['first']/'second-install.log').read_text(), 'second')
        self.assertEqual({p['machine'] for p in record['second_probes']}, {'second'})

    def test_missing_failed_or_mismatched_half_is_refused(self):
        cases = [('first', {'status': 'failed'}, 'not a pass'), ('second', {'commit': 'd'*40}, 'not a pass'),
                 ('second', {'part': 'first'}, 'not a pass'), ('second', {'installer_sha256': 'b'*64}, 'halves differ'),
                 ('first', {'version': '0.23.1'}, 'halves differ'), ('second', {'uninstalled': False}, 'complete installation'),
                 ('first', {'pw2dn': None}, 'missing or unexpected'), ('second', {'metal_parallel': {}}, 'empty check'),
                 ('second', {'vga': {'status': 'PASS'}}, 'missing or unexpected'),
                 ('second', {'probes': [{'scale': '1', 'status': 'passed'}]*3}, 'display scale'),
                 ('first', {'probes': [{'scale': s, 'status': 'failed'} for s in ('1', '1.5', '2')]}, 'display scale')]
        for part, changes, message in cases:
            with self.subTest(part=part, changes=changes):
                original = (self.folders[part]/f'windows-release-{part}.json').read_bytes()
                self.edit(part, **changes)
                self.rejects(message)
                (self.folders[part]/f'windows-release-{part}.json').write_bytes(original)
        self.merge()

    def test_absent_half_same_half_and_missing_evidence_are_refused(self):
        with self.assertRaisesRegex(ValueError, 'separate folders'):
            merge.merge(self.folders['first'], self.folders['first'], COMMIT)
        (self.folders['second']/'ihp-resistors/verification.json').unlink()
        self.rejects('missing evidence: ihp-resistors')
        (self.folders['second']/'windows-release-second.json').unlink()
        self.rejects('Missing Windows acceptance half: second')

    def test_one_half_cannot_stand_in_for_the_other(self):
        (self.folders['first']/'metal-parallel').mkdir()
        self.rejects('contains the other half')


class OverlayTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.build, self.new = Path(temp.name)/'build', Path(temp.name)/'build/first-half'
        for path, text in ((self.build/'a-evidence/same.txt', 'old'), (self.build/'a-evidence/kept.txt', 'kept'),
                           (self.new/'a-evidence/same.txt', 'new'), (self.new/'b-evidence/deep/x.txt', 'x')):
            path.parent.mkdir(parents=True, exist_ok=True); path.write_text(text)

    def test_newer_evidence_replaces_older_and_nothing_is_left_behind(self):
        self.assertEqual(overlay(self.new, self.build), 2)
        self.assertEqual((self.build/'a-evidence/same.txt').read_text(), 'new')
        self.assertEqual((self.build/'a-evidence/kept.txt').read_text(), 'kept')
        self.assertEqual((self.build/'b-evidence/deep/x.txt').read_text(), 'x')
        self.assertFalse(self.new.exists())

    def test_paths_past_the_classic_windows_limit_are_moved(self):
        relative = Path('b-evidence', *['long-folder-name-for-this-test'] * 9, 'result.raw')
        source = extended(self.new/relative); os.makedirs(os.path.dirname(source)); Path(source).write_text('long')
        overlay(self.new, self.build)
        self.assertEqual(Path(extended(self.build/relative)).read_text(), 'long')
        shutil.rmtree(extended(self.build/'b-evidence'))

    def test_empty_or_missing_evidence_is_refused(self):
        shutil.rmtree(self.new)
        with self.assertRaisesRegex(ValueError, 'must exist'):
            overlay(self.new, self.build)
        self.new.mkdir()
        with self.assertRaisesRegex(ValueError, 'empty'):
            overlay(self.new, self.build)


if __name__ == '__main__':
    unittest.main()
