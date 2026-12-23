"""Interactive receipt, critical-path and stream inspection for the SKY 26e target."""
import json
from pathlib import Path
from PySide6.QtCore import QSignalBlocker, Qt, QThread, QTimer
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QDialog, QFileDialog, QGraphicsScene,
    QGraphicsView, QHeaderView, QHBoxLayout, QInputDialog, QLabel, QMessageBox, QPlainTextEdit,
    QPushButton, QSplitter, QTabWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)
from . import handoff_bundle, hardening_session, tapeout_review
from .model import atomic_write
from .tapeout_ui import source_snapshot


def table(headers, name):
    view = QTableWidget(0, len(headers))
    view.setAccessibleName(name)
    view.setHorizontalHeaderLabels(headers)
    view.verticalHeader().hide()
    view.setSelectionBehavior(QAbstractItemView.SelectRows)
    view.setSelectionMode(QAbstractItemView.SingleSelection)
    view.setEditTriggers(QAbstractItemView.NoEditTriggers)
    view.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
    view.horizontalHeader().setStretchLastSection(True)
    view.setAlternatingRowColors(True)
    return view


def fill(view, rows):
    view.setRowCount(0)
    for i, values in enumerate(rows):
        view.insertRow(i)
        for j, value in enumerate(values):
            item = QTableWidgetItem(str(value))
            item.setToolTip(str(value))
            view.setItem(i,j,item)


LOCATIONS = {'port': 'Exact pin', 'exact': 'Exact cell', 'missing': 'Not found'}


class Task(QThread):
    def __init__(self, fn, parent):
        super().__init__(parent)
        self.fn = fn
        self.error = ''

    def run(self):
        try:
            self.value = self.fn()
        except Exception as exc:
            self.error = str(exc) or type(exc).__name__


class ReviewWindow(QDialog):
    def __init__(self, studio, package):
        super().__init__(studio)
        self.studio, self.package = studio, Path(package)
        self.project, self.cid, self.draft = source_snapshot(studio)
        self.setWindowTitle('Verification center · SKY 26e')
        self.resize(1090, 720)
        self.pending = False
        self.report = None
        # A placement map is an optional diagnostic. It never enters self.report.
        self.mapping = None
        self.highlights = []
        self.marker = None
        self.timer = QTimer(self)
        self.timer.setInterval(12000)
        self.timer.timeout.connect(self.poll)
        box = QVBoxLayout(self)
        self.note = QLabel()
        self.note.setTextFormat(Qt.PlainText)
        self.note.setWordWrap(True)
        self.note.setTextInteractionFlags(Qt.TextSelectableByMouse)
        box.addWidget(self.note)
        self.tabs = QTabWidget()
        box.addWidget(self.tabs,1)
        self.summary = table(['Check','State','Evidence'],'Verification status')
        self.summary.cellActivated.connect(self.navigate)
        self.summary.cellClicked.connect(self.navigate)
        self.tabs.addTab(self.summary,'Summary')
        self.corners = table(['RC and process', 'Setup (ns)', 'Hold (ns)', 'Power (µW)', 'Leakage (µW)'],'Corner comparison')
        self.corners.itemSelectionChanged.connect(self.draw_path)
        timing = QWidget()
        pane = QVBoxLayout(timing)
        pane.addWidget(self.corners, 1)
        self.kind = QComboBox()
        self.kind.addItems(['Setup','Hold'])
        self.kind.setAccessibleName('Path type')
        self.kind.currentIndexChanged.connect(self.draw_path)
        pane.addWidget(self.kind)
        self.route = QLabel()
        self.route.setTextFormat(Qt.PlainText)
        self.route.setWordWrap(True)
        pane.addWidget(self.route)
        self.steps = table(['Pin', 'Cell', 'Net', 'Delay (ns)', 'Arrival (ns)', 'Location'],'Critical path stages')
        pane.addWidget(self.steps,1)
        placing = QHBoxLayout()
        pane.addLayout(placing)
        self.map_note = QLabel()
        self.map_note.setTextFormat(Qt.PlainText)
        self.map_note.setWordWrap(True)
        self.map_note.setAccessibleName('Placement map')
        placing.addWidget(self.map_note,1)
        self.map_button = QPushButton('Load placements…')
        self.map_button.setToolTip('Use the routed DEF from the build logs of this run, or a saved placement map')
        self.map_save = QPushButton('Save placement map…')
        for button, action in ((self.map_button,self.choose_placements),(self.map_save,self.save_placements)):
            placing.addWidget(button)
            button.setAutoDefault(False)
            button.clicked.connect(lambda checked=False,fn=action:studio.guard(fn))
        self.tabs.addTab(timing,'Corners')
        stream = QSplitter()
        self.scene = QGraphicsScene(self)
        self.map = QGraphicsView(self.scene)
        self.map.setAccessibleName('GDS instance bounds and pin locations')
        self.map.setDragMode(QGraphicsView.ScrollHandDrag)
        self.map.setRenderHint(QPainter.Antialiasing)
        self.pins = table(['Label','X (µm)','Y (µm)'],'Stream labels')
        self.pins.itemSelectionChanged.connect(self.locate)
        stream.addWidget(self.map)
        stream.addWidget(self.pins)
        stream.setSizes([680,300])
        self.tabs.addTab(stream,'Stream')
        self.tabs.currentChanged.connect(self.fit)
        self.checks = table(['Suite','Check','State'],'Downstream checks')
        self.tabs.addTab(self.checks,'Checks')
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        self.tabs.addTab(self.details,'Details')
        self.steps.cellActivated.connect(lambda *_:studio.guard(self.probe_stage))
        self.steps.setToolTip('Activate a row to locate the pin or cell in the final layout')
        self.delta = table(['Corner','Δ setup (ps)','Δ hold (ps)','Δ power (µW)','Declines'],'Changes from reference review')
        self.delta.cellActivated.connect(self.open_corner)
        self.tabs.addTab(self.delta,'Changes')
        self.compare_button=QPushButton('Compare review…')
        self.compare_button.setAutoDefault(False)
        self.compare_button.clicked.connect(lambda:studio.guard(self.compare_file))
        pane.addWidget(self.compare_button)
        tools = QHBoxLayout()
        box.addLayout(tools)
        self.save = QPushButton('Save review…')
        self.bundle = QPushButton('Create handoff ZIP…')
        self.refresh = QPushButton('Recheck')
        self.fit_button = QPushButton('Fit stream')
        self.close_button = QPushButton('Close')
        for button, action in ((self.refresh,self.verify),(self.fit_button,self.fit),(self.save,self.save_report),
                               (self.bundle,self.export),(self.close_button,self.close)):
            tools.addWidget(button)
            button.setAutoDefault(False)
            button.clicked.connect(lambda checked=False,fn=action:studio.guard(fn))
        self.update_buttons()

    def update_buttons(self):
        self.save.setEnabled(not self.pending and bool(self.report))
        self.compare_button.setEnabled(self.save.isEnabled())
        self.bundle.setEnabled(self.save.isEnabled() and self.report['status']=='reviewed')
        self.refresh.setEnabled(not self.pending and hasattr(self,'folder'))
        located = bool(self.report and self.report['checks'].get('stream') and self.report['checks'].get('source'))
        self.map_button.setEnabled(not self.pending and located and hasattr(self,'folder'))
        self.map_save.setEnabled(not self.pending and self.mapping is not None)

    def work(self, label, fn, done, failed=None):
        if self.pending:
            return
        self.note.setText(label)
        self.pending = True
        self.update_buttons()
        worker = self.worker = Task(fn, self)
        def completed():
            self.pending = False
            self.update_buttons()
            if worker.error and failed:
                self.studio.guard(lambda:failed(worker.error))
            elif worker.error:
                self.timer.stop()
                self.note.setText('Blocked · ' + worker.error)
            else:
                self.studio.guard(lambda:done(worker.value))
            worker.deleteLater()
        worker.finished.connect(completed)
        worker.start()

    def done(self, code):
        if self.pending:
            self.note.setText('Waiting for the current file or network operation to finish.')
            return
        self.timer.stop()
        super().done(code)

    def launch_remote(self, repo, branch, output):
        self.output = output
        self.work('Checking GitHub export and starting the pinned workflow…',
                  lambda:hardening_session.dispatch(self.project,self.cid,self.package,repo,branch), self.started)

    def started(self, state):
        self.state = state
        self.timer.start()
        self.poll()

    def poll(self):
        if self.pending:
            return
        def display(result):
            status, finished = result
            self.note.setText(status + ' · Closing stops monitoring only.')
            if finished:
                self.timer.stop()
                self.work('Downloading the bound workflow artifact…',
                          lambda:hardening_session.download(self.state,self.output), self.open_folder)
        self.work(self.note.text(),lambda:hardening_session.poll(self.state),display)

    def open_folder(self, path):
        self.folder = Path(path)
        self.verify()

    def verify(self):
        if self.pending:
            return
        self.studio._uart_review_summary = None
        if hasattr(self.studio, 'session'):
            self.studio.session.changed()
        self.project, self.cid, self.draft = source_snapshot(self.studio)
        self.report = None
        self.use_placements(None)
        self.tabs.setEnabled(False)
        self.work('Checking design, final GDS, metrics and original reports…',
                  lambda:tapeout_review.review(self.project,self.package,self.folder,self.cid),self.present)

    def present(self, result):
        self.report = result
        self.use_placements(None)
        self.delta.setRowCount(0)
        self.tabs.setEnabled(True)
        self.update_buttons()
        self.rows = handoff_bundle.dashboard(result)
        if not self.draft and self.project['id'] == self.studio.project['id']:
            from .design_health import stamp
            self.studio._uart_review_summary = dict(identity=stamp(self.project), cid=self.cid,
                                                     blockers=list(result['blockers']),
                                                     commit=str(result.get('commit','')),
                                                     steps=[r[:3] for r in self.rows])
            if hasattr(self.studio, 'session'):
                self.studio.session.changed()
        fill(self.summary, [r[:3] for r in self.rows])
        self.summary.horizontalHeader().setSectionResizeMode(2,QHeaderView.Stretch)
        self.summary.resizeRowsToContents()
        self.summary.setMinimumWidth(310)
        status = 'Blocked · ' + result['blockers'][0][:240] if result['blockers'] else 'Local checks passed'
        self.note.setText(status + (' · Includes draft RTL' if self.draft else '') +
                          ' · Verify origin in Actions. Shuttle acceptance pending.\n' + result.get('workflow',''))
        self.details.setPlainText(json.dumps(result,indent=2,ensure_ascii=False))
        checks = result['checks']
        fill(self.checks,[(k,name,'Passed') for k in ('rtl_test_results','gatelevel_test_results','precheck_reports')
                          for name in checks.get(k,[])])
        metrics = checks.get('timing',result.get('diagnostic_metrics',{}))
        self.paths = checks.get('paths',result.get('diagnostic_paths',{}))
        rows = []
        for corner in sorted(tapeout_review.CORNERS):
            p = self.paths.get(corner,{}).get('power',{})
            row = [corner]
            for kind in ('setup','hold'):
                value = metrics.get('timing__'+kind+'__ws__corner:'+corner)
                row.append(f'{value:+.5f}' if value is not None else 'Missing')
            row.extend(f'{p[k]*1e6:.4g}' if k in p else '—' for k in ('total_w','leakage_w'))
            rows.append(row)
        # The stage list looks up stream labels, so read the stream first.
        self.draw_stream(checks.get('stream',{}))
        fill(self.corners, rows)
        self.corners.selectRow(0)
        self.tabs.setCurrentIndex(0)

    def navigate(self, i, col):
        title, status, _, page = self.rows[i]
        if status in ('Unavailable','Blocked') and not (page=='Corners' and getattr(self,'paths',{})):
            page = 'Details'
        if page=='Corners' and title in ('Setup','Hold'):
            self.kind.setCurrentText(title)
            col = 1+self.kind.currentIndex()
            points = [(float(self.corners.item(j,col).text()),j) for j in range(self.corners.rowCount())
                      if self.corners.item(j,col).text() != 'Missing']
            if points:
                self.corners.selectRow(min(points)[1])
        self.tabs.setCurrentIndex(next(j for j in range(self.tabs.count()) if self.tabs.tabText(j)==page))

    def draw_path(self,*_):
        row = self.corners.currentRow()
        if row < 0 or not self.corners.item(row,0):
            return
        path = self.paths.get(self.corners.item(row,0).text(),{}).get(self.kind.currentText().lower(),{})
        if not path:
            self.route.setText('No captured path for this condition. Export a new build with detailed reports.')
            self.steps.setRowCount(0)
            return
        self.route.setText(f"{path['start']} → {path['end']}  ·  {path['group']}  ·  {path['slack_ns']:+.6f} ns  ·  Power is an OpenSTA estimate")
        rows = []
        for s in path['steps']:
            found = self.find(s)
            place = LOCATIONS.get(found['state']) or f"{len(found['boxes'])} possible"
            rows.append((s['pin'],s['cell'],s.get('net',''),f"{s['delay_ns']:.6f}",f"{s['arrival_ns']:.6f}",place))
        fill(self.steps,rows)

    def find(self, stage):
        from .studio_timing import identity, locate
        placements = self.report['checks'].get('stream',{}).get('placements_um',[])
        build = identity(self.report) if self.mapping else None
        return locate(stage,getattr(self,'labels',[]),placements,self.mapping,build)

    def clear_location(self):
        for rect in self.highlights:
            self.scene.removeItem(rect)
        self.highlights.clear()
        # A cleared selection keeps its current row, which would draw the old marker again.
        with QSignalBlocker(self.pins):
            self.pins.clearSelection()
            self.pins.setCurrentCell(-1,-1)
        if self.marker is not None:
            self.scene.removeItem(self.marker)
            self.marker = None

    def use_placements(self, mapping, reason=''):
        self.mapping = mapping
        self.clear_location()
        if mapping:
            self.map_note.setText(f"Placement map loaded · {len(mapping['instances'])} cells confirmed in the final layout")
        else:
            self.map_note.setText(reason or 'No placement map. Cells of the same type cannot be told apart.')
        if self.report:
            self.draw_path()
        self.update_buttons()

    def choose_placements(self):
        path,_ = QFileDialog.getOpenFileName(self,'Routed DEF or saved placement map','',
                                             'Placements (*.def *.json);;Routed DEF (*.def);;Placement map (*.json)')
        if path:
            self.load_placements(path)

    def load_placements(self, path):
        from .timing_placements import build_map, load_map
        note, report, folder = self.note.text(), self.report, self.folder
        read = load_map if Path(path).suffix.lower() == '.json' else None
        self.use_placements(None)
        def done(mapping):
            self.note.setText(note)
            self.use_placements(mapping)
        def failed(reason):
            # The review itself is unchanged, so keep its own status.
            self.note.setText(note)
            self.use_placements(None,'Placement map not used. ' + reason)
        self.work('Matching placements to the final layout…',
                  lambda:read(path,report,folder) if read else build_map(report,folder,path),done,failed)

    def save_placements(self):
        path,_ = QFileDialog.getSaveFileName(self,'Save placement map','uart-placements.json','JSON (*.json)')
        if path:
            atomic_write(self.outside(path), json.dumps(self.mapping,indent=1) + '\n')

    def compare_file(self):
        path,_=QFileDialog.getOpenFileName(self,'Compare UART review','','Review (*.json)')
        if path:
            if Path(path).stat().st_size>16_000_000:
                raise ValueError('Reference exceeds 16 MB.')
            self.compare(json.loads(Path(path).read_text(encoding='utf-8')))

    def compare(self,previous):
        from .studio_timing import compare
        rows=compare(previous,self.report,tapeout_review.CORNERS)
        def value(x):
            return 'Missing' if x is None else f'{x:+.5g}'
        fill(self.delta,[(corner,value(a),value(b),value(power),flags)
                         for corner,a,b,power,flags in rows])
        self.tabs.setCurrentWidget(self.delta)
        self.note.setText('Current minus reference · '+str(previous.get('commit',''))[:12]+
            ' · Comparison is diagnostic. Reference origin and constraints require independent review. '
            'Activate a corner to inspect the current path. No acceptance granted.')

    def open_corner(self,i,column):
        self.corners.selectRow(i)
        if column in (1,2):
            self.kind.setCurrentIndex(column-1)
        self.tabs.setCurrentIndex(1)

    def probe_stage(self):
        i=self.steps.currentRow()
        if i<0:
            return
        stage=dict(pin=self.steps.item(i,0).text(),cell=self.steps.item(i,1).text())
        self.clear_location()
        found=self.find(stage)
        if found['state']=='port':
            self.tabs.setCurrentIndex(2)
            self.pins.selectRow(found['label'])
            self.note.setText('Exact stream pin · '+stage['pin'])
        elif found['state']=='exact':
            self.tabs.setCurrentIndex(2)
            place=found['instance']
            l,b,r,t=place['bounds']
            self.highlight(place['bounds'],'#2e9e6b')
            self.map.fitInView(l-10,-t-10,r-l+20,t-b+20,Qt.KeepAspectRatio)
            self.note.setText(f"Exact cell · {place['path']} · pin {place['terminal']} · {place['master']} · "
                              f"{place['orientation']} at {l:g}, {b:g} µm")
        elif found['state']=='candidates':
            for box in found['boxes']:
                self.highlight(box,'#ed8721')
            self.tabs.setCurrentIndex(2)
            self.note.setText(f"{len(found['boxes'])} possible placement(s) of {stage['cell']} · {found['reason']}")
        else:
            self.note.setText('No location · '+(found['reason'] or 'This cell type is not in the captured layout.'))

    def highlight(self, box, color):
        l,b,r,t=box
        shade=QColor(color)
        shade.setAlpha(110)
        self.highlights.append(self.scene.addRect(l,-t,r-l,t-b,QPen(QColor(color),.15),shade))

    def draw_stream(self, stream):
        self.scene.clear()
        self.highlights=[]
        self.marker = None
        self.scene.setSceneRect(-3,-115,167,118)
        self.scene.addRect(0,-111.52,161,111.52,QPen(QColor('#6e8595'),0))
        for name,l,b,r,t in stream.get('placements_um',[]):
            rect = self.scene.addRect(l,-t,r-l,t-b,QPen(QColor('#558da7'),0),QColor('#448aaa55'))
            rect.setToolTip(name)
        self.labels = sorted(stream.get('labels_um',[]))
        fill(self.pins,self.labels)
        for name,x,y in self.labels:
            self.scene.addEllipse(x-.45,-y-.45,.9,.9,QPen(Qt.NoPen),QColor('#e79535')).setToolTip(name)

    def fit(self,*_):
        if self.tabs.currentIndex()==2:
            self.map.fitInView(self.scene.sceneRect(), Qt.KeepAspectRatio)

    def locate(self):
        i = self.pins.currentRow()
        if i < 0:
            return
        if self.marker is not None:
            self.scene.removeItem(self.marker)
        name,x,y = self.labels[i]
        self.marker = self.scene.addEllipse(x-1,-y-1,2,2,QPen(QColor('#e84852'),.25))
        self.map.fitInView(x-10,-y-10,20,20,Qt.KeepAspectRatio)

    def save_report(self):
        path,_ = QFileDialog.getSaveFileName(self,'Save review','uart-review.json','JSON (*.json)')
        if path:
            atomic_write(self.outside(path), handoff_bundle.serialize(self.report).decode())

    def outside(self, path):
        dest = Path(path).resolve()
        if dest.is_relative_to(self.folder.resolve()) or dest == self.package.resolve() or (
                self.studio.path and dest==Path(self.studio.path).resolve()):
            raise ValueError('Choose a separate review file outside the evidence folder.')
        return dest

    def export(self):
        name = f"uart-{self.report['commit'][:10]}-run{self.report['attempt']}.zip"
        path,_ = QFileDialog.getSaveFileName(self,'Create reviewed handoff',name,'ZIP (*.zip)')
        if path:
            p,cid,_ = source_snapshot(self.studio)
            self.work('Revalidating the source and evidence…',
                      lambda:handoff_bundle.build(p,self.package,self.folder,cid,path,self.report),
                      lambda _:self.note.setText('Saved engineering handoff · ' + path + ' · No submission made'))


def launch(studio, remote=False):
    package,_ = QFileDialog.getOpenFileName(studio,'Choose the exported UART source ZIP','','ZIP (*.zip)')
    if not package:
        return
    dialog = ReviewWindow(studio, package)
    if remote:
        repo,ok = QInputDialog.getText(studio,'GitHub build','Repository with your exported project (owner/repository)')
        if not ok:
            return
        branch,ok = QInputDialog.getText(studio,'GitHub build','Branch',text='main')
        if not ok:
            return
        folder = QFileDialog.getExistingDirectory(studio,'Save downloaded evidence in')
        if not folder:
            return
        answer = QMessageBox.question(studio,'Start a remote build?',
            f'Run gds.yaml on {repo} at {branch} using GitHub CLI and download the reports? '
            'This uses Actions minutes. No project files will be uploaded and no shuttle submission will occur.',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if answer != QMessageBox.Yes:
            return
        dialog.launch_remote(repo.strip(),branch.strip(),folder)
    else:
        folder = QFileDialog.getExistingDirectory(studio,'Select the extracted studio-uart-review folder')
        if not folder:
            return
        dialog.open_folder(folder)
    dialog.exec()
    dialog.deleteLater()
