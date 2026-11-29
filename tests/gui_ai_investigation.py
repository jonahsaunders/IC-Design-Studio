"""Exercise scoped answers, evidence navigation and the real simulation queue."""
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox, QFileDialog, QInputDialog, QLineEdit, QPlainTextEdit
from icstudio import ai_fixture_ui, ai_investigation as evidence, analog_guided, simulation, specifications
from icstudio.ai_trial_ui import Trial
from icstudio.model import clone, design_digest, load_project
from tests import gui_ai_assistant as desktop
from tests.test_ai_assistant import rc_spec


class InvestigationDesktop(unittest.TestCase):
    setUpClass = classmethod(desktop.AssistantDesktop.setUpClass.__func__)
    tearDownClass = classmethod(desktop.AssistantDesktop.tearDownClass.__func__)
    setUp = desktop.AssistantDesktop.setUp
    wait = desktop.AssistantDesktop.wait
    ask = desktop.AssistantDesktop.ask

    def test_workspace_keyboard_evidence_and_cancel(self):
        from icstudio.ai_project_ui import ReviewSheet
        panel=self.panel
        row=self.saved('100n',85)
        self.studio.show()
        self.studio.ask_about(row=row,requirement='Output swing')
        panel.investigations_button.setFocus()
        QTest.keyClick(panel.investigations_button,Qt.Key_Space)
        work=panel.project_tools.window
        work.activateWindow()
        QTest.qWaitForWindowActive(work)
        work.tabs.setCurrentIndex(1)
        work.review_button.setFocus()
        QTest.keyClick(work.review_button,Qt.Key_Space)
        self.assertIn('Lower limit',work.detail.toPlainText())
        self.assertTrue(work.open_button.isEnabled())
        work.filter.setCurrentText('Unchecked')
        self.assertTrue(work.findings.count())
        work.findings.setCurrentRow(work.findings.count()-1)
        selected=work.findings.currentItem().text()
        work.exact_finding.setFocus()
        QTest.keyClick(work.exact_finding,Qt.Key_Space)
        self.assertEqual(json.loads(work.detail.toPlainText())['status'],'Unchecked')
        panel.project_tools.save('Preserve the finding')
        self.assertEqual(work.findings.currentItem().text(),selected)
        self.assertIs(work.focusWidget(),work.exact_finding)
        work.tabs.setCurrentIndex(3)
        seen={}
        def inspect(dialog):
            def cancel():
                details=dialog.findChild(QCheckBox)
                fields={w.accessibleName():w for w in dialog.findChildren(QPlainTextEdit)}
                seen['initially_hidden']=fields['Exact reviewer requests'].isHidden()
                details.setFocus()
                QTest.keyClick(details,Qt.Key_Space)
                seen['prompt']=fields['Exact reviewer requests'].toPlainText()
                seen['recipients']=fields['Recipients and review scope'].toPlainText()
                seen['cancel']=dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.Cancel).isVisible()
                seen['modality']=dialog.windowModality()
                QTest.keyClick(dialog,Qt.Key_Escape)
            QTimer.singleShot(0,cancel)
            return QDialog.exec(dialog)
        with patch.object(ReviewSheet,'exec',inspect), patch.object(panel.project_tools.agents,'launch') as send:
            work.send_review.click()
            send.assert_not_called()
        self.assertEqual(seen['modality'],Qt.WindowModal)
        self.assertTrue(seen['cancel'] and seen['initially_hidden'])
        self.assertIn('local-test',seen['recipients'])
        self.assertIn('Review the supplied records',seen['prompt'])
        work.close()

    def test_excerpt_validation_retains_draft_and_cancel(self):
        from icstudio.ai_project_ui import ReviewSheet
        tools=self.panel.project_tools
        self.studio.ask_about()
        tools.show()
        work=tools.window
        states=[]
        with patch('icstudio.ai_project_ui.sys.platform','darwin'):
            sheet=ReviewSheet(work,'Attach Document Excerpt')
            self.assertEqual(sheet.windowType(),Qt.Sheet)
            self.assertEqual(sheet.windowModality(),Qt.WindowModal)
            sheet.deleteLater()
        def inspect(dialog):
            def type_excerpt():
                fields=dialog.findChildren(QLineEdit)
                excerpt=dialog.findChild(QPlainTextEdit)
                box=dialog.findChild(QDialogButtonBox)
                attach=next(b for b in box.buttons() if box.buttonRole(b)==QDialogButtonBox.AcceptRole)
                states.append(attach.isEnabled())
                fields[0].setText('Reference manual')
                fields[1].setText('Section 2')
                excerpt.setPlainText('x'*4001)
                states.append(attach.isEnabled())
                excerpt.setPlainText('Connect the return to ground.')
                states.append(attach.isEnabled())
                states.append(fields[0].text())
                QTest.keyClick(dialog,Qt.Key_Escape)
            QTimer.singleShot(0,type_excerpt)
            return QDialog.exec(dialog)
        with patch.object(ReviewSheet,'exec',inspect):
            work.document()
        self.assertEqual(states,[False,False,True,'Reference manual'])
        self.assertNotIn('document',self.panel.project_evidence)
        work.close()

    def test_investigation_text_size_persists_and_reflows(self):
        self.studio.ask_about()
        tools=self.panel.project_tools
        tools.show()
        window=tools.window
        window.tabs.setCurrentIndex(3)
        initial=window.question.fontMetrics().height()
        window.resize(660,600)
        window.size_group.actions()[-1].trigger()
        self.app.processEvents()
        self.assertEqual(window.text_percent,200)
        self.assertGreater(window.question.fontMetrics().height(),initial*1.6)
        for button in (window.send_review,window.arm_review):
            self.assertGreaterEqual(button.width(),button.sizeHint().width())
        window.close()
        tools.show()
        self.assertEqual(tools.window.size_group.checkedAction().data(),200)
        tools.window.close()

    def test_saved_cell_review_resume_and_separate_design_branch(self):
        from icstudio.model import save_project
        from icstudio.project_git import ProjectGit
        studio,panel = self.studio,self.panel
        tools = panel.project_tools
        row = self.saved('100n',85)
        studio.ask_about(row=row,requirement='Output swing')
        panel.note.setText('Why is the swing low?')
        panel.remember_send()
        panel.receive_explanation('The saved output missed the limit.')
        key = tools.save('Cold start')
        tools.show()
        report = tools.review()
        self.assertTrue(any(f.get('run')==row['id'] and f['status']=='FAIL' for f in report['findings']))
        self.assertTrue(tools.window.findings.count())
        self.assertIn('Why is the swing low?',tools.window.history.toPlainText())
        studio.path = self.settings_file.parent/'branch-test.icproj'
        save_project(studio.project,studio.path)
        branch = tools.fork()
        git = ProjectGit(studio.path,studio.project['id'])
        self.assertEqual(git.active().name,'main')
        self.assertEqual(design_digest(git.load(branch.head)),design_digest(row['job']['project']))
        self.assertNotEqual(branch.head,git.active().head)
        panel.new_investigation()
        tools.resume(key)
        self.assertEqual(panel.current_row()['id'],row['id'])
        self.assertIn('saved output',panel.answer.toPlainText())
        self.assertEqual(tools.fork().head,branch.head)
        self.assertIn('cell review',panel.current_prompt())
        tools.window.close()

    @unittest.skipUnless(os.environ.get('ICSTUDIO_NGSPICE'), 'requires configured ngspice')
    def test_voltage_reference_procedure_runs_real_jobs(self):
        from icstudio.ai_project_ui import ReviewSheet
        project = load_project(Path(__file__).resolve().parents[1]/'examples/gf180-banba/banba.icproj')
        self.studio.set_project(project)
        self.studio.ask_about()
        tools = self.panel.project_tools
        tools.show()
        work = tools.window
        work.tabs.setCurrentIndex(2)
        self.assertEqual(work.recipes.currentText(),'Characterize voltage reference')
        def queue(dialog):
            button=next(b for b in dialog.findChild(QDialogButtonBox).buttons() if b.text()=='Queue Runs')
            QTimer.singleShot(0,lambda:QTest.keyClick(button,Qt.Key_Space))
            return QDialog.exec(dialog)
        with patch.object(ReviewSheet,'exec',queue):
            work.run_recipe()
        self.assertFalse(work.progress.isHidden())
        self.assertEqual(work.progress.maximum(),6)
        end = time.monotonic()+60
        while tools.batches and time.monotonic()<end:
            QTest.qWait(20)
        self.assertFalse(tools.batches)
        self.assertTrue(work.progress.isHidden())
        result = self.panel.project_evidence['procedure results']
        self.assertTrue(all(r['state']=='Complete' for r in result['runs']),result)
        self.assertEqual(len(result['runs']),6)
        self.assertTrue(any(r.get('maximum_V',0)>.75 for r in result['runs']))
        self.assertTrue(any(m['name']=='Startup overshoot limit' and m['status']=='FAIL'
                            for r in result['runs'] for m in r['measurements']))
        self.assertTrue(result['temperature_drift'])
        self.assertTrue(any('endpoint_line_sensitivity_V_per_V' in r for r in result['runs']))
        work.show_results()
        self.assertIn(result['runs'][0]['run'],work.results.toPlainText())
        self.assertIn('Line sensitivity',work.results.toPlainText())
        work.exact_result.setChecked(True)
        self.assertEqual(json.loads(work.results.toPlainText()),result)
        work.close()

    def test_reviewers_complete_in_original_thread_and_restore_routine(self):
        from PySide6.QtCore import QByteArray,QObject,QTimer,Signal
        from PySide6.QtNetwork import QNetworkReply
        class Reply(QObject):
            readyRead = Signal()
            finished = Signal()

            def setReadBufferSize(self,_): pass
            def readAll(self):
                return QByteArray(b'{"choices":[{"message":{"content":"Check the recorded limits."}}]}')
            def error(self): return QNetworkReply.NoError
            def attribute(self,_): return 200
            def abort(self): self.finished.emit()

        calls = []
        def post(req,body):
            calls.append((req.url().toString(),bytes(body)))
            reply = Reply(agents)
            QTimer.singleShot(0,reply.finished.emit)
            return reply

        self.studio.ask_about()
        panel = self.panel
        tools = panel.project_tools
        agents = tools.agents
        report = tools.review()
        key = panel.thread_key
        roles = {k:'custom' for k in ('Layout reviewer','Simulation reviewer')}
        cfg = dict(roles=roles,question='Review the cell.',reference=None,peer=None)
        requests = agents.requests(roles,report,cfg['question'])
        with patch.object(agents.network,'post',side_effect=post):
            group = agents.launch(requests,'https://example.invalid/phone')
            panel.new_investigation()
            tools.save('Other question')
            self.wait(lambda:any(k=='phone notification' for k,_ in tools.store().history(key)))
        self.assertNotIn(group,agents.groups)
        self.assertNotIn('reviewers',panel.project_evidence)
        self.assertEqual(len(calls),3)
        self.assertNotIn(report['design'].encode(),calls[-1][1])
        tools.resume(key)
        self.assertEqual([r['state'] for r in panel.project_evidence['reviewers']['reviews']],['Complete','Complete'])
        agents.arm(requests,'Webhook','',report,cfg)
        try:
            self.assertTrue(agents.server.server_port)
            old = agents.secret
            agents.disarm(forget=False)
            agents.restore()
            self.assertNotEqual(agents.secret,old)
            with patch.object(agents,'automatic') as automatic:
                agents.webhook_received(old)
                automatic.assert_not_called()
                agents.webhook_received(agents.secret)
                automatic.assert_called_once()
        finally:
            agents.disarm()

    def test_authenticated_webhook_dispatches_two_provider_profiles(self):
        from http.client import HTTPConnection
        self.studio.ask_about()
        panel = self.panel
        panel.configure('ollama',panel.profile('custom')[0],'second-test-model','')
        tools = panel.project_tools
        agents = tools.agents
        report = tools.review()
        key = panel.thread_key
        roles = {'Layout reviewer':'ollama','Simulation reviewer':'custom'}
        cfg = dict(roles=roles,question='Review the cell.',reference=None,peer=None)
        requests = agents.requests(roles,report,cfg['question'])
        self.server.answer = 'Review complete.'
        agents.arm(requests,'Webhook','',report,cfg)
        try:
            for token,expected in [('incorrect',403),(agents.secret,202)]:
                connection = HTTPConnection('127.0.0.1',agents.server.server_port,timeout=3)
                try:
                    connection.request('POST','/review',headers={'Authorization':'Bearer '+token})
                    self.assertEqual(connection.getresponse().status,expected)
                finally:
                    connection.close()
            self.wait(lambda:any(k=='delegation finished' for k,_ in tools.store().history(key)))
            reviews = panel.project_evidence['reviewers']['reviews']
            self.assertEqual({(r['provider'],r['model'],r['state']) for r in reviews},
                             {('ollama','second-test-model','Complete'),('custom','local-test','Complete')})
        finally:
            agents.disarm()

    @unittest.skipUnless(os.environ.get('ICSTUDIO_NGSPICE'), 'requires configured ngspice')
    def test_banba_cited_peak_and_hierarchical_connection(self):
        from icstudio.engines import run_ngspice
        from icstudio.canvas import Canvas
        from icstudio.ai_evidence import follow
        project_dir = Path(__file__).resolve().parents[1]/'examples/gf180-banba'
        project = load_project(project_dir/'banba.icproj')
        setup = next(s for s in project['simulation_setups'] if s['name'] == 'Banba power-on startup')
        studio, panel = self.studio, self.panel
        studio.set_project(project)
        job = studio.prepare_simulation(setup['settings'], 'ngspice', project, setup['cell'])
        with tempfile.TemporaryDirectory() as folder:
            result = run_ngspice(project, setup['cell'], setup['settings'], os.environ['ICSTUDIO_NGSPICE'], folder)
        specifications.attach(job, result)
        row = studio.run_manager.enqueue(job, studio.jobs_dir, setup['name'], dict(id='fixture', result=result))
        studio.ask_about(row=row, requirement='Startup overshoot limit')
        reference = json.loads((project_dir/'validation.json').read_text())['startup']
        peak = panel.check['actual']['value']
        self.assertEqual(peak, max(result['traces']['vref']))
        self.assertEqual(panel.check['actual']['status'], reference['specifications'][1]['status'])
        final = evidence.saved_check(row, 'Reference initial window')['actual']
        self.assertEqual(final['value'], result['traces']['vref'][-1])
        self.assertEqual(final['status'], reference['specifications'][0]['status'])
        panel.current_prompt()
        key = next(k for k,v in panel.citations.items() if v.definition['name'] == 'Startup overshoot limit')
        panel.remember_send()
        panel.receive_explanation(f'Peak [[e:{key}]]. Inspect [[net:VREF]]. <a href="other">Other</a>')
        self.assertIn(f'{peak:.6g} V', panel.answer.toPlainText())
        self.assertIn('max .75 V', panel.answer.toPlainText())
        self.assertNotIn('href="other"', panel.answer.toHtml())
        link = next(k for k,v in panel.answer_links.items() if v is panel.citations[key])
        panel.answer.anchorClicked.emit(QUrl('studio:'+link))
        inspector = panel.windows[-1]
        marker = inspector.plot.markers[0]
        self.assertAlmostEqual(marker['y'], peak)
        self.assertEqual(marker['x'], result['x'][result['traces']['vref'].index(peak)])
        inspector.close()
        link = next(k for k,v in panel.answer_links.items() if v == 'net:VREF')
        panel.answer.anchorClicked.emit(QUrl('studio:'+link))
        self.assertEqual(panel.followed['net'].upper(), 'VREF')
        self.assertTrue(panel.windows[-1].findChild(Canvas).selection)
        panel.windows[-1].close()
        with patch.object(QInputDialog, 'getItem', return_value=('Instance · XDUT/XSTART', True)):
            panel.follow_button.click()
        self.assertEqual(panel.followed['cell'], 'startup')
        self.assertIn('XDUT/XSTART/', panel.preview.toPlainText())
        with self.assertRaises(ValueError):
            follow(project, setup['cell'], 'instance', 'XSTART')
        panel.windows[-1].close()
        panel.experiment_button.trigger()
        trial = panel.windows[-1]
        trial.target.setCurrentIndex(trial.target.findData('temperature'))
        trial.value.setText('85')
        trial.start.click()
        self.wait(lambda: panel.comparison is not None)
        replay, warmer = panel.comparison['baseline'], panel.comparison['variant']
        self.assertEqual((replay['state'], warmer['state']), ('Complete','Complete'))
        self.assertEqual(warmer['conditions']['temperature'], 85)
        origin_peak = next(m for m in replay['measurements'] if m['name'] == 'Startup overshoot limit')
        self.assertAlmostEqual(origin_peak['value'], peak, places=5)
        measured = next(m for m in warmer['measurements'] if m['name'] == origin_peak['name'])
        self.assertEqual(measured['value'], max(trial.rows[1]['result']['traces']['vref']))
        self.assertAlmostEqual(measured['delta'], measured['value'] - origin_peak['value'])
        trial.close()

    def test_experiment_returns_to_its_question_and_reopens_overlay(self):
        studio, panel = self.studio, self.panel
        row = self.saved('100n', 85)
        studio.ask_about(row=row, requirement='Output swing')
        panel.note.setText('Will a smaller load help?')
        panel.remember_send()
        panel.receive_explanation('Try a smaller load.\n```experiment\n{"target":"C1.value","value":"1n"}\n```')
        panel.experiment_button.trigger()
        trial = panel.windows[-1]
        trial.start.click()
        self.wait(lambda: panel.comparison is not None)
        recorded = panel.comparison
        self.assertEqual(recorded['question'], 'Will a smaller load help?')
        self.assertEqual(recorded['baseline']['measurements'][0]['status'], 'FAIL')
        changed = recorded['variant']['measurements'][0]
        self.assertEqual(changed['status'], 'PASS')
        self.assertGreater(changed['delta'], 0)
        self.assertEqual(recorded['variant']['id'], trial.rows[1]['id'])
        self.assertIn('C1.value', panel.answer.toPlainText())
        trial.close()
        panel.answer.anchorClicked.emit(QUrl('studio:overlay'))
        self.assertIsNotNone(panel.windows[-1].layout().itemAt(0).widget().plot.compare)
        panel.windows[-1].close()
        panel.note.setText('What changed?')
        self.assertIn(recorded['variant']['id'], panel.current_prompt())
        panel.experiment_button.trigger()
        old_trial = panel.windows[-1]
        studio.ask_about(row=row, requirement='Output swing')
        old_trial.comparison_completed.emit(('C1.value', 1e-7, '1n'), trial.rows)
        self.assertIsNone(panel.comparison)
        self.assertNotIn('Measured one-change experiment', panel.current_prompt())
        old_trial.close()

    def saved(self, capacitance, temp):
        s = self.studio
        p = clone(s.project)
        c = next(c for c in p['cells'] if c['id']==s.cid)
        next(d for d in c['devices'] if d['name']=='C1')['value'] = capacitance
        c['specifications'] = [dict(name='Output swing', expression='max(V("vout"))',min=1,unit='V')]
        settings = {**p['analysis'], 'type':'tran','stop':'100u','step':'200n','temperature':temp}
        job = s.prepare_simulation(settings,'builtin',p,s.cid)
        result = simulation.run(p,s.cid,settings)
        specifications.attach(job,result)
        return s.run_manager.enqueue(job,s.jobs_dir,'Transient '+str(temp)+' C',dict(id='fixture',result=result))

    def test_failure_to_waveform_followup_and_one_change(self):
        s, panel = self.studio, self.panel
        baseline = self.saved('100n',85)
        passing = self.saved('1n',27)
        self.assertEqual(evidence.checks(baseline)[0]['actual']['status'],'FAIL')
        self.assertEqual(evidence.checks(passing)[0]['actual']['status'],'PASS')
        active_hash = design_digest(s.project)
        s.ask_about(row=baseline,requirement='Output swing')
        self.assertIn('85',panel.evidence_note.text())
        self.assertIn('min 1 V',panel.evidence_note.text())
        self.assertTrue(panel.wave_button.isEnabled())
        self.assertTrue(panel.pass_button.isEnabled())
        panel.wave_button.click()
        inspector = panel.windows[-1]
        self.assertEqual(inspector.project,baseline['job']['project'])
        self.assertTrue(inspector.plot.names)
        inspector.close()
        with patch.object(QInputDialog,'getItem',return_value=('C1',True)):
            panel.device_button.click()
        self.assertIn('C1',panel.windows[-1].note.text())
        panel.windows[-1].close()
        panel.pass_button.trigger()
        self.assertIsNotNone(panel.windows[-1].layout().itemAt(0).widget().plot.compare)
        panel.windows[-1].close()
        panel.note.setText('Why did the output miss its limit?')
        self.ask('The recorded output swing missed the 1 V limit.')
        panel.note.setText('Does it also fail at room temperature?')
        prompt = panel.preview.toPlainText()
        self.assertIn('Why did the output miss',prompt)
        self.assertIn('other_recorded_conditions',prompt)
        self.assertIn('"temperature": 27',prompt)
        self.ask('The 27 °C run passed. Try the smaller load.\n```experiment\n{"target":"C1.value","value":"1n"}\n```')
        self.assertEqual(panel.suggestion,('C1.value','1n'))
        panel.experiment_button.trigger()
        trial = panel.windows[-1]
        self.assertIsInstance(trial,Trial)
        self.assertEqual(trial.target.currentData(),'C1.value')
        self.assertFalse(trial.rows)
        trial.start.click()
        self.wait(lambda: trial.rows and all(r['state'] not in ('Running','Queued') for r in trial.rows))
        self.assertEqual([r['state'] for r in trial.rows],['Complete','Complete'])
        self.assertIsNotNone(trial.overlay.plot.compare)
        self.assertEqual(evidence.checks(trial.rows[1])[0]['actual']['status'],'PASS')
        with tempfile.TemporaryDirectory() as td:
            path = str(Path(td)/'variant.icproj')
            with patch.object(QFileDialog,'getSaveFileName',return_value=(path,'')):
                trial.keep.click()
            variant = load_project(path)
            self.assertNotEqual(variant['id'],s.project['id'])
            self.assertEqual(evidence.parameters({**baseline['job'],'project':variant})['C1.value'],1e-9)
        self.assertEqual(design_digest(s.project),active_hash)
        trial.close()
        panel.remove_attachment('requirement')
        self.assertFalse(panel.turns)
        self.assertIsNone(panel.check)
        panel.remove_attachment('run')
        self.assertFalse(panel.preview.toPlainText())

    def test_schematic_pin_survives_navigation_and_visual_draft(self):
        s, panel = self.studio, self.panel
        from icstudio.model import example
        p, cid = analog_guided.teaching_example(example(),'differential_pair')
        s.set_project(p)
        s.ask_about()
        name = panel.pinned.cell['name']
        first = panel.preview.toPlainText()
        s.cid = cid
        s.refresh()
        panel.note.setText('Which cell did I select?')
        self.assertEqual(panel.pinned.cell['name'],name)
        self.assertIn('"circuit": "'+name+'"',first)
        self.assertIn('"circuit": "'+name+'"',panel.preview.toPlainText())
        panel.action.setCurrentIndex(panel.action.findData('bench'))
        cell = s.cell
        ports = cell['ports']
        candidates = [p for p in ports if 'OUT' in p.upper()][:2]
        self.assertEqual(len(candidates),2)
        connections = {n:dict(kind='observe') for n in ports}
        connections['VDD'] = dict(kind='dc',value='1.8')
        connections['VSS'] = dict(kind='ground')
        spec = dict(name='diff_visual',analysis={'type':'op'},connections=connections,probes=['@output'],
                    measurements=[dict(name='output',node='@output',max='1.8')],output_candidates=candidates)
        self.ask(json.dumps(spec))
        self.assertFalse(panel.add_button.isEnabled())
        self.assertEqual(panel.fixture_view.candidates,set(candidates))
        editor = ai_fixture_ui.FixtureEditor(panel,spec)
        editor.output.setCurrentText(candidates[1])
        editor.connections['VDD'][1]['value'].setText('1.5')
        editor.measure.item(0,3).setText('1.5')
        edited = editor.preview()
        self.assertEqual(edited['probes'],[candidates[1]])
        self.assertEqual(edited['measurements'][0]['max'],'1.5')
        editor.close()
        panel.fixture_view.resize(400,300)
        panel.fixture_view.fit()
        pt = next(pt for name,pt in panel.fixture_view.marks() if name==candidates[0])
        QTest.mouseClick(panel.fixture_view, Qt.LeftButton, pos=pt.toPoint())
        self.assertTrue(panel.add_button.isEnabled())
        self.assertEqual(panel.proposal[1]['probes'],[candidates[0]])

    def test_run_draft_without_saving(self):
        from icstudio.spice_program import find_ngspice
        if not find_ngspice():
            self.skipTest('ngspice required for a native saved bench')
        s, panel = self.studio, self.panel
        panel.action.setCurrentIndex(panel.action.findData('bench'))
        self.ask(json.dumps(rc_spec()))
        editor = ai_fixture_ui.FixtureEditor(panel,rc_spec())
        editor.overrides['C1.value'][0].setText('2n')
        self.assertEqual(editor.preview()['overrides']['C1.value'],'2n')
        editor.close()
        before = design_digest(s.project)
        panel.draft_button.click()
        trial = panel.windows[-1]
        trial.start.click()
        self.wait(lambda: trial.rows and trial.rows[0]['state'] not in ('Running','Queued'))
        self.assertEqual(trial.rows[0]['state'],'Complete',trial.status.text())
        self.assertTrue(trial.overlay.trace.count())
        self.assertEqual(design_digest(s.project),before)
        self.assertFalse(s.project.get('testbenches'))

    def test_stale_followup_and_incompatible_measurement(self):
        s, panel = self.studio, self.panel
        failed = self.saved('100n',85)
        other = self.saved('1n',27)
        other['job']['project']['cells'][0]['specifications'][0]['min'] = 0.5
        s.ask_about(row=failed,requirement='Output swing')
        self.assertFalse(panel.pass_button.isEnabled())
        self.assertNotIn(other['name'],panel.preview.toPlainText())
        invalid = 'Try a load.\n```experiment\n{"target":"C1.value","value":true}\n```'
        self.assertEqual(evidence.split_suggestion(invalid,{'C1.value':1e-9}),('Try a load.',None))
        panel.action.setCurrentIndex(panel.action.findData('bench'))
        self.ask(json.dumps(rc_spec()))
        s.commit(lambda p:p.update(name='Changed since draft'),'Rename')
        panel.note.setText('Try the same test again')
        self.ask(json.dumps(rc_spec()))
        self.assertFalse(panel.add_button.isEnabled())
        self.assertIn('circuit changed',panel.status.text())
        s.ask_about()
        panel.remove_attachment('circuit')
        self.assertFalse(panel.send_button.isEnabled())
