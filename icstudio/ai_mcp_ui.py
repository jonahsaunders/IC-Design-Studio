"""Connect local MCP clients to one saved design in the Studio window."""
from concurrent.futures import Future, TimeoutError
import json
from pathlib import Path
import secrets

from PySide6.QtCore import QObject, Qt, Signal, Slot
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QFormLayout, QLabel,
                               QLineEdit, QPushButton, QSpinBox)

from . import ai_evidence, ai_investigation, ai_schematic_edits, test_plans
from .ai_instructions import FILENAME, read_instructions
from .ai_mcp import LocalServer
from .ai_review_ui import frozen_selection
from .model import design_digest, digest


def tool(name, description, **properties):
    return {'name': name, 'description': description, 'inputSchema': {
        'type': 'object', 'properties': properties, 'required': list(properties),
        'additionalProperties': False}}


DESIGN = {'type': 'string', 'description': 'Design ID returned by get_active_cell.'}
TOOLS = [
    tool('get_project_instructions', 'Read the current project AGENTS.md Markdown.'),
    tool('get_active_cell', 'Read project instructions, the active cell, permitted edits, and saved test plans.'),
    tool('trace_net', 'Trace an exact net name through the active cell hierarchy.',
         design=DESIGN, cell_id={'type': 'string'}, net={'type': 'string'}),
    tool('propose_schematic_edit', 'Open a native visual review with ERC. The designer decides whether to apply. '
         'Send ordered change objects from the edit scope returned by get_active_cell.',
         scope={'type': 'string'}, summary={'type': 'string'},
         changes={'type': 'array', 'items': {'type': 'object'}, 'minItems': 1, 'maxItems': 64}),
    tool('queue_test_plan', 'Queue a saved interactive test plan on the current design and return its run IDs.',
         design=DESIGN, plan_id={'type': 'string'}),
    tool('get_run_measurements', 'Read state, conditions and recorded measurements for a saved run.',
         run_id={'type': 'string'}),
]


class StudioBridge(QObject):
    request = Signal(object, str, object, object)

    def __init__(self, studio, show_assistant):
        super().__init__(studio)
        self.studio = studio
        self.show_assistant = show_assistant
        self.project = None
        self.server = None
        self.session = None
        self.token = ''
        self.request.connect(self.dispatch, Qt.QueuedConnection)

    def project_key(self):
        if self.studio.path:
            return self.studio.project['id'], Path(self.studio.path).resolve()

    def start(self, port):
        project = self.project_key()
        if project is None:
            raise ValueError('Save the project before starting the agent connection.')
        if self.server is not None:
            raise ValueError('Stop the current agent connection first.')
        token = secrets.token_urlsafe(32)
        session = object()
        self.server = LocalServer(port, token, TOOLS, lambda name, args: self.call(session, name, args))
        self.project, self.session, self.token = project, session, token
        self.server.start()

    def stop(self):
        if self.server is not None:
            server, self.server = self.server, None
            self.project, self.session, self.token = None, None, ''
            server.close()

    def sync_project(self):
        if self.server is not None and self.project != self.project_key():
            self.stop()

    def call(self, session, name, args):
        future = Future()
        self.request.emit(session, name, args, future)
        try:
            return future.result(timeout=30)
        except TimeoutError:
            if future.cancel():
                raise ValueError('Studio is busy. Retry when the editor is available.') from None
            raise ValueError('Studio did not return a result in time. Check the editor before retrying.') from None

    @Slot(object, str, object, object)
    def dispatch(self, session, name, args, future):
        if not future.set_running_or_notify_cancel():
            return
        try:
            if session is not self.session or self.project != self.project_key():
                raise ValueError('This agent connection does not match the active project.')
            result = getattr(self, name)(**args)
        except (ValueError, OSError, RuntimeError, TypeError, KeyError, ArithmeticError, RecursionError) as exc:
            future.set_exception(ValueError(str(exc)))
        else:
            future.set_result(result)

    def check_design(self, expected=None):
        if not self.studio.flush_inspector():
            raise ValueError('Finish or discard the current inspector edit first.')
        current = design_digest(self.studio.project)
        if expected is not None and current != expected:
            raise ValueError('The design changed. Read the active cell again.')
        return current

    def scope_key(self, design):
        studio = self.studio
        return digest([design, studio.cid, studio.current_mode, sorted(studio.selection), studio.net])

    def get_project_instructions(self):
        return dict(file=FILENAME, markdown=read_instructions(self.studio.path))

    def get_active_cell(self):
        design = self.check_design()
        studio = self.studio
        cell = studio.cell
        devices = cell['devices']
        recent_runs = [r for r in studio.run_manager.rows if r['job']['project']['id'] == studio.project['id']]
        result = dict(project=studio.project['name'], revision=studio.project['revision'], design=design,
                      cell=dict(id=cell['id'], name=cell['name'], ports=cell.get('ports', []),
                                devices=[{k: d[k] for k in ('id', 'name', 'kind', 'nets')} for d in devices[:200]],
                                omitted_devices=max(0, len(devices) - 200)),
                      selection=list(studio.selection), net=studio.net,
                      instructions=self.get_project_instructions(),
                      recent_runs=[{k: r[k] for k in ('id', 'name', 'state')} for r in recent_runs[-20:][::-1]],
                      test_plans=[dict(id=p['id'], name=p['name'], cases=test_plans.case_count(p))
                                  for p in studio.project.get('test_plans', [])])
        try:
            if studio.current_mode != 'schematic':
                raise ValueError('Switch to the editable schematic to propose changes.')
            ctx = frozen_selection(studio)
            result['edit_scope'] = ai_schematic_edits.selection(ctx)
            result['scope'] = self.scope_key(design)
            result['edit_format'] = ai_schematic_edits.CHANGE_FORMAT
        except ValueError as exc:
            result['edit_status'] = str(exc)
        return result

    def trace_net(self, design, cell_id, net):
        self.check_design(design)
        if cell_id != self.studio.cid:
            raise ValueError('The active cell changed. Read it again.')
        return ai_evidence.follow(self.studio.project, cell_id, 'net', net)

    def propose_schematic_edit(self, scope, summary, changes):
        design = self.check_design()
        if self.studio.current_mode != 'schematic' or self.scope_key(design) != scope:
            raise ValueError('The schematic or selection changed. Read the active cell again.')
        panel = getattr(self.studio, '_ai_assistant', None)
        if panel is not None and (panel.reply is not None or panel.change is not None):
            raise ValueError('Finish the current assistant request or schematic review first.')
        ctx = frozen_selection(self.studio)
        summary, proposal = ai_schematic_edits.propose(ctx, json.dumps(dict(summary=summary, changes=changes)))
        if proposal is None:
            raise ValueError('Provide at least one supported schematic change.')
        panel = self.show_assistant()
        panel.investigate(edit=True)
        panel.pinned = ctx
        panel.change = proposal
        panel.answer.setPlainText(summary)
        panel.tabs.setCurrentIndex(1)
        panel.open_change_review()
        panel.controls()
        return dict(status='pending_review', summary=summary,
                    changes=[dict(component=e.name, field=e.field, before=e.before, after=e.after)
                             for e in proposal.edits])

    def queue_test_plan(self, design, plan_id):
        self.check_design(design)
        studio = self.studio
        plan = next((p for p in studio.project.get('test_plans', []) if p['id'] == plan_id), None)
        if plan is None:
            raise ValueError('Choose a saved test plan from the active project.')
        jobs = test_plans.prepare(studio.project, plan, studio.prepare_simulation)
        names = [j['case']['test_name'] + ' · ' + str(j['case']['labels']) for j in jobs]
        rows = studio.run_manager.enqueue_many(jobs, studio.jobs_dir, names)
        return dict(runs=[dict(id=r['id'], state=r['state'], conditions=ai_investigation.conditions(r['job']))
                          for r in rows])

    def get_run_measurements(self, run_id):
        studio = self.studio
        row = next((r for r in studio.run_manager.rows
                    if r['id'] == run_id and r['job']['project']['id'] == studio.project['id']), None)
        if row is None:
            raise ValueError('That run is unavailable in the active project.')
        job = row['job']
        return dict(id=run_id, name=row['name'], state=row['state'], engine=ai_investigation.solver(job),
                    revision=job['project']['revision'], design=job.get('case', {}).get('base_design_hash')
                    or design_digest(job['project']), conditions=ai_investigation.conditions(job),
                    measurements=ai_investigation.checks(row))

    def show_connection(self):
        self.sync_project()
        dialog = QDialog(self.studio)
        dialog.setWindowTitle('Local Agent Connection')
        dialog.resize(520, 240)
        layout = QFormLayout(dialog)
        details = QLabel('A client with the token can read the current project, queue saved test plans, '
                         'and open schematic edit previews for your review.')
        details.setWordWrap(True)
        layout.addRow(details)
        port = QSpinBox()
        port.setRange(1024, 65535)
        port.setValue(self.server.server_port if self.server else 8765)
        layout.addRow('&Port', port)
        address, token = QLineEdit(), QLineEdit()
        address.setPlaceholderText('Start the connection to get an endpoint')
        token.setPlaceholderText('A new token is generated on start')
        for field in (address, token):
            field.setReadOnly(True)
        layout.addRow('&Endpoint', address)
        layout.addRow('&Bearer token', token)
        status = QLabel()
        status.setTextFormat(Qt.PlainText)
        status.setWordWrap(True)
        layout.addRow(status)
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        toggle = QPushButton()
        buttons.addButton(toggle, QDialogButtonBox.ActionRole)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)

        def refresh():
            running = self.server is not None
            address.setText(self.server.url if running else '')
            token.setText(self.token)
            toggle.setText('Stop' if running else 'Start')
            port.setEnabled(not running)
            status.setText('Listening on this computer.' if running else 'Connection stopped.')

        def change():
            try:
                if self.server is not None:
                    self.stop()
                else:
                    self.start(port.value())
                refresh()
            except (ValueError, OSError) as exc:
                status.setText(str(exc))

        refresh()
        toggle.clicked.connect(change)
        dialog.exec()
