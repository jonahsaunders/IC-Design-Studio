"""Inline trial controls for the selected test-plan requirement."""
from PySide6.QtWidgets import QWidget,QComboBox,QFormLayout,QHBoxLayout,QLabel,QLineEdit,QPushButton,QVBoxLayout
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QSlider, QCheckBox
from . import case_tuning
from .model import design_digest


class CaseTuner(QWidget):
    def __init__(self,workspace,baseline,definition,inspector):
        super().__init__()
        self.workspace=workspace;self.studio=workspace.studio;self.baseline=baseline
        self.definition=definition;self.inspector=inspector;self.trial=None
        layout=QVBoxLayout(self);form=QFormLayout();layout.addLayout(form)
        self.target=QComboBox();self.target.setAccessibleName('Parameter to tune')
        for cid,key,name in case_tuning.available(baseline['job']):self.target.addItem(name,(cid,key))
        self.value=QLineEdit();self.value.setAccessibleName('Trial parameter value')
        row=QHBoxLayout();row.addWidget(self.target,2);row.addWidget(self.value,1)
        self.run=QPushButton('Run This Case');self.apply=QPushButton('Apply Tested Value')
        for button in (self.run,self.apply):button.setAutoDefault(False);row.addWidget(button)
        form.addRow('Tune parameter',row);self.status=QLabel();self.status.setWordWrap(True);layout.addWidget(self.status)
        scale = QHBoxLayout()
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(-50,50)
        self.slider.setAccessibleName('Trial adjustment in percent of the captured value')
        self.percent = QLabel('0%')
        self.auto_run = QCheckBox('Simulate after adjustment')
        self.debounce = QTimer(self)
        self.debounce.setSingleShot(True)
        self.debounce.setInterval(450)
        self.debounce.timeout.connect(self.run_pending)
        self.slider.valueChanged.connect(self.adjust)
        self.auto_run.toggled.connect(lambda on: None if on else self.debounce.stop())
        scale.addWidget(self.slider,1)
        scale.addWidget(self.percent)
        scale.addWidget(self.auto_run)
        layout.addLayout(scale)
        tools = QHBoxLayout()
        layout.addLayout(tools)
        self.screen_button = QPushButton('Sensitivity…')
        self.verify = QPushButton('Apply and verify')
        for button in (self.screen_button, self.verify):
            button.setAutoDefault(False)
            tools.addWidget(button)
        tools.addStretch()
        self.screen_button.clicked.connect(self.show_ranking)
        self.verify.clicked.connect(lambda:workspace.call(lambda:self.commit(True)))
        self.target.currentIndexChanged.connect(self.load_value);self.load_value()
        self.value.textEdited.connect(self.clear_trial)
        self.run.clicked.connect(lambda:workspace.call(self.preview));self.apply.clicked.connect(lambda:workspace.call(self.commit))
        self.value.returnPressed.connect(lambda:workspace.call(self.preview))
        self.studio.run_manager.changed.connect(self.update_result)
        for previous in reversed(self.studio.run_manager.rows):
            if previous.get('summary') and previous['summary'].get('tuning') != baseline['id']:
                continue
            edit=(previous.get('job') or {}).get('tuning',{})
            if edit.get('baseline')==baseline['id'] and not edit.get('screen'):
                self.load_trial(previous)
                break

    def load_trial(self,row):
        self.debounce.stop()
        edit=row['job']['tuning']
        for index in range(self.target.count()):
            if tuple(self.target.itemData(index))==(edit['cell'],edit['target']):
                self.target.setCurrentIndex(index)
                self.value.setText(format(edit['value'],'.12g'))
                self.trial=row
                self.rendered=None
                self.update_result()
                break

    def show_ranking(self):
        from .sensitivity_ui import TrialRanking
        self.ranking=TrialRanking(self)
        self.ranking.show()

    def adjust(self, percent):
        if not self.target.currentData():
            return
        self.clear_trial()
        value = self.anchor * (1 + percent/100)
        self.value.setText(format(value, '.12g'))
        self.percent.setText(f'{percent:+d}%')
        if self.auto_run.isChecked():
            self.debounce.start()

    def run_pending(self):
        if not self.isVisible() or not self.auto_run.isChecked():
            return
        if getattr(self,'pending_row',{}).get('state') in ('Queued','Running','Stopping'):
            self.debounce.start()
            return
        self.workspace.call(self.preview)

    def clear_trial(self,*_):
        self.debounce.stop()
        self.trial=None;self.rendered=None;self.apply.setEnabled(False);self.verify.setEnabled(False);self.status.clear()

    def load_value(self,*_):
        self.clear_trial();key=self.target.currentData()
        self.run.setEnabled(bool(key))
        self.screen_button.setEnabled(bool(key))
        self.slider.blockSignals(True)
        self.slider.setValue(0)
        self.slider.blockSignals(False)
        self.percent.setText('0%')
        self.anchor = case_tuning.get_target(self.baseline['job']['project'],*key) if key else 0
        self.slider.setEnabled(bool(self.anchor))
        if key:self.value.setText(format(self.anchor,'.12g'))

    def preview(self):
        self.debounce.stop()
        if not self.studio.flush_inspector():return
        job=case_tuning.preview(self.baseline,*self.target.currentData(),self.value.text(),self.studio.prepare_simulation)
        self.trial=self.studio.run_manager.enqueue(job,self.studio.jobs_dir,self.baseline['name']+' · tuned')
        self.pending_row = self.trial
        self.update_result()

    def update_result(self):
        if not self.trial:return
        row=self.trial
        self.apply.setEnabled(False)
        self.verify.setEnabled(False)
        if row['state']!='Complete' or not row.get('result'):
            self.status.setText(row['state']+' · '+row.get('log','')[-220:]);return
        edit = row['job']['tuning']
        current = design_digest(self.studio.project)==edit['source']
        effect = ''
        if current:
            from .model import clone
            try:
                plan = clone(case_tuning.saved_plan(self.studio.project, edit))
                effect = case_tuning.plan_change(plan, edit)
            except ValueError as exc:
                effect = str(exc)
                current = False
        else:
            effect = 'The project changed. Rerun the baseline to apply this trial.'
        self.apply.setEnabled(current)
        self.verify.setEnabled(current)
        identity = (row['id'], current, effect)
        if self.rendered == identity:return
        self.rendered = identity
        a=case_tuning.measured(self.baseline,self.definition);b=case_tuning.measured(row,self.definition)
        before,after=a.get('value'),b.get('value');text=self.definition['name']
        if isinstance(before,(int,float)) and isinstance(after,(int,float)):
            text+=f" · baseline {before:.6g} → trial {after:.6g} {self.definition.get('unit','')} · Δ {after-before:+.5g}"
        else:text+=' · '+str(b.get('error') or 'Measurement unavailable')
        self.status.setText(text+' · '+str(b.get('status',''))+(' · '+effect if effect else ''))
        baseline=self.baseline.get('result') or {};candidate=row.get('result') or {}
        if candidate.get('silicon_report') and self.definition.get('stage') in ('schematic','post-layout'):
            from .verification_navigation import waveform
            try:baseline,candidate=(waveform(r,self.definition['stage']) for r in (baseline,candidate))
            except (ValueError,OSError) as exc:self.status.setText(text+' · '+str(exc));return
        try:
            baseline=case_tuning.loop_wave(self.baseline['job'],baseline,self.definition) or baseline
            candidate=case_tuning.loop_wave(row['job'],candidate,self.definition) or candidate
        except ValueError as exc:self.status.setText(text+' · '+str(exc));return
        names=[n for n in self.inspector.plot.names if n in candidate.get('traces',{}) and n in baseline.get('traces',{})]
        if not names:names=[n for n in candidate.get('traces',{}) if n in baseline.get('traces',{})][:2]
        if names and baseline.get('x_label')==candidate.get('x_label'):
            self.inspector.plot.set_result(candidate,names,compare=baseline)
            for c in candidate.get('diagnostics',{}).get('unity_crossings',[]):
                if 'Loop gain' in names:self.inspector.plot.add_marker('X',c['frequency_Hz'],0,'Loop gain')
            self.status.setText(self.status.text()+' · Solid trial, dashed baseline')

    def commit(self, verify=False):
        from .test_plans import case_count, MAX_INTERACTIVE_CASES
        from .verification_service import verify_trial
        from .model import clone
        if not self.trial or not self.studio.flush_inspector():
            return
        studio, trial = self.studio, self.trial
        edit = trial['job']['tuning']
        workspace = self.workspace
        if hasattr(workspace,'require_saved_setup'):
            workspace.require_saved_setup()
        preview = clone(studio.project)
        case_tuning.apply(preview, trial)
        plan = next((v for v in preview.get('test_plans',[]) if v['id']==edit.get('plan_id')),None)
        if verify and plan and case_count(plan)>MAX_INTERACTIVE_CASES:
            raise ValueError('This plan exceeds 200 cases. Apply the edit, then create a resumable campaign.')
        studio.commit(lambda p:case_tuning.apply(p,trial),'Apply tested parameter and matching plan changes')
        self.apply.setEnabled(False)
        self.verify.setEnabled(False)
        if hasattr(workspace,'reload_setup'):
            workspace.reload_setup()
        if not verify:
            return
        jobs = verify_trial(studio.project, edit, self.baseline, studio.run_manager.rows,
                            studio.prepare_simulation)
        studio.run_manager.enqueue_many(jobs,studio.jobs_dir,
            ['Verify · '+j.get('case',{}).get('test_name',self.baseline['name']) for j in jobs])
        if plan and hasattr(workspace,'runs'):
            workspace.refresh_plans(edit['plan_id'])
            workspace.refresh()
            workspace.baseline.setCurrentIndex(max(0,workspace.baseline.findData(edit['group'])))
            workspace.runs.setCurrentIndex(workspace.runs.findData(jobs[0]['case']['group']))
        studio.statusBar().showMessage(f'Applied trial and queued {len(jobs)} verification cases.',8000)
