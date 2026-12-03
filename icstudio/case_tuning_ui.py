"""Inline trial controls for the selected test-plan requirement."""
from PySide6.QtWidgets import QWidget,QComboBox,QFormLayout,QHBoxLayout,QLabel,QLineEdit,QPushButton,QVBoxLayout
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
        self.target.currentIndexChanged.connect(self.load_value);self.load_value()
        self.value.textEdited.connect(self.clear_trial)
        self.run.clicked.connect(lambda:workspace.call(self.preview));self.apply.clicked.connect(lambda:workspace.call(self.commit))
        self.value.returnPressed.connect(lambda:workspace.call(self.preview))
        self.studio.run_manager.changed.connect(self.update_result)
        previous=next((r for r in reversed(self.studio.run_manager.rows) if r['job'].get('tuning',{}).get('baseline')==baseline['id']),None)
        if previous:
            edit=previous['job']['tuning']
            for index in range(self.target.count()):
                if tuple(self.target.itemData(index))==(edit['cell'],edit['target']):
                    self.target.setCurrentIndex(index);self.value.setText(format(edit['value'],'.12g'))
                    self.trial=previous;self.update_result();break

    def clear_trial(self,*_):
        self.trial=None;self.rendered=None;self.apply.setEnabled(False);self.status.clear()

    def load_value(self,*_):
        self.clear_trial();key=self.target.currentData()
        self.run.setEnabled(bool(key))
        if key:self.value.setText(format(case_tuning.get_target(self.baseline['job']['project'],*key),'.12g'))

    def preview(self):
        if not self.studio.flush_inspector():return
        job=case_tuning.preview(self.baseline,*self.target.currentData(),self.value.text(),self.studio.prepare_simulation)
        self.trial=self.studio.run_manager.enqueue(job,self.studio.jobs_dir,self.baseline['name']+' · tuned')
        self.update_result()

    def update_result(self):
        if not self.trial:return
        row=self.trial
        self.apply.setEnabled(False)
        if row['state']!='Complete':
            self.status.setText(row['state']+' · '+row.get('log','')[-220:]);return
        self.apply.setEnabled(design_digest(self.studio.project)==row['job']['tuning']['source'])
        if self.rendered==row['id']:return
        self.rendered=row['id']
        a=case_tuning.measured(self.baseline,self.definition);b=case_tuning.measured(row,self.definition)
        before,after=a.get('value'),b.get('value');text=self.definition['name']
        if isinstance(before,(int,float)) and isinstance(after,(int,float)):
            text+=f" · baseline {before:.6g} → trial {after:.6g} {self.definition.get('unit','')} · Δ {after-before:+.5g}"
        else:text+=' · '+str(b.get('error') or 'Measurement unavailable')
        self.status.setText(text+' · '+str(b.get('status','')))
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

    def commit(self):
        if self.trial and self.studio.flush_inspector():
            self.studio.commit(lambda p:case_tuning.apply(p,self.trial),'Apply tested parameter')
            self.apply.setEnabled(False)
