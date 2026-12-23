"""Follow one matrix point to its net and recheck it after a manual edit."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from . import margin_review
from .model import design_digest

TITLES = {'fixed': 'Fixed', 'improved': 'Improved', 'worse': 'Worse', 'broken': 'Now failing', 'unchanged': 'No change',
          'not comparable': 'Not comparable'}


class PointReview(QWidget):
    def __init__(self, workspace, baseline, definition, inspector):
        super().__init__()
        self.workspace, self.studio = workspace, workspace.studio
        self.baseline, self.definition, self.inspector = baseline, definition, inspector
        self.run = None
        self.comparison = self.compared = None
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        box.addLayout(row)
        self.nets = QComboBox()
        self.nets.setAccessibleName('Net measured by this requirement')
        self.nets.addItems(margin_review.requirement_nets(baseline['job'], definition))
        self.show_net = QPushButton('Show net in open design')
        self.recheck = QPushButton('Recheck with open design')
        self.overlay = QPushButton('Overlay both')
        self.overlay.setToolTip('Recheck solid, saved point dashed')
        row.addWidget(self.nets, 1)
        for button, action in ((self.show_net, self.open_net), (self.recheck, self.start), (self.overlay, self.compare_waves)):
            button.setAutoDefault(False)
            button.clicked.connect(lambda checked=False, action=action: workspace.call(action))
            row.addWidget(button)
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.PlainText)
        self.status.setAccessibleName('Recheck result')
        box.addWidget(self.status)
        for previous in reversed(self.studio.run_manager.rows):
            header = previous.get('summary')
            if header and header.get('recheck') != baseline['id']:
                continue
            if (previous.get('job') or {}).get('recheck', {}).get('baseline') == baseline['id']:
                self.run = previous
                break
        self.studio.run_manager.changed.connect(self.update_state)
        self.studio.session.updated.connect(self.update_state)
        self.update_state()

    def source(self):
        return self.baseline['job']['case'].get('base_design_hash')

    def open_net(self):
        name = self.nets.currentText()
        if not name:
            raise ValueError('This requirement does not measure a net voltage.')
        if self.studio.project['id'] != self.baseline['job']['project']['id']:
            raise ValueError('Open the project of this saved run first.')
        spot = margin_review.locate_net(self.baseline['job'], name)
        row = self.studio.go_to_net(spot['net'], spot['path'], spot['indices'], root=spot['root'], design=self.source())
        if row:
            self.studio.raise_()
            self.studio.activateWindow()

    def start(self):
        if self.run is not None and self.run['state'] in ('Queued', 'Running', 'Stopping'):
            raise ValueError('The recheck of this point is still running.')
        if not self.studio.flush_inspector():
            return
        job = margin_review.recheck(self.baseline, self.studio.project, self.studio.prepare_simulation)
        self.run = self.studio.run_manager.enqueue(job, self.studio.jobs_dir, self.baseline['name'] + ' · recheck')
        self.update_state()

    def compare_waves(self):
        if not self.comparison or self.comparison['state'] in ('waiting', 'not comparable'):
            raise ValueError('Finish a comparable recheck first.')
        before, after = self.baseline['result'], self.run['result']
        if self.definition.get('stage') in ('schematic', 'post-layout'):
            from .verification_navigation import waveform
            before, after = (waveform(r, self.definition['stage']) for r in (before, after))
        shared = [n for n in after.get('traces', {}) if n in before.get('traces', {})]
        names = [n for n in shared if n in self.inspector.plot.names] or shared[:2]
        if not names or before.get('x_label') != after.get('x_label'):
            raise ValueError('The two runs share no waveform on the same axis.')
        self.inspector.tabs.setCurrentIndex(0)
        self.inspector.plot.set_result(after, names, compare=before)
        self.inspector.note.setText('Recheck solid · saved point dashed · same condition')

    def update_state(self, *_):
        same = design_digest(self.studio.project) == self.source()
        usable = self.studio.project['id'] == self.baseline['job']['project']['id']
        self.show_net.setEnabled(bool(self.nets.count()) and usable and same)
        self.show_net.setToolTip('' if self.show_net.isEnabled() else 'This requirement measures no net voltage.' if not self.nets.count()
                                 else 'The design changed since this point was measured. The saved circuit stays available below.')
        waiting = self.run is not None and self.run['state'] in ('Queued', 'Running', 'Stopping')
        self.recheck.setEnabled(usable and not same and not waiting)
        self.recheck.setToolTip('Edit the design first. This point belongs to the current revision.' if same else
                                'Run this one test and condition on the open design. The full plan is separate.')
        self.overlay.setEnabled(False)
        if self.run is None:
            self.status.setText('' if same else 'The design changed since this point was measured. Recheck it to compare the margin.')
            return
        # Both rows are fixed once finished, so compare them only once.
        key = self.run['id'], self.run['state'], bool(self.run.get('result'))
        if key != self.compared:
            self.compared, self.comparison = key, margin_review.compare_point(self.baseline, self.run, self.definition)
        result = self.comparison
        if result['state'] == 'waiting':
            self.status.setText('Recheck ' + self.run['state'].lower() + '…')
            return
        edit = self.run['job']['recheck']
        parts = [f"Recheck of revision {edit['revision']} · {TITLES[result['state']]}"]
        if result['reasons']:
            parts += result['reasons']
        else:
            unit = self.definition.get('unit', '')
            parts.append(f"{result['before_status']} → {result['after_status']}" if result['delta'] is None else
                         f"margin {result['before']:+.5g} → {result['after']:+.5g} {unit} ({result['delta']:+.4g})".replace('  ', ' '))
            edits = [key for key, _, _ in result['design']]
            parts.append((f"{len(edits)} design change{'s' if len(edits) != 1 else ''}: " + ', '.join(edits[:4]) + ('…' if len(edits) > 4 else '')) if edits
                         else 'no electrical or layout change found')
            parts.append('one condition only, run the full plan before relying on it')
            self.overlay.setEnabled(True)
        if edit['source'] != design_digest(self.studio.project):
            parts.append('the design changed again after this recheck')
        self.status.setText(' · '.join(parts))
