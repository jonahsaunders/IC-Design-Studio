"""Project-level conversations, design review, procedures and reviewer controls."""
import json
import sys

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QAccessible, QAccessibleAnnouncementEvent, QActionGroup, QFontDatabase, QKeySequence, QShortcut
from PySide6.QtWidgets import (QCheckBox,QComboBox,QDialog,QDialogButtonBox,QFormLayout,QHBoxLayout,QInputDialog,QLabel,QMenu,
    QLineEdit,QListWidget,QListWidgetItem,QPlainTextEdit,QProgressBar,QSplitter,QStackedWidget,QTabWidget,
    QToolButton,QVBoxLayout,QWidget)

from . import ai_cell_review as review, ai_providers, ai_review_agents
from .analog_widgets import actions, label, scroll
from .model import design_digest
from .project_versions import compare


def plain(title):
    field = QPlainTextEdit()
    field.setAccessibleName(title)
    field.setReadOnly(True)
    return field


def compact(value):
    return json.dumps(value,indent=2,ensure_ascii=False)


def display(field, text):
    # Keep the selection and scroll position when unrelated jobs refresh the window.
    if field.toPlainText()!=text:
        field.setPlainText(text)


def conditions(values):
    units = {'temperature':' °C','voltage':' V'}
    return ' · '.join(f"{name.replace('_',' ').capitalize()} {value}{units.get(name,'')}"
                      for name,value in values.items() if value is not None)


def finding_text(f):
    lines = [f['title'],f['source']+' · '+finding_status(f)]
    unit=f.get('unit','')
    if f.get('value') is not None:
        value=f['value']
        formatted=f'{value:.6g}' if isinstance(value,(int,float)) else str(value)
        lines.append(f'Measured  {formatted} {unit}'.rstrip())
    for key,title in [('min','Lower limit'),('max','Upper limit')]:
        if key in f.get('limits',{}):
            limit=f['limits'][key]
            try:
                limit=f'{float(limit):.6g}'
            except (TypeError,ValueError):
                pass
            lines.append(f"{title}  {limit} {unit}".rstrip())
    if f.get('conditions'):
        lines.append(conditions(f['conditions']))
    if f.get('document'):
        lines.extend([f"{f['document']} · {f.get('page','')}",f"Device pin  {f.get('pin','')}"])
    if f.get('quote'):
        lines.append('“'+f['quote']+'”')
    if f.get('confidence'):
        lines.append('Reviewer confidence  '+f['confidence'])
    if f.get('run'):
        lines.append('Saved run  '+f['run'])
    return '\n'.join(lines)


def finding_status(f):
    value=f['status']
    return {'fail':'Failed','pass':'Passed'}.get(value.lower(),value.capitalize())


def procedure_text(value):
    lines=[value['name']]
    for run in value['runs']:
        lines.extend(['',run['name']+' · '+run['state'],conditions(run.get('conditions',{}))])
        for field,title,unit in [('final_V','Final','V'),('maximum_V','Peak','V'),('minimum_V','Minimum','V'),
                                 ('current_A','Supply current','A'),('endpoint_line_sensitivity_V_per_V','Line sensitivity','V/V')]:
            if field in run:
                lines.append(f'{title}  {run[field]:.6g} {unit}')
        for m in run.get('measurements',[]):
            lines.append(f"{m.get('name','Measurement')} · {m.get('status','Unchecked')}  {m.get('value','')} {m.get('unit','')}".rstrip())
        lines.extend(run[k] for k in ('unchecked','current_unchecked') if run.get(k))
        lines.append('Saved run  '+run['run'])
    for drift in value.get('temperature_drift',[]):
        low,high=drift['span_C']
        lines.append(f"\nEndpoint temperature drift  {drift['endpoint_drift_V_per_C']:.6g} V/°C · {low} to {high} °C")
    if value.get('missing_cases'):
        lines.append(f"\n{value['missing_cases']} missing cases · {value['reason']}")
    return '\n'.join(lines)


class ReviewSheet(QDialog):
    def __init__(self,parent,title):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setWindowModality(Qt.WindowModal)
        if sys.platform=='darwin':
            self.setWindowFlag(Qt.Sheet)
        self.body=QVBoxLayout(self)
        self.body.setSpacing(10)

    def add_buttons(self,action):
        box=QDialogButtonBox(QDialogButtonBox.Cancel)
        confirm=box.addButton(action,QDialogButtonBox.AcceptRole)
        confirm.setDefault(True)
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)
        self.body.addWidget(box)
        return confirm


class Workspace(QDialog):
    text_sizes=(100,125,150,200)

    def __init__(self,tools):
        super().__init__(tools.panel)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.tools,self.panel,self.studio = tools,tools.panel,tools.studio
        self.setWindowTitle('Project Investigations')
        self.resize(825,620)
        root = QVBoxLayout(self)
        root.setContentsMargins(16,12,16,12)
        root.setSpacing(8)
        self.active = QLabel()
        self.active.setProperty('role','subtitle')
        self.active.setWordWrap(True)
        self.active.setTextFormat(Qt.PlainText)
        header=QHBoxLayout()
        root.addLayout(header)
        header.addWidget(self.active,1)
        self.text_size=QToolButton()
        self.text_size.setText('Text Size')
        self.text_size.setAccessibleName('Investigation text size')
        self.text_size.setPopupMode(QToolButton.InstantPopup)
        sizes=QMenu(self.text_size)
        self.size_group=QActionGroup(sizes)
        for percent in self.text_sizes:
            choice=sizes.addAction(f'{percent}%')
            choice.setData(percent)
            choice.setCheckable(True)
            self.size_group.addAction(choice)
        self.size_group.triggered.connect(lambda a:self.set_text_size(a.data()))
        self.text_size.setMenu(sizes)
        header.addWidget(self.text_size)
        self.tabs = QTabWidget()
        self.tabs.setAccessibleName('Investigation workflows')
        root.addWidget(self.tabs)
        self.message = QLabel()
        self.message.setTextFormat(Qt.PlainText)
        self.message.setWordWrap(True)
        self.message.setAccessibleName('Investigation status')
        root.addWidget(self.message)
        self.message.hide()
        self.thread_page()
        self.review_page()
        self.procedure_page()
        self.delegate_page()
        tools.changed.connect(self.reload)
        self.studio.run_manager.changed.connect(self.update_progress)
        self.tabs.currentChanged.connect(self.tab_changed)
        QShortcut(QKeySequence.StandardKey.Close,self,activated=self.close)
        QShortcut(QKeySequence.StandardKey.ZoomIn,self,activated=lambda:self.step_text_size(1))
        QShortcut(QKeySequence.StandardKey.ZoomOut,self,activated=lambda:self.step_text_size(-1))
        saved=self.studio.settings.value('assistant/investigationTextSize',100,type=int)
        self.set_text_size(saved if saved in self.text_sizes else 100)
        self.reload()

    def step_text_size(self,step):
        index=self.text_sizes.index(self.text_percent)+step
        self.set_text_size(self.text_sizes[max(0,min(index,len(self.text_sizes)-1))])

    def set_text_size(self,percent):
        self.text_percent=percent
        base=max(10,QFontDatabase.systemFont(QFontDatabase.GeneralFont).pointSizeF())
        points=round(base*percent/100)
        self.setStyleSheet(f'QWidget {{font-size: {points}pt;}} QLabel[role="subtitle"] {{font-size: {points+1}pt;}}')
        for form in self.findChildren(QFormLayout):
            form.setRowWrapPolicy(QFormLayout.WrapAllRows if percent>=150 else QFormLayout.WrapLongRows)
        for action in self.size_group.actions():
            action.setChecked(action.data()==percent)
        self.text_size.setAccessibleDescription(f'{percent} percent')
        self.studio.settings.setValue('assistant/investigationTextSize',percent)

    def page(self,name,scrollable=True):
        w=QWidget()
        self.tabs.addTab(scroll(w) if scrollable else w,name)
        return QVBoxLayout(w)

    def controls(self,layout,items,primary=None):
        return actions(layout,items,self.call,primary)

    def status(self,text):
        self.message.setText(text)
        self.message.setVisible(bool(text))
        if text and self.isVisible() and QAccessible.isActive():
            QAccessible.updateAccessibility(QAccessibleAnnouncementEvent(self.message,text))

    def call(self,fn):
        try:
            self.status('')
            fn()
        except (ValueError,OSError,RuntimeError,KeyError) as exc:
            self.status(str(exc))

    def scope_token(self):
        project,cid=self.tools.scope()
        return self.studio.project['id'],self.panel.thread_key,cid,design_digest(project)

    def verify_scope(self,token):
        if token!=self.scope_token():
            raise ValueError('The investigation or circuit changed. Open the preview again.')

    def thread_page(self):
        page=self.page('Investigations')
        self.threads=QComboBox()
        self.threads.setAccessibleName('Saved project investigations')
        page.addWidget(label('Saved investigations',self.threads))
        page.addWidget(self.threads)
        self.resume_button,self.save_button,self.compare_button=self.controls(page,[
            ('Resume',self.resume),('Name Investigation…',self.save),('Compare with Active',self.compare_threads)],'Resume')
        self.branch_button,self.merge_button=self.controls(page,[('Create Design Branch…',lambda:self.tools.branches(True)),
                            ('Branches and Merge…',self.tools.branches)])
        self.exact_history=QCheckBox('Show exact history')
        page.addWidget(self.exact_history)
        self.history=plain('Investigation history')
        page.addWidget(self.history,1)
        self.exact_history.toggled.connect(self.show_history)
        self.threads.currentIndexChanged.connect(self.show_history)

    def reload(self):
        store=self.tools.store()
        selected=self.threads.currentData() or self.panel.thread_key
        self.threads.blockSignals(True)
        self.threads.clear()
        for record in store.list():
            self.threads.addItem(record['title']+(' · '+record['branch'] if record['branch'] else ''),record['id'])
        self.threads.setCurrentIndex(max(0,self.threads.findData(selected)))
        self.threads.blockSignals(False)
        project,cid=self.tools.scope()
        cell=next(c for c in project['cells'] if c['id']==cid)
        scope=(project['id'],project['revision'],cid)
        if getattr(self,'_scope',scope)!=scope:
            self.reload_recipes()
        self._scope=scope
        supported=self.panel.action.currentData() in ('circuit','failure','edit')
        self.save_button.setEnabled(supported)
        self.branch_button.setEnabled(supported)
        self.merge_button.setEnabled(supported)
        for index in (1,2,3):
            self.tabs.setTabEnabled(index,supported)
        self.active.setText((self.panel.thread_title or 'New investigation')+'  ·  '+cell['name']+
                            '  ·  Revision '+str(project['revision']))
        self.show_history()
        self.show_findings()
        self.show_results()
        self.reviewer_results()
        self.update_progress()

    def tab_changed(self,index):
        if index==2:
            self.update_progress()
        if index==3:
            self.reviewer_results()

    def event(self,event):
        if event.type()==QEvent.WindowActivate and hasattr(self,'reviewer_text'):
            self.reload()
        return super().event(event)

    def show_history(self,*_):
        key=self.threads.currentData()
        self.resume_button.setEnabled(bool(key))
        self.compare_button.setEnabled(bool(key and key!=self.panel.thread_key and self.save_button.isEnabled()))
        rows=self.tools.store().history(key) if key else []
        self.exact_history.setEnabled(bool(rows))
        text=[]
        for kind,entry in rows:
            if self.exact_history.isChecked():
                text.append(kind.capitalize()+'\n'+compact(entry))
            elif kind=='turn':
                text.append(entry['question']+'\n'+entry['answer'])
            elif kind=='delegation started':
                text.append('Delegated · '+', '.join(i['role'] for i in entry['requests']))
            elif kind=='routine armed':
                text.append('Routine · '+entry['mode'])
            elif kind=='cell review':
                text.append(f"Reviewed {entry['name']} · {len(entry['findings'])} findings")
            elif kind=='procedure results':
                text.append(f"{entry['name']} · {len(entry['runs'])} saved runs")
            elif kind=='reviewer result':
                text.append(entry['role']+' · '+entry['state']+'\n'+entry['answer'])
            elif kind=='procedure started':
                text.append(f"{entry['name']} · Queued {entry['total']} cases")
            elif kind=='experiment':
                text.append(entry.get('question') or 'Compared two simulation runs')
            elif kind=='document':
                text.append(f"Attached {entry['source']} · {entry['page']} · {entry['pin']}")
            else:
                text.append(kind.capitalize()+(' · '+str(entry['reason']) if entry.get('reason') else ''))
        display(self.history,'\n\n'.join(text) or ('No recorded activity yet.' if key else
                'Name this investigation to return to its circuit and evidence later.'))

    def save(self):
        title,ok=QInputDialog.getText(self,'Name Investigation','Name',text=self.panel.thread_title)
        if ok:
            key=self.tools.save(title)
            self.threads.setCurrentIndex(self.threads.findData(key))

    def resume(self):
        key=self.threads.currentData()
        if key:
            self.tools.resume(key)
            self.close()
            self.panel.raise_()
            self.panel.activateWindow()
            self.panel.note.setFocus(Qt.OtherFocusReason)

    def compare_threads(self):
        key=self.threads.currentData()
        active=self.tools.ensure_thread()
        if not key or key==active:
            raise ValueError('Select a different saved investigation to compare.')
        store=self.tools.store()
        before,after=store.load(active),store.load(key)
        def design(record):
            if record['branch'] and self.studio.path:
                from .project_git import ProjectGit
                git=ProjectGit(self.studio.path,store.project)
                ref=git.tip('refs/heads/'+record['branch'])
                if ref:
                    return git.load(ref)
            return record['state']['snapshot']
        differences=compare(design(before),design(after))
        readings=[]
        for record in (before,after):
            readings.append(record['title'])
            for kind,data in store.history(record['id']):
                if kind in ('experiment','procedure results'):
                    if self.exact_history.isChecked():
                        readings.append(compact(data))
                    elif kind=='procedure results':
                        readings.append(procedure_text(data))
                    else:
                        for side in ('baseline','variant'):
                            run=data[side]
                            readings.append(side.capitalize()+' · '+run['state']+' · '+run['id'])
                            readings.extend(f"{m['name']} · {m.get('status','Unchecked')}  {m.get('value','')} {m.get('unit','')}"
                                            for m in run['measurements'])
        self.history.setPlainText('\n'.join(differences or ['Matching design contents'])+'\n\n'+'\n'.join(readings))

    def review_page(self):
        page=self.page('Cell Review',scrollable=False)
        self.review_button,self.open_button,_=self.controls(page,[('Review This Cell',self.tools.review),
            ('Open Evidence',self.open_finding),('Attach Excerpt…',self.document)],'Review This Cell')
        self.filter=QComboBox()
        self.filter.addItems(['All findings','Needs attention','Unchecked'])
        self.filter.setAccessibleName('Filter cell findings')
        page.addWidget(self.filter)
        split=QSplitter(Qt.Vertical)
        split.setChildrenCollapsible(False)
        page.addWidget(split,1)
        self.findings=QListWidget()
        self.findings.setAccessibleName('Revision-bound design findings')
        split.addWidget(self.findings)
        details=QWidget()
        form=QVBoxLayout(details)
        form.setContentsMargins(0,4,0,0)
        self.exact_finding=QCheckBox('Show exact finding')
        form.addWidget(self.exact_finding)
        self.detail=plain('Finding evidence')
        form.addWidget(self.detail)
        split.addWidget(details)
        split.setStretchFactor(0,1)
        split.setStretchFactor(1,1)
        self.findings.currentItemChanged.connect(self.finding_selected)
        self.exact_finding.toggled.connect(self.finding_selected)
        self.filter.currentIndexChanged.connect(self.show_findings)
        self.findings.itemActivated.connect(lambda *_:self.call(self.open_finding))

    def finding_selected(self,*_):
        item=self.findings.currentItem()
        f=item.data(Qt.UserRole) if item else {}
        self.open_button.setEnabled(bool(f.get('run') or f.get('marker') or f.get('pin')))
        self.exact_finding.setEnabled(bool(item))
        if f:
            display(self.detail,compact(f) if self.exact_finding.isChecked() else finding_text(f))
        else:
            recorded='cell review' in self.panel.project_evidence
            display(self.detail,'No findings match this filter.' if recorded else
                    'Review this cell to see rule checks, measurements, and missing test conditions.')

    def show_findings(self,*_):
        report=self.panel.project_evidence.get('cell review',{})
        judged=[r['finding'] for r in self.panel.project_evidence.get('reviewers',{}).get('reviews',[])
                if r.get('finding',{}).get('design')==report.get('design') and 'finding' in r]
        mode=self.filter.currentIndex()
        records=[*report.get('findings',[]),*judged]
        priorities={'error':0,'fail':0,'failed':0,'blocked':0,'warning':1,'unchecked':2}
        records.sort(key=lambda f:priorities.get(f['status'].lower(),3))
        if mode==1:
            records=[f for f in records if priorities.get(f['status'].lower(),3)<2]
        elif mode==2:
            records=[f for f in records if f['status'].lower()=='unchecked']
        if records==getattr(self,'_shown_findings',None):
            self.finding_selected()
            return
        self._shown_findings=records
        current=self.findings.currentItem()
        selected=current.data(Qt.UserRole) if current else None
        self.findings.blockSignals(True)
        self.findings.clear()
        row=0
        for index,f in enumerate(records):
            item=QListWidgetItem(finding_status(f)+' · '+f['source']+' · '+f['title'])
            item.setData(Qt.UserRole,f)
            self.findings.addItem(item)
            if selected==f:
                row=index
        self.findings.setCurrentRow(row if records else -1)
        self.findings.blockSignals(False)
        self.finding_selected()

    def open_finding(self):
        item=self.findings.currentItem()
        if not item:
            return
        f=item.data(Qt.UserRole)
        report=self.panel.project_evidence['cell review']
        if f.get('run'):
            row=next((r for r in self.studio.run_manager.rows if r['id']==f['run'] and r['job']['project']['id']==report['project']),None)
            if not row:
                raise ValueError('The run is unavailable on this computer.')
            from .analog_run_ui import RunInspector
            from .ai_investigation import saved_check
            inspector=self.panel.open_window(RunInspector(self.studio,row))
            check=saved_check(row,f.get('measurement')) if f.get('measurement') else None
            if check:
                inspector.focus_requirement(check['definition'])
        elif f.get('marker'):
            if design_digest(self.studio.project)!=report['design']:
                raise ValueError('Open the reviewed revision to navigate its drawing.')
            marker=f['marker']
            cid=f['cell']
            self.studio.cid=cid
            self.studio.selection=[marker['object']] if marker.get('object') else []
            self.studio.refresh(True)
            if f['source']=='Layout DRC':
                self.studio.ask_layout(marker)
            else:
                self.studio.show_design_workspace()
                self.studio.schematic.fit()
        elif f.get('pin'):
            if design_digest(self.studio.project)!=report['design']:
                raise ValueError('Open the reviewed revision to locate that pin.')
            self.studio.cid=f['cell']
            part,pin=f['pin'].rsplit('/',1)
            d=next(d for d in self.studio.cell['devices'] if d['name']==part)
            self.studio.selection=[d['id']]
            self.studio.net=d['nets'][pin]
            self.studio.refresh(True)
        else:
            self.detail.setPlainText(compact(f))

    def document(self):
        token=self.scope_token()
        project,cid=self.tools.scope()
        cell=next(c for c in project['cells'] if c['id']==cid)
        anchors=[d['name']+'/'+p for d in cell['devices'] for p in d['nets']]
        if not anchors:
            raise ValueError('Choose a cell containing a device pin.')
        dialog=ReviewSheet(self,'Attach Document Excerpt')
        form=QFormLayout()
        form.setRowWrapPolicy(QFormLayout.WrapAllRows if self.text_percent>=150 else QFormLayout.WrapLongRows)
        dialog.body.addLayout(form)
        name,page,pin,text=QLineEdit(),QLineEdit(),QComboBox(),QPlainTextEdit()
        name.setMaxLength(512)
        page.setMaxLength(120)
        pin.addItems(anchors)
        for title,widget in [('Document name or URL',name),('Page or section',page),('Device / pin',pin),('Reference excerpt',text)]:
            form.addRow(title,widget)
        count=label('')
        count.setAccessibleName('Excerpt length')
        dialog.body.addWidget(count)
        attach=dialog.add_buttons('Attach Excerpt')
        def validate():
            size=len(text.toPlainText().strip())
            count.setText(f'{size:,} of 4,000 characters')
            attach.setEnabled(bool(name.text().strip() and page.text().strip() and 0<size<=4000))
        for field in (name,page,text):
            field.textChanged.connect(validate)
        validate()
        name.setFocus()
        if dialog.exec()==QDialog.Accepted:
            self.verify_scope(token)
            self.tools.ensure_thread()
            source,loc,excerpt=name.text().strip(),page.text().strip(),text.toPlainText().strip()
            self.tools.attach('document',dict(source=source,page=loc,pin=pin.currentText(),excerpt=excerpt,
                                              cell=cid,design=design_digest(project)))
            self.status('Excerpt attached to '+pin.currentText()+'.')

    def procedure_page(self):
        page=self.page('Procedures')
        outer=page
        self.procedure_stack=QStackedWidget()
        page.addWidget(self.procedure_stack,1)
        setup=QWidget()
        self.procedure_stack.addWidget(setup)
        page=QVBoxLayout(setup)
        page.setContentsMargins(0,0,0,0)
        self.recipes=QComboBox()
        page.addWidget(label('Saved procedure',self.recipes))
        page.addWidget(self.recipes)
        self.steps=QListWidget()
        self.steps.setAccessibleName('Procedure steps')
        page.addWidget(self.steps)
        self.empty_steps=label('Save a simulation setup or test plan in this project to build a procedure.')
        page.addWidget(self.empty_steps)
        form=QFormLayout();page.addLayout(form)
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.output,self.supply=QLineEdit('VREF'),QLineEdit('VDD')
        form.addRow('Output voltage net',self.output);form.addRow('Supply current source',self.supply)
        self.run_button,self.save_recipe_button,self.results_button=self.controls(page,[
            ('Review Runs…',self.run_recipe),('Save Procedure As…',self.save_recipe),('View Results',self.view_results)],'Review Runs…')
        results=QWidget()
        self.procedure_stack.addWidget(results)
        layout=QVBoxLayout(results)
        layout.setContentsMargins(0,0,0,0)
        self.controls(layout,[('Back to Setup',lambda:self.procedure_stack.setCurrentIndex(0))])
        self.exact_result=QCheckBox('Show exact results')
        layout.addWidget(self.exact_result)
        self.results=plain('Procedure measurements')
        layout.addWidget(self.results,1)
        self.progress=QProgressBar()
        self.progress.setAccessibleName('Simulation cases finished')
        outer.addWidget(self.progress)
        self.exact_result.toggled.connect(self.show_results)
        self.steps.itemChanged.connect(self.step_selection)
        self.recipes.currentIndexChanged.connect(self.load_recipe)
        self.reload_recipes()

    def reload_recipes(self):
        self.recipes.blockSignals(True);self.recipes.clear()
        self.recipes.addItem('Characterize voltage reference',None)
        for name in self.tools.store().procedures():
            self.recipes.addItem(name,name)
        self.recipes.blockSignals(False)
        self.load_recipe()

    def load_recipe(self,*_):
        project,cid=self.tools.scope()
        available=review.procedure_steps(project)
        name=self.recipes.currentData()
        recipe=self.tools.store().procedures().get(name)
        if recipe is None:
            from .analog_debug import contexts
            selected = {c['cell_id'] for c in contexts(project,cid)}
            def related(key,step):
                entries=step['entries'] if key.startswith('plan:') else [step]
                return any(selected.intersection(c['cell_id'] for c in contexts(project,e['cell'])) for e in entries)
            chosen=[k for k,(_,step) in available.items() if related(k,step)]
            recipe=dict(steps=chosen,output='VREF',supply='VDD')
        self.steps.clear()
        self.steps.blockSignals(True)
        for key,(label,_) in available.items():
            item=QListWidgetItem(label);item.setData(Qt.UserRole,key)
            item.setFlags(item.flags()|Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if key in recipe['steps'] else Qt.Unchecked);self.steps.addItem(item)
        for missing in set(recipe['steps'])-available.keys():
            item=QListWidgetItem('Unavailable · '+missing)
            item.setData(Qt.UserRole,missing);item.setCheckState(Qt.Checked);self.steps.addItem(item)
        self.output.setText(recipe['output']);self.supply.setText(recipe['supply'])
        self.steps.blockSignals(False)
        self.step_selection()

    def step_selection(self,*_):
        selected=self.recipe()['steps']
        available=review.procedure_steps(self.tools.scope()[0])
        enabled=bool(selected) and all(key in available for key in selected)
        self.run_button.setEnabled(enabled)
        self.save_recipe_button.setEnabled(enabled)
        self.empty_steps.setVisible(not available)
        self.steps.setVisible(bool(self.steps.count()))
        self.steps.setToolTip('Choose the setups and test plans to queue.')

    def recipe(self):
        rows=[self.steps.item(i) for i in range(self.steps.count())]
        return dict(steps=[i.data(Qt.UserRole) for i in rows if i.checkState()==Qt.Checked],
                    output=self.output.text().strip(),supply=self.supply.text().strip())

    def save_recipe(self):
        name,ok=QInputDialog.getText(self,'Save procedure','Procedure name')
        if ok:
            self.tools.store().save_procedure(name,self.recipe())
            self.reload_recipes()
            self.recipes.setCurrentIndex(self.recipes.findData(name.strip()))

    def run_recipe(self):
        token=self.scope_token()
        project,_=self.tools.scope()
        recipe=self.recipe()
        available=review.procedure_steps(project)
        if not recipe['steps'] or any(k not in available for k in recipe['steps']):
            raise ValueError('Select available setups and plans for this procedure.')
        lines=[]
        total=0
        for k in recipe['steps']:
            label,step=available[k]
            count=review.test_plans.case_count(step) if k.startswith('plan:') else 1
            total+=count
            lines.append(f"{label} · {count} {'case' if count==1 else 'cases'}")
        dialog=ReviewSheet(self,'Review Simulation Runs')
        heading=QLabel(f"Queue {total} simulation {'case' if total==1 else 'cases'}?")
        heading.setProperty('role','subtitle')
        dialog.body.addWidget(heading)
        _,cid=self.tools.scope()
        cell=next(c for c in project['cells'] if c['id']==cid)
        scope=QLabel(cell['name']+' · Revision '+str(project['revision']))
        scope.setTextFormat(Qt.PlainText)
        dialog.body.addWidget(scope)
        steps=plain('Cases to queue')
        steps.setPlainText('\n'.join(lines))
        dialog.body.addWidget(steps)
        dialog.add_buttons('Queue Runs')
        if dialog.exec()==QDialog.Accepted:
            self.verify_scope(token)
            self.tools.run_procedure(self.recipes.currentText(),recipe)
            self.view_results()
            self.status('Queued in Simulation Explorer.')

    def view_results(self):
        self.procedure_stack.setCurrentIndex(1)
        self.show_results()
        self.update_progress()

    def show_results(self,*_):
        value=self.panel.project_evidence.get('procedure results')
        self.exact_result.setEnabled(bool(value))
        if value:
            display(self.results,compact(value) if self.exact_result.isChecked() else procedure_text(value))
        else:
            display(self.results,'Results appear here when the queued cases finish.')

    def update_progress(self):
        key=self.panel.thread_key
        batches={k:v for k,(store,v) in self.tools.batches.items()
                 if v['thread']==key and store.project==self.studio.project['id']}
        self.results_button.setEnabled(bool(batches or self.panel.project_evidence.get('procedure results')))
        self.progress.setVisible(bool(batches))
        previous=getattr(self,'_progress_key',None)
        self._progress_key=key if batches else None
        result=self.panel.project_evidence.get('procedure results')
        if not batches and key and previous==key and result:
            self.status(result['name']+f" finished · {len(result['runs'])} saved runs.")
        if batches:
            total=sum(b['total'] for b in batches.values())
            finished=sum(r['job'].get('assistant_procedure',{}).get('batch') in batches and
                         r['state'] not in ('Queued','Running','Stopping') for r in self.studio.run_manager.rows)
            self.progress.setRange(0,total)
            self.progress.setValue(finished)
            self.progress.setFormat('%v of %m cases finished')
            self.progress.setAccessibleDescription(f'{finished} of {total} simulation cases finished')

    def delegate_page(self):
        page=self.page('Reviewers')
        form=QFormLayout()
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        page.addLayout(form)
        self.reviewers={}
        for role in ai_review_agents.ROLES:
            box=QComboBox()
            box.addItem('Off',None)
            for key,provider in ai_providers.PROVIDERS.items():
                if self.panel.profile(key)[1]:
                    box.addItem(provider.name,key)
            box.setCurrentIndex(max(0,box.findData(self.panel.provider)))
            form.addRow(role,box)
            self.reviewers[role]=box
        self.question=QLineEdit('Review this cell and identify the next check.')
        self.question.setCursorPosition(0)
        self.question.setMaxLength(4000)
        self.peer=QCheckBox('Include the last reviewer results')
        self.phone=QLineEdit()
        self.phone.setEchoMode(QLineEdit.Password)
        self.mode=QComboBox()
        self.mode.addItems(['After simulation','Hourly','Webhook'])
        form.addRow('Question',self.question)
        form.addRow(self.peer)
        form.addRow('Phone notification URL (optional)',self.phone)
        form.addRow('Routine trigger',self.mode)
        self.send_review,self.cancel_review,self.arm_review,self.stop_routine=self.controls(page,[
            ('Review Requests…',self.delegate),('Cancel Review',lambda:self.tools.agents.cancel(self.panel.thread_key)),
            ('Set Up Routine…',lambda:self.delegate(True)),('Stop Routine',self.disarm)],'Review Requests…')
        self.webhook_details=QCheckBox('Show local webhook credentials')
        page.addWidget(self.webhook_details)
        self.webhook_details.toggled.connect(self.reviewer_results)
        self.reviewer_text=plain('Reviewer results and routine status')
        page.addWidget(self.reviewer_text)
        for box in self.reviewers.values():
            box.currentIndexChanged.connect(self.reviewer_results)

    def reviewer_results(self,*_):
        key=self.panel.thread_key
        agents=self.tools.agents
        running=any(g['key']==key for g in agents.groups.values())
        routine=agents.routine
        owned=bool(routine and routine['owner'][1]==key)
        webhook=owned and agents.server is not None
        if not webhook:
            self.webhook_details.setChecked(False)
        self.webhook_details.setVisible(webhook)
        selected=any(box.currentData() for box in self.reviewers.values())
        self.send_review.setEnabled(selected)
        self.arm_review.setEnabled(selected)
        self.stop_routine.setEnabled(owned)
        self.cancel_review.setEnabled(running)
        self.stop_routine.setVisible(owned)
        self.cancel_review.setVisible(running)
        lines=[]
        if routine:
            lines.append('Routine active · '+routine['mode']+('' if owned else ' · Another investigation'))
        if webhook and self.webhook_details.isChecked():
            lines.append(f'POST http://127.0.0.1:{agents.server.server_port}/review\nAuthorization: Bearer '+agents.secret)
        events=self.tools.store().history(key) if key else []
        groups={}
        for kind,data in events:
            if kind=='delegation started':
                groups[data['group']]={r['role']:None for r in data['requests']}
            elif kind=='reviewer result' and data['group'] in groups:
                groups[data['group']][data['role']]=data
        for group,roles in reversed(groups.items()):
            for role,result in roles.items():
                if result:
                    lines.append(f"{role} · {result['model']} · {result['state']}\n{result['answer']}")
                else:
                    lines.append(role+(' · Reviewing…' if group in agents.groups else ' · Interrupted'))
        display(self.reviewer_text,'\n\n'.join(lines) or ('Choose Review Requests to inspect what each model will receive.' if selected
                else 'Choose a configured connection for at least one reviewer.'))

    def disarm(self):
        self.tools.agents.disarm()
        self.reviewer_results()
        self.status('Routine stopped.')

    def delegate(self,routine=False):
        token=self.scope_token()
        roles={role:w.currentData() for role,w in self.reviewers.items() if w.currentData()}
        if not roles:
            raise ValueError('Configure a provider and select at least one reviewer.')
        project,cid=self.tools.scope()
        report=review.cell_review(project,cid,self.studio.run_manager.rows)
        question=self.question.text().strip()
        reference=self.panel.project_evidence.get('document')
        if reference and reference['design']!=report['design']:
            raise ValueError('Attach the reference to this revision before delegating.')
        peer=self.panel.project_evidence.get('reviewers') if self.peer.isChecked() else None
        if peer:
            peer=[dict(role=r['role'],answer=r['answer'][:2000]) for r in peer['reviews']]
        agents=self.tools.agents
        requests=agents.requests(roles,report,question,reference,peer)
        address=self.phone.text().strip()
        ai_review_agents.validate_notification(address)
        dialog=ReviewSheet(self,'Set Up Review Routine' if routine else 'Review Outgoing Requests')
        title=QLabel(report['name']+' · Revision '+str(report['revision']))
        title.setTextFormat(Qt.PlainText)
        title.setProperty('role','subtitle')
        dialog.body.addWidget(title)
        summary=[f"{i['role']} · {ai_providers.PROVIDERS[i['provider']].name} · {i['model']}\n{i['base']}" for i in requests]
        if routine:
            summary.append('Trigger · '+self.mode.currentText()+' while Studio is open.')
            if agents.routine:
                previous=agents.routine['owner']
                summary.append('Replaces the active routine for '+previous[0].load(previous[1])['title']+'.')
        if reference:
            summary.append(f"Reference · {reference['source']}, {reference['page']} · {reference['pin']}")
        if peer:
            summary.append('Includes the last reviewer results.')
        if address:
            summary.append('Completion notification · '+address)
        recipients=plain('Recipients and review scope')
        recipients.setPlainText('\n\n'.join(summary))
        dialog.body.addWidget(recipients)
        details=QCheckBox('Show exact requests')
        dialog.body.addWidget(details)
        view=plain('Exact reviewer requests')
        view.setPlainText('\n\n'.join(i['role']+'\n'+i['prompt'] for i in requests))
        dialog.body.addWidget(view)
        view.hide()
        details.toggled.connect(view.setVisible)
        dialog.add_buttons('Start Routine' if routine else 'Send to Reviewers')
        dialog.resize(610,410)
        if dialog.exec()!=QDialog.Accepted:
            return
        self.verify_scope(token)
        self.tools.ensure_thread()
        self.tools.attach('cell review',report)
        if routine:
            agents.arm(requests,self.mode.currentText(),address,report,
                       dict(roles=roles,question=question,reference=reference,peer=peer))
            self.status('Routine active while Studio is open.')
        else:
            agents.launch(requests,address)
            self.status('Review in progress. You can continue working.')
