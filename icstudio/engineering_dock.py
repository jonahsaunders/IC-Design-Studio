"""A single entry point for schematic, layout, verified edits and evidence."""
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import (QDockWidget, QWidget, QVBoxLayout, QGridLayout, QHBoxLayout, QTabWidget,
    QComboBox, QCheckBox, QLineEdit, QInputDialog, QLabel, QPushButton, QMessageBox, QAbstractItemView)
from . import engineering_design as design
from .model import clone,design_digest
from .verification_center_ui import table,fill,Task


class EngineeringDock(QDockWidget):
    def __init__(self,s):
        super().__init__('Engineering workspace',s)
        self.setObjectName('engineeringDock')
        self.s = s
        self.busy = False
        self.trial = None
        self.revision = None
        panel = QWidget()
        self.setWidget(panel)
        root=QVBoxLayout(panel)
        self.note=QLabel()
        self.note.setWordWrap(True)
        self.note.setTextFormat(Qt.PlainText)
        root.addWidget(self.note)
        self.tabs=QTabWidget()
        root.addWidget(self.tabs)
        def page(title):
            body=QWidget()
            self.tabs.addTab(body,title)
            return QVBoxLayout(body)
        def buttons(layout,actions):
            grid=QGridLayout()
            layout.addLayout(grid)
            for i,(label,fn) in enumerate(actions):
                button=QPushButton(label)
                button.setAccessibleName(label.replace('…',''))
                button.clicked.connect(lambda checked=False,fn=fn:self.call(fn))
                grid.addWidget(button,i//2,i%2)
        controls=page('Design')
        self.plan=QComboBox()
        self.plan.setAccessibleName('Active verification plan')
        controls.addWidget(self.plan)
        search=QPushButton('Find cell, device or net…')
        search.clicked.connect(lambda:self.call(self.find))
        controls.addWidget(search)
        project=QPushButton('Project overview and impact…')
        project.clicked.connect(lambda:s.session.open('Changes'))
        controls.addWidget(project)
        buttons(controls,[('New two-stage OTA',lambda:s.new_analog('two_stage_opamp')),
                         ('Show DUT',self.focus_dut),('Split views',self.split),
                         ('Float results',self.float_results),('Optimize',self.optimize),
                         ('Run schematic',lambda:self.run(False)),('Generate layout',self.generate),
                         ('Verify extracted',lambda:self.run(True)),('Review results',self.matrix),
                         ('Review amplifier…',lambda:s.profiles.review.amplifier())])
        self.status=table(['Step','Current project'],'Design workflow progress')
        controls.addWidget(self.status)
        pair=page('M1 / M2')
        caption=QLabel('Match the input pair. Each trial runs four benches on the original and the candidate at 1.8 V, 27 °C, nominal. Apply only after comparing both.')
        caption.setWordWrap(True)
        pair.addWidget(caption)
        from .amplifier_explore_ui import show as explore
        buttons(pair, [('Explore length and bias…', lambda: explore(self))])
        line=QHBoxLayout()
        pair.addLayout(line)
        self.length=QLineEdit('1.1u')
        self.length.setAccessibleName('Input pair length in metres')
        line.addWidget(QLabel('Length (m)'))
        line.addWidget(self.length)
        self.metrics=table(['Metric','Before','Trial','Δ','State'],'Measured trial changes')
        pair.addWidget(self.metrics)
        self.metrics.cellActivated.connect(lambda *_: self.call(self.inspect_metric))
        buttons(pair,[('Simulate both',self.compare),('Inspect waveforms',self.inspect_metric),
                      ('Ask about change',self.ask),('Apply and verify…',self.apply)])
        layout=page('Layout')
        self.inventory=table(['Device','Placement','Change'],'Schematic and layout cross-probe')
        self.inventory.cellActivated.connect(lambda *_:self.call(self.locate))
        layout.addWidget(self.inventory)
        self.nets=QComboBox()
        self.nets.setAccessibleName('Net to highlight in both editors')
        layout.addWidget(self.nets)
        buttons(layout,[('Refresh links',self.scan),('Show device',self.locate),
                        ('Highlight net',self.net),('Check connectivity',s.check_linked_layout),
                        ('Review changes…',s.layout_eco_dialog),('Arrange units…',self.arrange),
                        ('Route pair…',s.matched_route_dialog),('Run local DRC',lambda:s.check('drc'))])
        live=QCheckBox('Live geometry checks')
        live.setChecked(s.live_check.isChecked())
        live.toggled.connect(s.live_check.setChecked)
        s.live_check.toggled.connect(live.setChecked)
        layout.addWidget(live)
        tools=page('Evidence')
        buttons(tools,[('Inspect waveform',lambda:s.profiles.review.inspect()),('RF / mixed signal…',self.signals),
                       ('Review UART…',self.uart),('Parasitics…',self.couplings),
                       ('Run hardening…',self.harden),('Ask about result',self.ask_selected)])
        self.history=table(['Run','State','Engine'],'Recent simulations')
        self.history.cellActivated.connect(lambda *_:self.call(self.choose_run))
        tools.addWidget(self.history)
        s.session.updated.connect(self.on_change)
        self.visibilityChanged.connect(self.visible)
        self.refresh()

    def call(self,fn):
        try:
            if self.busy:
                raise ValueError('Wait for the layout calculation to finish.')
            fn()
        except (OSError,KeyError,ValueError,RuntimeError,TypeError,StopIteration) as exc:
            self.note.setText(str(exc) or 'This task needs a different design or result.')

    def on_change(self):
        if self.isVisible() or self.trial:
            self.refresh()

    def visible(self,on):
        if on:
            self.refresh()

    def refresh(self):
        s=self.s
        current=(id(s.project),s.project['revision'],s.cid)
        if current!=self.revision:
            self.revision=current
            saved=self.plan.currentData()
            self.plan.clear()
            for item in s.project.get('test_plans',[]):
                self.plan.addItem(item['name'],item['id'])
            self.plan.setCurrentIndex(max(0,self.plan.findData(saved)))
            self.snapshot=None
            self.inventory.setRowCount(0)
            self.nets.clear()
            self.nets.addItems(sorted({n for d in s.cell['devices'] for n in d['nets'].values() if n}))
            self.note.setText(f"{s.cell['name']} · revision {s.project['revision']}")
            c=design.dut(s.project,s.cid)
            fill(self.status,[('Design',c['name']),('Testbenches',len(s.project.get('testbenches',[]))),
                 ('Verification plans',self.plan.count()),('Geometry',len(c.get('shapes',[]))),
                 ('Placed devices',len(c.get('pdk_layouts',[]))),('Constraints',len(c.get('analog_constraints',[])))])
            if self.trial and self.trial['source']!=design_digest(s.project):
                self.note.setText('Design changed. Start a fresh trial before applying.')
                self.trial=None
                self.metrics.setRowCount(0)
        recent=s.run_manager.rows[-60:][::-1]
        key=tuple((r['id'],r['state']) for r in recent)
        if key!=getattr(self,'history_key',None):
            self.history_key=key
            self.recent=recent
            fill(self.history,[(r['name'],r['state'],(r.get('summary') or r.get('job') or {}).get('engine',''))
                               for r in recent])
        if self.trial and 'rows' in self.trial and 'cases' not in self.trial:
            rows=self.trial['rows']
            count=sum(r['state']=='Complete' for r in rows)
            if any(r['state'] in ('Failed','Cancelled','Interrupted') for r in rows):
                self.note.setText('Trial incomplete. Inspect the affected run in Evidence.')
                self.trial=None
            elif count==8 and not self.busy:
                self.trial['cases']=[]
                self.call(self.finish)
            else:
                self.note.setText(f'{count}/8 nominal simulations complete')

    def background(self,title,fn,done):
        self.busy=True
        self.note.setText(title)
        worker=Task(fn,self.s)
        def finish():
            self.busy=False
            if worker.error:
                self.note.setText(worker.error)
            else:
                self.call(lambda:done(worker.value))
            worker.deleteLater()
        worker.finished.connect(finish)
        self.worker=worker
        worker.start()

    def selected_plan(self):
        plan=next((p for p in self.s.project.get('test_plans',[]) if p['id']==self.plan.currentData()),None)
        if not plan:
            raise ValueError('Save or select a verification plan first.')
        return plan

    def focus_dut(self):
        s=self.s
        if not s.flush_inspector():
            raise ValueError('Finish the pending edit first.')
        c=design.dut(s.project,s.cid)
        s.cid=c['id']
        s.selection=[]
        s.refresh(True)
        self.refresh()

    def split(self):
        s=self.s
        s.show_design_workspace()
        s.mode_combo.setCurrentIndex(2)
        s.results_dock.show()
        s.results_tabs.setCurrentIndex(0)
        s.results_dock.raise_()

    def float_results(self):
        dock=self.s.results_dock
        dock.setFloating(not dock.isFloating())
        dock.show()
        dock.raise_()

    def optimize(self):
        w=self.s.open_analog_workspace()
        w.tabs.setCurrentIndex(4)

    def matrix(self):
        plan=self.selected_plan()
        w=self.s.open_analog_workspace()
        w.refresh_plans(plan['id'])
        w.tabs.setCurrentIndex(1)
        return w

    def run(self,extracted):
        from .verification_service import queue
        from .test_plans import case_count
        plan=self.selected_plan()
        if extracted and case_count(plan)>4 and QMessageBox.question(self,'Run extracted plan?',
                f"Run {case_count(plan)} physical checks with the configured engines? This may take hours.",
                QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:
            return
        selected=clone(plan)
        selected['compare_layout']=extracted
        rows=queue(self.s,selected,extracted=extracted)
        if rows:
            w=self.matrix()
            w.refresh()
            w.runs.setCurrentIndex(w.runs.findData(rows[0]['job']['case']['group']))

    def generate(self):
        self.focus_dut()
        s=self.s
        c=s.cell
        if c.get('opamp_reference'):
            s.two_stage_layout_dialog()
        elif len(c['devices'])==2 and all(d['kind']=='NMOS' for d in c['devices']) and any(
                d['nets']['g']==d['nets']['d'] for d in c['devices']):
            s.mirror_layout_dialog()
        else:
            s.analog_bank_dialog()

    def compare(self):
        s=self.s
        if not s.idle_edit():
            return
        if self.trial and 'cases' not in self.trial:
            raise ValueError('The current trial is still running.')
        plan=clone(self.selected_plan())
        original=clone(s.project)
        source=design_digest(original)
        cid=design.dut(original,s.cid)['id']
        length=self.length.text().strip()
        locked=tuple(s.layout.locked_layers)
        def queue(candidate):
            if source!=design_digest(s.project):
                raise ValueError('Project changed during preview.')
            jobs=[]
            for p in (original,candidate):
                jobs.extend(design.nominal(p,cid,plan,s.prepare_simulation))
            names=[('Candidate' if i>=4 else 'Baseline')+' · '+j['case']['test_name'] for i,j in enumerate(jobs)]
            rows=s.run_manager.enqueue_many(jobs,s.jobs_dir,names)
            self.metrics.setRowCount(0)
            self.trial=dict(source=source,candidate=candidate,signature=design_digest(candidate),rows=rows,
                            plan=plan,locked=set(locked),length=length,cid=cid)
        self.background('Checking matched geometry and attached routes…',
                        lambda:design.pair_trial(original,cid,length,locked),queue)

    def finish(self):
        cases=design.compare_pair(self.trial['rows'])
        self.trial['cases']=cases
        fill(self.metrics,[(r['name']+' '+r['unit'], f"{v['baseline']:.5g}",f"{v['value']:.5g}",
                            f"{v['delta']:+.4g}",v['status']) for r,v in cases])
        self.metrics.selectRow(0)
        self.note.setText('Nominal comparison ready · ' + self.trial_settings() + ' · Full plan still required')

    def trial_settings(self):
        settings = 'M1/M2 length ' + self.trial['length']
        if 'bias' in self.trial:
            settings += ' m and external IREF ' + self.trial['bias'] + ' A in all four benches'
        return settings

    def selected(self):
        if not self.trial or not self.trial.get('cases') or self.metrics.currentRow()<0:
            raise ValueError('Select a completed trial measurement first.')
        r,v=self.trial['cases'][self.metrics.currentRow()]
        return r,next(x for x in self.trial['rows'] if x['id']==v['run_id']),next(
            x for x in self.trial['rows'] if x['id']==v['baseline_run_id'])

    def inspect_metric(self):
        from .analog_run_ui import RunInspector
        r,row,baseline=self.selected()
        view=self.inspector=RunInspector(self.s,row)
        view.show()
        view.focus_requirement(r['definition'])
        a,b=row['result'],baseline['result']
        names=[key for key in a.get('traces',{}) if key in b.get('traces',{})]
        if names:
            view.plot.set_result(a,names[:3],compare=b)
            view.note.setText('Candidate solid · baseline dashed · same condition')

    def ask(self):
        r,row,baseline=self.selected()
        panel=self.s.ask_about(row=row,requirement=r['name'])
        if panel:
            _,v=self.trial['cases'][self.metrics.currentRow()]
            panel.note.setText(f"Explain the measured change in {r['name']} from {v['baseline']:.6g} "
                f"to {v['value']:.6g} {r['unit']} with {self.trial_settings()}. "
                "Separate evidence from hypotheses and propose an isolated follow-up test.")

    def apply(self):
        s=self.s
        if not self.trial or not self.trial.get('cases') or not s.idle_edit():
            raise ValueError('Finish and review the isolated nominal trial first.')
        trial=self.trial
        if trial['length']!=self.length.text().strip() or trial['locked']!=set(s.layout.locked_layers):
            raise ValueError('The length or layer locks changed. Preview again.')
        if self.selected_plan()!=trial['plan']:
            raise ValueError('Select the original plan or rerun this experiment.')
        from .test_plans import case_count,iter_prepare,MAX_INTERACTIVE_CASES
        from PySide6.QtWidgets import QProgressDialog
        cfg=clone(trial['plan'])
        cell=design.dut(trial['candidate'],trial['cid'])
        cfg['compare_layout']=bool(cell.get('opamp_layout'))
        total=case_count(cfg)
        if total>MAX_INTERACTIVE_CASES:
            raise ValueError('Use a plan within the interactive limit of 200 cases.')
        cases=design.compare_pair(trial['rows'])
        failed=sum(v['status']=='FAIL' for _,v in cases)
        label='schematic and extracted' if cfg['compare_layout'] else 'schematic'
        if QMessageBox.question(self,'Commit matched change?',
                f"Apply {self.trial_settings()} in one undo step? {failed} failed candidate limits. "
                f"Queue {case_count(cfg)} {label} cases. Full verification may take hours.",
                QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:
            return
        if design_digest(s.project)!=trial['source']:
            raise ValueError('Design changed during review.')
        # Materialize the whole plan against the next revision. A failure on a
        # later bench or corner must leave the editor and run queue untouched.
        future=clone(trial['candidate'])
        future['revision']=s.history.serial+1
        jobs=[]
        progress=QProgressDialog('Checking the saved testbenches…','Cancel',0,total,self)
        progress.setWindowModality(Qt.ApplicationModal)
        progress.setMinimumDuration(300)
        progress.setAutoClose(False)
        progress.setAutoReset(False)
        self.busy=True
        try:
            progress.setValue(0)
            for job in iter_prepare(future,cfg,s.prepare_simulation):
                message=job.get('preparation_error') or job['settings'].get('physical_blocked_reason')
                if message:
                    raise ValueError(message)
                jobs.append(job)
                progress.setLabelText(f"Preparing {len(jobs)}/{total} · {job['case']['test_name']}")
                progress.setValue(len(jobs))
                if progress.wasCanceled():
                    self.note.setText('Cancelled before applying. No jobs started.')
                    return
        finally:
            self.busy=False
            progress.close()
            progress.deleteLater()
        if not jobs or len(jobs)!=total:
            raise ValueError('Incomplete verification plan. Check the selected testbenches.')
        if (self.trial is not trial or self.selected_plan()!=trial['plan'] or
                trial['locked']!=set(s.layout.locked_layers) or trial['length']!=self.length.text().strip()):
            raise ValueError('Preview changed while preparing. No jobs started.')
        # The isolated candidate already includes the checked connectivity.
        # Generic schematic commits regenerate wire labels on unrelated cells.
        if not s.capture_commit(lambda p:design.install(p,trial['source'],trial['candidate'],trial['signature']),
                                'Update ' + self.trial_settings()):
            raise ValueError('Resolve pending editor changes. No jobs started.')
        if design_digest(s.project)!=design_digest(future):
            raise ValueError('The editor differs from the prepared revision. No jobs started.')
        self.trial=None
        self.metrics.setRowCount(0)
        rows=s.run_manager.enqueue_many(jobs,s.jobs_dir,['Verify · '+j['case']['test_name'] for j in jobs])
        w=self.matrix()
        w.refresh()
        w.runs.setCurrentIndex(w.runs.findData(rows[0]['job']['case']['group']))

    def scan(self):
        from .layout_eco import inventory
        s=self.s
        p,cid=clone(s.project),s.cid
        def show(data):
            if data['design_hash']!=design_digest(s.project) or cid!=s.cid:
                raise ValueError('Project changed. Refresh the links again.')
            self.snapshot=data
            fill(self.inventory,[(r['name'],r['status'],r['detail']) for r in data['devices']])
            self.note.setText(f"{len(data['connectivity'])} connectivity findings · activate a device to locate it")
        self.background('Checking physical device bindings…',lambda:inventory(p,cid),show)

    def locate(self):
        s=self.s
        i=self.inventory.currentRow()
        if i<0 or not self.snapshot or self.snapshot['design_hash']!=design_digest(s.project) or self.snapshot['cell_id']!=s.cid:
            raise ValueError('Refresh links and choose a device.')
        self.reveal(s.cid,'Device',self.snapshot['devices'][i]['device_id'])

    def net(self):
        if self.nets.currentText():
            self.reveal(self.s.cid,'Net',self.nets.currentText())

    def reveal(self,cid,kind,key):
        s=self.s
        if not s.flush_inspector():
            raise ValueError('Finish the pending edit first.')
        cell=next(c for c in s.project['cells'] if c['id']==cid)
        if kind=='Device' and not any(d['id']==key for d in cell['devices']):
            raise ValueError('The selected device changed. Search again.')
        if cid!=s.cid:
            s.cid=cid
            s.selection=[]
            s.net=''
            s.refresh(True)
            self.refresh()
        self.split()
        s.select([key] if kind=='Device' else [],'schematic')
        if kind=='Net':
            s.net=key
            s.schematic.set_data(s.cell,s.project['pdk'],[],key)
            s.layout.set_data(s.cell,s.project['pdk'],[],key,revision=s.project['revision'])
        elif kind=='Device':
            shapes=[a['id'] for a in s.cell.get('shapes',[])+s.cell.get('layout_instances',[])
                    if a.get('device_id')==key or a.get('generated_device')==key]
            s.layout.set_data(s.cell,s.project['pdk'],shapes,revision=s.project['revision'])
        else:
            s.schematic.fit()
            s.layout.fit()

    def find(self):
        from PySide6.QtWidgets import QDialog,QListWidget,QDialogButtonBox
        s=self.s
        if not s.flush_inspector():
            return
        dialog=QDialog(self)
        dialog.setWindowTitle('Find cell, device or net')
        dialog.resize(520,440)
        box=QVBoxLayout(dialog)
        query=QLineEdit()
        query.setPlaceholderText('Type a device, cell or net name')
        query.setAccessibleName('Search all project cells')
        results=QListWidget()
        results.setAccessibleName('Matching design objects')
        actions=QDialogButtonBox(QDialogButtonBox.Open|QDialogButtonBox.Cancel)
        box.addWidget(query)
        box.addWidget(results)
        box.addWidget(actions)
        choices=design.ProjectSearch(s.project)
        matches=[]
        def update():
            matches.clear()
            results.clear()
            items,total=choices.find(query.text())
            results.addItems([label for label,_ in items])
            matches.extend(ref for _,ref in items)
            dialog.setWindowTitle(f'Find in project · {len(matches)} of {total} matches')
            results.setCurrentRow(0)
            actions.button(QDialogButtonBox.Open).setEnabled(bool(matches))
        actions.accepted.connect(dialog.accept)
        actions.rejected.connect(dialog.reject)
        results.itemActivated.connect(lambda *_:dialog.accept())
        query.textChanged.connect(update)
        query.returnPressed.connect(lambda:dialog.accept() if matches else None)
        update()
        query.setFocus()
        if dialog.exec() and results.currentRow()>=0:
            self.reveal(*matches[results.currentRow()])

    def arrange(self):
        s=self.s
        if not s.idle_edit():
            return
        cid=s.cid
        pattern,ok=QInputDialog.getItem(self,'Place equal units','Pattern',['Common centroid','Interdigitated'],0,False)
        if not ok:
            return
        groups=[]
        for name in ('A','B'):
            names,ok=QInputDialog.getText(self,'Equal units','Group '+name+' · comma-separated instance names')
            if not ok:
                return
            groups.append([n.strip() for n in names.split(',') if n.strip()])
        pitch,ok=QInputDialog.getDouble(self,'Horizontal pitch','Pitch (µm)',10,.001,100000,3)
        if not ok:
            return
        original=design_digest(s.project)
        candidate,order=design.placement(s.project,cid,groups,round(1000*pitch),pattern,s.layout.locked_layers)
        signature=design_digest(candidate)
        if QMessageBox.question(self,'Review placement',' → '.join(order)+'\nApply placement and inspect the connections?',
                QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes:
            if not s.capture_commit(lambda p:design.install(p,original,candidate,signature),
                                    'Arrange '+pattern.lower()+' units'):
                raise ValueError('Resolve pending editor changes before arranging units.')
            s.check_linked_layout()
            s.layout.fit()

    def choose_run(self):
        i=self.history.currentRow()
        if i<0:
            return
        row=self.recent[i]
        s=self.s
        s.simulation_runs.selectRow(s.run_manager.rows.index(row))
        s.open_selected_run()

    def ask_selected(self):
        from .verification_service import current_row
        row=current_row(self.s)
        if not row:
            raise ValueError('Open a completed run first.')
        self.s.ask_about(row=row)

    def signals(self):
        from .lab_inspection import signals
        signals(self.s)

    def couplings(self):
        from .lab_inspection import couplings
        couplings(self.s)

    def uart(self):
        from .tapeout_ui import review_results_dialog
        review_results_dialog(self.s)

    def harden(self):
        from .tapeout_ui import harden_dialog
        harden_dialog(self.s)


def show(studio, index=0):
    studio.finish_workspace_startup()
    studio.show_design_workspace()
    if not hasattr(studio,'engineering_dock'):
        studio.engineering_dock=EngineeringDock(studio)
        studio.addDockWidget(Qt.RightDockWidgetArea,studio.engineering_dock)
        studio.restoreDockWidget(studio.engineering_dock)
    dock=studio.engineering_dock
    dock.tabs.setCurrentIndex(index)
    dock.show()
    dock.raise_()
    return dock
