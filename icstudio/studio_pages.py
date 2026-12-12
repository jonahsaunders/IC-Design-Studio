"""On-demand pages sharing only the owning Studio window and its existing services."""
from pathlib import Path
from PySide6.QtWidgets import (QComboBox,QLineEdit,QFormLayout,QMessageBox,QFileDialog,
                              QPlainTextEdit,QHBoxLayout,QWidget,QVBoxLayout)
from . import model,studio_experiment as experiment
from .studio_ui import grid,draw,label


def build(w,name,box):
    if name == 'Design health':
        from .design_health_ui import Health
        return Health(w,box)
    if name == 'Design library':
        from .design_library_ui import Library
        return Library(w,box)
    return {'Experiments':Experiments,'Waveforms':Waveforms,'Technology':Technology,
            'Review':Review,'Learning':Learning,'Layout':Layout}[name](w,box)


def combo(title,choices=()):
    widget=QComboBox()
    widget.setAccessibleName(title)
    widget.addItems(choices)
    widget.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    widget.setMinimumContentsLength(12)
    return widget


def replace(control,items):
    current=control.currentData()
    control.clear()
    for name,key in items:
        control.addItem(name,key)
    if current is not None and (index:=control.findData(current))>=0:
        control.setCurrentIndex(index)


class Page:
    def __init__(self,w,box):
        self.w,self.s,self.box=w,w.s,box
        self.key=None

    def buttons(self,*items):
        self.w.buttons(self.box,items)

    def reset(self):
        self.key=None


class Experiments(Page):
    def __init__(self,w,box):
        super().__init__(w,box)
        self.status=label()
        box.addWidget(self.status)
        form=QFormLayout()
        box.addLayout(form)
        self.target=combo('Parameter')
        self.also=combo('Scale together')
        self.engine=combo('Simulator',['builtin','ngspice'])
        self.offsets=QLineEdit('-10, 10')
        form.addRow('Active cell parameter',self.target)
        form.addRow('Also scale',self.also)
        form.addRow('Change (%)',self.offsets)
        form.addRow('Simulator',self.engine)
        self.goals=[]
        for n,initial,direction in [('A','final(V("vout"))','Max'),('B','','Min')]:
            line=QHBoxLayout()
            expr=QLineEdit(initial)
            expr.setAccessibleName('Objective '+n)
            expr.setPlaceholderText('Optional scalar expression')
            sense=combo('Direction '+n,['Min','Max'])
            sense.setCurrentText(direction)
            line.addWidget(expr)
            line.addWidget(sense)
            form.addRow('Objective '+n,line)
            self.goals.append((expr,sense))
        self.buttons(('Run isolated trials',self.run),('Recalculate',self.calculate),
                     ('Multi-axis optimizer…',lambda:self.s.open_analog_workspace().tabs.setCurrentIndex(4)))
        self.details=label()
        box.addWidget(self.details)
        self.table=grid(['Change','Parameter values','A','B','Measurement'],'Measured alternatives')
        box.addWidget(self.table)
        self.buttons(('Compare traces',self.plot),('Ask about measurements…',self.ask),
                     ('Review and apply…',self.apply))
        self.reset()

    def reset(self):
        super().reset()
        self.trials=[]
        self.scores={}
        self.rows=[]
        self.seen=None
        self.table.setRowCount(0)
        self.details.clear()

    def refresh(self):
        from .analog_optimizer import targets
        s=self.s
        key=(s.cid,s.project['revision'])
        if key!=self.key:
            opts=[(t,t) for t in targets(s.project,s.cid)]
            replace(self.target,opts)
            replace(self.also,[('One parameter only',None)]+opts)
            self.status.setText(f"{s.cell['name']} · saved {s.project['analysis']['type']} analysis. "
                "The baseline and variants run on separate copies. Applying a variant requires a new verification run.")
            self.key=key
        if self.trials and tuple(r['state'] for r in self.rows)!=self.seen:
            self.calculate()

    def run(self):
        from .project_versions_ui import working_design_ready
        s=self.s
        if not working_design_ready(s):
            return
        if s.run_manager.busy:
            raise ValueError('Wait for the queue to finish.')
        self.refresh()
        chosen=[t for t in [self.target.currentData(),self.also.currentData()] if t]
        self.criteria()
        trials=experiment.drafts(s.project,s.cid,chosen,self.offsets.text().split(','),
                                 self.engine.currentText(),s.prepare_simulation)
        jobs=[t.pop('job') for t in trials]
        for trial,job in zip(trials,jobs):
            trial['input']=model.digest(job)
        title=' + '.join(chosen)
        rows=s.run_manager.enqueue_many(jobs,s.jobs_dir,[f"{title} · {t['offset']:+g}%" for t in trials])
        self.trials,self.rows=trials,rows
        self.caption=f"{s.cell['name']} · {title} · r{s.project['revision']}"
        self.calculate()

    def criteria(self):
        goals=[(expr.text().strip(),direction.currentText()) for expr,direction in self.goals]
        if not goals[0][0]:
            raise ValueError('Enter a scalar objective for A.')
        from .wavecalc import parse
        for expr,_ in goals:
            if expr:
                parse(expr)
        return [(expr,d) for expr,d in goals if expr]

    def calculate(self):
        self.scores={}
        if not self.rows:
            return
        goals=self.criteria()
        errors={}
        self.seen=tuple(r['state'] for r in self.rows)
        for i,(row,trial) in enumerate(zip(self.rows,self.trials)):
            try:
                self.scores[i]=experiment.objectives(row,trial,goals)
            except (ValueError,KeyError,TypeError,ArithmeticError) as exc:
                errors[i]=str(exc)
        best=experiment.frontier(self.scores,[d for _,d in goals])
        def metric(i,n):
            values=self.scores.get(i,[])
            return f'{values[n]:.7g}' if len(values)>n else '—'
        draw(self.table,[(f"{t['offset']:+g}%",', '.join(f'{v:.6g}' for v in t['values']),
            metric(i,0),metric(i,1),errors.get(i,'Pareto' if i in best else 'Dominated'))
            for i,t in enumerate(self.trials)])
        self.details.setText(self.caption+f' · {len(self.scores)} measured · {len(best)} non-dominated')

    def selected(self):
        i=self.table.currentRow()
        if i<0 or not self.rows:
            raise ValueError('Choose an experiment row.')
        return i

    def ask(self):
        i=self.selected()
        self.calculate()
        if i not in self.scores or 0 not in self.scores:
            raise ValueError('Measurements are incomplete.')
        panel=self.s.ask_about(row=self.rows[i])
        if panel:
            panel.note.setText(f"Explain {self.caption}, {self.trials[i]['offset']:+g}%. "
                f"Objectives {self.criteria()}. Baseline {self.rows[0]['id']} measured {self.scores[0]}. "
                f"Trial {self.rows[i]['id']} measured {self.scores[i]}. Identify trade-offs and suggest a falsifiable follow-up test.")

    def plot(self):
        i=self.selected()
        self.w.select_page('Waveforms')
        view=self.w.extras['Waveforms']
        view.load([self.rows[0],self.rows[i]])

    def apply(self):
        from .engineering_design import install
        from .project_versions_ui import working_design_ready
        from .project_versions import compare
        i=self.selected()
        s=self.s
        if not working_design_ready(s):
            return
        if s.run_manager.busy:
            raise ValueError('Wait for all trials before applying.')
        self.calculate()
        p=experiment.candidate(s.project,self.trials,i,self.scores)
        preview='\n'.join(compare(s.project,p)[:12])
        body=(self.caption+f"\n{self.criteria()}\n{self.scores[0]} → {self.scores[i]}\n{preview}"
              '\nApply as one undoable edit? Current results will become stale.')
        if QMessageBox.question(self.w,'Apply measured alternative?',body,
                QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:
            return
        source=self.trials[0]['stamp']
        dest=self.trials[i]['stamp']
        if s.capture_commit(lambda project:install(project,source,p,dest),'Apply measured parameter change'):
            self.w.baseline=model.clone(self.trials[0]['design'])
            self.w.select_page('Changes')


class Waveforms(Page):
    def __init__(self,w,box):
        super().__init__(w,box)
        from .studio_wave import LinkedPlot
        self.content=QWidget()
        layout=QVBoxLayout(self.content)
        box.addWidget(self.content,1)
        self.panes=[]
        for name in ['A','B']:
            line=QHBoxLayout()
            choose=combo('Saved run '+name)
            expr=QLineEdit()
            expr.setPlaceholderText('Trace name or expression such as V("out")')
            expr.setAccessibleName('Trace or expression '+name)
            line.addWidget(choose,2)
            line.addWidget(expr,3)
            layout.addLayout(line)
            chart=LinkedPlot()
            chart.dark=self.s.dark
            chart.setAccessibleName('Plot '+name)
            caption=label()
            chart.cursor_changed.connect(caption.setText)
            layout.addWidget(chart,1)
            layout.addWidget(caption)
            self.panes.append((choose,expr,chart,caption))
        self.info=label()
        box.addWidget(self.info)
        self.buttons(('Plot and link',self.plot),('Find peak difference',self.peak),('Fit',self.fit),('Save PNG…',self.save),
                     ('Inspect RF / logic A',self.signals))
        self.reset()

    def reset(self):
        super().reset()
        self.rows={}
        for choose,expr,chart,caption in self.panes:
            choose.clear()
            expr.clear()
            chart.peer=None
            chart.set_result(None)
            caption.clear()
        self.info.setText('Select two runs. Leave a trace blank for the first available signal.')

    def refresh(self):
        rows=[r for r in self.s.run_manager.rows if r['state']=='Complete'][::-1]
        key=tuple(r['id'] for r in rows)
        if self.key==key:
            return
        self.rows={r['id']:r for r in rows}
        for i,(choose,*_) in enumerate(self.panes):
            replace(choose,[(r['name']+' · '+r['id'][-8:],r['id']) for r in rows])
            if self.key is None and i and len(rows)>1:
                choose.setCurrentIndex(1)
        self.key=key

    def load(self,rows):
        for row,(choose,expr,*_) in zip(rows,self.panes):
            choose.setCurrentIndex(choose.findData(row['id']))
            expr.clear()
        self.plot()

    def plot(self):
        from .studio_wave import series,link
        values=[]
        for choose,expr,chart,caption in self.panes:
            if not (row:=self.rows.get(choose.currentData())):
                raise ValueError('Choose two completed analog runs.')
            values.append(series(row,expr.text().strip()))
        for (_,_,chart,caption),(result,name) in zip(self.panes,values):
            chart.peer=None
            chart.set_result(result,[name])
            caption.setText(name)
        self.info.setText(link(*(p[2] for p in self.panes)))

    def peak(self):
        self.plot()
        a,b=[p[2] for p in self.panes]
        k=a.peak_sample
        if k is None:
            raise ValueError('Peak difference requires identical sample grids and comparable units.')
        self.fit()
        for _,_,chart,caption in self.panes:
            chart.a,chart.b=k,None
            name=chart.names[0]
            caption.setText(f"Peak difference at x={chart.result['x'][k]:.6g} · {name}={chart.result['traces'][name][k]:.6g}")
            chart.update()

    def fit(self):
        for _,_,chart,_ in self.panes:
            chart.fit_plot()

    def save(self):
        path,_=QFileDialog.getSaveFileName(self.w,'Save plots','waveforms.png','PNG (*.png)')
        if path and not self.content.grab().save(path,'PNG'):
            raise ValueError('Could not save plots.')

    def signals(self):
        from PySide6.QtWidgets import QDialog
        from . import studio_signals
        from .lab_inspection import display
        row=self.rows.get(self.panes[0][0].currentData())
        result=(row.get('result') if row else None) or {}
        if result.get('rf_network'):
            headers=['Hz','S21 dB','K','µ','Delay (s)','VSWR in','Max power ratio','Power']
            rows=studio_signals.rf(result)
            detail=('Matched output, equal real port impedances. Peak power ratio is the largest squared '
                    'singular value of S. A value above unity can be expected for active circuits.')
        elif result.get('mixed_signal'):
            headers=['Time (s)','Edge','Input','Node','Bit','Level (V)','Threshold (V)','Margin (V)']
            rows=studio_signals.margins(row['job'],result)
            detail=(f'Worst captured input margin {min(r[-1] for r in rows):.6g} V. '
                    'Only enabled clock samples are included. Asynchronous setup and hold are unmeasured.')
        else:
            raise ValueError('Choose a two-port RF or mixed-signal run in A.')
        self.diagnostics=dialog=QDialog(self.w)
        dialog.setWindowTitle('Sample diagnostics')
        dialog.resize(960,500)
        box=QVBoxLayout(dialog)
        table=grid(headers,'Measured samples')
        box.addWidget(label(detail+f' Showing {min(10000,len(rows))} of {len(rows)} samples. Activate a row to mark A.'))
        draw(table,[[display(v) for v in r] for r in rows[:10000]])
        box.addWidget(table)
        def inspect(i):
            choose,expr,chart,caption=self.panes[0]
            if choose.currentData()!=row['id'] or self.rows.get(row['id']) is not row:
                raise ValueError('Run changed. Reopen the diagnostics.')
            name='S21' if result.get('rf_network') else rows[i][3]
            if name not in result['traces']:
                raise ValueError('This input was not retained in the analog waveform.')
            expr.setText(name)
            for pane in self.panes:
                pane[2].peer=None
            chart.set_result(result,[name])
            chart.add_marker('X',rows[i][0],0,name)
            caption.setText(f'{name} · x={rows[i][0]:.7g}')
            self.info.setText('Sample marked on A. Plot again to relink both panes.')
            dialog.hide()
        table.cellActivated.connect(lambda i,_:self.w.call(lambda:inspect(i)))
        dialog.show()


class Technology(Page):
    def __init__(self,w,box):
        super().__init__(w,box)
        self.title=label()
        self.result=label()
        self.search=QLineEdit()
        self.search.setAccessibleName('Filter models or parameters')
        self.search.setPlaceholderText('Find a model, parameter or unavailable device')
        self.table=grid(['Device','Kind','Catalog','Parameters'],'Process models')
        self.description=QPlainTextEdit()
        self.description.setReadOnly(True)
        self.description.setAccessibleName('Device parameter rules')
        for widget in (self.title,self.search,self.table,self.description,self.result):
            box.addWidget(widget)
        self.buttons(('Verify files',self.verify),('Compare / switch…',self.s.switch_pdk_dialog),
                     ('Engine paths…',self.s.engine_dialog))
        self.search.textChanged.connect(self.filter)
        self.table.itemSelectionChanged.connect(self.inspect)
        self.worker=None
        self.catalog={}

    def refresh(self):
        p=self.s.project['pdk']
        key=model.digest(p)
        if self.key==key:
            return
        self.key=key
        self.catalog=p.get('simulation',{}).get('catalog',{})
        lock=p.get('package_lock',{})
        self.title.setText(f"{p['name']} · {p.get('revision','')} · {len(p['layers'])} layers · "
            f"{len(self.catalog)} model entries · {len(lock.get('files',{}))} pinned files. "
            "Catalog availability does not establish process qualification.")
        self.result.setText('File integrity unchecked.' if lock else 'No package lock. Use the process chooser to bind a package.')
        self.filter()

    def filter(self,*_):
        q=self.search.text().strip().casefold()
        self.entries=[(k,v) for k,v in sorted(self.catalog.items()) if q in (k+' '+str(v)).casefold()]
        draw(self.table,[(k,v.get('kind',''),v.get('unavailable') or 'Available',', '.join(v.get('parameters',{})))
                         for k,v in self.entries])
        self.inspect()

    def inspect(self):
        import json
        i=self.table.currentRow()
        self.description.setPlainText(json.dumps(self.entries[i][1],indent=2,ensure_ascii=False)
                                      if 0<=i<len(self.entries) else '')

    def verify(self):
        from .verification_center_ui import Task
        if self.worker:
            return
        self.refresh()
        key=self.key
        p=model.clone(self.s.project['pdk'])
        lock=p.get('package_lock',{})
        if not lock.get('files') or not p.get('package_root'):
            raise ValueError('This technology has no local package with pinned files.')
        def check():
            root=Path(p['package_root']).resolve(strict=True)
            for name,checksum in lock['files'].items():
                path=(root/name).resolve()
                if not path.is_relative_to(root) or not path.is_file() or model.file_digest(path)!=checksum:
                    raise ValueError('Missing or changed file · '+name)
            return len(lock['files'])
        self.result.setText('Checking package contents…')
        task=self.worker=Task(check,self.w)
        def done():
            if self.key==key and model.digest(self.s.project['pdk'])==key:
                self.result.setText(task.error or f'{task.value} files match this lock. Deck and tool qualification are separate.')
            self.worker=None
            task.deleteLater()
        task.finished.connect(done)
        task.start()


class Review(Page):
    def __init__(self,w,box):
        super().__init__(w,box)
        self.summary=label()
        box.addWidget(self.summary)
        self.table=grid(['Plan','Reference','Current','Change'],'Verification comparison')
        box.addWidget(self.table,1)
        self.comparison=label()
        box.addWidget(self.comparison)
        self.buttons(('Compare review…',self.load),('Reproduce evidence',self.reproduce),
                     ('Clear reference',self.clear))
        self.buttons(('UART evidence…',w.uart),('Save version…',w.save_version),
                     ('Team review…',lambda:self.s.collaboration_dashboard(3)))
        form=QFormLayout()
        self.person=QLineEdit()
        self.decision=combo('Review outcome',['Open','Changes requested','Reviewed'])
        self.notes=QPlainTextEdit()
        self.notes.setMaximumHeight(110)
        form.addRow('Reviewer',self.person)
        form.addRow('Outcome',self.decision)
        form.addRow('Reason and actions',self.notes)
        box.addLayout(form)
        box.addWidget(label('Exports include project and plan names, changed objects, these comments and run checksums. '
                            'Review records are unsigned and never grant manufacturing approval.'))
        self.buttons(('Export review JSON…',lambda:self.export('.json')),
                     ('Printable HTML…',lambda:self.export('.html')))
        self.reference=None

    def reset(self):
        super().reset()
        self.reference=None
        self.person.clear()
        self.decision.setCurrentIndex(0)
        self.notes.clear()

    def reproduce(self):
        from . import studio_api
        if not self.reference:
            raise ValueError('Choose an exported JSON review first.')
        current=self.w.evidence.captured()
        differences=studio_api.reproduce(self.reference,current)
        self.w.note.setText('Changed or missing · '+', '.join(differences) if differences else
                            'Loaded design, outcomes and captured inputs and results match. Reviewer identity is unverified.')

    def clear(self):
        self.reference=None
        self.refresh()

    def refresh(self):
        from . import studio_api
        result=self.w.evidence.get()
        if result is None:
            self.summary.setText('Checking captured cases and result hashes…')
            self.table.setRowCount(0)
            self.comparison.clear()
            return
        data,captured=result
        signature=model.digest(captured if captured else data)
        if self.key!=signature and self.decision.currentIndex()>0:
            self.decision.setCurrentIndex(0)
            self.w.note.setText('Design or evidence changed. Review the revised outcome before exporting.')
        self.key=signature
        self.summary.setText('Current design SHA-256\n'+data['design'])
        if self.reference:
            rows=studio_api.compare(self.reference,data)
            review=self.reference['review']
            self.comparison.setText(f"Reference r{self.reference['revision']} · {review['reviewer']} · "
                f"{review['decision']} · {review['notes'][:600]}\nOutcome applies to the reference only.")
        else:
            rows=[(r['name'],'—',r['status'],'—') for r in data['plans']]
            self.comparison.setText('Choose an exported review from this project to compare saved plans.')
        draw(self.table,rows)

    def load(self):
        from . import studio_api
        path,_=QFileDialog.getOpenFileName(self.w,'Compare with review','','Studio review (*.json)')
        if path:
            data=studio_api.read(path)
            if data['project']!=self.s.project['id']:
                raise ValueError('This report belongs to another project.')
            self.reference=data
            self.refresh()

    def export(self,suffix):
        from . import studio_api
        from .project_versions_ui import working_design_ready
        if not working_design_ready(self.s):
            return
        decision=self.decision.currentText()
        self.refresh()
        if decision!=self.decision.currentText():
            return
        packet=studio_api.annotate(self.w.evidence.captured(),
            reviewer=self.person.text(),decision=self.decision.currentText(),notes=self.notes.toPlainText())
        path,_=QFileDialog.getSaveFileName(self.w,'Export local review','review'+suffix,'Review (*'+suffix+')')
        if path:
            dest=Path(path).resolve()
            if ((self.s.path and dest==Path(self.s.path).resolve()) or
                    dest.is_relative_to((Path(self.s.jobs_dir)/self.s.project['id']).resolve())):
                raise ValueError('Save the report outside the project and its captured runs.')
            studio_api.write(path,packet)
            self.w.note.setText('Saved review '+packet['sha256'][:16])


class Learning(Page):
    def __init__(self,w,box):
        super().__init__(w,box)
        self.summary=label()
        box.addWidget(self.summary)
        self.table=grid(['Path','Completed','Earned steps','Next accessible lesson'],'Curriculum progress')
        box.addWidget(self.table,1)
        self.buttons(('Continue selected path',self.open),('Recommended next lesson',lambda:self.open(True)),
                     ('Export instructor summary…',self.export))
        box.addWidget(label('Progress counts are based on the current lesson checks. Export omits private notes, '
                            'project paths and design contents. A summary is a self-report.'))

    def refresh(self):
        from .student_hub import earned,missing_prerequisites
        hub=self.s.app_workspaces.hub()
        key=(hub.portfolio.token,id(hub.data))
        if key==self.key:
            return
        lessons=hub.data['lessons']
        state=hub.portfolio.state
        awards={l['id']:earned(state,l) for l in lessons}
        learned={l['id']:sum(step['id'] in awards[l['id']] for step in l['steps']) for l in lessons}
        completed={l['id'] for l in lessons if learned[l['id']]==len(l['steps'])}
        self.paths=[]
        self.records=[]
        self.next=None
        for path in hub.data['paths']:
            entries=[l for l in lessons if l['path']==path['id']]
            ready=[l for l in entries if l['id'] not in completed and not missing_prerequisites(
                state,l,hub.data,by_id=hub.by_id,completed=completed)]
            ready.sort(key=lambda l:not learned[l['id']])
            following=ready[0] if ready else None
            if following and (not self.next or learned[following['id']] and not learned[self.next['id']]):
                self.next=following
            self.paths.append(following)
            total=sum(l['id'] in completed for l in entries)
            steps=sum(learned[l['id']] for l in entries)
            self.records.append((path['title'],f'{total}/{len(entries)}',steps,
                following['title'] if following else 'Complete' if total==len(entries) else 'Check prerequisites'))
        draw(self.table,self.records)
        self.summary.setText(f"{len(completed)}/{len(lessons)} lessons completed · "+
                             ('Continue '+self.next['title'] if self.next else 'No lesson ready'))
        self.key=key

    def open(self,recommended=False):
        from .student_hub_ui import show
        i=self.table.currentRow()
        lesson=self.next if recommended else self.paths[i] if i>=0 else None
        if not lesson:
            raise ValueError('Choose an available lesson or review its prerequisites in Student Hub.')
        self.w.hide()
        show(self.s).select_lesson(lesson['id'])

    def export(self):
        import json
        path,_=QFileDialog.getSaveFileName(self.w,'Save learning summary','progress-summary.json','JSON (*.json)')
        if path:
            self.refresh()
            model.atomic_write(path,json.dumps(dict(format='icstudio.progress.v1',paths=[
                dict(path=name,completed=count,steps=steps,next_lesson=following)
                for name,count,steps,following in self.records]),indent=2))


class Layout(Page):
    def __init__(self,w,box):
        super().__init__(w,box)
        from PySide6.QtWidgets import QTableWidget,QAbstractItemView
        self.layer=combo('Process layer')
        self.sheet=QLineEdit()
        self.sheet.setPlaceholderText('Optional Ω/square')
        self.cap=QLineEdit()
        self.cap.setPlaceholderText('Optional fF/µm')
        form=QFormLayout()
        form.addRow('Layer',self.layer)
        form.addRow('Sheet resistance',self.sheet)
        form.addRow('Capacitance per length',self.cap)
        box.addLayout(form)
        self.buttons(('Calculate density',self.scan),('Locate window',self.locate),
                     ('Run geometry DRC',lambda:self.s.check('drc')),('Placement…',self.place))
        self.message=label()
        box.addWidget(self.message)
        self.map=QTableWidget()
        self.map.setAccessibleName('Layer occupancy by window, high Y at top')
        self.map.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.map.setSelectionMode(QAbstractItemView.SingleSelection)
        self.map.cellActivated.connect(lambda *_:w.call(self.locate))
        self.map.horizontalHeader().setVisible(False)
        self.map.verticalHeader().setVisible(False)
        box.addWidget(self.map,2)
        self.paths=grid(['Net','µm','Squares','Σ R (Ω)','Σ C (fF)'],'Local path estimates')
        self.paths.cellActivated.connect(lambda *_:w.call(self.net))
        box.addWidget(self.paths,1)
        box.addWidget(label('Density uses merged hierarchical polygons over the full cell bounds. '
            'Estimates sum labeled local path segments only. They omit polygons, child paths, vias, '
            'coupling and parallel effects. Use extracted results and process decks for verification.'))
        self.worker=None
        self.result=None
        self.layer.activated.connect(self.invalidate)
        self.sheet.textEdited.connect(self.invalidate)
        self.cap.textEdited.connect(self.invalidate)

    def invalidate(self,*_):
        self.result=None
        self.map.setRowCount(0)
        self.paths.setRowCount(0)
        self.message.setText('Choose a layer and calculate its occupied area.')

    def reset(self):
        super().reset()
        self.sheet.clear()
        self.cap.clear()
        self.invalidate()

    def refresh(self):
        key=(self.s.cid,self.s.project['revision'])
        if key!=self.key:
            self.key=key
            used={x['layer'] for x in self.s.cell['shapes']}
            names=[l['name'] for l in self.s.project['pdk']['layers']]
            replace(self.layer,[(l,l) for l in sorted(names,key=lambda l:l not in used)])
            self.invalidate()

    def signature(self):
        return (self.s.project['id'],self.s.cid,self.s.project['revision'],self.layer.currentText(),
                self.sheet.text().strip(),self.cap.text().strip())

    def scan(self):
        from .verification_center_ui import Task
        from .studio_layout import survey
        if self.worker:
            return
        if not self.s.flush_inspector():
            return
        self.refresh()
        self.invalidate()
        self.stamp=self.signature()
        _,cid,_,layer,sheet,cap=self.stamp
        p=model.clone(self.s.project)
        self.message.setText('Merging geometry and clipping windows…')
        task=self.worker=Task(lambda:survey(p,cid,layer,sheet=sheet or None,capacitance=cap or None),self.w)
        def done():
            self.worker=None
            if self.signature()==self.stamp:
                if task.error:
                    self.message.setText(task.error)
                else:
                    self.w.call(lambda:self.show(task.value))
            task.deleteLater()
        task.finished.connect(done)
        task.start()

    def show(self,result):
        from PySide6.QtWidgets import QTableWidgetItem,QHeaderView
        from PySide6.QtGui import QColor
        self.result=result
        count=result['tiles']
        self.map.setRowCount(count)
        self.map.setColumnCount(count)
        self.map.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.map.verticalHeader().setSectionResizeMode(QHeaderView.Stretch)
        for n,window in enumerate(result['windows']):
            fraction=window['density']
            item=QTableWidgetItem(f'{fraction:.1%}')
            item.setToolTip('Bounds (nm) '+str(window['bounds']))
            item.setBackground(QColor.fromHslF(.53,.55,.95-.76*fraction))
            item.setForeground(QColor('white' if fraction>.64 else '#102131'))
            self.map.setItem(n//count,n%count,item)
        self.message.setText(f"{result['layer']} · {result['area_um2']:.4g} µm² · {result['density']:.2%} occupied. "
                             "Activate a tile to center it or a local route to trace its net.")
        def show(v):
            return '—' if v is None else f'{v:.5g}'
        draw(self.paths,[(row['net'],*[show(row[k]) for k in ('length','squares','ohms','ff')])
                          for row in result['paths']])

    def locate(self):
        from PySide6.QtCore import QPointF
        if not self.result or self.signature()!=self.stamp or self.map.currentRow()<0:
            raise ValueError('Calculate the current cell and select a window first.')
        index=self.map.currentRow()*self.result['tiles']+self.map.currentColumn()
        x,y,r,t=self.result['windows'][index]['bounds']
        s=self.s
        if self.w.session.visit(s.cid,1):
            self.w.hide()
            canvas=s.layout
            canvas.offset=QPointF(canvas.rect().center())-QPointF((x+r)/2,(y+t)/2)*canvas.scale
            canvas.update()

    def net(self):
        if not self.result or self.signature()!=self.stamp or self.paths.currentRow()<0:
            raise ValueError('Select a current local path.')
        self.w.engineering().reveal(self.s.cid,'Net',self.result['paths'][self.paths.currentRow()]['net'])

    def place(self):
        dock=self.w.engineering()
        dock.tabs.setCurrentIndex(2)
        dock.scan()
