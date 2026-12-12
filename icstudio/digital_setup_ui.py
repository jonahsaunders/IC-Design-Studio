"""Nonblocking setup and repair for the included digital engines."""
import json
import os
import shutil
from pathlib import Path
import sys

from PySide6.QtCore import QProcess, QTimer, Signal, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QPlainTextEdit, QPushButton,
                              QHBoxLayout, QComboBox, QProgressBar, QToolButton,
                              QFormLayout, QLineEdit, QDialogButtonBox)

from . import digital_runtime
from . import package_download
from .transfer_progress import ProgressRate, duration
import time


class DigitalSetupDialog(QDialog):
    ready = Signal()
    changed = Signal()

    def __init__(self, parent=None, custom=None, automatic=False, physical=False):
        super().__init__(parent)
        self.physical=physical
        self.setWindowTitle('Physical tools' if physical else 'Digital tools'); self.resize(690,440)
        self.custom = custom; self.pending = None; self.pending_cancelled = None
        self.process = None; self.buffer = ''; self.cancel_requested = False
        layout=QVBoxLayout(self)
        title=QLabel('Everything you need for digital design'); title.setStyleSheet('font-size:20px;font-weight:600'); layout.addWidget(title)
        note=QLabel('Studio includes tools for simulation, synthesis and chip layout, with digital platforms listed in the package. '
                    'First setup takes several minutes and several GB of disk space. You can keep editing while it runs.')
        note.setWordWrap(True); layout.addWidget(note)
        self.storage = QLabel()
        self.storage.setWordWrap(True)
        self.storage.setAccessibleName('Included tools disk space and system requirements')
        layout.addWidget(self.storage)
        if physical:
            title.setText('Physical verification tools')
            note.setText('Set up the included Magic, Netgen and ngspice tools. Windows uses Studio’s private Linux environment. Your project must provide matching, locked PDK files. Setup is shared with the digital tools.')
        self.mode=QComboBox(); self.mode.setAccessibleName('Digital toolchain')
        self.mode.addItem('Included tools (recommended)', 'included'); self.mode.addItem('Custom tools', 'custom')
        from .digital_tools import selection
        settings=getattr(parent,'settings',None)
        fallback='custom' if settings and any(settings.value('engine/'+name,'') or shutil.which(name) for name in ('magic','netgen')) else 'included'
        self.mode.setCurrentIndex(1 if settings and (settings.value('physical/toolchain',fallback) if physical else selection(settings)['toolchain'])=='custom' else 0)
        self.mode.currentIndexChanged.connect(self.select_mode); layout.addWidget(self.mode)
        self.status=QLabel(); self.status.setWordWrap(True); layout.addWidget(self.status)
        self.next_action=QLabel(); self.next_action.setWordWrap(True); layout.addWidget(self.next_action)
        self.progress=QProgressBar(); self.progress.setRange(0,0); self.progress.setVisible(False); layout.addWidget(self.progress)
        self.progress.setAccessibleName('Completed tool setup steps')
        self.timing=QLabel(); self.timing.setWordWrap(True); layout.addWidget(self.timing)
        self.clock=QTimer(self, interval=500); self.clock.timeout.connect(self.update_progress)
        self.details=QToolButton(); self.details.setText('Show setup details'); self.details.setCheckable(True)
        self.details.toggled.connect(self.toggle_details); layout.addWidget(self.details)
        self.log=QPlainTextEdit(); self.log.setReadOnly(True); self.log.setAccessibleName('Digital installation log'); layout.addWidget(self.log,1)
        self.log.hide()
        buttons=QHBoxLayout(); layout.addLayout(buttons)
        self.start=QPushButton('Set up and verify'); self.start.clicked.connect(self.setup); buttons.addWidget(self.start)
        self.enable=QPushButton('Enable Windows Linux support'); self.enable.clicked.connect(self.enable_wsl); self.enable.setVisible(os.name=='nt'); buttons.addWidget(self.enable)
        self.custom_button=QPushButton('Configure custom tools…'); self.custom_button.clicked.connect(self.configure_custom); buttons.addWidget(self.custom_button)
        self.close_button=QPushButton('Close'); self.close_button.clicked.connect(self.close); buttons.addWidget(self.close_button)
        links=QHBoxLayout(); layout.addLayout(links)
        self.download=QPushButton('Get the desktop package'); self.download.clicked.connect(lambda:package_download.show(self)); links.addWidget(self.download)
        self.preview=QPushButton('Desktop builds'); self.preview.clicked.connect(lambda:QDesktopServices.openUrl(QUrl('https://github.com/jonahsaunders/IC-Design-Studio/actions/workflows/build-desktop.yml?query=branch%3Amain'))); links.addWidget(self.preview)
        self.logs=QPushButton('Open setup logs'); self.logs.clicked.connect(self.open_logs); links.addWidget(self.logs)
        self.refresh()
        if automatic and digital_runtime.status()['state']=='setup': QTimer.singleShot(100,self.setup)

    def toggle_details(self, visible):
        self.log.setVisible(visible); self.details.setText('Hide setup details' if visible else 'Show setup details')

    def select_mode(self):
        settings=getattr(self.parent(),'settings',None)
        if settings: settings.setValue('physical/toolchain' if self.physical else 'digital/toolchain',self.mode.currentData())
        self.cancel_pending(); self.refresh(); self.changed.emit()

    def cancel_pending(self):
        callback=self.pending_cancelled
        self.pending=None; self.pending_cancelled=None; self.next_action.clear()
        if callback: callback()

    def configure_custom(self):
        if self.custom: self.custom()
        self.refresh()

    def open_logs(self):
        folder=digital_runtime.state_root(); folder.mkdir(parents=True,exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    def refresh(self):
        info=digital_runtime.status(); custom=self.mode.currentData()=='custom'
        if self.physical:
            try:data=digital_runtime.manifest()
            except ValueError:data=None
            if data and not {'magic','netgen','ngspice'}<=set(data.get('tools',[])):
                info={'state':'error','reason':'package_missing','message':'This tool package has no physical engines. Install the current complete desktop package.'}
            elif info['state']=='ready':
                info={**info,'message':'Ready · Magic, Netgen and ngspice passed positive and negative installation checks.'}
        space = digital_runtime.setup_space() if not custom and info['state'] != 'ready' else None
        detail = []
        if not custom and os.name == 'nt' and info['state'] != 'ready':
            detail.append('Digital and physical tools use a private WSL 2 distribution. Windows may require a restart. The RC example runs without WSL.')
        if space:
            detail.append(f"Runtime files occupy {space['unpacked']/2**30:.1f} GiB before filesystem overhead. "
                          f"{space['free']/2**30:.1f} GiB free on the setup drive. Allow extra space for projects and results.")
            self.storage.setToolTip(space['target'])
        self.storage.setText(' '.join(detail))
        self.storage.setVisible(bool(detail))
        if not self.process:
            self.status.setText('Using custom tools. Configure your executable paths below; other tools are discovered on PATH.' if custom else info['message'])
        available=info['state']!='unavailable' and info.get('reason')!='package_missing'
        self.start.setVisible(not custom and available); self.start.setEnabled(available and self.process is None)
        self.start.setText('Verify again' if info['state']=='ready' else 'Set up and continue' if self.pending else 'Set up and verify')
        self.enable.setVisible(os.name=='nt' and not custom and info['state']!='ready')
        self.enable.setEnabled(self.process is None)
        self.mode.setEnabled(self.process is None)
        self.custom_button.setVisible(custom); self.custom_button.setEnabled(self.custom is not None and self.process is None)
        self.download.setVisible(not custom and info['state'] in ('unavailable','error'))
        self.preview.setVisible(not custom and info['state'] in ('unavailable','error'))
        self.logs.setEnabled(digital_runtime.state_root().is_dir())

    def setup(self):
        if self.process or self.mode.currentData()=='custom': return
        manager=getattr(self.parent(),'run_manager',None)
        if manager and manager.busy:
            self.status.setText('Finish or stop the active jobs before verifying the runtime.'); return
        space = digital_runtime.setup_space()
        if space and space['free'] < space['unpacked'] and digital_runtime.status()['state'] == 'setup':
            # Re-use an existing runtime when merely checking or repairing it.
            try:
                data = digital_runtime.manifest()
                existing = Path(digital_runtime.location(data)['root']) / 'opt/icstudio/runtime.json'
            except (OSError, KeyError, TypeError, ValueError):
                existing = None
            if existing is not None and not existing.is_file():
                self.refresh()
                self.status.setText('Free space on the setup drive and retry. You can keep using the built-in RC solver.')
                return
        self.cancel_requested=False
        self.buffer=''; self.log.clear(); self.status.setText('Preparing the included tools…'); self.progress.show()
        self.setup_event={}; self.started=time.monotonic(); self.progress.setRange(0,0)
        self.timing.show(); self.update_progress(); self.clock.start()
        self.close_button.setText('Stop setup')
        self.process=QProcess(self); self.process.setProcessChannelMode(QProcess.MergedChannels)
        self.process.readyReadStandardOutput.connect(self.read)
        self.process.finished.connect(self.process_finished)
        self.process.errorOccurred.connect(lambda error:self.failed_start() if error==QProcess.FailedToStart else None)
        args=['--digital-setup']
        if not getattr(sys,'frozen',False): args.insert(0,str(Path(__file__).resolve().parents[1]/'main.py'))
        self.refresh()
        self.process.start(sys.executable,args)

    def read(self):
        if not self.process: return
        self.buffer+=bytes(self.process.readAllStandardOutput()).decode('utf-8',errors='replace')
        while '\n' in self.buffer:
            line,self.buffer=self.buffer.split('\n',1)
            try:
                data=json.loads(line)
                if isinstance(data,dict) and 'progress' in data:
                    event=data['progress']
                    if self.setup_event.get('phase')!=event['phase']:self.rate=ProgressRate()
                    self.setup_event=event; self.update_progress()
                    continue
                if isinstance(data,dict):line=data.get('message',data.get('error',line))
            except ValueError: pass
            self.log.appendPlainText(line)
            self.status.setText(line[:350])
        self.log.document().setMaximumBlockCount(1500)

    def update_progress(self):
        elapsed='Elapsed '+duration(time.monotonic()-self.started)
        if not self.setup_event:
            self.timing.setText(elapsed+' · Estimating time remaining…')
            return
        event=self.setup_event
        fraction=event['done']/event['total'] if event['unit']=='bytes' and event['total'] else 0
        percent=int(100*(event['completed']+fraction)/event['steps'])
        self.progress.setRange(0,100); self.progress.setValue(percent)
        self.progress.setFormat('%p% of setup steps')
        detail=(self.rate.describe(event['done'],event['total'],event['unit'])
                if event['unit'] else 'Time remaining unknown')
        self.timing.setText(event['phase']+' · '+detail+' · '+elapsed)

    def failed_start(self):
        self.log.appendPlainText('The setup worker could not start. Repair the application installation.'); self.process_finished(1)

    def process_finished(self, code, *_):
        if not self.process: return
        self.read(); self.process.deleteLater(); self.process=None
        if code!=0 or self.cancel_requested:
            try:
                if not digital_runtime.cleanup_partial_install():
                    self.log.appendPlainText('Unrecognized partial setup files were retained for safety.')
            except (OSError,ValueError) as exc:
                self.log.appendPlainText('Partial setup cleanup was deferred. Retry setup to reclaim it. '+str(exc))
        if self.cancel_requested:
            self.cancel_pending()
            self.log.appendPlainText('Setup cancelled. The queued run was not started.')
        try:
            from .model import atomic_write
            folder=digital_runtime.state_root(); folder.mkdir(parents=True,exist_ok=True)
            atomic_write(folder/'last-setup.log',self.log.toPlainText())
        except OSError:
            self.log.appendPlainText('The setup log could not be saved. Copy the details from this window before closing it.')
        self.clock.stop(); self.progress.hide(); self.timing.hide(); self.close_button.setText('Close'); self.refresh()
        if self.cancel_requested:
            self.status.setText('Setup cancelled. You can keep editing and start setup again when you are ready.')
            self.changed.emit()
        elif code==0 and digital_runtime.status()['state']=='ready':
            pending=self.pending; self.pending=None; self.pending_cancelled=None; self.next_action.clear()
            self.ready.emit(); self.changed.emit()
            if pending: QTimer.singleShot(0,pending)
        else:
            self.details.setChecked(True)
            self.status.setText('Setup did not complete. See the details below. On Windows, enable Windows Linux support if requested, then retry setup.')
        self.start.setText('Verify again' if digital_runtime.status()['state']=='ready' else 'Set up and verify' if self.cancel_requested else 'Retry setup' if self.log.toPlainText() else 'Set up and verify')

    def enable_wsl(self):
        if os.name!='nt': return
        import ctypes
        import shutil
        executable=shutil.which('wsl.exe')
        if not executable:
            self.status.setText('wsl.exe is unavailable. Install Windows Subsystem for Linux through Windows Features, then retry.'); return
        code=ctypes.windll.shell32.ShellExecuteW(None,'runas',executable,'--install --no-distribution',None,1)
        self.status.setText('Windows will request administrator approval to enable Linux support. Restart Windows if requested, then reopen Studio and retry setup.' if code>32 else 'Windows Linux support was not enabled. You can retry this action.')

    def stop_setup(self):
        self.cancel_pending()
        if not self.process:return False
        self.cancel_requested=True
        self.status.setText('Stopping setup…')
        from .digital_backend import cancel
        active=digital_runtime.state_root()/'active-check.json'
        try:
            folder=Path(json.loads(active.read_text())['directory']); cancel(folder)
        except (OSError,ValueError,KeyError): pass
        self.process.kill(); return True

    def reject(self):
        # Escape rejects a QDialog without going through closeEvent.
        if not self.stop_setup():super().reject()

    def closeEvent(self, event):
        if self.stop_setup():event.ignore()
        else:super().closeEvent(event)


def show(studio, automatic=False, custom=None):
    dialog=getattr(studio,'_digital_setup_dialog',None)
    if dialog is None:
        dialog=DigitalSetupDialog(studio,custom); studio._digital_setup_dialog=dialog
        dialog.ready.connect(lambda:apply_defaults(studio))
        def refresh_workspace():
            window=getattr(studio,'_digital_window',None)
            if window and window.project_id==studio.project['id']: window.shell.refresh()
        dialog.changed.connect(refresh_workspace)
    dialog.custom=custom or (lambda:configure_custom_tools(studio,dialog))
    dialog.refresh(); dialog.show(); dialog.raise_()
    if automatic and digital_runtime.status()['state']=='setup': dialog.setup()
    return dialog


def configure_custom_tools(studio, parent=None):
    from .digital_tools import normalize_executable
    dialog=QDialog(parent or studio); dialog.setWindowTitle('Custom digital tools')
    layout=QVBoxLayout(dialog)
    note=QLabel('Use your own installed tools. Empty paths are discovered on PATH. '
                'Verilator also needs a C++ compiler and make. Your paths are saved when you switch back to Included tools.')
    note.setWordWrap(True); layout.addWidget(note)
    form=QFormLayout(); layout.addLayout(form); edits={}
    for name in digital_runtime.TOOLS:
        edit=QLineEdit(studio.settings.value('engine/'+name,'')); edit.setAccessibleName(name+' executable')
        form.addRow(name,edit); edits[name]=edit
    buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel); layout.addWidget(buttons)
    buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject)
    if dialog.exec():
        for name,edit in edits.items(): studio.settings.setValue('engine/'+name,normalize_executable(edit.text()))
        studio.settings.setValue('digital/toolchain','custom')


def startup(studio):
    from .digital_tools import selection
    if selection(studio.settings)['toolchain']=='custom': return
    info=digital_runtime.status()
    if info['state'] in ('setup','error'):
        dialog=show(studio)
        if info['state']=='setup': dialog.setup()


def ensure(window, continuation, description='your run'):
    """Defer one user request; never run a changed or closed design after setup."""
    from .digital_tools import selection
    from .model import clone
    if selection(window.studio.settings)['toolchain']=='custom' or digital_runtime.status()['state']=='ready':
        return True
    studio=window.studio; project_id=window.project_id; cid=window.cell_id
    captured=clone(window.config)
    stage=window.stage.currentData(); simulator=window.simulator.currentData()
    def cancelled():
        from shiboken6 import isValid
        if (isValid(studio) and isValid(window) and studio.project['id']==project_id
                and getattr(studio,'_digital_window',None) is window):
            window.message.setText('Digital setup cancelled. The requested run was not started. Click Run when you are ready.')
    def resume():
        from shiboken6 import isValid
        if (not isValid(studio) or not isValid(window) or not studio.isVisible()
                or studio.project['id']!=project_id or getattr(studio,'_digital_window',None) is not window):
            return
        expected=clone(captured)
        if 'platform' not in expected:
            runtime=digital_runtime.installed()
            if runtime: expected['platform']=digital_runtime.platform(runtime)
        if (window.cell_id!=cid or window.dirty or window.config!=expected
                or window.stage.currentData()!=stage or window.simulator.currentData()!=simulator):
            window.message.setText('Digital tools are ready. Your design or run selection changed during setup; click Run when you are ready.')
            return
        window.attempt(continuation)
    dialog=show(studio,custom=window.configure_custom_tools)
    info=digital_runtime.status()
    if info['state']!='unavailable' and info.get('reason')!='package_missing':
        dialog.pending=resume; dialog.pending_cancelled=cancelled
        dialog.next_action.setText('After setup, Studio will continue '+description+'.')
    else:
        dialog.pending=None; dialog.pending_cancelled=None; dialog.next_action.clear()
    dialog.refresh()
    window.message.setText('Preparing the included digital tools. Your run will continue after setup.' if info['state']=='setup' else info['message'])
    if info['state']=='setup': dialog.setup()
    return False


def ensure_lesson(guide, continuation):
    """Continue an unchanged digital lesson after Included tools are ready."""
    from .digital_tools import selection
    from .model import clone, digest
    from .student_hub_ui import feedback
    studio=guide.studio
    if selection(studio.settings)['toolchain']=='custom' or digital_runtime.status()['state']=='ready':
        return True
    project=clone(studio.project); lesson_id=guide.lesson['id'];step=guide.active_step
    def current():
        from shiboken6 import isValid
        return (isValid(studio) and isValid(guide) and studio.isVisible()
                and studio.project['id']==project['id'] and guide.lesson
                  and guide.lesson['id']==lesson_id and guide.active_step==step)
    def cancelled():
        if current(): feedback(guide.feedback,'Digital setup cancelled. The lesson was not run. Click Run lesson when you are ready.')
    def resume():
        if not current(): return
        expected=clone(project)
        digital_runtime.defaults(expected)
        # Setup may add the included platform through a normal project commit.
        # Any other design change, including unapplied fields, needs a new Run.
        identity=lambda p:digest({k:v for k,v in p.items() if k not in ('revision','modified')})
        window=getattr(studio,'_digital_window',None)
        if (getattr(studio,'_inspector_dirty',False) or window and window.dirty
                or selection(studio.settings)['toolchain']!='included'
                or identity(studio.project) not in (identity(project),identity(expected))):
            feedback(guide.feedback,'Digital tools are ready. Your lesson changed during setup; click Run lesson when you are ready.')
            return
        guide.call(continuation)
    dialog=show(studio)
    info=digital_runtime.status()
    if info['state']!='unavailable' and info.get('reason')!='package_missing':
        dialog.cancel_pending()
        dialog.pending=resume; dialog.pending_cancelled=cancelled
        dialog.next_action.setText('After setup, Studio will continue this lesson run.')
        feedback(guide.feedback,'Preparing the included digital tools. This lesson will run after setup.')
    else:
        feedback(guide.feedback,info['message'],True)
    dialog.refresh()
    if info['state']=='setup': dialog.setup()
    return False


def apply_defaults(studio):
    from .digital_tools import selection
    if selection(studio.settings)['toolchain']=='custom': return
    from .digital_design import config
    window=getattr(studio,'_digital_window',None)
    if window and window.project_id!=studio.project['id']: window=None
    if window and window.dirty and not window.attempt(window.apply): return
    cid=window.cell_id if window else studio.project.get('digital_cell',studio.project['top'])
    value=config(studio.project,cid)
    if value and 'platform' not in value:
        studio.commit(lambda p:digital_runtime.defaults(p,cid),'Configure included SKY130 digital platform')
        if window: window.load_sources()
