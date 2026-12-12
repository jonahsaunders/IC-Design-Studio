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

    def test_stage_matches_receipt_to_exact_draft_and_original_desktops(self):
        from functools import partial
        f = self.f
        env = dict(GITHUB_REF_NAME='experimental', GITHUB_SHA=f.commit, GITHUB_REPOSITORY='owner/repo',
                   GITHUB_RUN_ID='72', GITHUB_RUN_ATTEMPT='3')
        receipt = f.root / 'candidate.json'
        draft = {}
        rows = []

        def create(command, check):
            self.assertTrue(check)
            self.assertEqual(command[:3], ['gh', 'release', 'create'])
            self.assertIn('--draft', command)
            self.assertIn('--prerelease', command)
            self.assertIn('Studio Complete', Path(command[command.index('--notes-file')+1]).read_text())
            draft.update(databaseId=17, isDraft=True, tagName=command[3],
                         targetCommitish=command[command.index('--target')+1])
            for path in map(Path, command[4:command.index('--repo')]):
                rows.append(dict(name=path.name, state='uploaded', size=path.stat().st_size,
                                 digest='sha256:' + checksum(path)))

        with patch.dict(release.os.environ, env), patch.object(release, '__version__', '0.23.0'), \
             patch.object(release, 'publish', partial(release.publish, root=f.root, run=create)), \
             patch.object(release, 'gh_json', side_effect=[draft, [rows]]):
            release.stage(f.assets, self.output, receipt)
        data = json.loads(receipt.read_text())
        self.assertEqual(data['release_id'], 17)
        self.assertEqual(data['commit'], f.commit)
        self.assertEqual(data['tag'], release.preview_tag('0.23.0', 'experimental', f.commit, '72', '3'))
        self.assertEqual(set(data['inventory']), {p.name for p in f.assets.iterdir()})
        self.assertEqual(data['original'], {f.prefix + suffix: checksum(f.assets / (f.prefix + suffix))
                         for suffix in ('Windows-x64-Setup.exe', 'Windows-x64-Portable.zip', 'Linux-x86_64.tar.gz')})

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
        publisher = next(item for item in report['observations'] if item['id'] == 'publisher')
        publisher['notes'] = 'Fixture publisher verified'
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
            publisher['notes'] = ''
            win.write_text(json.dumps(report))
            with self.assertRaisesRegex(ValueError, 'publisher'):
                release.check_sessions(candidate, win, linux)
            publisher['notes'] = 'Fixture publisher verified'
            win.write_text(json.dumps(report))
            for change in (dict(status='pending'), dict(observations=[]), dict(package=report['package'])):
                linux.write_text(json.dumps(dict(ubuntu, **change)))
                with self.assertRaisesRegex(ValueError, 'ubuntu blocked'):
                    release.check_sessions(candidate, win, linux)

    def test_promotion_checks_hosted_receipt_and_never_rebuilds(self):
        from types import SimpleNamespace
        args = SimpleNamespace(repository='owner/repo', run='4321', commit='b'*40,
                               windows='windows.json', ubuntu='ubuntu.json')
        info = dict(head_branch='main', head_sha=args.commit, event='workflow_dispatch',
                    path='.github/workflows/release-preview.yml', conclusion='success', run_attempt=2)
        tag = release.preview_tag(release.__version__, 'main', args.commit, args.run, '2')
        data = dict(tag=tag, repo=args.repository, commit=args.commit, version=release.__version__,
                    branch='main', release_id=123, inventory={'a': {}})

        def download(command, check):
            self.assertEqual(command[:3], ['gh', 'run', 'download'])
            self.assertIn('complete-receipt-2', command)
            self.assertTrue(check)
            (Path(command[-1]) / 'candidate.json').write_text(json.dumps(data))

        with patch.object(release, 'gh_json', return_value=info), \
             patch.object(release.subprocess, 'run', side_effect=download), \
             patch.object(release, 'check_sessions') as sessions, \
             patch.object(release, 'verify_draft', return_value=123) as verify, \
             patch.object(release, 'promote_draft') as promote:
            for field, bad in [('head_branch', 'experimental'), ('head_sha', 'c'*40),
                               ('conclusion', 'failure'), ('event', 'pull_request'), ('path', 'another.yml')]:
                with patch.dict(info, {field: bad}), self.assertRaises(ValueError):
                    release.promote(args)
            sessions.assert_not_called()
            with patch.dict(data, {'release_id': 321}), self.assertRaisesRegex(ValueError, 'Replaced draft'):
                release.promote(args)
            promote.assert_not_called()
            release.promote(args)
            sessions.assert_called_with(data, args.windows, args.ubuntu)
            verify.assert_called_with(args.repository, tag, args.commit, data['inventory'])
            promote.assert_called_once()

    def test_workflow_stages_only_and_installs_reader_before_validation(self):
        workflow = (Path(__file__).resolve().parents[1] / '.github/workflows/release-preview.yml').read_text()
        self.assertLess(workflow.index('pip install klayout==0.30.5'), workflow.index('assemble_prerelease.py'))
        self.assertIn('python scripts/studio_complete.py stage', workflow)
        self.assertNotIn('--public', workflow)
        self.assertNotIn('publish_release:', workflow)
        self.assertIn('path: candidate.json', workflow)
