"""Local two-sided sensitivity checks for one captured operating point."""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QPushButton, QTableWidget, QTableWidgetItem, QAbstractItemView, QHeaderView)
from .run_insights import probes, ranked


class TrialRanking(QDialog):
    def __init__(self, tuner):
        super().__init__(tuner)
        self.tuner = tuner
        self.setWindowTitle('Measured sensitivity')
        self.resize(690, 540)
        self.rows = []
        layout = QVBoxLayout(self)
        tip = QLabel('Select up to eight parameters. Each trial changes one saved value by ±5%. '
                     'A positive margin change improves this requirement at this operating point.')
        tip.setWordWrap(True)
        layout.addWidget(tip)
        self.choices = QListWidget()
        self.choices.setAccessibleName('Parameters to perturb')
        for i in range(tuner.target.count()):
            item = QListWidgetItem(tuner.target.itemText(i), self.choices)
            item.setCheckState(Qt.Checked if i == tuner.target.currentIndex() else Qt.Unchecked)
        layout.addWidget(self.choices)
        self.start = QPushButton('Run selected trials')
        layout.addWidget(self.start)
        self.start.clicked.connect(self.launch)
        self.results = QTableWidget(0, 5)
        self.results.setHorizontalHeaderLabels(['Parameter', 'Trial value', 'Measured', 'Δ margin', 'Status'])
        self.results.setAccessibleName('Measured trial ranking')
        self.results.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.results.setSelectionMode(QAbstractItemView.SingleSelection)
        self.results.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.results.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        layout.addWidget(self.results)
        self.note = QLabel()
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.select = QPushButton('Inspect selected trial')
        self.select.setEnabled(False)
        layout.addWidget(self.select)
        self.select.clicked.connect(self.pick)
        self.results.itemActivated.connect(lambda *_: self.pick())
        self.timer = QTimer(self)
        self.timer.setInterval(300)
        self.timer.timeout.connect(self.refresh)

    def launch(self):
        t = self.tuner
        if t.studio.project['id'] != t.baseline['job']['project']['id']:
            self.note.setText('The project changed. Reopen the saved run.')
            return
        selected = [tuple(t.target.itemData(i)) for i in range(self.choices.count())
                    if self.choices.item(i).checkState() == Qt.Checked]
        try:
            jobs, skipped = probes(t.baseline, t.studio.prepare_simulation, selected)
            self.note.setText(' · '.join(skipped) or 'A dash means the saved requirement has no measurable margin.')
            if not jobs:
                return
            self.rows = t.studio.run_manager.enqueue_many(jobs, t.studio.jobs_dir,
                ['Sensitivity · ' + j['tuning']['target'] for j in jobs])
            self.start.setEnabled(False)
            self.timer.start()
            self.refresh()
        except (ValueError, OSError, KeyError) as exc:
            self.note.setText(str(exc))

    def refresh(self):
        t = self.tuner
        self.ranking = ranked(t.baseline, t.definition, self.rows)
        self.results.setRowCount(len(self.ranking))
        for i, row in enumerate(self.ranking):
            edit = row['edit']
            label = next(t.target.itemText(j) for j in range(t.target.count())
                         if tuple(t.target.itemData(j)) == (edit['cell'], edit['target']))
            for j, value in enumerate([label, edit['value'], row['value'], row['change'], row['status']]):
                text = f'{value:.6g}' if isinstance(value, (float, int)) else str(value or '—')
                self.results.setItem(i,j,QTableWidgetItem(text))
        if all(r['state'] not in ('Queued', 'Running', 'Stopping') for r in self.rows):
            self.timer.stop()
            self.select.setEnabled(True)
            self.start.setEnabled(True)
            self.results.selectRow(0)

    def pick(self):
        i = self.results.currentRow()
        if self.timer.isActive() or i < 0:
            return
        row = self.ranking[i]['run']
        if row['state'] != 'Complete':
            self.note.setText(row.get('log', '')[-300:] or row['state'])
            return
        self.tuner.load_trial(row)
        self.accept()

    def done(self, result):
        self.timer.stop()
        super().done(result)
