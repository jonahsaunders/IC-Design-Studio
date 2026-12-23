"""Native entry points for RF network runs and locally installed simulator decks."""

import cmath
import math
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QLabel, QVBoxLayout

from . import external_simulation, periodic_steady_state, rf_network
from .model import atomic_write, scalar


def queue(studio, job, title):
    if studio.process and studio.process not in studio.run_manager.processes:
        raise ValueError('Wait for the active external command before starting another run.')
    row = studio.run_manager.enqueue(job, studio.jobs_dir, title)
    studio.open_simulation_explorer()
    studio.simulation_runs.selectRow(studio.run_manager.rows.index(row))
    return row


def rf_dialog(studio):
    project_id, cell_id = studio.project['id'], studio.cid
    analysis = studio.project['analysis']
    fields = [('ports', 'Ports in order', ('',)), ('impedance', 'Reference impedance (Ω)', '50'),
              ('start', 'Start frequency (Hz)', '1Meg'), ('stop', 'Stop frequency (Hz)', '1G'),
              ('points', 'Linear frequency points', 201),
              ('corner', 'Model corner', analysis.get('corner', 'nominal')),
              ('temperature', 'Temperature (°C)', analysis.get('temperature', 27))]

    def submit(values):
        if studio.project['id'] != project_id or studio.cid != cell_id:
            raise ValueError('Reopen RF network analysis for the current fixture schematic.')
        settings = {name: scalar(values[name]) for name in ('impedance', 'start', 'stop', 'temperature')}
        settings.update(ports=rf_network.port_lines(values['ports']), points=int(values['points']),
                        corner=values['corner'].strip() or 'nominal')
        job = rf_network.prepare(studio.project, cell_id, settings, studio.settings.value('engine/ngspice', ''))
        queue(studio, job, 'RF network analysis')

    dialog = studio.workflow_form('RF network analysis', fields, submit,
        'Enter one port per line as signal net, return net, and optional DC volts. '
        'Example: in 0 and out 0 on separate lines. The ports place the reference impedance in series '
        'with their voltage sources, which can change the DC bias. Use the fixture to provide bias and coupling.')
    dialog.fields['ports'].setPlaceholderText('in 0\nout 0')
    return dialog


def export_touchstone(studio):
    result = studio.result
    if not result or 'rf_network' not in result:
        raise ValueError('Select an RF network result before exporting Touchstone.')
    suffix = f'.s{len(result["settings"]["ports"])}p'
    path, _ = QFileDialog.getSaveFileName(studio, 'Export RF Touchstone', 'network'+suffix,
                                          'Touchstone (*'+suffix+')')
    if path:
        from .save_names import with_extension
        target = with_extension(studio, path, suffix, other=tuple(f'.s{n}p' for n in range(1, 10)))
        if target is None:
            return
        atomic_write(target, rf_network.touchstone(result))
        studio.statusBar().showMessage('Exported scattering parameters to '+str(target), 10000)


def inspect_rf(studio):
    from .plot import WavePlot
    result = studio.result
    if not result or 'rf_network' not in result:
        raise ValueError('Select an RF network result before inspecting its parameters.')
    matrices = result['rf_network']['matrices']
    dialog = QDialog(studio)
    dialog.setWindowTitle('RF network parameters')
    dialog.resize(760, 490)
    layout = QVBoxLayout(dialog)
    ports = ' · '.join(f'{i}: {row[0]} / {row[1]}' for i, row in enumerate(result['settings']['ports'], 1))
    note = QLabel(f'Revision {result["revision"]} · {result["settings"]["impedance"]:g} Ω reference\n'+ports)
    note.setWordWrap(True)
    layout.addWidget(note)
    missing = ', '.join(name for name in ('Y', 'Z') if name not in matrices)
    if missing:
        warning = QLabel(missing+' matrix unavailable because its conversion is singular or ill-conditioned in the sweep.')
        warning.setWordWrap(True)
        layout.addWidget(warning)
    controls = QFormLayout()
    parameter, view = QComboBox(), QComboBox()
    parameter.setAccessibleName('Network parameter')
    view.setAccessibleName('Parameter display')
    for values in matrices.values():
        parameter.addItems(list(values))
    view.addItems(['Magnitude', 'Phase', 'Real', 'Imaginary'])
    controls.addRow('Parameter', parameter)
    controls.addRow('Display', view)
    layout.addLayout(controls)
    plot = WavePlot()
    plot.dark = studio.dark
    layout.addWidget(plot, 1)
    cursor = QLabel('')
    cursor.setWordWrap(True)
    plot.cursor_changed.connect(cursor.setText)
    layout.addWidget(cursor)

    def refresh():
        name = parameter.currentText()
        values = [complex(*value) for value in matrices[name[0]][name]]
        operation = view.currentText()
        transform = {'Magnitude': abs, 'Phase': lambda value: math.degrees(cmath.phase(value)),
                     'Real': lambda value: value.real, 'Imaginary': lambda value: value.imag}[operation]
        unit = '°' if operation == 'Phase' else {'S': '', 'Y': 'S', 'Z': 'Ω'}[name[0]]
        plot.set_result({**result, 'traces': {name: [transform(value) for value in values]}, 'plot_unit': unit})

    parameter.currentIndexChanged.connect(refresh)
    view.currentIndexChanged.connect(refresh)
    buttons = QDialogButtonBox(QDialogButtonBox.Close)
    buttons.rejected.connect(dialog.close)
    layout.addWidget(buttons)
    dialog.setAttribute(Qt.WA_DeleteOnClose)
    refresh()
    dialog.show()
    return dialog


def external_dialog(studio):
    project_id, cell_id = studio.project['id'], studio.cid
    entry, _ = QFileDialog.getOpenFileName(studio, 'Choose simulator deck or argument file', '',
                                          'Simulation inputs (*.cir *.sp *.scs *.f);;All files (*)')
    if not entry:
        return None

    def items(value):
        return [line.strip() for line in value.splitlines() if line.strip()]

    def submit(values):
        if studio.project['id'] != project_id or studio.cid != cell_id:
            raise ValueError('Reopen the simulator setup for the current project.')
        job = external_simulation.prepare(studio.project, cell_id, values['executable'],
              items(values['arguments']), entry, items(values['dependencies']), items(values['outputs']),
              values['csv'].strip(), int(values['timeout']))
        queue(studio, job, 'External simulation · '+Path(job['executable']).name)
        studio.settings.setValue('engine/externalSimulator', job['executable'])

    return studio.workflow_form('Run external simulator', [
        ('executable', 'Simulator executable', studio.settings.value('engine/externalSimulator', '')),
        ('arguments', 'Arguments, one per line', ('{input}',)),
        ('dependencies', 'Additional input files', ('',)),
        ('outputs', 'Required output files or folders', ('',)),
        ('csv', 'CSV result to plot (optional)', ''),
        ('timeout', 'Timeout (seconds)', 180),
    ], submit, 'Selected input: '+Path(entry).name+'. Use {input} as one argument. '
        'Enter each dependency and output on its own line, using paths relative to the selected input. '
        'Use the installed engine’s own deck syntax and ensure the engine writes its files into the run folder.')


def open_external_outputs(studio):
    rows = studio.selected_simulation_runs()
    if len(rows) != 1 or rows[0]['job']['settings'].get('type') != 'external_simulator':
        raise ValueError('Select one external simulation in Simulation Explorer first.')
    path = Path(rows[0]['path'])/'external'
    if not path.is_dir() or not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
        raise ValueError('The simulator output folder is not available yet.')


def pss_dialog(studio):
    project_id, cell_id = studio.project['id'], studio.cid
    fields = [('node', 'Observation net', ''), ('frequency', 'Estimated fundamental (Hz)', '1Meg'),
              ('stabilization', 'Startup settling time (s)', '20u'), ('points', 'Samples per period', 256),
              ('harmonics', 'Spectral bins including DC', 7), ('iterations', 'Shooting iterations', 50),
              ('coefficient', 'Convergence coefficient', '.005'), ('corner', 'Model corner', 'nominal'),
              ('temperature', 'Temperature (°C)', 27)]

    def submit(values):
        if studio.project['id'] != project_id or studio.cid != cell_id:
            raise ValueError('Reopen periodic steady state for the current fixture schematic.')
        settings = {name: scalar(values[name]) for name in ('frequency','stabilization','temperature','coefficient')}
        settings.update({name: int(values[name]) for name in ('points','harmonics','iterations')})
        settings.update(node=values['node'].strip(), corner=values['corner'].strip() or 'nominal')
        job = periodic_steady_state.prepare(studio.project, cell_id, settings, studio.settings.value('engine/ngspice', ''))
        queue(studio, job, 'Experimental periodic steady state')

    return studio.workflow_form('Periodic steady state (experimental)', fields, submit,
        'Uses the experimental ngspice shooting solver. Configure the periodic source and loads '
        'on the fixture schematic. Successful runs show one orbit and a harmonic spectrum. '
        'This workflow was verified with the driven RC reference.')


def inspect_pss(studio):
    from .plot import WavePlot
    result = studio.result
    if not result or 'pss' not in result:
        raise ValueError('Select a periodic steady-state result before opening its spectrum.')
    captured = result['pss']
    dialog = QDialog(studio)
    dialog.setWindowTitle('Periodic steady-state harmonics')
    dialog.setAttribute(Qt.WA_DeleteOnClose)
    dialog.resize(720, 460)
    layout = QVBoxLayout(dialog)
    layout.addWidget(QLabel(f'Revision {result["revision"]} · Fundamental {captured["fundamental"]:.8g} Hz'))
    plot = WavePlot()
    plot.dark = studio.dark
    layout.addWidget(plot, 1)
    traces = QComboBox()
    traces.setAccessibleName('Select node for the harmonic spectrum')
    traces.addItems(list(captured['spectrum']['traces']))
    traces.setCurrentText(result['settings']['node'].casefold())
    form = QFormLayout()
    form.addRow('Node', traces)
    layout.insertLayout(1, form)
    caption = QLabel('')
    caption.setWordWrap(True)
    plot.cursor_changed.connect(caption.setText)
    layout.addWidget(caption)
    spectrum = {**result, **captured['spectrum'], 'x_label':'Harmonic frequency (Hz)'}
    traces.currentTextChanged.connect(lambda name: plot.set_result(spectrum, [name]))
    plot.set_result(spectrum, [traces.currentText()])
    buttons = QDialogButtonBox(QDialogButtonBox.Close)
    buttons.rejected.connect(dialog.close)
    layout.addWidget(buttons)
    dialog.show()
    return dialog


def loop_dialog(studio):
    from . import loop_probe
    from PySide6.QtWidgets import QLineEdit
    project_id,cell=studio.project['id'],studio.cid
    dialog=QDialog(studio);dialog.setWindowTitle('Place Loop Probe')
    layout=QVBoxLayout(dialog);form=QFormLayout();layout.addLayout(form)
    terminal=QComboBox();terminal.setAccessibleName('Feedback branch terminal')
    for part,pin,label in loop_probe.terminals(studio.project,cell):terminal.addItem(label,(part,pin))
    selected=set(studio.selection)
    for index in range(terminal.count()):
        if terminal.itemData(index)[0] in selected:
            terminal.setCurrentIndex(index);break
    form.addRow('Feedback terminal',terminal)
    inputs={}
    for key,title,value in [('start','Start frequency (Hz)','1'),('stop','Stop frequency (Hz)','100Meg'),('points','Points per decade','40'),('minimum_margin','Minimum phase margin (°)','45')]:
        field=QLineEdit(value);field.setAccessibleName(title);form.addRow(title,field);inputs[key]=field
    note=QLabel('Select the terminal where feedback returns to the amplifier. The probe is inserted in the simulated copy.');note.setWordWrap(True);layout.addWidget(note)
    buttons=QDialogButtonBox(QDialogButtonBox.Cancel)
    submit=buttons.addButton('Run Loop Probe',QDialogButtonBox.AcceptRole);submit.setDefault(True)
    save=buttons.addButton('Save to Test Setups',QDialogButtonBox.ActionRole);save.setAutoDefault(False)
    layout.addWidget(buttons);buttons.rejected.connect(dialog.reject)
    def launch(save_only=False):
        try:
            if studio.project['id']!=project_id or studio.cid!=cell or not terminal.currentData():raise ValueError('Select a terminal on the active fixture.')
            part,pin=terminal.currentData()
            s={k:w.text() for k,w in inputs.items()}
            s.update(device=part,pin=pin,temperature=studio.project['analysis'].get('temperature',27),corner=studio.project['analysis'].get('corner','nominal'))
            if save_only:
                loop_probe.validate_settings(studio.project,cell,s)
                setup=dict(name=('Loop probe · '+terminal.currentText())[:100],cell=cell,engine='ngspice',settings={**s,'type':'loop_probe'})
                studio.commit(lambda p:p.setdefault('simulation_setups',[]).append(setup),'Save loop probe')
                dialog.accept();return
            queue(studio,loop_probe.prepare(studio.project,cell,s,studio.settings.value('engine/ngspice','')),'Loop probe · '+terminal.currentText())
            dialog.accept()
        except (ValueError,OSError,KeyError) as exc:note.setText(str(exc))
    save.clicked.connect(lambda:launch(True));buttons.accepted.connect(launch);dialog.show();studio._loop_probe_dialog=dialog


def inspect_loop(studio):
    from .plot import WavePlot
    r=studio.result or {}
    if r.get('settings',{}).get('type')!='loop_probe':raise ValueError('Open a completed loop-probe result first.')
    dialog=QDialog(studio);dialog.setWindowTitle('Loop Gain and Margins');dialog.resize(760,560)
    content=QVBoxLayout(dialog);mode=QComboBox();mode.addItems(['Loop gain (dB)','Phase (degrees)']);mode.setAccessibleName('Loop response quantity');content.addWidget(mode)
    plot=WavePlot();plot.dark=studio.dark;content.addWidget(plot,1)
    crossings=r['diagnostics']['unity_crossings'];gain=r['diagnostics']['negative_real_crossings']
    summary=QLabel();summary.setWordWrap(True);summary.setTextInteractionFlags(Qt.TextSelectableByMouse|Qt.TextSelectableByKeyboard)
    summary.setText('\n'.join([f"Unity crossing {c['frequency_Hz']:.6g} Hz · phase margin {c['phase_margin_deg']:.4g}°" for c in crossings]
        +[f"Phase crossing {c['frequency_Hz']:.6g} Hz · gain margin {c['gain_margin_dB']:.4g} dB" for c in gain])
        or 'No measured crossings in this frequency interval.')
    content.addWidget(summary)
    def display():
        phase=mode.currentIndex()==1;name=mode.currentText()
        angles=r['phase']['Loop gain'];unwrapped=[(angles[0]+180)%360-180]
        for a,b in zip(angles,angles[1:]):unwrapped.append(unwrapped[-1]+(b-a+180)%360-180)
        plot.set_result({**r,'plot_unit':'°' if phase else 'dB','traces':{name:unwrapped if phase else r['traces']['Loop gain']}})
        for c in crossings:plot.add_marker('X',c['frequency_Hz'],c['phase_margin_deg']-180 if phase else 0,name)
    mode.currentIndexChanged.connect(display);display()
    buttons=QDialogButtonBox(QDialogButtonBox.Close);buttons.rejected.connect(dialog.close);content.addWidget(buttons)
    dialog.setAttribute(Qt.WA_DeleteOnClose);dialog.show();studio._loop_probe_results=dialog


def install(studio):
    menu = studio.task_menus['Simulate'].addMenu('Advanced simulation')
    studio.action(menu,'Place loop probe…',lambda:loop_dialog(studio))
    studio.action(menu,'Inspect loop gain and margins…',lambda:inspect_loop(studio))
    from . import matched_pair_ui
    studio.action(menu,'GF180 matched-pair statistics…',lambda:matched_pair_ui.setup(studio))
    studio.action(menu,'Inspect matched-pair trials…',lambda:matched_pair_ui.inspect(studio))
    for title, handler in [('RF network analysis…', rf_dialog), ('Inspect RF parameters…', inspect_rf),
                           ('Export RF Touchstone…', export_touchstone),
                           ('Periodic steady state (experimental)…', pss_dialog),
                           ('Inspect periodic harmonics…', inspect_pss),
                           ('Run external simulator…', external_dialog), ('Open external run folder', open_external_outputs)]:
        studio.action(menu, title, lambda handler=handler: handler(studio))
