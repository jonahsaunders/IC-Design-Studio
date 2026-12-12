"""Exercise transport with real desktop validators and deliberately small limits."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import studio_complete as release
from scripts.release_evidence import reassemble, checksum


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        from tests.test_publish_prerelease import PublicPublishingTests
        fixture = PublicPublishingTests()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        self.f = fixture
        self.output = fixture.root / 'delivery'

    def test_qualified_desktops_and_evidence_remain_identical(self):
        files, notes = release.delivery(self.f.assets, self.output, '0.23.0', self.f.commit)
        self.assertEqual({p.name: checksum(p) for p in files if p.name != self.f.sums.name},
                         {p.name: checksum(p) for p in self.f.assets.iterdir() if p != self.f.sums})
        self.assertEqual((self.output / self.f.sums.name).read_text(), self.f.sums.read_text())
        self.assertIn('Studio Complete', notes)
        self.assertNotIn('numbered parts', notes)

    def test_all_three_large_packages_round_trip_and_detect_corruption(self):
        for suffix in ('Windows-x64-Setup.exe', 'Windows-x64-Portable.zip', 'Linux-x86_64.tar.gz'):
            with self.subTest(suffix=suffix), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                src = self.f.assets / (self.f.prefix + suffix)
                record = release.split_file(src, root, checksum(src), 20)
                manifest = root / (src.name + '.parts.json')
                self.assertEqual(json.loads(manifest.read_text()), record)
                self.assertEqual(reassemble(manifest, root / 'joined').read_bytes(), src.read_bytes())
                part = root / record['parts'][0]['name']
                part.write_bytes(b'x' * part.stat().st_size)
                with self.assertRaisesRegex(ValueError, 'checksum'):
                    reassemble(manifest, root / 'bad')
                self.assertFalse(any((root / 'bad').iterdir()))

    def test_delivery_boundary_and_recomputed_checksums(self):
        f = self.f
        setup = f.prefix + 'Windows-x64-Setup.exe'
        (f.assets / setup).write_bytes(b'A' * 131072)
        record = f.assets / (f.prefix + 'Validation-Windows.json')
        values = json.loads(record.read_bytes())
        values['installer']['installer_sha256'] = values['assets'][setup] = checksum(f.assets / setup)
        record.write_text(json.dumps(values))
        f.refresh_checksums()
        files, notes = release.delivery(f.assets, self.output, '0.23.0', f.commit, limit=131072, part_size=65536)
        self.assertIn('2 numbered parts', notes)
        self.assertFalse((self.output / setup).exists())
        sums = self.output / f.sums.name
        self.assertEqual({p.name: checksum(p) for p in files if p != sums},
                         {n: d for d, n in (s.split('  ') for s in sums.read_text().splitlines())})
        self.assertEqual(checksum(reassemble(self.output / (setup + '.parts.json'), self.output / 'joined')),
                         values['installer']['installer_sha256'])

    def test_invalid_original_cannot_be_staged(self):
        (self.f.assets / (self.f.prefix + 'Linux-x86_64.tar.gz')).write_bytes(b'tampered')
        with self.assertRaises(ValueError):
            release.delivery(self.f.assets, self.output, '0.23.0', self.f.commit)
        self.assertFalse(self.output.exists())


class PromotionTests(unittest.TestCase):
    def test_uploaded_inventory_is_bound_to_draft_commit_and_each_digest(self):
        digest = hashlib.sha256(b'x').hexdigest()
        draft = dict(databaseId=12, isDraft=True, tagName='preview', targetCommitish='a'*40)
        asset = dict(name='setup.exe', state='uploaded', size=1, digest='sha256:' + digest)
        def verify(meta, rows):
            with patch.object(release, 'gh_json', side_effect=[meta, [rows]]):
                return release.verify_draft('owner/repo', 'preview', 'a'*40, {'setup.exe': dict(bytes=1, sha256=digest)})
        self.assertEqual(verify(draft, [asset]), 12)
        for meta, rows in [(dict(draft, isDraft=False), [asset]), (dict(draft, targetCommitish='b'*40), [asset]),
                           (draft, []), (draft, [asset, asset]), (draft, [dict(asset, digest='sha256:' + '0'*64)])]:
            with self.assertRaises(ValueError):
                verify(meta, rows)

    def test_platform_reports_must_match_original_whole_files(self):
        from tests.test_release_acceptance import ConsumerAcceptanceTests
        report = ConsumerAcceptanceTests().report()
        report['status'] = 'passed'
        prefix = 'IC-Design-Studio-0.24.0-'
        candidate = dict(version='0.24.0', commit='a'*40, original={
            prefix + 'Windows-x64-Setup.exe': 'b'*64, prefix + 'Linux-x86_64.tar.gz': 'c'*64})
        with tempfile.TemporaryDirectory() as root:
            win, linux = Path(root)/'win.json', Path(root)/'linux.json'
            win.write_text(json.dumps(report))
            ubuntu = dict(report, display='wayland', consumer_platform='ubuntu',
                          package=dict(name='linux.tar.gz', sha256='c'*64))
            linux.write_text(json.dumps(ubuntu))
            release.check_sessions(candidate, win, linux)
            for change in (dict(status='pending'), dict(observations=[]), dict(package=report['package'])):
                linux.write_text(json.dumps(dict(ubuntu, **change)))
                with self.assertRaisesRegex(ValueError, 'ubuntu blocked'):
                    release.check_sessions(candidate, win, linux)

    def test_workflow_stages_only_and_installs_reader_before_validation(self):
        workflow = (Path(__file__).resolve().parents[1] / '.github/workflows/release-preview.yml').read_text()
        self.assertLess(workflow.index('pip install klayout==0.30.5'), workflow.index('assemble_prerelease.py'))
        self.assertIn('python scripts/studio_complete.py stage', workflow)
        self.assertNotIn('--public', workflow)
        self.assertNotIn('publish_release:', workflow)
        self.assertIn('path: candidate.json', workflow)
