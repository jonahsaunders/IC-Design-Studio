"""Project-level conversations, design review, procedures and reviewer controls."""
import json

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox,QComboBox,QDialog,QFormLayout,QHBoxLayout,QInputDialog,QLabel,
    QLineEdit,QListWidget,QListWidgetItem,QMessageBox,QPlainTextEdit,QPushButton,QTabWidget,QVBoxLayout,QWidget)

from . import ai_cell_review as review, ai_providers, ai_review_agents
from .model import design_digest
from .project_versions import compare


def plain(title):
    field = QPlainTextEdit()
    field.setAccessibleName(title)
    field.setReadOnly(True)
    return field


def compact(value):
    return json.dumps(value,indent=2,ensure_ascii=False)


class Workspace(QDialog):
    def __init__(self,tools):
        super().__init__(tools.panel)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.tools,self.panel,self.studio = tools,tools.panel,tools.studio
        self.setWindowTitle('Project investigations')
        self.resize(825,620)
        root = QVBoxLayout(self)
        self.active = QLabel()
        self.active.setTextFormat(Qt.PlainText)
        root.addWidget(self.active)
        self.tabs = QTabWidget()
        root.addWidget(self.tabs)
        self.message = QLabel()
        self.message.setTextFormat(Qt.PlainText)
        self.message.setWordWrap(True)
        root.addWidget(self.message)
        self.thread_page()
        self.review_page()
        self.procedure_page()
        self.delegate_page()
        tools.changed.connect(self.reload)
        self.reload()

    def page(self,name):
        w=QWidget()
        self.tabs.addTab(w,name)
        return QVBoxLayout(w)

    def controls(self,layout,items):
        row=QHBoxLayout()
        layout.addLayout(row)
        for title,fn in items:
            b=QPushButton(title)
            b.setAutoDefault(False)
            b.clicked.connect(lambda checked=False,fn=fn:self.call(fn))
            row.addWidget(b)
        row.addStretch()

    def call(self,fn):
        try:
            self.message.clear()
            fn()
        except (ValueError,OSError,RuntimeError,KeyError) as exc:
            self.message.setText(str(exc))

    def thread_page(self):
        page=self.page('Investigations')
        self.threads=QComboBox()
        self.threads.setAccessibleName('Saved project investigations')
        page.addWidget(self.threads)
        self.controls(page,[('Save / name…',self.save),('Resume',self.resume),('Compare with active',self.compare_threads)])
        self.controls(page,[('Create design branch',lambda:self.tools.branches(True)),
                            ('Branches and merge…',self.tools.branches)])
        self.history=plain('Investigation history')
        page.addWidget(self.history,1)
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
        self.active.setText('Active investigation · '+(self.panel.thread_title or 'New investigation'))
        self.show_history()
        self.show_findings()

    def show_history(self,*_):
        key=self.threads.currentData()
        rows=self.tools.store().history(key) if key else []
        text=[]
        for kind,entry in rows:
            if kind=='turn':
                text.append(entry['question']+'\n'+entry['answer'])
            elif kind=='delegation started':
                text.append('Delegated · '+', '.join(i['role'] for i in entry['requests']))
            elif kind=='routine armed':
                text.append('Routine · '+entry['mode'])
            else:
                text.append(kind+'\n'+compact(entry))
        self.history.setPlainText('\n\n'.join(text))

    def save(self):
        title,ok=QInputDialog.getText(self,'Save investigation','Name',text=self.panel.thread_title)
        if ok:
            key=self.tools.save(title)
            self.threads.setCurrentIndex(self.threads.findData(key))

    def resume(self):
        key=self.threads.currentData()
        if key:
            self.tools.resume(key)
            self.message.setText('Continue in the assistant’s Question field.')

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
                    readings.append(compact(data))
        self.history.setPlainText('\n'.join(differences or ['Matching design contents'])+'\n\n'+'\n'.join(readings))

    def review_page(self):
        page=self.page('Cell review')
        self.controls(page,[('Review this cell',self.tools.review),('Open finding',self.open_finding),
                            ('Attach document excerpt…',self.document)])
        self.findings=QListWidget()
        self.findings.setAccessibleName('Revision-bound design findings')
        page.addWidget(self.findings)
        self.detail=plain('Finding evidence')
        page.addWidget(self.detail)
        self.findings.currentItemChanged.connect(lambda item,_:self.detail.setPlainText(compact(item.data(Qt.UserRole)) if item else ''))
        self.findings.itemActivated.connect(lambda *_:self.call(self.open_finding))

    def show_findings(self):
        report=self.panel.project_evidence.get('cell review',{})
        self.findings.clear()
        judged=[r['finding'] for r in self.panel.project_evidence.get('reviewers',{}).get('reviews',[])
                if r.get('finding',{}).get('design')==report.get('design') and 'finding' in r]
        for f in [*report.get('findings',[]),*judged]:
            item=QListWidgetItem(f['status']+' · '+f['source']+' · '+f['title'])
            item.setData(Qt.UserRole,f)
            self.findings.addItem(item)
        if self.findings.count():
            self.findings.setCurrentRow(0)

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
        self.tools.ensure_thread()
        project,cid=self.tools.scope()
        cell=next(c for c in project['cells'] if c['id']==cid)
        anchors=[d['name']+'/'+p for d in cell['devices'] for p in d['nets']]
        if not anchors:
            raise ValueError('Choose a cell containing a device pin.')
        dialog=QDialog(self)
        dialog.setWindowTitle('Attach reference evidence')
        form=QFormLayout(dialog)
        name,page,pin,text=QLineEdit(),QLineEdit(),QComboBox(),QPlainTextEdit()
        pin.addItems(anchors)
        for title,widget in [('Document name or URL',name),('Page or section',page),('Device / pin',pin),('Reference excerpt',text)]:
            form.addRow(title,widget)
        b=QPushButton('Attach');b.clicked.connect(dialog.accept);form.addRow(b)
        if dialog.exec()==QDialog.Accepted:
            source,loc,excerpt=name.text().strip(),page.text().strip(),text.toPlainText().strip()
            if not source or not loc or not excerpt or len(excerpt)>4000:
                raise ValueError('Supply a document, page or section, and up to 4,000 characters of reference text.')
            self.tools.attach('document',dict(source=source[:512],page=loc[:120],pin=pin.currentText(),excerpt=excerpt,
                                              cell=cid,design=design_digest(project)))

    def procedure_page(self):
        page=self.page('Procedures')
        self.recipes=QComboBox()
        page.addWidget(self.recipes)
        self.steps=QListWidget()
        self.steps.setAccessibleName('Procedure steps')
        page.addWidget(self.steps)
        form=QFormLayout();page.addLayout(form)
        self.output,self.supply=QLineEdit('VREF'),QLineEdit('VDD')
        form.addRow('Output voltage net',self.output);form.addRow('Supply current source',self.supply)
        self.controls(page,[('Save procedure as…',self.save_recipe),('Preview and run…',self.run_recipe),('Show results',self.show_results)])
        self.results=plain('Procedure measurements')
        page.addWidget(self.results)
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
        for key,(label,_) in available.items():
            item=QListWidgetItem(label);item.setData(Qt.UserRole,key)
            item.setFlags(item.flags()|Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if key in recipe['steps'] else Qt.Unchecked);self.steps.addItem(item)
        for missing in set(recipe['steps'])-available.keys():
            item=QListWidgetItem('Unavailable · '+missing)
            item.setData(Qt.UserRole,missing);item.setCheckState(Qt.Checked);self.steps.addItem(item)
        self.output.setText(recipe['output']);self.supply.setText(recipe['supply'])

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
        project,_=self.tools.scope()
        recipe=self.recipe()
        available=review.procedure_steps(project)
        if not recipe['steps'] or any(k not in available for k in recipe['steps']):
            raise ValueError('Select available setups and plans for this procedure.')
        lines=[]
        for k in recipe['steps']:
            label,step=available[k]
            count=review.test_plans.case_count(step) if k.startswith('plan:') else 1
            lines.append(f'{label} · {count} case(s)')
        if QMessageBox.question(self,'Queue procedure','\n'.join(lines)+'\n\nRun these tests on the pinned revision?')==QMessageBox.Yes:
            self.tools.run_procedure(self.recipes.currentText(),recipe)
            self.message.setText('Queued in Simulation Explorer. Results also appear in the investigation.')

    def show_results(self):
        value=self.panel.project_evidence.get('procedure results')
        self.results.setPlainText(compact(value) if value else 'No completed procedure in this investigation.')

    def delegate_page(self):
        page=self.page('Background reviewers')
        form=QFormLayout();page.addLayout(form)
        self.reviewers={}
        for role in ai_review_agents.ROLES:
            box=QComboBox();box.addItem('Off',None)
            for key,provider in ai_providers.PROVIDERS.items():
                if self.panel.profile(key)[1]:
                    box.addItem(provider.name,key)
            box.setCurrentIndex(max(0,box.findData(self.panel.provider)))
            form.addRow(role,box);self.reviewers[role]=box
        self.question=QLineEdit('Review this cell and identify the next check.')
        self.peer=QCheckBox('Include the last reviewer results')
        self.phone=QLineEdit();self.phone.setEchoMode(QLineEdit.Password)
        self.mode=QComboBox();self.mode.addItems(['After simulation','Hourly','Webhook'])
        for title,field in [('Question',self.question),('',self.peer),('Phone notification URL (optional)',self.phone),('Routine trigger',self.mode)]:
            form.addRow(title,field)
        self.controls(page,[('Delegate…',self.delegate),('Cancel reviewers',lambda:self.tools.agents.cancel(self.panel.thread_key)),
                            ('Arm routine…',lambda:self.delegate(True)),('Disarm',self.disarm)])
        self.reviewer_text=plain('Reviewer results and routine status')
        page.addWidget(self.reviewer_text)
        self.controls(page,[('Show reviewer results',self.reviewer_results)])

    def reviewer_results(self):
        key=self.panel.thread_key
        events=self.tools.store().history(key) if key else []
        groups={v['group']:{} for k,v in events if k=='delegation started'}
        for kind,value in events:
            if kind=='reviewer result' and value['group'] in groups:
                groups[value['group']][value['role']]=value
        agents=self.tools.agents
        lines=[group+'\n'+(compact(results) if results else 'Awaiting results.' if group in agents.groups else 'Interrupted. Delegate again to retry.')
               for group,results in groups.items()]
        if agents.routine:
            lines.append('Routine · '+agents.routine['mode'])
        if agents.server:
            lines.append(f'POST http://127.0.0.1:{agents.server.server_port}/review\nAuthorization: Bearer '+agents.secret)
        self.reviewer_text.setPlainText('\n\n'.join(lines))

    def disarm(self):
        self.tools.agents.disarm()
        self.reviewer_text.clear()
        self.message.setText('Routine disarmed.')

    def delegate(self,routine=False):
        report=self.tools.review()
        roles={role:w.currentData() for role,w in self.reviewers.items() if w.currentData()}
        if not roles:
            raise ValueError('Configure a provider and select at least one reviewer.')
        question=self.question.text().strip()[:4000]
        reference=self.panel.project_evidence.get('document')
        if reference and reference['design']!=report['design']:
            raise ValueError('Attach the reference to this revision before delegating.')
        peer=self.panel.project_evidence.get('reviewers') if self.peer.isChecked() else None
        if peer:
            peer=[dict(role=r['role'],answer=r['answer'][:2000]) for r in peer['reviews']]
        agents=self.tools.agents
        requests=agents.requests(roles,report,question,reference,peer)
        dialog=QDialog(self);dialog.setWindowTitle('Review outgoing requests')
        layout=QVBoxLayout(dialog);view=plain('Exact reviewer requests');layout.addWidget(view)
        destinations = [i['role']+' · '+i['model']+' · '+i['base']+'\n'+i['prompt'] for i in requests]
        if self.phone.text().strip():
            destinations.append('Completion status only → '+self.phone.text().strip())
        view.setPlainText('\n\n'.join(destinations))
        b=QPushButton('Arm routine' if routine else 'Send to reviewers');b.clicked.connect(dialog.accept);layout.addWidget(b)
        dialog.resize(700,480)
        if dialog.exec()!=QDialog.Accepted:
            return
        if routine:
            agents.arm(requests,self.mode.currentText(),self.phone.text().strip(),report,
                       dict(roles=roles,question=question,reference=reference,peer=peer))
            if agents.server:
                self.reviewer_text.setPlainText(f'POST http://127.0.0.1:{agents.server.server_port}/review\nAuthorization: Bearer '+agents.secret)
            self.message.setText('Routine armed while Studio is open.')
        else:
            agents.launch(requests,self.phone.text().strip())
            self.message.setText('Reviewers are working in the background.')
