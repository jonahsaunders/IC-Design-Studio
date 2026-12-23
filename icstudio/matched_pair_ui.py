"""Set up a matched-pair campaign and inspect or replay its individual trials."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox,QDialog,QDialogButtonBox,QFormLayout,QLabel,QSpinBox,QVBoxLayout
from . import matched_pair
from .plot import WavePlot


def setup(studio):
    from .advanced_simulation_ui import queue
    project_id,cell=studio.project['id'],studio.cid
    dialog=QDialog(studio);dialog.setWindowTitle('GF180 Matched-Pair Statistics')
    layout=QVBoxLayout(dialog);form=QFormLayout();layout.addLayout(form)
    mode=QComboBox();mode.addItems(matched_pair.MODES);mode.setCurrentText('Mismatch only');form.addRow('Variation',mode)
    seed=QSpinBox();seed.setRange(1,2**31-513);seed.setValue(101);form.addRow('Starting seed',seed)
    count=QSpinBox();count.setRange(1,512);count.setValue(32);form.addRow('Trials',count)
    note=QLabel('GF180MCU-C reference fixture · matched 10 µm / 1 µm NMOS pair, 20 µA tail current, 27 °C.');note.setWordWrap(True);layout.addWidget(note)
    buttons=QDialogButtonBox(QDialogButtonBox.Cancel)
    run=buttons.addButton('Run Pair',QDialogButtonBox.AcceptRole);run.setDefault(True)
    layout.addWidget(buttons);buttons.rejected.connect(dialog.reject)
    def launch():
        try:
            if studio.project['id']!=project_id or studio.cid!=cell:raise ValueError('Reopen the study for the active circuit.')
            job=matched_pair.prepare(studio.project,cell,mode.currentText(),seed.value(),count.value(),studio.settings.value('engine/ngspice',''))
            queue(studio,job,'GF180 pair · '+mode.currentText());dialog.accept()
        except (ValueError,OSError) as exc:note.setText(str(exc))
    buttons.accepted.connect(launch);dialog.show();studio._pair_setup=dialog


def inspect(studio):
    from .advanced_simulation_ui import queue
    result=studio.result or {};record=result.get('matched_pair')
    if not record:raise ValueError('Open a completed GF180 matched-pair result first.')
    dialog=QDialog(studio);dialog.setWindowTitle('Matched-Pair Trials');dialog.resize(760,500)
    layout=QVBoxLayout(dialog);choices=QComboBox();choices.setAccessibleName('Trial by absolute input offset')
    for trial in sorted(record['trials'],key=lambda t:-abs(t['offset_V'])):
        choices.addItem(f"Seed {trial['seed']} · {trial['offset_V']*1e3:+.4f} mV",trial)
    sigma=record['sample_sigma_V']
    layout.addWidget(QLabel(record['mode']+(f' · measured σ {sigma*1e3:.4g} mV' if sigma is not None else '')
                     +f" · first-order reference σ {record['reference_mismatch_sigma_V']*1e3:.4g} mV"))
    layout.addWidget(choices);plot=WavePlot();plot.dark=studio.dark;layout.addWidget(plot,1)
    def display():
        trial=choices.currentData();trace='Drain current difference'
        plot.set_result(dict(x=record['bias_sweep_V'],x_label='Differential input (V)',plot_unit='A',traces={trace:trial['imbalance_A']}))
        plot.add_marker('X',trial['offset_V'],0,trace)
    choices.currentIndexChanged.connect(display);display()
    buttons=QDialogButtonBox(QDialogButtonBox.Close);layout.addWidget(buttons);buttons.rejected.connect(dialog.close)
    replay=buttons.addButton('Replay Trial',QDialogButtonBox.ActionRole)
    def rerun():
        from .model import design_digest,file_digest
        if design_digest(studio.project)!=result['design_hash']:raise ValueError('Open the captured project revision to replay this trial.')
        job=matched_pair.prepare(studio.project,result['cell_id'],record['mode'],choices.currentData()['seed'],1,studio.settings.value('engine/ngspice',''))
        if file_digest(job['executable'])!=result['engine_hash']:raise ValueError('Restore the captured simulator build to replay this trial.')
        queue(studio,job,'GF180 pair · replay')
    message=QLabel();message.setWordWrap(True);layout.addWidget(message)
    def replay_selected():
        try:rerun()
        except (ValueError,OSError) as exc:message.setText(str(exc))
    replay.clicked.connect(replay_selected)
    dialog.setAttribute(Qt.WA_DeleteOnClose);dialog.show();studio._pair_results=dialog
