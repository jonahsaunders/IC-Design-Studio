"""Dockable measured specifications for the selected run."""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QDockWidget, QWidget, QVBoxLayout, QLabel, QTableWidget,
    QTableWidgetItem, QPushButton, QComboBox, QHeaderView, QAbstractItemView, QGridLayout)
from . import verification_service as verification


class DesignReview(QDockWidget):
    def __init__(self, studio):
        super().__init__('Design review', studio)
        self.studio = studio
        self.setObjectName('designReviewDock')
        page = QWidget()
        self.setWidget(page)
        layout = QVBoxLayout(page)
        self.context = QLabel()
        self.subtitle = QLabel()
        for label in (self.context, self.subtitle):
            label.setTextFormat(Qt.PlainText)
            label.setWordWrap(True)
            layout.addWidget(label)
        self.table = QTableWidget(0, 4)
        self.table.setAccessibleName('Measured requirements and remaining margins')
        self.table.setHorizontalHeaderLabels(['Requirement', 'Value', 'Margin', 'State'])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.itemActivated.connect(lambda *_: studio.guard(self.inspect))
        layout.addWidget(self.table, 1)
        self.plan = QComboBox()
        self.plan.setAccessibleName('Verification plan')
        layout.addWidget(self.plan)
        self.plan.activated.connect(lambda *_: self.save_plan())
        grid = QGridLayout()
        layout.addLayout(grid)
        actions = [('Inspect result', self.inspect), ('Device readings', studio.annotation_preferences),
                   ('Run full plan', self.run), ('Verify layout', lambda:self.run(True)),
                   ('Results matrix', self.matrix), ('Layout tools', self.layout_tools)]
        for i, (title, fn) in enumerate(actions):
            button = QPushButton(title)
            button.clicked.connect(lambda checked=False, fn=fn:studio.guard(fn))
            grid.addWidget(button, i//2, i%2)
        self.version = None
        self.timer = QTimer(self)
        self.timer.setInterval(350)
        self.timer.timeout.connect(self.refresh)
        self.visibilityChanged.connect(self.visibility)

    def visibility(self, visible):
        if visible:
            self.version = None
            self.refresh()
            self.timer.start()
        else:
            self.timer.stop()

    def save_plan(self):
        self.studio.settings.setValue(self.key, self.plan.currentData())

    def refresh(self):
        s = self.studio
        version = (id(s.project), s.project['revision'], s.cid, tuple(s.selection), id(s.result),
                   len(s.run_manager.rows))
        if version == self.version:
            return
        self.version = version
        self.key = 'verification/plan/' + s.project['id']
        active = s.settings.value(self.key, '')
        self.plan.clear()
        for plan in s.project.get('test_plans', []):
            self.plan.addItem(plan['name'], plan['id'])
        self.plan.setCurrentIndex(max(0, self.plan.findData(active)))
        self.context.setText(verification.context(s.project, s.cell, s.selection))
        self.row = verification.current_row(s)
        title, self.data = verification.readings(self.row, s.project)
        self.subtitle.setText(title + ('' if self.data else ' · No saved limits'))
        self.table.setRowCount(len(self.data))
        for i, (spec, value, margin, state) in enumerate(self.data):
            unit = spec.get('unit', '')
            for j, field in enumerate([spec['name'], value, margin, state]):
                text = '—' if field is None else (f'{field:.5g} {unit}' if isinstance(field,(int,float)) else str(field))
                item = QTableWidgetItem(text)
                item.setToolTip(str(spec))
                self.table.setItem(i,j,item)
        if self.data:
            self.table.selectRow(0)

    def inspect(self):
        from .analog_run_ui import RunInspector
        self.refresh()
        if not self.row:
            raise ValueError('Open a saved simulation first.')
        s = self.studio
        if self.row['job']['engine'] == 'digital':
            s.open_simulation_explorer()
            return
        self.inspector = RunInspector(s, self.row)
        self.inspector.show()
        i = self.table.currentRow()
        if i >= 0:
            self.inspector.focus_requirement(self.data[i][0])

    def matrix(self):
        self.refresh()
        w = self.studio.open_analog_workspace()
        w.refresh_plans(self.plan.currentData())
        w.tabs.setCurrentIndex(1)
        return w

    def layout_tools(self):
        self.studio.open_analog_workspace().tabs.setCurrentIndex(2)

    def run(self, extracted=False):
        self.refresh()
        plan = next((p for p in self.studio.project.get('test_plans', [])
                     if p['id'] == self.plan.currentData()), None)
        if not plan:
            raise ValueError('Create a verification plan in Results matrix first.')
        rows = verification.queue(self.studio, plan, extracted=extracted)
        if rows:
            w = self.matrix()
            w.runs.setCurrentIndex(w.runs.findData(rows[0]['job']['case']['group']))
