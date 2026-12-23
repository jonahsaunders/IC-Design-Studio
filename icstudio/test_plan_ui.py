"""A specification-by-condition workspace backed by the existing job scheduler."""
import csv
import io
import json
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, QCheckBox, QLineEdit,
    QFormLayout, QDialogButtonBox, QFileDialog, QAbstractItemView, QPlainTextEdit, QProgressBar, QWidget)
from .model import clone, uid, scalar, atomic_write
from .run_archive import case_index
from .test_plans import sources, validate_plans, prepare, matrix, compare, case_count, MAX_INTERACTIVE_CASES, condition_name
from .analog_widgets import actions, label as field_label


class PlanEditor(QDialog):
    def __init__(self, window, plan=None):
        super().__init__(window);self.window=window;self.plan=clone(plan or {});self.identity=window.studio.project['id']
        self.setWindowTitle('Edit test plan' if plan else 'New test plan');self.resize(720,550)
        root=QVBoxLayout(self);form=QFormLayout()
        self.name=QLineEdit(self.plan.get('name','Analog verification'))
        self.corners=QLineEdit(', '.join(self.plan.get('corners',['nominal'])))
        self.temperatures=QLineEdit(', '.join(map(str,self.plan.get('temperatures',[27]))))
        self.voltages=QLineEdit(', '.join(map(str,self.plan.get('voltages',[]))))
        for label,widget in [('Plan name',self.name),('Model corners',self.corners),('Temperatures (°C)',self.temperatures),('Supply voltages (V; optional)',self.voltages)]:
            widget.setAccessibleName(label);form.addRow(label,widget)
        root.addLayout(form)
        self.variables=QPlainTextEdit('\n'.join(k+' = '+str(v) for k,v in self.plan.get('variables',{}).items()))
        self.variables.setAccessibleName('Plan design variable overrides');self.variables.setMaximumHeight(75)
        self.variables.setPlaceholderText('Optional project variable overrides, one name = value per line')
        form.addRow('Design variable overrides',self.variables)
        self.sweep=QComboBox();self.sweep.addItem('No design-variable sweep','')
        for var in sorted(window.studio.project.get('parameters',{})):self.sweep.addItem(var,var)
        from .plan_sweeps import axes
        saved_axes=axes(self.plan)
        axis=saved_axes[0] if saved_axes else {}
        self.sweep.setCurrentIndex(max(0,self.sweep.findData(axis.get('variable',''))))
        self.sweep_values=QLineEdit(', '.join(map(str,axis.get('values',[]))))
        form.addRow('Sweep design variable',self.sweep);form.addRow('Sweep values',self.sweep_values)
        self.axis_form=QFormLayout();root.addLayout(self.axis_form)
        self.extra_axes=[]
        self.axis_mode=QComboBox()
        self.axis_mode.addItem('All combinations','independent')
        self.axis_mode.addItem('Pair values by position','paired')
        self.axis_mode.setCurrentIndex(max(0,self.axis_mode.findData(self.plan.get('sweep',{}).get('mode'))))
        self.axis_mode.setAccessibleName('Sweep combinations')
        self.axis_controls=QHBoxLayout()
        add_axis=QPushButton('Add sweep variable');add_axis.setAutoDefault(False)
        add_axis.clicked.connect(lambda:self.add_axis())
        self.axis_controls.addWidget(add_axis);self.axis_controls.addWidget(self.axis_mode)
        root.addLayout(self.axis_controls)
        for extra in saved_axes[1:]:self.add_axis(extra)
        self.axis_mode.setVisible(bool(self.extra_axes))
        self.compare_layout=QCheckBox('Compare schematic and post-layout, including DRC and LVS')
        self.compare_layout.setChecked(self.plan.get('compare_layout',False));root.addWidget(self.compare_layout)
        self.statistics_config=clone(self.plan.get('statistics'))
        self.statistics_button=QPushButton('Statistical verification…');self.statistics_button.clicked.connect(self.edit_statistics);root.addWidget(self.statistics_button)
        note=QLabel('Use comma-separated analog conditions. RTL cases run once with their saved definitions; they are not repeated or qualified as analog PVT tests. Analog voltage sweeps need a DC supply target.')
        note.setWordWrap(True);root.addWidget(note)
        available=sources(window.studio.project);saved={e['id']:e for e in self.plan.get('entries',[])}
        self.entries=[clone(saved.get(e['id'],e)) for e in available]
        self.entries.extend(clone(e) for key,e in saved.items() if key not in {v['id'] for v in available})
        self.table=QTableWidget(len(self.entries),3);self.table.setHorizontalHeaderLabels(['Run','Test','DC supply target'])
        self.table.horizontalHeader().setSectionResizeMode(1,QHeaderView.Stretch)
        from .studies import supply_targets
        for i,e in enumerate(self.entries):
            checked=QTableWidgetItem();checked.setFlags(Qt.ItemIsEnabled|Qt.ItemIsUserCheckable)
            checked.setCheckState(Qt.Checked if not plan or e['id'] in saved else Qt.Unchecked);self.table.setItem(i,0,checked)
            item=QTableWidgetItem(e['name']);item.setFlags(Qt.ItemIsEnabled|Qt.ItemIsSelectable);self.table.setItem(i,1,item)
            targets=supply_targets(window.studio.project,e['cell'])
            default=next((t for t in targets if t.lower().startswith('vdd.')),targets[0] if targets else '')
            self.table.setItem(i,2,QTableWidgetItem(e.get('supply',default)))
        self.table.setAccessibleName('Tests included in plan');root.addWidget(self.table,1)
        self.error=QLabel('');self.error.setWordWrap(True);root.addWidget(self.error)
        buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.save);buttons.rejected.connect(self.reject);root.addWidget(buttons)

    def add_axis(self, saved=None):
        saved=saved or {}
        row=QHBoxLayout();variable=QComboBox()
        used={self.sweep.currentData(),*(box.currentText() for box,_ in self.extra_axes)}
        names=sorted(self.window.studio.project.get('parameters',{}))
        variable.addItems(names);variable.setAccessibleName('Additional sweep variable')
        variable.setCurrentText(saved.get('variable',next((name for name in names if name not in used),'')))
        values=QLineEdit(', '.join(map(str,saved.get('values',[]))))
        values.setPlaceholderText('Values, separated by commas');values.setAccessibleName('Values for additional sweep variable')
        remove=QPushButton('Remove');remove.setAutoDefault(False);remove.setAccessibleName('Remove sweep variable')
        for widget in (variable,values,remove):row.addWidget(widget)
        self.axis_form.addRow(row);self.extra_axes.append((variable,values))
        def discard():
            self.extra_axes.remove((variable,values));self.axis_form.removeRow(row)
            self.axis_mode.setVisible(bool(self.extra_axes))
        remove.clicked.connect(discard);self.axis_mode.show()
        if not saved:variable.setFocus()

    def save(self):
        try:
            studio=self.window.studio
            if studio.project['id']!=self.identity:raise ValueError('The project changed. Open a new plan editor.')
            if self.plan and next((p for p in studio.project.get('test_plans',[]) if p['id']==self.plan['id']),None)!=self.plan:
                raise ValueError('This plan changed or was deleted. Close and reopen its editor before saving.')
            values=lambda w:[s.strip() for s in w.text().split(',') if s.strip()]
            plan=dict(id=self.plan.get('id',uid()),name=self.name.text().strip(),corners=values(self.corners),
                      temperatures=[scalar(v) for v in values(self.temperatures)],voltages=[scalar(v) for v in values(self.voltages)],entries=[],compare_layout=self.compare_layout.isChecked())
            from .analog_workspace import assignments
            plan['variables']=assignments(self.variables.toPlainText())
            if self.extra_axes:
                if not self.sweep.currentData():raise ValueError('Choose the first sweep variable.')
                axes=[{'variable':self.sweep.currentData(),'values':values(self.sweep_values)}]
                axes.extend({'variable':box.currentText(),'values':values(field)} for box,field in self.extra_axes)
                plan['sweep']={'axes':axes,'mode':self.axis_mode.currentData()}
            elif self.sweep.currentData():
                plan['sweep']={'variable':self.sweep.currentData(),'values':values(self.sweep_values)}
            if self.statistics_config:plan['statistics']=clone(self.statistics_config)
            for i,entry in enumerate(self.entries):
                if self.table.item(i,0).checkState()==Qt.Checked:
                    plan['entries'].append(dict(entry,supply=self.table.item(i,2).text().strip()))
            plans=[p for p in studio.project.get('test_plans',[]) if p['id']!=plan['id']]+[plan]
            validate_plans({**studio.project,'test_plans':plans})
            studio.commit(lambda p:p.update(test_plans=clone(plans)),'Save verification test plan')
            self.window.refresh_plans(plan['id']);self.accept()
        except Exception as exc:self.error.setText(str(exc))

    def edit_statistics(self):
        from .campaign_statistics_ui import StatisticsEditor
        plan={**self.plan,'entries':[entry for i,entry in enumerate(self.entries) if self.table.item(i,0).checkState()==Qt.Checked],
              'corners':['nominal'],'temperatures':[27],'voltages':[]}
        dialog=StatisticsEditor(self,self.window.studio.project,plan,self.statistics_config)
        if dialog.exec()==QDialog.Accepted:
            self.statistics_config=clone(dialog.value)
            self.statistics_button.setText('Statistical verification…'+(f" · {dialog.value['count']} trials" if dialog.value else ''))


class TestPlanWindow(QDialog):
    def __init__(self,studio):
        super().__init__(studio);self.studio=studio;self.project_id=studio.project['id'];self.data=None;self.condition_page=0
        self.setWindowTitle('Verification test plans');self.resize(1000,650)
        root=QVBoxLayout(self);self.plans=QComboBox();root.addWidget(field_label('Saved test &plan',self.plans));root.addWidget(self.plans)
        self.plan_buttons=actions(root,[('New plan…',lambda:self.edit()),('Edit plan…',lambda:self.edit(self.plan())),('Delete plan',self.delete),('Run plan',self.run)],self.call,'Run plan')
        actions(root,[('Run preview…',self.preview),('Create resumable campaign…',self.create_campaign),('Open campaign…',self.open_campaign)],self.call)
        row=QHBoxLayout();self.runs=QComboBox();self.runs.setAccessibleName('Test plan run');self.baseline=QComboBox();self.baseline.setAccessibleName('Baseline run')
        row.addWidget(QLabel('Run'));row.addWidget(self.runs,1);row.addWidget(QLabel('Compare with'));row.addWidget(self.baseline,1);root.addLayout(row)
        self.note=QLabel('Save a testbench or analysis setup, then create a plan. Each cell shows a requirement under one operating condition.')
        self.note.setWordWrap(True);root.addWidget(self.note)
        self.progress=QProgressBar();self.progress.setAccessibleName('Completed test plan simulations');self.progress.setTextVisible(False);root.addWidget(self.progress)
        self.failed=QCheckBox('Failures, errors and missing coverage')
        review=QHBoxLayout();root.addLayout(review);review.addWidget(self.failed)
        self.diff=QPushButton('Compare inputs…')
        self.diff.clicked.connect(lambda:self.call(self.compare_inputs))
        self.heat = QCheckBox('Margin heatmap')
        self.heat.setToolTip('Compare headroom within each requirement. Grey means unresolved.')
        self.heat.toggled.connect(lambda *_:self.render())
        review.addWidget(self.heat)
        self.worst = QPushButton('Worst point')
        self.worst.clicked.connect(lambda:self.call(self.worst_point))
        review.addWidget(self.worst)
        review.addStretch();review.addWidget(self.diff)
        paging=QHBoxLayout();root.addLayout(paging)
        self.previous_conditions=QPushButton('Previous conditions');self.previous_conditions.clicked.connect(lambda:self.move_conditions(-1));paging.addWidget(self.previous_conditions)
        self.condition_label=QLabel();paging.addWidget(self.condition_label)
        self.next_conditions=QPushButton('Next conditions');self.next_conditions.clicked.connect(lambda:self.move_conditions(1));paging.addWidget(self.next_conditions)
        self.table=QTableWidget();self.table.setAccessibleName('Specifications by operating condition');self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        if hasattr(studio,'ask_about'):
            from .ai_entry_points import install_matrix
            install_matrix(self)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents);root.addWidget(self.table,1)
        self.result_buttons=actions(root,[('Open selected run',self.open_run),('Retry failed / cancelled',self.retry),('Cancel remaining',self.cancel),('Export CSV…',self.export),('Close',self.close)],self.call)
        self.case_panel=QWidget();self.case_layout=QVBoxLayout(self.case_panel);self.case_panel.hide()
        root.addWidget(self.case_panel,2);self.detail_key=None
        self.table.itemSelectionChanged.connect(self.selection_changed)
        self.table.itemActivated.connect(lambda *_:self.call(self.open_run))
        self.timer=QTimer(self);self.timer.setSingleShot(True);self.timer.setInterval(180);self.timer.timeout.connect(self.refresh)
        studio.run_manager.changed.connect(self.schedule)
        self.plans.currentIndexChanged.connect(self.refresh);self.runs.currentIndexChanged.connect(self.render);self.baseline.currentIndexChanged.connect(self.save_baseline);self.failed.toggled.connect(self.render)
        self.table.cellDoubleClicked.connect(lambda *_:self.call(self.open_run));self.refresh_plans()

    def call(self,fn):
        try:
            if self.studio.project['id']!=self.project_id:raise ValueError('The project changed. Close and reopen Test plans.')
            return fn()
        except Exception as exc:self.note.setText(str(exc))

    def schedule(self):
        if self.isVisible() and not self.timer.isActive():self.timer.start()

    def plan(self):
        p=next((p for p in self.studio.project.get('test_plans',[]) if p['id']==self.plans.currentData()),None)
        if p is None:raise ValueError('Create or select a test plan first.')
        return p

    def refresh_plans(self,selected=None):
        selected=selected or self.plans.currentData();self.plans.blockSignals(True);self.plans.clear()
        for p in self.studio.project.get('test_plans',[]):self.plans.addItem(p['name'],p['id'])
        index=self.plans.findData(selected);self.plans.setCurrentIndex(max(0,index));self.plans.blockSignals(False);self.refresh()

    def edit(self,plan=None):
        if not sources(self.studio.project):raise ValueError('Save a testbench or analysis setup before creating a test plan.')
        self.editor=PlanEditor(self,plan);self.editor.show();return self.editor

    def delete(self):
        key=self.plan()['id']
        self.studio.commit(lambda p:p.update(test_plans=[v for v in p.get('test_plans',[]) if v['id']!=key]),'Delete verification test plan')
        self.refresh_plans()

    def run(self):
        if not self.studio.flush_inspector():return
        if case_count(self.plan())>MAX_INTERACTIVE_CASES:return self.create_campaign()
        from .verification_service import queue
        if not queue(self.studio, self.plan()):return
        self.refresh();self.runs.setCurrentIndex(self.runs.count()-1)

    def preview(self):
        from .run_preview import RunPreview
        if not self.studio.flush_inspector():return
        if hasattr(self,'require_saved_setup'):self.require_saved_setup()
        self.preview_dialog=RunPreview(self,self.plan());self.preview_dialog.show()

    def create_campaign(self):
        if not self.studio.flush_inspector():return
        parent=QFileDialog.getExistingDirectory(self,'Choose a folder for the new campaign')
        if not parent:return
        from pathlib import Path
        from .campaign_ui import prepare_campaign
        self.capture=prepare_campaign(self.studio,clone(self.plan()),Path(parent)/('campaign-'+uid()),self.note)

    def open_campaign(self):
        path=QFileDialog.getExistingDirectory(self,'Open a saved campaign folder')
        if path:
            from .campaign_ui import show
            show(self.studio,path)

    def move_conditions(self,direction):
        self.condition_page=max(0,self.condition_page+direction);self.render()

    def baseline_key(self):
        from .model import digest
        return 'verification/baseline/' + digest([self.project_id, self.plans.currentData()])

    def save_baseline(self, *_):
        self.studio.settings.setValue(self.baseline_key(), self.baseline.currentData() or '')
        self.render()

    def compare_inputs(self):
        from .run_insights import differences
        item = self.table.currentItem()
        if not item or not item.data(Qt.UserRole+2) or not item.data(Qt.UserRole):
            raise ValueError('Select a measured candidate cell with a matching baseline.')
        by_id = {r['id']:r for r in self.studio.run_manager.rows}
        rows = differences(by_id[item.data(Qt.UserRole+2)], by_id[item.data(Qt.UserRole)])
        dialog = QDialog(self)
        dialog.setWindowTitle('Baseline and candidate inputs')
        dialog.resize(800, 430)
        layout = QVBoxLayout(dialog)
        table = QTableWidget(len(rows), 3)
        table.setAccessibleName('Changed design and simulation inputs')
        table.setHorizontalHeaderLabels(['Input', 'Baseline', 'Candidate'])
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        for i, values in enumerate(rows):
            for j, value in enumerate(values):
                table.setItem(i,j,QTableWidgetItem(str(value) if value is not None else '—'))
        layout.addWidget(QLabel(f'{len(rows)} differences in captured inputs'))
        layout.addWidget(table)
        close = QDialogButtonBox(QDialogButtonBox.Close)
        close.rejected.connect(dialog.reject)
        layout.addWidget(close)
        dialog.exec()

    def refresh(self):
        if self.studio.project['id']!=self.project_id:return
        groups={}
        for row in self.studio.run_manager.rows:
            if row.get('summary') and row['summary'].get('plan') != self.plans.currentData():
                continue
            case=case_index(row)
            if case.get('kind')=='test_plan' and case.get('plan_id')==self.plans.currentData():groups[case['group']]=case
        for combo,is_baseline in ((self.runs,False),(self.baseline,True)):
            selected=self.studio.settings.value(self.baseline_key(),'') if is_baseline else combo.currentData()
            combo.blockSignals(True);combo.clear()
            if is_baseline:combo.addItem('No baseline',None)
            for i,(key,case) in enumerate(groups.items(),1):combo.addItem(f"Run {i} · {case['base_design_hash'][:8]}",key)
            index=combo.findData(selected);combo.setCurrentIndex(index if index>=0 else (0 if is_baseline else combo.count()-1));combo.blockSignals(False)
        self.render()

    def worst_point(self):
        from .engineering_metrics import worst
        index = self.table.currentRow()
        rows = self.display_rows
        if not rows:
            return
        index = max(index,0)
        target = worst(rows[index]['values'])
        if target is None:
            raise ValueError('No measured or failed point for this requirement.')
        offset = self.data['conditions'].index(target)
        self.condition_page = offset // 40
        self.render()
        self.table.setCurrentCell(index,2+offset%40)
        self.table.scrollToItem(self.table.currentItem())

    def render(self):
        current=self.table.currentItem()
        previous=(current.data(Qt.UserRole),(current.data(Qt.UserRole+1) or {}).get('definition')) if current else None
        restore=None
        self.data=matrix(self.studio.run_manager.rows,self.runs.currentData())
        if self.baseline.currentData():self.data=compare(self.data,matrix(self.studio.run_manager.rows,self.baseline.currentData()))
        rows=self.data['rows'];all_conditions=self.data['conditions']
        self.condition_page=min(self.condition_page,max(0,(len(all_conditions)-1)//40))
        first=self.condition_page*40;conditions=all_conditions[first:first+40]
        self.previous_conditions.setEnabled(self.condition_page>0);self.next_conditions.setEnabled(first+40<len(all_conditions))
        self.condition_label.setText(f'Conditions {first+1 if conditions else 0}–{first+len(conditions)} of {len(all_conditions)}')
        self.diff.setEnabled(bool(self.baseline.currentData()))
        if self.failed.isChecked():rows=[r for r in rows if any(v['status'] in ('FAIL','ERROR','CANCELLED','NOT RUN','INTERRUPTED') or v.get('regressed') for v in r['values'].values())]
        self.display_rows = rows
        self.table.blockSignals(True)
        self.table.setColumnCount(2+len(conditions));self.table.setHorizontalHeaderLabels(['Test','Requirement']+[condition_name(c) for c in conditions]);self.table.setRowCount(len(rows))
        for i,row in enumerate(rows):
            self.table.setItem(i,0,QTableWidgetItem(row['test']));self.table.setItem(i,1,QTableWidgetItem(row['name']))
            maximum=max([abs(v['margin']) for v in row['values'].values() if v.get('margin') is not None] or [0])
            for j,condition in enumerate(conditions,2):
                cell=row['values'].get(condition,{});value=cell.get('value');text=cell.get('status','NOT RUN')
                if value is not None:text+=f' · {value:.6g} {row["unit"]}'
                if 'delta' in cell:text+=f' · Δ {cell["delta"]:+.4g}'
                if cell.get('margin') is not None:text+=f' · margin {cell["margin"]:+.4g}'
                if cell.get('baseline_status'):text+=' · was '+str(cell['baseline_status'])
                item=QTableWidgetItem(text);item.setData(Qt.UserRole,cell.get('run_id'));item.setToolTip(str(row['definition'])+'\n'+str(cell.get('detail',''))+'\nMargin: '+str(cell.get('margin')))
                item.setData(Qt.UserRole+1,row['definition'])
                item.setData(Qt.UserRole+2,cell.get('baseline_run_id'))
                if cell.get('status') in ('FAIL','ERROR'):item.setForeground(QColor('#ff929f' if self.studio.dark else '#bc2940'))
                elif cell.get('status')=='PASS':item.setForeground(QColor('#76c9b1' if self.studio.dark else '#17755e'))
                if self.heat.isChecked():
                    color = QColor({'FAIL':'#d4384f','ERROR':'#bb3860','PASS':'#008977'}.get(cell.get('status'),'#7a8594'))
                    weight = abs(cell.get('margin') or 0)/maximum if maximum else 0
                    color.setAlpha(32+int(weight*80))
                    item.setBackground(color)
                self.table.setItem(i,j,item)
                if cell.get('run_id') and previous==(cell['run_id'],row['definition'].get('definition')):restore=(i,j)
        self.table.setCurrentCell(*(restore or (-1,-1)))
        self.table.blockSignals(False)
        selected=[r for r in self.studio.run_manager.rows if self.runs.currentData() and (r.get('summary') or r['job'].get('case',{})).get('group')==self.runs.currentData()]
        done=sum(r['state'] in ('Complete','Failed','Cancelled','Interrupted') for r in selected)
        self.progress.setRange(0,max(1,len(selected)));self.progress.setValue(done);self.progress.setFormat('%v / %m simulations finished' if selected else 'No runs yet')
        for button in self.plan_buttons[1:]:button.setEnabled(self.plans.count()>0)
        self.result_buttons[1].setEnabled(bool(selected));self.result_buttons[2].setEnabled(any(r['state'] in ('Queued','Running','Stopping') for r in selected));self.result_buttons[3].setEnabled(bool(self.data['rows']))
        self.selection_changed()
        if self.data['rows']:
            cells=[v for r in self.data['rows'] for v in r['values'].values()]
            missing=sum(v['status'] in ('NOT RUN','INTERRUPTED','CANCELLED') for v in cells)
            self.note.setText(f"{done}/{len(selected)} simulations finished. {missing} unresolved. {len(self.data['rows'])} requirements · {sum(v['status']=='PASS' for v in cells)} passed · {sum(v['status'] in ('FAIL','ERROR') for v in cells)} failed/error. Values belong to the run's saved revision. Baseline deltas require identical requirements and conditions.")

    def selection_changed(self):
        item=self.table.currentItem();self.result_buttons[0].setEnabled(bool(item and item.data(Qt.UserRole)))
        if item and item.data(Qt.UserRole):self.call(lambda:self.open_run(automatic=True))
        else:self.case_panel.hide()

    def cancel(self):
        self.studio.run_manager.cancel([r for r in self.studio.run_manager.rows if self.runs.currentData() and case_index(r).get('group')==self.runs.currentData()])

    def open_run(self,automatic=False):
        item=self.table.currentItem();key=item.data(Qt.UserRole) if item else None
        row=next((r for r in self.studio.run_manager.rows if r['id']==key),None)
        if row is None:raise ValueError('Select a condition result in the matrix.')
        if not row.get('job'):
            self.case_panel.hide()
            if automatic:return
            raise ValueError(row.get('log') or 'Cannot restore the saved input.')
        if row['job']['engine']=='digital' and not automatic:
            self.studio.open_simulation_explorer();self.studio.simulation_runs.selectRow(self.studio.run_manager.rows.index(row))
            self.studio.show_run_details();self.studio.open_selected_run();return
        definition=item.data(Qt.UserRole+1) or {}
        identity=(key,definition.get('definition'),row['state'])
        if self.detail_key==identity:self.case_panel.show();return
        while self.case_layout.count():
            widget=self.case_layout.takeAt(0).widget();widget.hide();widget.deleteLater()
        self.detail_key=identity;self.case_panel.show()
        from .test_plans import condition_key
        case=row['job']['case']
        caption=QLabel(case['test_name']+' · '+condition_name(condition_key(case['labels']))+' · '+definition.get('name',''))
        caption.setWordWrap(True);self.case_layout.addWidget(caption)
        if not row.get('result') or row['job']['engine']=='digital':
            self.case_layout.addWidget(QLabel(row['state']));return
        from .analog_run_ui import RunInspector
        from .case_tuning_ui import CaseTuner
        self.run_inspector=RunInspector(self.studio,row)
        self.run_inspector.setParent(self.case_panel,Qt.Widget)
        self.run_inspector.setMinimumSize(320,260)
        if definition:self.run_inspector.call(lambda:self.run_inspector.focus_requirement(definition))
        from .margin_review_ui import PointReview
        self.point_review=PointReview(self,row,definition,self.run_inspector);self.case_layout.addWidget(self.point_review)
        self.tuner=CaseTuner(self,row,definition,self.run_inspector);self.case_layout.addWidget(self.tuner)
        self.case_layout.addWidget(self.run_inspector,1)

    def retry(self):
        latest={}
        for row in self.studio.run_manager.rows:
            case=case_index(row)
            if self.runs.currentData() and case.get('group')==self.runs.currentData():latest[case['index']]=row
        failed_ids={v['run_id'] for entry in matrix(self.studio.run_manager.rows,self.runs.currentData())['rows'] for v in entry['values'].values() if v['status'] in ('FAIL','ERROR','CANCELLED')}
        rows=[r for r in latest.values() if r['state'] in ('Failed','Cancelled','Complete') and r['id'] in failed_ids]
        if not rows:raise ValueError('This run has no failed requirements, errors, or cancelled jobs to retry.')
        if not all(r.get('job') for r in rows):
            raise ValueError('Cannot retry damaged inputs. Run the saved plan again.')
        self.studio.run_manager.enqueue_many([clone(r['job']) for r in rows],self.studio.jobs_dir,[r['name']+' · retry' for r in rows])

    def export(self):
        path,_=QFileDialog.getSaveFileName(self,'Export test plan matrix','test-plan.csv','CSV (*.csv)')
        if not path:return
        stream=io.StringIO();writer=csv.writer(stream);writer.writerow(['test','requirement','corner','temperature_C','voltage_V','trial','seed','status','value','unit','margin','baseline','delta','run_id','sweep_variable','sweep_value','sweep_coordinates','baseline_status','baseline_run_id','baseline_margin'])
        for row in self.data['rows']:
            for condition,cell in row['values'].items():
                axes=dict(zip(condition[5::2],condition[6::2]))
                legacy=condition[5:] if len(axes)==1 else ('','')
                writer.writerow([row['test'],row['name'],*(condition[:5] if len(condition)>3 else condition+('','')),cell['status'],cell['value'],row['unit'],cell['margin'],cell.get('baseline',''),cell.get('delta',''),cell['run_id'],*legacy,json.dumps(axes,sort_keys=True),cell.get('baseline_status',''),cell.get('baseline_run_id',''),cell.get('baseline_margin','')])
        atomic_write(path,stream.getvalue())


def install(studio):
    def show():
        old=getattr(studio,'_test_plan_window',None)
        if old:old.close()
        studio._test_plan_window=TestPlanWindow(studio);studio._test_plan_window.show();return studio._test_plan_window
    studio.test_plan_window=show
    studio.action(studio.task_menus['Simulate'],'Verification test plans…',show)
