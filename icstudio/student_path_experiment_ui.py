"""Editor and measurement readout for the analytical Student Hub exercises."""
import html
import math
from pathlib import Path

from PySide6.QtCore import QPointF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QFileDialog, QFormLayout,
                               QLabel, QLineEdit, QTextBrowser, QVBoxLayout, QWidget)

from . import student_path_experiments as experiments
from .student_system_models import CONTEXT as SYSTEM_CONTEXT
from .student_workshop_models import CONTEXT as WORKSHOP_CONTEXT


CONTEXT = {
    'bridge': 'Balanced bridge with 1 kΩ fixed legs, an ideal gain stage, a one-pole DC servo and a 12-bit ADC.',
    'rail': 'Charge and current budget for a 47 µF, 1.8 V rail. The regulator is represented by its programmed ramp and current clamp.',
    'adc': 'An 80-sample two-tone record, a one-pole analog filter and a repeatable 256-sample noise record.',
    'io': 'A bounded voltage-domain and cycle-level model. Clamp current and logic thresholds are illustrative values.',
    'kelvin': 'Fixed teaching coupon with 600 × 3 µm force, 200 × 2 µm sense and 90 × 4 µm shared-return routes. Sheet resistance is 0.04 Ω per square.',
    'rf': 'A linear lumped match between 50 Ω and 25 Ω. Both measurement fixture sections are matched in this exercise.',
    **SYSTEM_CONTEXT,
    **WORKSHOP_CONTEXT,
}


class SmithChart(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(160)
        self.setAccessibleName('Smith chart with the 25 ohm load plotted at reflection minus one third')

    def sizeHint(self):
        return QSize(320, 230)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        center = QPointF(self.width()/2, self.height()/2)
        radius = min(self.width(), self.height())/2-12
        grid = self.palette().mid().color()
        painter.setPen(QPen(grid, 1))
        painter.drawEllipse(center, radius, radius)
        painter.drawLine(QPointF(center.x()-radius, center.y()), QPointF(center.x()+radius, center.y()))

        def draw_impedance(impedances):
            line = QPainterPath()
            for index, z in enumerate(impedances):
                gamma = (z-1)/(z+1)
                point = QPointF(center.x()+gamma.real*radius, center.y()-gamma.imag*radius)
                line.lineTo(point) if index else line.moveTo(point)
            painter.drawPath(line)

        reactances = [math.tan(math.pi*i/240) for i in range(-119,120)]
        for resistance in (.25, .5, 1, 2, 4):
            draw_impedance(complex(resistance, x) for x in reactances)
        resistances = [math.tan(math.pi*i/240) for i in range(120)]
        for reactance in (-2, -1, -.5, .5, 1, 2):
            draw_impedance(complex(r, reactance) for r in resistances)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor('#3984d6'))
        painter.drawEllipse(QPointF(center.x()-radius/3, center.y()), 5, 5)


class ExperimentDialog(QDialog):
    def __init__(self, guide, key, *, opening=None, read_only=False):
        super().__init__(guide)
        self.guide, self.key = guide, key
        project = guide.studio.project
        self.identity = (project['id'], project['revision'], guide.lesson['id'], guide.active_step['id'])
        self.setWindowTitle(guide.lesson['title'])
        self.setModal(False)
        self.resize(610, 480)
        layout = QVBoxLayout(self)
        scope = QLabel(CONTEXT[key.split('-',1)[0]])
        scope.setWordWrap(True)
        layout.addWidget(scope)
        if key == 'rf-reflection':
            layout.addWidget(SmithChart(self))
        form = QFormLayout()
        layout.addLayout(form)
        self.edits = {}
        for name, label, *_ in experiments.fields(key):
            value = project['student_path_study']['settings'][name]
            self.edits[name] = QLineEdit(f'{value:g}')
            self.edits[name].setAccessibleName(label)
            self.edits[name].setReadOnly(read_only)
            form.addRow(label, self.edits[name])
        self.results = QTextBrowser()
        self.results.setAccessibleName('Calculated measurements and targets')
        layout.addWidget(self.results, 1)
        self.status = QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        controls = QDialogButtonBox(QDialogButtonBox.Close)
        if not read_only:
            controls.addButton('Apply and measure', QDialogButtonBox.ApplyRole).clicked.connect(self.apply)
        controls.rejected.connect(self.reject)
        if key.startswith('handoff-'):
            controls.addButton('Export teaching ZIP…', QDialogButtonBox.ActionRole).clicked.connect(self.export_handoff)
            controls.addButton('Inspect ZIP…', QDialogButtonBox.ActionRole).clicked.connect(self.inspect_handoff)
        layout.addWidget(controls)
        self.opening = (opening if opening is not None else
                        {row['name']: row['value'] for row in experiments.measure(project, key)})
        self.show_readings(project)

    def show_readings(self, project):
        lines = ['<table><thead><tr><th>Measurement</th><th>On open</th><th>Current</th>'
                 '<th>Target</th><th>Status</th></tr></thead>']
        for row in experiments.measure(project, self.key):
            low, high = row['low'], row['high']
            target = ' · '.join(filter(None, [f'≥ {low:g}' if low is not None else '',
                                               f'≤ {high:g}' if high is not None else '']))
            before = self.opening.get(row['name'])
            opening = '—' if before is None else f"{before:.4g} {row['units']}".strip()
            values = (row['name'], opening, f"{row['value']:.4g} {row['units']}".strip(), target or '—',
                      ('Pass' if row['passed'] else 'Revise') if target else '—')
            lines.append('<tr>'+''.join(f'<td>{html.escape(value)}</td>' for value in values)+'</tr>')
        rendered = ''.join(lines)+'</table>'
        if self.key.startswith('clocks-'):
            from .student_workshop_models import timing_paths
            from .student_workshop_package import clocks_sdc
            settings = project['student_path_study']['settings']
            endpoints = ''.join(
                f'<tr><td>{html.escape(name)}</td><td>{html.escape(state)}</td></tr>'
                for name, state in timing_paths(settings)
            )
            rendered += ('<h3>Fixture path coverage</h3><table><tr><th>Path</th><th>Status</th></tr>'
                         +endpoints+'</table><h3>Constraint source</h3><pre>'
                         +html.escape(clocks_sdc(settings))+'</pre>')
        self.results.setHtml(rendered)

    def export_handoff(self):
        from .model import atomic_write
        from .student_workshop_package import bundle, inspect

        settings = self.guide.studio.project.get('student_path_study', {}).get('settings', {})
        if not settings.get('locked') or not settings.get('fresh'):
            self.status.setText('Finish the profile and evidence milestones before exporting a checked copy.')
            return
        name, _ = QFileDialog.getSaveFileName(self, 'Export teaching handoff', 'uart-teaching-handoff.zip',
                                              'ZIP archives (*.zip)')
        if name:
            try:
                data = bundle(settings)
                evidence = inspect(data)
                atomic_write(Path(name), data)
                self.status.setText(f"Saved {evidence['members']} verified members.")
            except (OSError, ValueError) as exc:
                self.status.setText(str(exc))

    def inspect_handoff(self):
        from .student_workshop_package import inspect

        name, _ = QFileDialog.getOpenFileName(self, 'Inspect teaching handoff', '', 'ZIP archives (*.zip)')
        if name:
            try:
                path = Path(name)
                if path.stat().st_size>262144:
                    raise ValueError('The teaching handoff ZIP is too large.')
                report = inspect(path.read_bytes())
                self.status.setText(f"Verified {report['members']} members and {report['vertices']} boundary vertices.")
            except (OSError, ValueError) as exc:
                self.status.setText(str(exc))

    def apply(self):
        studio = self.guide.studio
        project = studio.project
        current = (project['id'], project['revision'], (self.guide.lesson or {}).get('id'),
                   (self.guide.active_step or {}).get('id'))
        if current != self.identity:
            self.status.setText('The lesson or project changed. Reopen Edit and measure.')
            return
        values = {name: edit.text() for name, edit in self.edits.items()}
        from .model import clone
        try:
            revised = clone(project)
            experiments.update(revised, self.key, values)
            settings = revised['student_path_study']['settings']
            studio.commit(lambda p: p['student_path_study']['settings'].update(
                {field[0]: settings[field[0]] for field in experiments.fields(self.key)}), 'Edit lesson experiment')
        except ValueError as exc:
            self.status.setText(str(exc))
            return
        current = studio.project
        if current['revision']==project['revision']:
            self.status.setText('The settings were not applied. Check the active project fields and retry.')
            return
        self.show_readings(current)
        self.identity = (current['id'], current['revision'], *self.identity[2:])
        self.status.setText('Measurements updated. Use Check this step to record your evidence.')
