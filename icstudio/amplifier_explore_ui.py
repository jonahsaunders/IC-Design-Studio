"""Measured amplifier trade-offs in the existing engineering dock."""
import json
from pathlib import Path
from threading import Event

from PySide6.QtCore import Slot
from PySide6.QtWidgets import (QComboBox, QDialog, QFileDialog, QFormLayout, QHBoxLayout, QLineEdit,
                               QPushButton, QVBoxLayout)
from . import amplifier_explore as explore, engineering_design as design
from .model import atomic_write, clone, design_digest, digest
from .studio_ui import grid, draw, label
from .verification_center_ui import Task


class Explorer(QDialog):
    def __init__(self, dock):
        super().__init__(dock.s)
        self.dock, self.s = dock, dock.s
        self.setWindowTitle('Amplifier design space')
        self.resize(960, 680)
        self.worker = self.run = None
        box = QVBoxLayout(self)
        box.addWidget(label('Explore the two-stage SKY130 amplifier. Each point runs operating point, AC, noise '
                            'and startup at nominal process, 1.8 V and 27 °C. IREF sets the external DC source '
                            'in all four fixtures. Enter comma-separated values.'))
        form = QFormLayout()
        self.lengths = QLineEdit('1u, 1.1u')
        self.currents = QLineEdit('4u, 5u, 6u')
        self.goal = QComboBox()
        self.goal.addItems(['Lowest power', 'Highest unity frequency'])
        form.addRow('M1 / M2 length (m)', self.lengths)
        form.addRow('IREF (A)', self.currents)
        form.addRow('Prefer among points passing every limit', self.goal)
        box.addLayout(form)
        self.note = label('Up to 12 variants plus the current design. The original stays open and unchanged.')
        self.note.setAccessibleName('Screen progress and recommendation')
        box.addWidget(self.note)
        def actions(*pairs):
            line = QHBoxLayout()
            box.addLayout(line)
            for title, fn in pairs:
                button = QPushButton(title)
                button.setAutoDefault(False)
                button.clicked.connect(lambda checked=False, f=fn: self.call(f))
                line.addWidget(button)
        actions(('Run nominal screen', self.start), ('Stop this screen', self.stop),
                ('Select suggested point', self.suggest))
        self.points = grid(['Point', 'Length (m)', 'IREF (A)', 'Power (µW)', 'Unity (MHz)', 'Review'], 'Nominal trial points')
        self.points.setMinimumHeight(150)
        self.details = grid(['Measurement', 'Value', 'Change', 'Unit', 'Limit'], 'Selected point versus baseline')
        self.details.setMinimumHeight(130)
        box.addWidget(self.points, 3)
        box.addWidget(self.details, 2)
        actions(('Review in M1 / M2', self.review), ('Save measurements…', self.export), ('Close', self.hide))
        self.goal.currentIndexChanged.connect(lambda *_: self.call(self.describe) if self.done() else None)
        self.points.itemSelectionChanged.connect(self.detail)
        self.s.session.updated.connect(lambda: self.call(self.update_run) if self.run else None)

    def call(self, fn):
        try:
            fn()
        except Exception as exc:
            self.note.setText(str(exc) or type(exc).__name__)

    def done(self):
        return bool(self.run and self.run.get('data'))

    def validate_source(self):
        r = self.run
        if (not r or r['source'] != design_digest(self.s.project) or r['locked'] != set(self.s.layout.locked_layers)
                or r['plan'] != self.dock.selected_plan() or r['waivers'] != digest(self.s.project.get('waivers', []))):
            raise ValueError('Design, plan, waivers or locks changed. Start a new screen.')

    def start(self):
        if self.worker or self.s.run_manager.busy or self.dock.busy:
            raise ValueError('Wait for active work to finish, or stop the current screen.')
        if not self.s.idle_edit() or not self.s.flush_inspector():
            return
        self.dock.refresh()
        project = clone(self.s.project)
        plan = clone(self.dock.selected_plan())
        cid = design.dut(project, self.s.cid)['id']
        points = explore.coordinates(project, cid, self.lengths.text(), self.currents.text())
        locks = set(self.s.layout.locked_layers)
        self.run = dict(source=design_digest(project),
                        waivers=digest(project.get('waivers', [])), cid=cid, locked=locks, plan=plan)
        self.points.setRowCount(0)
        self.details.setRowCount(0)
        self.cancelled = Event()
        self.note.setText(f'Preparing {4*len(points)} runs. Checking attached routes and locked layers…')
        self.worker = Task(lambda: explore.variants(project, cid, points, locks, self.cancelled.is_set), self)
        self.worker.finished.connect(self.queue)
        self.worker.start()

    @Slot()
    def queue(self):
        worker, self.worker = self.worker, None
        worker.deleteLater()
        if self.cancelled.is_set():
            self.note.setText('Cancelled before queueing.')
            return
        if worker.error:
            self.note.setText(worker.error)
            return
        def submit():
            self.validate_source()
            if self.s.run_manager.busy:
                raise ValueError('The queue changed. Start the screen again.')
            r = self.run
            r['trials'] = worker.value
            jobs, names = explore.jobs(worker.value, r['cid'], r['plan'], self.s.prepare_simulation)
            self.validate_source()
            r['rows'] = self.s.run_manager.enqueue_many(jobs, self.s.jobs_dir, names)
            self.update_run()
        self.call(submit)

    def stop(self):
        if self.worker:
            self.cancelled.set()
        elif self.run and 'rows' in self.run and not self.run.get('finished'):
            self.s.run_manager.cancel(self.run['rows'])

    def update_run(self):
        r = self.run
        if r.get('finished') and r.get('data'):
            self.validate_source()
        if r.get('finished') or 'rows' not in r:
            return
        rows = r['rows']
        active = sum(x['state'] in ('Queued', 'Running', 'Stopping') for x in rows)
        if active:
            self.note.setText(f'{len(rows)-active} of {len(rows)} nominal runs finished. You can keep editing.')
            return
        r['finished'] = True
        self.validate_source()
        r['data'] = explore.evaluate(r['trials'], rows)
        def show(row):
            if row.get('error'):
                return '—', '—', row['error']
            state = ', '.join(row['failures']) or ('Pareto' if row['pareto'] else 'Meets limits')
            return f"{row['power']*1e6:.5g}", f"{row['frequency']*1e-6:.5g}", state
        draw(self.points, [('Baseline' if not x['index'] else x['index'], x['length'], x['bias'], *show(x))
                           for x in r['data']])
        self.suggest()

    def describe(self):
        self.validate_source()
        index, message = explore.recommendation(self.run['data'], self.goal.currentText())
        self.note.setText(message)
        return index

    def suggest(self):
        if not self.done():
            raise ValueError('Finish a screen first.')
        self.points.selectRow(self.describe() or 0)
        self.detail()

    def detail(self):
        index = self.points.currentRow()
        if index >= 0 and self.done():
            row = self.run['data'][index]
            draw(self.details, [(m['name'], f"{m['value']:.6g}", f"{m['delta']:+.4g}", m['unit'], m['state'])
                                for m in row.get('metrics', [])])

    def reviewed(self):
        if not self.done():
            raise ValueError('Finish a screen first.')
        self.validate_source()
        r = self.run
        if explore.evaluate(r['trials'], r['rows']) != r['data']:
            raise ValueError('The measurements changed. Run the screen again.')
        return r

    def review(self):
        r = self.reviewed()
        i = self.points.currentRow()
        if i <= 0 or r['data'][i].get('error'):
            raise ValueError('Select a completed alternative to compare with the baseline.')
        t = r['trials'][i]
        d = self.dock
        if d.busy or self.s.run_manager.busy:
            raise ValueError('Wait for the current checks to finish.')
        d.length.setText(t['length'])
        d.trial = dict(source=r['source'], plan=r['plan'], locked=r['locked'], cid=r['cid'],
                       length=t['length'], bias=t['bias'], candidate=t['project'], signature=t['signature'],
                       rows=r['rows'][:4] + r['rows'][4*i:4*i+4])
        d.finish()
        d.tabs.setCurrentIndex(1)
        d.show()
        d.raise_()
        self.hide()

    def export(self):
        r = self.reviewed()
        path, _ = QFileDialog.getSaveFileName(self, 'Save nominal comparisons', 'amplifier-screen.json', 'JSON (*.json)')
        if not path:
            return
        dest = Path(path)
        if dest.suffix.lower() != '.json' or (self.s.path and dest.resolve() == Path(self.s.path).resolve()):
            raise ValueError('Choose a separate JSON file.')
        self.validate_source()
        packet = dict(schema=1, scope='Nominal schematic only', design=r['source'], plan=digest(r['plan']),
                      objective=self.goal.currentText(), points=r['data'])
        atomic_write(dest, json.dumps(dict(screen=packet, sha256=digest(packet)), indent=2, allow_nan=False))
        self.note.setText('Saved the measured points, limits, run identifiers and result hashes.')


def show(dock):
    if not hasattr(dock, 'explorer'):
        dock.explorer = Explorer(dock)
    dialog = dock.explorer
    dialog.show()
    dialog.raise_()
    dialog.activateWindow()
    return dialog
