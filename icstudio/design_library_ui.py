"""Guided routes to editable examples, qualification tools and local reusable IP."""
from pathlib import Path

from PySide6.QtCore import QObject, Qt, Slot
from PySide6.QtWidgets import QFileDialog, QMessageBox, QComboBox

from . import design_library as blocks, model
from .studio_ui import grid, label, draw
from .verification_center_ui import Task


class Library(QObject):
    def __init__(self, w, box):
        super().__init__(w)
        self.w, self.s = w, w.s
        self.worker = self.output = None
        self.summary = label()
        box.addWidget(self.summary)
        self.routes = {
            'SKY130 inverter': [
                ('Explore', 'Open the inverter schematic and inspect its pins.', lambda: self.example('sky130-inverter')),
                ('Simulate', 'Compare input and output transitions.', self.waves),
                ('Physical reference', 'Run the pinned HD cell separately with a local sky130A tree.', self.inverter),
                ('Inspect', 'Open an independent copy of the completed reference.', self.open_inverter),
                ('Review', 'Check layout findings and scope.', self.health)],
            'Two-stage amplifier': [
                ('Start', 'Select the SKY130A package first. Create the four testbenches.', self.amplifier),
                ('Explore', 'Sweep matched lengths and external bias. Inspect all limits.', self.explore),
                ('Lay out', 'Preview and generate linked amplifier geometry.', lambda: w.engineering().generate()),
                ('Verify', 'Run the schematic matrix on the saved plan.', lambda: w.engineering().run(False)),
                ('Extract', 'Verify the layout against the same requirements.', lambda: w.engineering().run(True)),
                ('Review', 'Inspect failing cases and unresolved requirements.', self.health)],
            'SKY 26e UART': [
                ('Start', 'Open the UART and run its RTL testbench.', self.s.new_digital_uart),
                ('Implement', 'Review requirements for the pinned hardening flow.', lambda:w.engineering().harden()),
                ('Evidence', 'Load the returned evidence and inspect each handoff gate.', w.uart),
                ('Review', 'Check source identity and outstanding acceptance.', self.health)],
            'Matched layout': [
                ('Start', 'Open the common-centroid resistor example.', lambda:self.example('common-centroid')),
                ('Inspect', 'Compare connectivity, matching and symmetry.', lambda:w.engineering().scan()),
                ('Edit', 'Inspect route lengths, layers and density.', lambda:w.select_page('Layout')),
                ('Review', 'Check the edited cell and save its report.', self.health)]}
        self.route = QComboBox()
        self.route.setAccessibleName('Design walkthrough')
        self.route.addItems(list(self.routes))
        box.addWidget(self.route)
        self.steps = grid(['Step', 'Suggested work'], 'Steps in the selected walkthrough')
        self.steps.setMinimumHeight(170)
        box.addWidget(self.steps, 1)
        self.route.currentIndexChanged.connect(self.load)
        self.steps.cellActivated.connect(lambda *_:w.call(self.launch))
        self.load()
        w.buttons(box, [('Open step', self.launch), ('Learning portfolio', lambda:w.select_page('Learning')),
                        ('Process readiness', lambda:w.select_page('Technology'))])
        self.progress = label('Steps are shortcuts. Check results in Design health after each change.')
        box.addWidget(self.progress)
        box.addWidget(label('Reusable designs include the full circuit, models, local paths and test plans. '
                            'Open trusted files only. Review any third-party material before sharing. '
                            'Copies start without saved runs or waivers.'))
        w.buttons(box, [('Save as template…', self.save), ('Inspect template…', self.read),
                        ('Save version…', w.save_version)])
        w.buttons(box, [('Save panel layout', self.s.profiles.save_project_view),
                        ('Restore panels', self.s.profiles.restore_project_view),
                        ('Review together…', lambda:self.s.collaboration_dashboard(3))])
        box.addStretch()

    def reset(self):
        self.summary.clear()

    def refresh(self):
        p = self.s.project
        self.summary.setText(f"{p['name']}  ·  {len(p['cells'])} cells  ·  {p['pdk']['name']}")

    def load(self, *_):
        self.items = self.routes[self.route.currentText()]
        draw(self.steps, [(a,b) for a,b,_ in self.items])
        self.steps.selectRow(0)

    def launch(self):
        i = self.steps.currentRow()
        if i < 0:
            raise ValueError('Choose a step.')
        self.items[i][2]()

    def health(self):
        self.w.select_page('Design health')

    def waves(self):
        self.w.select_page('Waveforms')

    def example(self, key):
        from .getting_started import examples
        entry = next(e for e in examples() if e['id']==key)
        if self.s.open_gallery_example(entry):
            self.w.hide()

    def amplifier(self):
        if self.s.idle_edit() and self.s.flush_inspector() and self.s.flush_analysis(allow_discard=True):
            self.s.new_analog('two_stage_opamp')

    def explore(self):
        from .amplifier_explore_ui import show
        show(self.w.engineering())

    def inverter(self):
        from .sky130_flow import run
        if self.worker:
            raise ValueError('The physical reference is already running.')
        root = QFileDialog.getExistingDirectory(self.w, 'Select a trusted, pinned sky130A directory')
        if not root:
            return
        out = QFileDialog.getExistingDirectory(self.w, 'Select an empty directory for reports and layout')
        if not out:
            return
        self.output = None
        self.pending = Path(out)
        self.progress.setText('Running the independent inverter reference with ngspice, Magic and Netgen…')
        self.worker = Task(lambda:run(root, out), self)
        self.worker.finished.connect(self.finished)
        self.worker.start()

    @Slot()
    def finished(self):
        worker, self.worker = self.worker, None
        worker.deleteLater()
        if worker.error:
            self.progress.setText(worker.error)
        elif worker.value['status'] != 'passed':
            self.progress.setText(worker.value['status'] + ' · ' + worker.value.get('error','Inspect report.json'))
        else:
            self.output = self.pending / 'inverter.icproj'
            self.output_hash = model.file_digest(self.output)
            self.progress.setText(f'Local reference completed. Inspect the reports in {self.pending}.')

    def open_inverter(self):
        if not self.output or model.file_digest(self.output) != self.output_hash:
            raise ValueError('Run the physical reference first and keep the resulting project unchanged.')
        self.replace(blocks.independent(model.load_project(self.output)))

    def replace(self, project):
        if self.s._replace_document() and self.s.set_project(project) is not False:
            self.w.hide()

    def save(self):
        if self.w.has_digital_draft():
            raise ValueError('Apply or discard the open RTL draft before saving a template.')
        if not self.s.flush_inspector() or not self.s.flush_analysis():
            return
        path, _ = QFileDialog.getSaveFileName(self.w, 'Save a project template', 'design.icblock',
                                              'Design template (*.icblock)')
        if path:
            blocks.save(path, self.s.project, self.s.path)
            self.w.note.setText('Saved a reusable design. Verify package paths before running a copy.')

    def read(self):
        path, _ = QFileDialog.getOpenFileName(self.w, 'Inspect a trusted template', '', 'Design template (*.icblock)')
        if not path:
            return
        m, project = blocks.read(path)
        confirm = QMessageBox(self.w)
        confirm.setWindowTitle('Open independent copy')
        confirm.setTextFormat(Qt.PlainText)
        confirm.setText(f"{m['name']} · {m['process']} · {m['revision']}\n"
                        f"{len(m['interfaces'])} cells, {len(m['plans'])} plans. Verify the source before use.")
        confirm.setDetailedText('\n'.join([c['name']+' ('+', '.join(c['ports'])+')' for c in m['interfaces']]
                                          + m['models'] + m['plans'] + [m['source']]))
        confirm.setStandardButtons(QMessageBox.Open | QMessageBox.Cancel)
        confirm.setDefaultButton(QMessageBox.Cancel)
        if confirm.exec()==QMessageBox.Open:
            self.replace(project)
