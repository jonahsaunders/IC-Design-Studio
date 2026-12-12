"""A project-scoped, actionable engineering review."""
from threading import Event

from PySide6.QtCore import Qt, QPointF, QObject, Slot
from PySide6.QtWidgets import QFileDialog, QLineEdit, QCheckBox, QHBoxLayout

from . import design_health as health, model
from .studio_ui import grid, label, draw
from .verification_center_ui import Task


class Health(QObject):
    def __init__(self, w, box):
        super().__init__(w)
        self.w, self.s = w, w.s
        self.task = self.local = self.report = None
        self.rows = []
        self.status = label()
        self.status.setAccessibleName('Outstanding design checks')
        box.addWidget(self.status)
        controls = QHBoxLayout()
        self.query = QLineEdit()
        self.query.setPlaceholderText('Find a cell, device, rule, plan or check')
        self.query.setAccessibleName('Filter design findings')
        self.pending = QCheckBox('Open items only')
        controls.addWidget(self.query, 1)
        controls.addWidget(self.pending)
        box.addLayout(controls)
        self.table = grid(['Area', 'State', 'Item', 'Next step or finding'], 'Design health and handoff checks')
        self.table.setMinimumHeight(170)
        self.table.cellActivated.connect(lambda *_: w.call(self.open))
        self.table.itemSelectionChanged.connect(self.describe)
        box.addWidget(self.table, 1)
        self.detail = label()
        box.addWidget(self.detail)
        self.query.textChanged.connect(self.filter)
        self.pending.toggled.connect(self.filter)
        w.buttons(box, [('Check active cell', self.scan), ('Stop checks', self.stop),
                        ('Open selected', self.open), ('Find in project…', lambda: w.engineering().find())])
        w.buttons(box, [('Explore amplifier…', self.explore), ('Verify changes…', w.verify),
                        ('Team review…', lambda: self.s.collaboration_dashboard(3))])
        w.buttons(box, [('Design library', lambda: w.select_page('Design library')),
                        ('Save health report…', self.export), ('Compare reviews', lambda: w.select_page('Review'))])
        box.addWidget(label(health.SCOPE))

    def reset(self):
        self.stop()
        self.local = self.report = None
        self.rows = []
        self.query.clear()
        self.table.setRowCount(0)
        self.detail.clear()

    def refresh(self):
        s = self.s
        result = self.w.evidence.get()
        self.report = None
        if not result:
            self.status.setText('Checking the saved input and result hashes…')
            self.filter()
            return
        self.report = health.assemble(s.project, s.cid, result[0], self.local, getattr(s, '_uart_review_summary', None),
                                      saved=bool(s.path and s.saved_hash == model.digest(s.project)),
                                      busy=s.run_manager.busy, draft=self.w.has_digital_draft())
        self.filter()

    def filter(self, *_):
        text = self.query.text().casefold().split()
        all_rows = self.report['rows'] if self.report else []
        self.rows = []
        for r in all_rows:
            if self.pending.isChecked() and r['state'] in ('Passed', 'Clear', 'Available'):
                continue
            haystack = ' '.join(r[k] for k in ('area','state','subject','detail')).casefold()
            if all(term in haystack for term in text):
                self.rows.append(r)
        draw(self.table, [(r['area'],r['state'],r['subject'],r['detail']) for r in self.rows[:300]])
        if self.report:
            problems = sum(r['state'] in ('Error','Blocked','Failed','Stale') for r in all_rows)
            self.status.setText(f"{problems} errors, blockers or stale checks · {min(300,len(self.rows))} of "
                                f"{len(self.rows)} matches shown · {len(all_rows)} total. Filter to narrow the list.")
        self.describe()

    def describe(self):
        i = self.table.currentRow()
        self.detail.setText(self.rows[i]['detail'] if 0 <= i < len(self.rows) else '')

    def scan(self):
        if self.task:
            raise ValueError('Wait for the current check.')
        if not self.s.flush_inspector():
            return
        project, cid = model.clone(self.s.project), self.s.cid
        self.cancelled = Event()
        self.task = Task(lambda: health.scan(project, cid, self.cancelled.is_set), self)
        self.task.finished.connect(self.finished)
        self.w.note.setText('Checking electrical connections, geometry and constraints…')
        self.task.start()

    def stop(self):
        if self.task:
            self.cancelled.set()
            self.w.note.setText('Stopping at the next check boundary…')

    @Slot()
    def finished(self):
        task, self.task = self.task, None
        task.deleteLater()
        if self.cancelled.is_set() or task.error:
            self.w.note.setText('Check cancelled.' if self.cancelled.is_set() else task.error)
            return
        if task.value['identity'] != health.stamp(self.s.project) or task.value['cid'] != self.s.cid:
            self.w.note.setText('The cell or design changed. Discarded the earlier checks.')
            return
        self.local = task.value
        if self.w.pages.currentItem().text() == 'Design health':
            self.w.call(self.refresh)

    def current(self):
        if (not self.report or self.report['design'] != model.design_digest(self.s.project)
                or self.report['waivers'] != model.digest(self.s.project.get('waivers', []))
                or self.report['cell'] != self.s.cid or self.w.last_update != self.w.update_key()):
            raise ValueError('Refresh this revision before using the selected result.')

    def open(self):
        i = self.table.currentRow()
        if i < 0:
            raise ValueError('Select a check first.')
        row = self.rows[i]
        if not self.s.flush_inspector():
            return
        self.current()
        action = row['action']
        if action in self.w.widgets:
            return self.w.select_page(action)
        if action == 'scan':
            return self.scan()
        if action == 'save':
            return self.s.save()
        if action == 'plan':
            self.w.select_page('Verification')
            for i, plan in enumerate(self.w.scopes):
                if plan['id'] == row['plan'] and plan['extracted'] == row['extracted']:
                    self.w.checks.selectRow(i)
                    return self.w.inspect_plan()
            raise ValueError('Select a current plan.')
        if action == 'plans':
            return self.w.open_plans()
        if action == 'source':
            from .tapeout_ui import export_source_dialog
            return export_source_dialog(self.s)
        if action == 'digital':
            self.w.hide()
            if self.w.has_digital_draft():
                window = self.s._digital_window
                window.show()
                window.raise_()
                window.editor.setFocus()
                return
            return self.s.digital_window()
        if action == 'uart':
            self.w.uart()
            return self.refresh()
        if action == 'limits':
            return self.s.open_editor_doc('CAPABILITIES.md')
        if action == 'extraction':
            dock = self.w.engineering()
            dock.plan.setCurrentIndex(dock.plan.findData(row['plan']))
            return dock.run(True)
        if action == 'generate':
            return self.w.engineering().generate()
        if action in ('issue','device','inspect'):
            self.locate(row)

    def locate(self, row):
        s = self.s
        cid, key = row['cell'], row.get('object')
        if not s.session.visit(cid, 2):
            return
        if model.design_digest(s.project) != self.report['design']:
            raise ValueError('The design changed during navigation. Check the cell again.')
        dock = self.w.engineering()
        if any(d['id'] == key for d in s.cell['devices']):
            dock.reveal(cid, 'Device', key)
        elif row.get('net'):
            dock.reveal(cid, 'Net', row['net'])
        else:
            dock.reveal(cid, 'Cell', None)
            shapes = s.cell['shapes'] + s.cell.get('layout_instances', [])
            if key and any(a['id'] == key for a in shapes):
                s.select([key], 'layout')
        if row.get('bbox'):
            x,y,r,t = row['bbox']
            s.layout.offset = QPointF(s.layout.rect().center()) - QPointF((x+r)/2, (y+t)/2)*s.layout.scale
            s.layout.update()
        s.statusBar().showMessage(row['detail'], 8000)

    def explore(self):
        from .amplifier_explore_ui import show
        dock = self.w.engineering()
        dock.tabs.setCurrentIndex(1)
        return show(dock)

    def export(self):
        self.current()
        if self.w.has_digital_draft():
            raise ValueError('Apply or discard the open RTL draft before exporting a report.')
        if self.task or self.s.run_manager.busy:
            raise ValueError('Wait for active work before exporting.')
        path, _ = QFileDialog.getSaveFileName(self.w, 'Save design health', 'design-health.html',
                                              'HTML (*.html);;JSON (*.json)')
        if path:
            self.current()
            health.save(path, self.report, self.s.path)
            self.w.note.setText('Saved all checks. Review design and instance names before sharing.')
