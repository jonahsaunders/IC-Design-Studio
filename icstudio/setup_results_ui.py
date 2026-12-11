"""Inspect immutable simulations of a fixture and compare matching signals."""
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QComboBox,QLabel,QFormLayout,QLineEdit,
    QDialogButtonBox,QTableWidgetItem)
from .analog_widgets import table,actions
from .wavecalc import plot_result,evaluate


class FixtureResults(QDialog):
    def __init__(self,parent,fixture):
        super().__init__(parent);self.studio=parent.studio;self.fixture=fixture
        self.setWindowTitle('Fixture results');self.resize(900,460)
        root=QVBoxLayout(self);self.table=table(['Run','Condition','State','Measurement','Value','Status'])
        self.table.setSortingEnabled(True);root.addWidget(self.table)
        self.baseline=QComboBox();root.addWidget(QLabel('Reference run for overlay'));root.addWidget(self.baseline)
        from .model import digest
        self.baseline_key='verification/fixture/'+digest([self.studio.project['id'],fixture])
        self.baseline.activated.connect(lambda *_:self.studio.settings.setValue(self.baseline_key,self.baseline.currentData()))
        self.note=QLabel();self.note.setWordWrap(True);root.addWidget(self.note)
        actions(root,[('Inspect waveform',self.inspect),('Sweep measurements…',lambda:self.review(False)),('Compare revisions…',lambda:self.review(True)),('Waveform calculator…',self.calculator),('Overlay with reference',self.overlay),('Refresh',self.refresh)],self.call)
        self.detail=QVBoxLayout();root.addLayout(self.detail);self.detail_key=None
        self.timer=QTimer(self);self.timer.setSingleShot(True);self.timer.setInterval(180)
        self.timer.timeout.connect(self.refresh)
        self.studio.run_manager.changed.connect(self.schedule)
        self.table.currentItemChanged.connect(lambda *_:self.call(self.inspect) if self.table.currentItem() else self.reset_detail())
        self.table.itemActivated.connect(lambda *_:self.call(self.inspect));self.refresh()

    def call(self,fn):
        try:return fn()
        except Exception as exc:self.note.setText(str(exc))

    def schedule(self):
        if self.isVisible() and not self.timer.isActive():self.timer.start()

    def reset_detail(self):
        while self.detail.count():
            widget=self.detail.takeAt(0).widget();widget.hide();widget.deleteLater()
        self.detail_key=None

    def refresh(self):
        from .test_plans import condition_key,condition_name
        item=self.table.currentItem();selected=item.data(Qt.UserRole) if item else None
        self.table.blockSignals(True)
        self.table.setSortingEnabled(False);self.table.setRowCount(0)
        previous=self.baseline.currentData() or self.studio.settings.value(self.baseline_key,'')
        self.baseline.clear()
        for row in self.studio.run_manager.rows:
            if row.get('summary') and row['summary']['cell'] != self.fixture:continue
            job=row['job']
            if job['project']['id']!=self.studio.project['id'] or job['cell']!=self.fixture:continue
            key=job['settings'].get('testbench')
            if not key:continue
            result=row.get('result') or {};case=job.get('case',{})
            cond=condition_name(condition_key(case['labels'])) if case.get('kind')=='test_plan' else 'Saved analysis conditions'
            if result.get('x'):self.baseline.addItem(row['name']+' · '+cond+' · '+row['id'][:8],row['id'])
            for m in result.get('measurements',{}).get('measurements',[]) or [{}]:
                i=self.table.rowCount();self.table.insertRow(i)
                for j,v in enumerate((row['name'],cond,row['state'],m.get('name',''),m.get('value'),m.get('status',''))):
                    item=QTableWidgetItem()
                    if v is not None:item.setData(Qt.DisplayRole,v)
                    item.setData(Qt.UserRole,(row['id'],m.get('name','')))
                    item.setToolTip(m.get('error','') or m.get('unit',''));self.table.setItem(i,j,item)
        self.table.setSortingEnabled(True)
        if previous:self.baseline.setCurrentIndex(max(0,self.baseline.findData(previous)))
        if self.table.rowCount():
            i=next((i for i in range(self.table.rowCount()) if self.table.item(i,0).data(Qt.UserRole)==selected),0)
            self.table.setCurrentCell(i,0)
        self.table.blockSignals(False)
        self.note.setText('' if self.table.rowCount() else 'No saved runs for this fixture yet.')
        if self.table.currentItem() and self.isVisible():self.call(self.inspect)
        elif not self.table.rowCount():self.reset_detail()

    def selected(self):
        item=self.table.currentItem()
        if not item:raise ValueError('Select a saved run.')
        key,name=item.data(Qt.UserRole)
        return next(r for r in self.studio.run_manager.rows if r['id']==key),name

    def inspect(self):
        from .analog_run_ui import RunInspector
        row,name=self.selected()
        if not row.get('result'):
            self.reset_detail();self.note.setText(row['state']);return
        identity=(row['id'],name)
        if self.detail_key==identity:
            self.viewer.show()
            return self.viewer
        self.reset_detail()
        from .test_plans import requirements
        from .case_tuning_ui import CaseTuner
        self.viewer=RunInspector(self.studio,row)
        self.viewer.setParent(self,Qt.Widget);self.viewer.setMinimumSize(320,260)
        spec=next((m for m in requirements(row['job']) if m['name']==name),None)
        if spec:self.viewer.call(lambda:self.viewer.focus_requirement(spec))
        self.tuner=CaseTuner(self,row,spec or {'name':'Waveform'},self.viewer)
        self.detail.addWidget(self.tuner);self.detail.addWidget(self.viewer)
        self.detail_key=identity
        return self.viewer

    def review(self,comparison=False):
        from .history_review_ui import HistoryReview
        selected=self.selected() if self.table.currentItem() else (None,'')
        self.review_window=HistoryReview(self,self.studio,self.fixture,comparison=comparison,
                                         run_id=selected[0]['id'] if selected[0] else None,metric_name=selected[1])
        self.review_window.show()
        return self.review_window

    def calculator(self):
        row,name=self.selected()
        result=row.get('result') or {}
        if not result.get('x'):raise ValueError('Select a completed simulation with saved samples.')
        job=row['job']
        bench=next((b for b in job['project'].get('testbenches',[]) if b['id']==job['settings'].get('testbench')), {})
        definition=next((o for o in bench.get('outputs',[]) if o['name']==name and o.get('expression')),None)
        return self.studio.wavecalc_dialog(result,definition)

    def overlay(self):
        row,_=self.selected()
        other=next((r for r in self.studio.run_manager.rows if r['id']==self.baseline.currentData()),None)
        if not other or other['id']==row['id']:raise ValueError('Choose a different reference run.')
        if other['job']['settings'].get('testbench')!=row['job']['settings'].get('testbench'):
            raise ValueError('Choose two runs of the same saved analysis.')
        a=row.get('result') or {};b=other.get('result') or {}
        if not a.get('x') or not b.get('x') or a.get('x_label')!=b.get('x_label') or a['settings']['type']!=b['settings']['type']:
            raise ValueError('These runs do not have compatible waveform axes.')
        common=[n for n in a['traces'] if n in b['traces']]
        if not common:raise ValueError('No common saved voltage signals.')
        view=self.inspect();view.tabs.setCurrentIndex(0);view.plot.set_result(a,common[:4],compare=b)
        view.note.setText('Solid: '+row['name']+' · dashed: '+other['name'])


def inspect_delay(view,bench,spec):
    from .testbenches import measure
    outcome=measure(view.wave,{**bench,'outputs':[],'measurements':[spec]},view.project)['measurements'][0]
    if 'target_time' not in outcome:raise ValueError(outcome.get('error','No saved crossings.'))
    names=[next(k for k in view.wave['traces'] if k.casefold()==spec[field].casefold()) for field in ('input','node')]
    view.tabs.setCurrentIndex(0);view.plot.set_result(view.wave,names);view.plot.markers=[]
    for i,edge in enumerate(('trigger','target')):
        view.plot.add_marker('X',outcome[edge+'_time'],outcome[edge+'_voltage'],names[i])
    view.note.setText(f"{spec['name']} = {outcome['value']:.6g} s · {outcome['status']} · markers at the trigger and target crossings")


def edit_delay(view,bench,spec):
    dlg=QDialog(view);dlg.setWindowTitle('Re-evaluate saved crossings');form=QFormLayout(dlg)
    fields={}
    for key,title,default in [('trigger_threshold','Trigger threshold',spec.get('threshold','.9')),
                              ('target_threshold','Target threshold',spec.get('threshold','.9')),('edge_number','Trigger edge number',1)]:
        fields[key]=QLineEdit(str(spec.get(key,default)));form.addRow(title,fields[key])
    buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel)
    buttons.accepted.connect(dlg.accept);buttons.rejected.connect(dlg.reject);form.addRow(buttons)
    if dlg.exec()==QDialog.Accepted:
        edited={**spec,**{key:field.text().strip() for key,field in fields.items()}}
        inspect_delay(view,bench,edited)
        view.note.setText('Re-evaluated on saved samples · '+view.note.text())


def install_outputs(view,layout):
    key=view.row['job']['settings'].get('testbench')
    bench=next((b for b in view.project.get('testbenches',[]) if b['id']==key),None)
    if not bench or not view.wave.get('x'):return
    outputs=[r for r in bench.get('outputs',[]) if r['save']]
    delays=[m for m in bench.get('measurements',[]) if m['kind'] in ('tPLH','tPHL')]
    if not outputs and not delays:return
    combo=QComboBox();combo.setAccessibleName('Saved output or edge delay');layout.addWidget(combo)
    for r in outputs+delays:combo.addItem(r['name'],r)
    def show():
        definition=combo.currentData()
        if definition.get('kind') in ('tPLH','tPHL'):return inspect_delay(view,bench,definition)
        from .setup_outputs import evaluate_output
        result=evaluate_output(definition,view.wave)
        if result.get('error') and 'value' not in result:raise ValueError(result['error'])
        from .timing_editor import crossing_markers
        if crossing_markers(definition['expression'],view.wave):
            return view.focus_requirement(definition)
        if evaluate(definition['expression'],view.wave).x is not None:
            data=plot_result(view.wave,definition['expression'],definition['name'])
            view.plot.set_result(data,list(data['traces']))
        view.note.setText(f"{definition['name']} · {result['value']:.6g} {definition['unit']} · {result['status']}")
    def recheck():
        definition=combo.currentData()
        if definition.get('kind') in ('tPLH','tPHL'):return edit_delay(view,bench,definition)
        from PySide6.QtWidgets import QInputDialog
        from .setup_outputs import evaluate_output
        expr,ok=QInputDialog.getText(view,'Re-evaluate saved samples','Output expression',text=definition['expression'])
        if ok:
            row=evaluate_output({**definition,'expression':expr},view.wave)
            view.note.setText('Re-evaluated · '+str(row.get('value',''))+' '+definition['unit']+' · '+(row.get('error') or row['status']))
    buttons=[('Show output',show),('Re-evaluate…',recheck)]
    def reference():
        from PySide6.QtWidgets import QFileDialog
        from .delay_reference import compare_csv
        spec=combo.currentData()
        if spec.get('kind') not in ('tPLH','tPHL'):raise ValueError('Select a directional delay to compare.')
        path,_=QFileDialog.getOpenFileName(view,'Open reference voltage samples','','CSV files (*.csv)')
        if not path:return
        other,measurement,delta=compare_csv(path,view.project,bench,spec,view.wave)
        names=[spec[k].casefold() for k in ('input','node')]
        source={**view.wave,'traces':{k.casefold():v for k,v in view.wave['traces'].items()}}
        view.plot.set_result(source,names,compare=other);view.tabs.setCurrentIndex(0)
        view.note.setText(f"{spec['name']} · reference {measurement['value']:.6g} s · Studio − reference {delta:+.6g} s")
    if delays:buttons.append(('Compare reference CSV…',reference))
    actions(layout,buttons,view.call)
    plotted=[r for r in outputs if r['plot']]
    if plotted:
        # Group compatible units on the initial plot; all outputs remain selectable.
        waves=[]
        for row in plotted:
            try:waves.append(plot_result(view.wave,row['expression'],row['name']))
            except ValueError:continue
        if waves:
            first=waves[0];traces={}
            for wave in waves:
                if wave['plot_unit']==first['plot_unit'] and wave['x']==first['x']:traces.update(wave['traces'])
            view.plot.set_result({**first,'traces':traces},list(traces))
