"""Bridge durable investigations to the live assistant, engine queue and project branches."""
import json
from pathlib import Path
from types import SimpleNamespace

from PySide6.QtCore import QObject, Signal

from . import ai_cell_review as review, ai_investigation
from .ai_workspace import Investigations
from .model import design_digest, uid


def prompt_evidence(records):
    visible = {}
    for name,value in records.items():
        if name=='cell review':
            rows = sorted(value['findings'],key=lambda f:str(f['status']).lower() in ('pass','passed'))
            value = {**value,'findings':rows[:32],'omitted':len(rows[32:])}
        elif name=='procedure results':
            runs = []
            for run in value['runs'][:16]:
                checks = run.get('measurements',[])
                runs.append({**run,'measurements':checks[:12],'omitted_measurements':len(checks[12:])})
            value = {**value,'runs':runs,'omitted':len(value['runs'][16:]),'temperature_drift':value['temperature_drift'][:16]}
        elif name=='reviewers':
            value = {**value,'reviews':[{**r,'answer':r['answer'][:2400]} for r in value['reviews']]}
        visible[name] = value
    return json.dumps(visible,ensure_ascii=False)


class ProjectTools(QObject):
    changed = Signal()

    def __init__(self,panel):
        super().__init__(panel)
        self.panel, self.studio = panel,panel.studio
        self.batches = {}
        self.window = None
        from .ai_review_agents import ReviewAgents
        self.agents = ReviewAgents(self)
        self.studio.run_manager.changed.connect(self.queue_changed)

    def store(self):
        return Investigations(Path(self.studio.jobs_dir).parent,self.studio.project['id'])

    def save(self,title=None,event=None):
        p = self.panel
        project = self.studio.project
        if p.action.currentData() not in ('circuit','failure','edit'):
            raise ValueError('Start a circuit, schematic edit or saved-run investigation.')
        ctx = p.pinned
        row = p.current_row()
        if row and row['job']['project']['id'] != project['id']:
            raise ValueError('The saved run belongs to another project.')
        if not ctx and not row:
            from .ai_review_ui import frozen_selection
            ctx = frozen_selection(self.studio)
            p.pinned = ctx
        state = dict(action=p.action.currentData(),run=row['id'] if row else None,
                     requirement=p.check['definition']['name'] if p.check else None,
                     probe=p.probe_ref,device=p.device_ref,followed=p.followed,
                     comparison=p.comparison,comparison_ids=[r['id'] for r in p.comparison_rows or []],
                     turns=p.turns,question=p.note.text(),extra=p.project_evidence,
                     snapshot=ctx.project if ctx else row['job']['project'],
                     cell=ctx.cid if ctx else row['job']['cell'],selection=ctx.selection if ctx else [],
                     net=ctx.net if ctx else '',engine=ctx.engine if ctx else row['job']['engine'])
        title = title or p.thread_title or getattr(p,'pending_question','') or (row['name'] if row else ctx.cell['name'])
        p.thread_key,p.thread_version = self.store().save(p.thread_key,p.thread_version,title,state,event)
        p.thread_title = title[:120]
        self.changed.emit()
        return p.thread_key

    def checkpoint(self,kind,data):
        if self.panel.action.currentData() in ('circuit','failure','edit'):
            self.save(event=(kind,data))

    def resume(self,key):
        p = self.panel
        record = self.store().load(key)
        state = record['state']
        rows = {r['id']:r for r in self.studio.run_manager.rows if r['job']['project']['id']==self.studio.project['id']}
        project = state['snapshot']
        cell = next(c for c in project['cells'] if c['id']==state['cell'])
        row = rows.get(state['run'])
        p.cancel()
        p.reset_context()
        p.row = row
        p.check = ai_investigation.saved_check(row,state['requirement']) if row and state['requirement'] else None
        p.probe_ref = tuple(state['probe']) if state['probe'] and row else None
        p.device_ref = state['device'] if row else None
        if not row:
            p.pinned = SimpleNamespace(project=project,cid=cell['id'],cell=cell,selection=state['selection'],net=state['net'],engine=state['engine'])
        action = 'circuit' if state['run'] and not row else state['action']
        p.action.blockSignals(True)
        p.action.setCurrentIndex(p.action.findData(action))
        p.action.blockSignals(False)
        p.turns = [tuple(t) for t in state['turns']]
        p.followed, p.comparison = state['followed'],state['comparison']
        p.comparison_rows = [rows[k] for k in state['comparison_ids']] if all(k in rows for k in state['comparison_ids']) else []
        p.thread_key,p.thread_version,p.thread_title = key,record['version'],record['title']
        p.project_evidence = state.get('extra',{})
        for kind,value in self.store().history(key):
            if kind in ('procedure results','delegation finished'):
                p.project_evidence['reviewers' if kind=='delegation finished' else kind]=value
        p.note.setText(state['question'])
        p.refresh()
        p.render_explanation()
        p.tabs.setCurrentIndex(1)
        p.status.setText('Reopened '+record['title']+(' · original run unavailable' if state['run'] and not row else ''))
        self.recover_batches(key)
        self.changed.emit()

    def scope(self):
        p = self.panel
        if p.row:
            job = p.row['job']
            return job['project'],job['cell']
        if p.pinned:
            return p.pinned.project,p.pinned.cid
        return self.studio.project,self.studio.cid

    def review(self):
        self.ensure_thread()
        project,cid = self.scope()
        data = review.cell_review(project,cid,self.studio.run_manager.rows)
        self.attach('cell review',data)
        return data

    def ensure_thread(self):
        if self.panel.thread_key is None:
            self.save()
        return self.panel.thread_key

    def attach(self,kind,data):
        self.panel.project_evidence[kind] = data
        self.checkpoint(kind,data)
        self.panel.update_preview()

    def fork(self):
        from .project_git import ProjectGit
        from .project_versions import same_design
        from .project_versions_ui import restore_blocker, working_design_ready
        s = self.studio
        if not s.path and not s.save():
            raise ValueError('Save the project to create its branch history.')
        if restore_blocker(s) or not working_design_ready(s):
            raise ValueError(restore_blocker(s) or 'Finish the pending edit before branching.')
        key = self.ensure_thread()
        project,_ = self.scope()
        git = ProjectGit(s.path,s.project['id'])
        git.initialize()
        base = git.active()
        if not base.head or not same_design(git.load(base.head),s.project):
            git.save(s.project,'Checkpoint before investigation branch')
            base = git.active()
        name = 'investigation/'+key
        existing = {b.name:b for b in git.entries() if not b.remote}
        branch = existing.get(name)
        if branch is None:
            branch = git.create(name,base.head)
            if not same_design(s.project,project):
                git.commit(project,branch,'Pinned investigation design')
                branch = next(b for b in git.entries() if b.name==name and not b.remote)
        self.store().set_branch(key,name)
        self.changed.emit()
        return branch

    def branches(self,create=False):
        from .project_branches_ui import BranchesDialog
        key = self.ensure_thread()
        name = self.fork().name if create else self.store().load(key)['branch']
        if not self.studio.path:
            raise ValueError('Save the current project first.')
        dialog = BranchesDialog(self.studio)
        if name:
            dialog.reload('refs/heads/'+name)
        if create and dialog.selected()!=dialog.active:
            dialog.switch()
        try:
            dialog.exec()
        finally:
            dialog.deleteLater()

    def run_procedure(self,name,recipe):
        key = self.ensure_thread()
        project,_ = self.scope()
        jobs,names = review.prepare_procedure(project,recipe,self.studio.prepare_simulation)
        batch = uid()
        info = dict(id=batch,name=name,thread=key,recipe=recipe,total=len(jobs),design=design_digest(project))
        for index,job in enumerate(jobs):
            job['assistant_procedure'] = dict(batch=batch,thread=key,index=index)
        store = self.store()
        store.record(key,'procedure started',info)
        self.batches[batch] = (store,info)
        try:
            self.studio.run_manager.enqueue_many(jobs,self.studio.jobs_dir,names)
        except (OSError, ValueError, RuntimeError) as exc:
            info['queue_error'] = str(exc)
            store.record(key,'procedure queue interrupted',info)
            self.queue_changed()
            raise
        self.queue_changed()
        return batch

    def recover_batches(self,key):
        log = self.store().history(key)
        finished = {v['id'] for k,v in log if k=='procedure results'}
        for kind,info in log:
            if kind in ('procedure started','procedure queue interrupted') and info['id'] not in finished:
                self.batches[info['id']] = (self.store(),{**info,'recovering':True})
        self.queue_changed()

    def queue_changed(self):
        for batch,(store,info) in list(self.batches.items()):
            if store.project != self.studio.project['id']:
                continue
            rows = [r for r in self.studio.run_manager.rows if r['job'].get('assistant_procedure',{}).get('batch')==batch]
            missing = info['total']-len(rows)
            if missing and not (info.get('queue_error') or info.get('recovering')):
                continue
            if any(r['state'] in ('Queued','Running','Stopping') for r in rows):
                continue
            recipe = info['recipe']
            result = review.reference_summary(rows,recipe['output'],recipe['supply'])
            result.update(id=batch,name=info['name'],design=info['design'])
            if missing:
                result.update(missing_cases=missing,reason=info.get('queue_error','Saved jobs unavailable on this computer.'))
            store.record(info['thread'],'procedure results',result)
            del self.batches[batch]
            p = self.panel
            if p.thread_key==info['thread']:
                p.project_evidence['procedure results']=result
                p.call_local(lambda:self.save())
                p.update_preview()
            self.changed.emit()

    def show(self):
        from .ai_project_ui import Workspace
        if self.window:
            self.window.raise_()
            self.window.activateWindow()
            return
        self.window = Workspace(self)
        self.window.finished.connect(self.closed)
        self.window.show()
        self.window.raise_()

    def closed(self,*_):
        self.window = None
