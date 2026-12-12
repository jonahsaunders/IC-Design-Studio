"""Project overview, navigable changes and verification for the active Studio window."""
from pathlib import Path
from PySide6.QtCore import Qt, QSignalBlocker
from PySide6.QtWidgets import (QDialog,QWidget,QVBoxLayout,QHBoxLayout,QLabel,QListWidget,
    QStackedWidget,QPushButton,QComboBox,QMessageBox,QHeaderView,QSplitter,QTabWidget,
    QAbstractItemView,QScrollArea)
from . import studio_graph as graph
from .model import clone,design_digest
from .verification_center_ui import table,fill


def grid(headers,title):
    view=table(headers,title)
    header=view.horizontalHeader()
    header.setSectionResizeMode(QHeaderView.Interactive)
    header.setDefaultSectionSize(139)
    header.setStretchLastSection(True)
    view.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
    return view


def label(text=''):
    view=QLabel(text)
    view.setTextFormat(Qt.PlainText)
    view.setWordWrap(True)
    view.setTextInteractionFlags(Qt.TextSelectableByMouse|Qt.TextSelectableByKeyboard)
    return view


def draw(view,values):
    current=view.currentRow()
    fill(view,values)
    if view.rowCount():
        view.selectRow(max(0,min(current,view.rowCount()-1)))


class Overview(QDialog):
    """Modeless, project-scoped view. Heavy tools are created on first use."""
    def __init__(self,session):
        super().__init__(session.s)
        self.setWindowTitle('Project overview')
        self.resize(1020,690)
        self.s,self.session=session.s,session
        from .studio_evidence import Evidence
        self.evidence=Evidence(self)
        self.identity=None
        self.baseline=None
        self.report=None
        self.widgets={}
        self.extras={}
        root=QVBoxLayout(self)
        header=QHBoxLayout()
        self.title=label()
        font=self.title.font()
        font.setPointSizeF(max(font.pointSizeF(),12))
        font.setBold(True)
        self.title.setFont(font)
        header.addWidget(self.title,1)
        self.buttons(header,[('Refresh',self.recheck),('Close',self.hide)])
        root.addLayout(header)
        split=QSplitter()
        root.addWidget(split,1)
        self.pages=QListWidget()
        self.pages.setAccessibleName('Workspace sections')
        self.pages.setMinimumWidth(120)
        self.stack=QStackedWidget()
        split.addWidget(self.pages)
        split.addWidget(self.stack)
        split.setSizes([175,825])
        self.note=label()
        self.note.setAccessibleName('Workspace message')
        root.addWidget(self.note)
        for name in session.commands:
            self.pages.addItem(name)
            body=QWidget()
            self.widgets[name]=QVBoxLayout(body)
            scroller=QScrollArea()
            scroller.setFrameShape(QScrollArea.NoFrame)
            scroller.setWidgetResizable(True)
            scroller.setWidget(body)
            self.stack.addWidget(scroller)
        home=self.widgets['Overview']
        self.summary=label()
        home.addWidget(self.summary)
        self.buttons(home,[('Engineering workspace',self.engineering),('Design workflow',self.s.design_workflow),
                           ('Simulation setup',self.s.open_simulation_setup)])
        self.buttons(home,[('Design health',lambda:self.select_page('Design health')),
                           ('Design library',lambda:self.select_page('Design library'))])
        self.preview=QLabel()
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setAccessibleName('Preview of the current editor')
        home.addWidget(self.preview)
        self.recents=grid(['Project','Process','File'],'Recently opened projects')
        self.recents.cellActivated.connect(lambda *_:self.call(self.open_recent))
        home.addWidget(self.recents)
        self.buttons(home,[('Open in new window',self.open_recent),('Browse…',session.new_window),
                           ('Project hub',self.s.project_manager)])
        self.events=grid(['State','Run','Identifier'],'Recent run notifications')
        self.events.cellActivated.connect(lambda *_:self.call(self.open_run))
        home.addWidget(self.events)
        self.buttons(home,[('Inspect selected run',self.open_run),('Verification',lambda:self.select_page('Verification'))])
        changes=self.widgets['Changes']
        self.versions=QComboBox()
        self.versions.setAccessibleName('Compare against saved version')
        self.versions.activated.connect(lambda *_:self.call(self.load_version))
        changes.addWidget(self.versions)
        self.buttons(changes,[('Pin current design',self.pin),('Save version…',self.save_version),
                              ('Compare',self.load_version)])
        self.diff=label()
        changes.addWidget(self.diff)
        self.changes=grid(['Object','Kind','Changed fields'],'Changed objects')
        self.changes.cellActivated.connect(lambda *_:self.call(self.locate_change))
        changes.addWidget(self.changes,2)
        self.details=QListWidget()
        self.details.setAccessibleName('Changes in values and layout geometry')
        changes.addWidget(self.details)
        self.buttons(changes,[('Locate object',self.locate_change),('Review layout…',self.s.layout_eco_dialog),
                               ('Verify changed…',self.verify)])
        checks=self.widgets['Verification']
        self.progress=label()
        checks.addWidget(self.progress)
        self.checks=grid(['Plan','Scope','Cases','State','Evidence'],'Plan coverage at this revision')
        self.checks.cellActivated.connect(lambda *_:self.call(self.inspect_plan))
        checks.addWidget(self.checks,2)
        self.buttons(checks,[('Verify changed…',self.verify),('Run selected…',lambda:self.verify(True)),
                             ('Inspect result',self.inspect_plan)])
        self.buttons(checks,[('Explain result…',self.explain),('Compare revisions…',lambda:self.select_page('Review')),
                             ('Team review…',lambda:self.s.collaboration_dashboard(3))])
        self.buttons(checks,[('Run ERC',lambda:self.s.check('erc')),('Run DRC',lambda:self.s.check('drc')),
                             ('Check links',self.s.check_linked_layout),('Plans…',self.open_plans)])
        self.findings=grid(['Severity','Rule','Finding'],'Local findings for active revision')
        self.findings.cellActivated.connect(lambda *_:self.call(self.locate_issue))
        checks.addWidget(self.findings)
        self.buttons(checks,[('Locate finding',self.locate_issue),('UART review…',self.uart),
                             ('Report…',lambda:self.select_page('Review'))])
        self.pages.currentRowChanged.connect(lambda i:self.call(lambda:self.switch(i)))
        session.updated.connect(self.on_update)

    def buttons(self,layout,items):
        line=layout if isinstance(layout,QHBoxLayout) else QHBoxLayout()
        if line!=layout:
            layout.addLayout(line)
        for name,fn in items:
            button=QPushButton(name)
            button.setAutoDefault(False)
            button.setAccessibleName(name.rstrip('…'))
            button.clicked.connect(lambda checked=False,f=fn:self.call(f))
            line.addWidget(button)

    def call(self,fn):
        try:
            self.note.clear()
            return fn()
        except Exception as exc:
            self.note.setText(str(exc) or type(exc).__name__)
            return None

    def select_page(self,page):
        i=list(self.widgets).index(page)
        with QSignalBlocker(self.pages):
            self.pages.setCurrentRow(i)
        self.call(lambda:self.switch(i))

    def switch(self,i):
        if i<0:
            return
        self.stack.setCurrentIndex(i)
        name=list(self.widgets)[i]
        if i>=3 and name not in self.extras:
            from .studio_pages import build
            self.extras[name]=build(self,name,self.widgets[name])
        self.reload()

    def recheck(self):
        self.evidence.invalidate()
        self.reload()

    def has_digital_draft(self):
        win=getattr(self.s,'_digital_window',None)
        return bool(win and win.dirty and win.project_id==self.s.project['id'] and win.cell_id==self.s.cid)

    def update_key(self):
        s=self.s
        return (id(s.project),s.project['revision'],str(s.path),s.cid,s.mode_combo.currentIndex(),
                s.check_revision,s.saved_hash,self.has_digital_draft(),id(getattr(s,'_uart_review_summary',None)),id(s.issues),id(self.baseline),self.stack.currentIndex(),
                tuple((r['id'],r['state']) for r in s.run_manager.rows))

    def on_update(self):
        if self.isVisible() and self.update_key()!=getattr(self,'last_update',None):
            try:
                self.reload()
            except Exception as exc:
                self.note.setText(str(exc) or type(exc).__name__)

    def reload(self):
        s=self.s
        p=s.project
        self.last_update=self.update_key()
        identity=(p['id'],str(s.path))
        if self.identity!=identity:
            self.identity=identity
            self.baseline=None
            self.report=None
            for page in self.extras.values():
                page.reset()
            self.refresh_versions()
        self.title.setText(f"{p['name']}   /   {s.cell['name']}   ·   revision {p['revision']}   ·   {p['pdk']['name']}")
        page=list(self.widgets)[self.stack.currentIndex()]
        if page=='Overview':
            self.summary.setText(f"{len(p['cells'])} cells   ·   {sum(len(c['devices']) for c in p['cells'])} devices   ·   "
                f"{len(p.get('test_plans',[]))} plans   ·   {len(s.run_manager.processes)} running   ·   "
                f"{sum(r['state']=='Queued' for r in s.run_manager.rows)} queued")
            view=s.layout if s.mode_combo.currentIndex()==1 else s.schematic
            if view.isVisible():
                self.preview.setPixmap(view.grab().scaled(560,122,Qt.KeepAspectRatio,Qt.SmoothTransformation))
            self.recent=s.project_index.entries()
            draw(self.recents,[(r['name'],r['pdk'],r['path']) for r in self.recent])
            self.entries=s.run_manager.rows[-100:][::-1]
            notices={item[2]:item[0] for item in self.session.notifications}
            draw(self.events,[(notices.get(r['id'],r['state']),r['name'],r['id']) for r in self.entries])
        elif page=='Changes':
            if self.baseline is None:
                self.diff.setText('Pin a baseline or select a saved version. Edits are compared by cell and device identity.')
                self.changes.setRowCount(0)
                self.details.clear()
                return
            from .project_versions import compare
            impact=graph.impact(self.baseline,p)
            self.edits=impact['edits']
            draw(self.changes,[(e['name'],e['kind'],', '.join(e['fields'])) for e in self.edits])
            self.details.clear()
            self.details.addItems(compare(self.baseline,p))
            self.diff.setText(f"From revision {self.baseline['revision']} · {len(impact['cells'])} affected cells · "
                f"{len(impact['tests'])} benches · {len(impact['plans'])} plans · {len(impact['layout'])} layout reviews")
        elif page=='Verification':
            result=self.evidence.get()
            if result is None:
                self.progress.setText('Checking retained cases and their input and result hashes…')
                self.report=None
                self.scopes=[]
                self.checks.setRowCount(0)
                self.findings.setRowCount(0)
                return
            self.report=result[0]
            rows=self.report['plans']
            self.scopes=rows+self.report['comparisons']
            draw(self.checks,[(r['name']+(' · extracted' if r['extracted'] else ''),
                              'Additional run' if r.get('alternate') else 'Affected' if r['affected'] else 'Outside change',
                              r['cases'],r['status'],r['detail']) for r in self.scopes])
            self.progress.setText(f"{sum(r['status']=='Passed' for r in rows)}/{len(rows)} saved plans passed. "
                "Activate a plan for its evidence. Unchanged scope does not transfer a pass. External acceptance is separate."
                if rows else 'No saved plans. Create a test plan before verifying changes.')
            self.issue_revision=s.check_revision
            self.issue_rows=list(s.issues) if s.check_revision==p['revision'] else []
            draw(self.findings,[(r.get('severity',''),r.get('code',''),r.get('message','')) for r in self.issue_rows])
        elif page in self.extras:
            self.extras[page].refresh()

    def refresh_versions(self):
        self.versions.clear()
        self.versions.addItem('Choose a saved version…',None)
        if self.s.path:
            from .project_versions_ui import version_store
            for v in version_store(self.s).list():
                self.versions.addItem(f"{v.name} · r{v.revision}",v.id)

    def pin(self):
        from .project_versions_ui import working_design_ready
        if working_design_ready(self.s):
            self.baseline=clone(self.s.project)
            self.versions.setCurrentIndex(0)
            self.reload()
            self.note.setText('Baseline pinned in this window. Save a version to keep it after closing.')

    def save_version(self):
        from .project_versions_ui import save_version
        if not self.s.path:
            raise ValueError('Save the project before creating a version.')
        if version:=save_version(self.s):
            self.refresh_versions()
            self.versions.setCurrentIndex(self.versions.findData(version.id))
            self.load_version()

    def load_version(self):
        from .project_versions_ui import version_store
        if ident:=self.versions.currentData():
            self.baseline=version_store(self.s).load(ident)
            self.reload()

    def open_recent(self):
        i=self.recents.currentRow()
        if i>=0:
            self.session.new_window(self.recent[i]['path'])

    def open_run(self):
        i=self.events.currentRow()
        if i<0:
            return
        s=self.s
        row=self.entries[i]
        s.simulation_runs.selectRow(s.run_manager.rows.index(row))
        if row['state']=='Complete':
            s.open_selected_run()
        else:
            self.note.setText(row.get('log','')[-500:] or row['state'])
            return
        self.hide()

    def engineering(self):
        from .engineering_dock import show
        self.hide()
        return show(self.s)

    def locate_change(self):
        i=self.changes.currentRow()
        if i<0:
            return
        e=self.edits[i]
        if e['kind']=='Plan':
            return self.open_plans()
        if not e['cell'] or e['kind']=='Removed':
            raise ValueError('Select a current cell or device to navigate.')
        self.engineering().reveal(e['cell'],'Device' if e['device'] else 'Cell',e['device'])

    def locate_issue(self):
        i=self.findings.currentRow()
        if i<0 or self.s.project['revision']!=self.issue_revision or self.s.issues!=self.issue_rows:
            raise ValueError('Refresh the current checks first.')
        self.hide()
        self.s.check_selected(i,0)

    def uart(self):
        from .tapeout_ui import review_results_dialog
        review_results_dialog(self.s)

    def open_plans(self):
        view=self.s.open_analog_workspace()
        view.tabs.setCurrentIndex(1)
        return view

    def explain(self):
        from .studio_graph import diagnosis
        i=self.checks.currentRow()
        if i<0:
            raise ValueError('Select a plan or additional result.')
        row,question=diagnosis(self.s.project,self.s.run_manager.rows,self.report,self.scopes[i])
        panel=self.s.ask_about(row=row)
        if panel:
            panel.note.setText(question)
            self.hide()

    def inspect_plan(self):
        i=self.checks.currentRow()
        if i<0:
            return self.open_plans()
        r=self.scopes[i]
        self.hide()
        w=self.open_plans()
        w.refresh_plans(r['id'])
        if r.get('group'):
            w.refresh()
            w.runs.setCurrentIndex(w.runs.findData(r['group']))
            w.failed.setChecked(r['status']=='Failed')

    def verify(self,selected=False):
        from .project_versions_ui import working_design_ready
        s=self.s
        if not working_design_ready(s):
            return
        if s.run_manager.busy:
            raise ValueError('Wait for the active queue to finish.')
        w=getattr(s,'analog_workspace',None)
        if w and w.project_id==s.project['id']:
            w.require_saved_setup()
        result=self.evidence.get()
        if result is None:
            self.select_page('Verification')
            self.note.setText('Wait for the saved evidence to finish loading before choosing a plan.')
            return
        report=result[0]
        i=self.checks.currentRow()
        if selected and (i<0 or not self.report or report['design']!=self.report['design']):
            raise ValueError('Refresh and select a current plan.')
        if selected and self.scopes[i].get('alternate'):
            raise ValueError('Additional evidence is read-only. Choose the saved plan or use the Engineering workspace to rerun a different mode.')
        ids=[self.scopes[i]['id']] if selected else None
        targets=[r for r in report['plans'] if (r['id'] in ids if selected else r['affected'])
                 and r['status'] not in ('Passed','Running')]
        if not targets:
            raise ValueError('No outstanding plans in this scope. Check the current verification summary.')
        names='\n'.join(f"{r['name']} · {r['cases']} cases · {r['status']}" for r in targets)
        if QMessageBox.question(self,'Verify changed design?',names+'\nRun every condition in these plans?',
            QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:
            return
        jobs=graph.prepare_changed(s.project,report,s.prepare_simulation,ids)
        s.run_manager.enqueue_many(jobs,s.jobs_dir,[j['case']['test_name']+' · '+str(j['case']['labels']) for j in jobs])
        self.select_page('Verification')
