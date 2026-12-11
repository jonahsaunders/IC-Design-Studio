"""Fault injection for the SKY 26e workflow artifact importer."""
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from icstudio import model, tapeout, tapeout_review as review
from icstudio.digital_examples import uart_project


class ReportTests(unittest.TestCase):
    def put(self, name, contents):
        path = self.root / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(contents if isinstance(contents, bytes) else contents.encode())
        return path

    def bind(self):
        self.receipt['files'] = {p.relative_to(self.root).as_posix(): review.sha(p)
                                 for p in self.root.rglob('*') if p.is_file() and p.name != 'receipt.json'}
        self.put('receipt.json', json.dumps(self.receipt))

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'evidence'
        self.package = self.root.parent / 'source.zip'
        self.project = uart_project()
        self.top = top = tapeout.DEFAULT_TOP
        self.package.write_bytes(tapeout.prepare(self.project, title='UART', author='Studio'))
        with zipfile.ZipFile(self.package) as archive:
            for name in archive.namelist():
                if name.startswith('src/') or name == 'info.yaml':
                    self.put('tt_submission/' + name, archive.read(name))
            self.receipt = dict(schema=1, jobs=dict.fromkeys(review.JOBS, 'success'), run='234', attempt='1',
                                repository='owner/uart', commit='1'*40,
                                manifest=tapeout._sha(archive.read(tapeout.MANIFEST)))
        self.put(review.SUB+'commit_id.json', json.dumps(dict(commit='1'*40,
            workflow_url='https://github.com/owner/uart/actions/runs/234')))
        self.put(review.SUB+'pdk.json', json.dumps(dict(PDK='sky130A', PDK_VERSION=tapeout.HARDENING_PDK,
                                                       FLOW_VERSION=tapeout.LIBRELANE)))
        self.put(review.SUB+top+'.v', f'module {top}(); sky130_fd_sc_hd__inv_1 U(); endmodule')
        self.gds = self.put(review.SUB+top+'.gds', 'mock geometry')
        self.put(review.SUB+top+'.lef', f'MACRO {top}\n')
        for rc in ('min', 'nom', 'max'):
            self.put(review.SUB+top+'.'+rc+'.spef', f'*DESIGN "{top}"\n')
        metrics = [f'{name},0' for name in review.COUNTS]
        for name in review.ELECTRICAL:
            metrics.extend(f'{name}__corner:{c},0' for c in review.CORNERS)
        for name in review.SLACK:
            metrics.append(f'{name},0.03')
            metrics.extend(f'{name}__corner:{c},0.03' for c in review.CORNERS)
        self.metrics = self.put(review.SUB+'stats/metrics.csv', '\n'.join(metrics) + '\n')
        for corner in review.CORNERS:
            for mode in ('min','max'):
                self.put(f'timing_paths/{corner}/{mode}.rpt',
                         f'Startpoint: a\nEndpoint: b\nPath Group: clk\nPath Type: {mode}\n'
                         '  0.02 0.4 ^ u1/Q (ff)\n  data (net)\n 0.03 slack (MET)\n')
            self.put(f'timing_paths/{corner}/power.rpt', 'Total 1e-5 2e-5 0 3e-5 100%')
        for name in ('rtl_test_results', 'gatelevel_test_results'):
            self.gate = self.put(name+'/results.xml',
                                 '<testsuite><testcase name="frames_reset_enable"/></testsuite>')
        self.put('precheck_reports/results.xml', '<testsuites><testsuite>' +
                 ''.join(f'<testcase name="{name}"/>' for name in review.PRECHECKS) + '</testsuite></testsuites>')
        self.bind()

    def run_review(self):
        with patch.object(review, 'stream_check', return_value={'synthetic': True}):
            return review.review(self.project, self.package, self.root)

    def test_paths_match_every_corner_and_reject_mixed_reports(self):
        detail = self.run_review()['checks']['paths']['max_ss_100C_1v60']
        self.assertEqual(detail['hold']['steps'][0]['net'], 'data')
        self.assertEqual(detail['power']['total_w'], 3e-5)
        report = self.root/'timing_paths/max_ss_100C_1v60/min.rpt'
        report.write_text(report.read_text().replace('0.03 slack', '0.15 slack'))
        self.bind()
        self.assertIn('path slack', self.run_review()['blockers'][0])
        report.unlink()
        self.bind()
        self.assertEqual(self.run_review()['status'], 'blocked')

    def test_reject_inconsistent_power_after_rebinding(self):
        self.put('timing_paths/max_ss_100C_1v60/power.rpt','Total 1e-5 2e-5 0 8e-5 100%')
        self.bind()
        blocked = self.run_review()
        self.assertEqual(blocked['status'],'blocked')
        self.assertIn('power components',blocked['blockers'][0])

    def test_handoff_rechecks_source_and_preserves_earlier_bundle(self):
        from icstudio import handoff_bundle
        out = self.root.parent/'handoff.zip'
        with patch.object(review, 'stream_check', return_value={'synthetic':True}):
            verified = review.review(self.project,self.package,self.root)
            args = (self.project,self.package,self.root,None,out,verified)
            receipt = handoff_bundle.build(*args)
            with zipfile.ZipFile(out) as z:
                self.assertEqual(set(z.namelist()),set(receipt['files'])|{'handoff.json'})
                self.assertEqual(z.read('source.zip'),self.package.read_bytes())
            with self.assertRaises(FileExistsError):
                handoff_bundle.build(*args)
            self.gate.write_text('changed')
            with self.assertRaisesRegex(ValueError,'Checks changed'):
                handoff_bundle.build(*args)
            self.assertFalse(any('Passed' == row[1] for row in handoff_bundle.dashboard(
                review.review(self.project,self.package,self.root))))

    def test_remote_dispatch_is_bound_to_the_reviewed_export(self):
        from icstudio import hardening_session
        import hashlib
        changed=set()
        calls = []
        def call(*args):
            calls.append(args)
            path = args[1]
            if 'branches/' in path:
                return dict(commit=dict(sha='1'*40))
            if '/git/trees/' in path:
                tree=[]
                with zipfile.ZipFile(self.package) as archive:
                    for name in archive.namelist():
                        data=archive.read(name)+(b'changed' if name in changed else b'')
                        blob=hashlib.sha1(f'blob {len(data)}\0'.encode()+data,usedforsecurity=False).hexdigest()
                        tree.append(dict(type='blob',path=name,mode='100644',sha=blob))
                return dict(tree=tree,truncated=False)
            if path.endswith('/jobs'):
                return dict(jobs=[dict(name='build',conclusion='success',status='completed')])
            if path.endswith('/runs/12'):
                return dict(head_sha='1'*40,status='completed')
            if 'workflows/gds.yaml/runs' in path:
                return dict(workflow_runs=[dict(head_branch='main',head_sha='1'*40,id=12)]
                            if any('--method' in a for a in calls) else [])
            return {}
        args = (self.project,None,self.package,'owner/uart','main')
        with self.assertRaises(ValueError):
            hardening_session.dispatch(*args,call=lambda *a:dict(commit=dict(sha='2'*40),content=''))
        for name in ['src/tt_wrapper.v','test/tb.v','studio/constraints.sdc','.github/workflows/gds.yaml']:
            changed.add(name)
            with self.assertRaisesRegex(ValueError,'differs at'):
                hardening_session.dispatch(*args,call=call)
            changed.clear()
        self.assertFalse(any('--method' in a for a in calls))
        state = hardening_session.dispatch(*args,call=call)
        self.assertEqual(hardening_session.poll(state,call),('build success',True))
        self.assertEqual(state['run'],12)
        self.assertEqual(sum('--method' in a for a in calls),1)

    def test_source_match_and_no_acceptance(self):
        result = self.run_review()
        self.assertEqual(result['blockers'], [])
        self.assertEqual(result['shuttle_acceptance'], 'not_run')
        self.assertEqual(result['status'], 'reviewed')
        self.project['digital']['files'][0]['text'] += '\n// updated'
        self.assertIn('Stale package', self.run_review()['blockers'][0])

    def test_slew_and_missing_slow_corner_override_positive_aggregate(self):
        data = self.metrics.read_text().replace('design__max_slew_violation__count,0',
                                                'design__max_slew_violation__count,2')
        self.metrics.write_text(data.replace('timing__setup__ws__corner:max_ss_100C_1v60,0.03', ''))
        self.bind()
        errors = self.run_review()['blockers'][0]
        self.assertIn('max_slew', errors)
        self.assertIn('max_ss', errors)

    def test_missing_electrical_corner_and_individual_supply_violation(self):
        data = self.metrics.read_text().replace('design__power_grid_violation__count__net:VPWR,0',
                                                'design__power_grid_violation__count__net:VPWR,1')
        self.metrics.write_text(data.replace('design__max_fanout_violation__count__corner:min_ff_n40C_1v95,0', ''))
        self.bind()
        errors = self.run_review()['blockers'][0]
        self.assertIn('VPWR', errors)
        self.assertIn('min_ff', errors)

    def test_reports_must_be_unchanged_from_the_same_run(self):
        self.gate.write_text('<testsuite/>')
        self.assertIn('checksum', self.run_review()['blockers'][0])
        self.receipt['commit'] = '2'*40
        self.bind()
        self.assertIn('different runs', self.run_review()['blockers'][0])

    def test_collect_independent_failures(self):
        self.metrics.write_text('timing__setup__ws,0.5\ntiming__hold__ws,-1.0\n')
        self.receipt['jobs']['precheck'] = 'failure'
        self.gate.write_text('<testsuite><testcase name="frames_reset_enable"><failure/></testcase></testsuite>')
        self.put(review.SUB+'pdk.json', json.dumps(dict(PDK='wrong')))
        self.bind()
        result = self.run_review()
        self.assertEqual(result['status'], 'blocked')
        self.assertEqual(len(result['blockers']), 4, result)

    def test_empty_skipped_or_malformed_xml_and_nonfinite_metrics(self):
        for data in ('<testsuite/>', '<testsuite><testcase name="frames_reset_enable"><skipped/></testcase></testsuite>',
                     '<testsuite errors="1"><testcase name="frames_reset_enable"/></testsuite>', 'abc'):
            self.gate.write_text(data)
            self.bind()
            self.assertIn('gatelevel_test_results', self.run_review()['blockers'][0])
        for value in ('nan', 'inf', 'bad'):
            self.metrics.write_text(f'timing__setup__ws,2\ntiming__hold__ws,{value}\n')
            with self.assertRaises(ValueError):
                review.timings(self.metrics)

    def test_cli_blocked_review_preserves_inputs(self):
        from contextlib import redirect_stdout
        from icstudio.digital_cli import main
        project = self.root.parent / 'source.icproj'
        output = self.root.parent / 'review.json'
        model.save_project(self.project, project)
        self.gate.unlink()
        with redirect_stdout(io.StringIO()):
            code = main(['review-tapeout', str(project), str(self.package), str(self.root), '--output', str(output)])
        self.assertEqual(code, 1)
        self.assertIn('inventory', json.loads(output.read_text(encoding='utf-8'))['blockers'][0])

    def test_geometry_reads_real_stream_and_catches_missing_pin(self):
        try:
            import klayout.db as db
        except ImportError:
            self.skipTest('KLayout required')
        layout = db.Layout()
        layout.dbu = 0.001
        cell = layout.create_cell(self.top)
        child = layout.create_cell('mapped_cell')
        layer = layout.layer(68, 20)
        child.shapes(layer).insert(db.Box(0, 0, 161000, 111520))
        cell.insert(db.CellInstArray(child.cell_index(), db.Trans()))
        for name in sorted(review.PINS - {'clk'}):
            cell.shapes(layer).insert(db.Text(name, db.Trans(10, 10)))
        layout.write(str(self.gds))
        with self.assertRaisesRegex(ValueError, 'clk'):
            review.stream_check(self.gds, self.top)
        cell.shapes(layer).insert(db.Text('clk', db.Trans(10, 10)))
        layout.write(str(self.gds))
        self.assertEqual(review.stream_check(self.gds, self.top)['cells'], 2)
