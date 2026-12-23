"""Named desktop arrangements, command shortcuts and schematic readability."""
from PySide6.QtCore import Qt, QSignalBlocker
from PySide6.QtGui import QAction, QKeySequence, QShortcut
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QFormLayout,
    QKeySequenceEdit, QLabel, QPushButton, QSpinBox, QVBoxLayout)
from shiboken6 import isValid
from .model import digest


def commands(studio):
    result = {}
    for menu, action in studio._commands:
        if not isValid(action) or action.isSeparator() or action.menu() or not action.text():
            continue
        name = menu + ' / ' + action.text().replace('&', '')
        if name in result and result[name] is not action:
            result[name] = None
        else:
            result[name] = action
    return {name: action for name, action in sorted(result.items()) if action is not None}


def conflict(studio, chosen, sequence):
    if sequence.isEmpty():
        return ''
    def matches(key):
        return (not key.isEmpty() and
                (key.matches(sequence) != QKeySequence.SequenceMatch.NoMatch or
                 sequence.matches(key) != QKeySequence.SequenceMatch.NoMatch))
    for other in studio.findChildren(QAction):
        if other is not chosen and any(matches(k) for k in other.shortcuts()):
            return other.text() or 'another command'
    for shortcut in studio.findChildren(QShortcut):
        if matches(shortcut.key()):
            return shortcut.objectName() or 'an editor shortcut'
    return ''


class WorkspaceProfiles:
    def __init__(self, studio):
        from .design_review_ui import DesignReview
        self.s = s = studio
        self.review = DesignReview(s)
        s.addDockWidget(Qt.RightDockWidgetArea, self.review)
        self.review.hide()
        self.mode = QComboBox()
        self.mode.setAccessibleName('Workspace mode')
        self.mode.addItems(['Learn', 'Design', 'Professional'])
        self.mode.setCurrentIndex(1)
        s.app_workspaces.navigation.addWidget(self.mode)
        self.active = 'Design'
        self.mode.activated.connect(lambda *_:s.guard(lambda:self.switch(self.mode.currentText())))
        s.app_workspaces.currentChanged.connect(self.tab_changed)
        menu = s.task_menus['Window']
        s.action(menu, 'Design review…', self.show_review)
        def open_lab(index=0):
            from .engineering_dock import show
            return show(s,index)
        s.action(menu, 'Engineering workspace…', open_lab)
        s.action(menu, 'Find cell, device or net…', lambda:open_lab().find())
        s.action(menu, 'Split schematic, layout and results', lambda:open_lab().split())
        s.action(s.task_menus['Simulate'], 'Compare matched amplifier pair…', lambda:open_lab(1))
        s.action(s.task_menus['Simulate'], 'Inspect RF or mixed-signal result…', lambda:open_lab(3).signals())
        s.action(s.task_menus['Design'], 'Review device placement…', lambda:open_lab(2).scan())
        s.action(menu, 'Save project workspace', self.save_project_view)
        s.action(menu, 'Restore project workspace', self.restore_project_view)
        s.action(menu, 'Shortcuts and schematic labels…', self.preferences)
        from .studio_session import Session
        s.session = Session(s)
        s.reindex_commands()
        self.actions = commands(s)
        self.defaults = {k: a.shortcuts() for k, a in self.actions.items()}
        self.scale(s.settings.value('workspace/labelSize', 115, type=int))
        for name, action in self.actions.items():
            key = 'workspace/key/' + digest(name)
            if s.settings.contains(key):
                seq = QKeySequence.fromString(s.settings.value(key, ''), QKeySequence.PortableText)
                if not conflict(s, action, seq):
                    action.setShortcut(seq)
        saved = s.settings.value('workspace/profile', 'Design')
        if saved in ('Professional','Design'):
            self.active = saved
            self.mode.setCurrentText(saved)
            # Core restores the general state before adding this dock.
            s.restoreDockWidget(self.review)
            self.review.setVisible(s.settings.value('workspace/reviewVisible', False, type=bool))

    def tab_changed(self, index):
        with QSignalBlocker(self.mode):
            self.mode.setCurrentText('Learn' if index == 1 else self.active)

    def save_project_view(self):
        s = self.s
        key = 'projectView/' + s.project['id']
        s.settings.setValue(key+'/state',s.saveState(3))
        s.settings.setValue(key+'/mode',s.mode_combo.currentIndex())
        s.settings.setValue(key+'/lab',hasattr(s,'engineering_dock') and not s.engineering_dock.isHidden())
        s.statusBar().showMessage('Saved panel arrangement for this project.',4000)

    def restore_project_view(self):
        s = self.s
        s.finish_workspace_startup()
        key = 'projectView/' + s.project['id']
        state = s.settings.value(key+'/state')
        if not state:
            raise ValueError('Save a workspace for this project first.')
        if s.settings.value(key+'/lab',False,type=bool):
            from .engineering_dock import show
            show(s)
        if not s.restoreState(state,3):
            raise ValueError('The saved workspace cannot be restored.')
        s.mode_combo.setCurrentIndex(s.settings.value(key+'/mode',0,type=int))
        from PySide6.QtWidgets import QApplication,QDockWidget
        from .window_geometry import keep_visible
        for dock in s.findChildren(QDockWidget):
            if not dock.isFloating():
                continue
            if not any(screen.availableGeometry().intersects(dock.frameGeometry()) for screen in QApplication.screens()):
                dock.setFloating(False)
            else:
                keep_visible(dock)

    def show_review(self):
        self.s.show_design_workspace()
        self.review.show()
        self.review.raise_()

    def remember(self):
        s = self.s
        if s.app_workspaces.currentIndex() == 0:
            s.settings.setValue('workspace/profile', self.active)
            s.settings.setValue('workspace/reviewVisible', not self.review.isHidden())
            s.settings.setValue('workspace/state/' + self.active, s.saveState(2))

    def switch(self, target):
        s = self.s
        s.finish_workspace_startup()
        if target == 'Learn':
            s.app_workspaces.setCurrentIndex(1)
            return
        s.show_design_workspace()
        if target == self.active:
            self.tab_changed(0)
            return
        if not s.flush_inspector() or not s.leave_digital_workspace():
            self.tab_changed(0)
            return
        self.remember()
        self.active = target
        state = s.settings.value('workspace/state/' + target)
        if not state or not s.restoreState(state, 2):
            s.apply_workspace_preset('Simulation' if target == 'Professional' else 'Schematic')
            self.review.setVisible(target == 'Professional')
        self.tab_changed(0)
        self.remember()

    def scale(self, size):
        self.s.schematic.design_text_scale = max(100, min(175, size)) / 100
        self.s.schematic.update()

    def preferences(self):
        s = self.s
        dialog = QDialog(s)
        dialog.setWindowTitle('Shortcuts and schematic labels')
        layout = QVBoxLayout(dialog)
        form = QFormLayout()
        layout.addLayout(form)
        scale = QSpinBox()
        scale.setRange(100,175)
        scale.setSuffix('%')
        scale.setValue(round(s.schematic.design_text_scale * 100))
        form.addRow('Schematic &labels',scale)
        choice = QComboBox()
        choice.setEditable(False)
        self.actions = {k: a for k, a in self.actions.items() if isValid(a)}
        choice.addItems(list(self.actions))
        form.addRow('&Command',choice)
        editor = QKeySequenceEdit()
        form.addRow('&Shortcut',editor)
        restore = QPushButton('Use original shortcut')
        form.addRow(restore)
        status = QLabel('Choose a command and record a shortcut. Save applies this command and label size.')
        status.setWordWrap(True)
        layout.addWidget(status)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        layout.addWidget(buttons)
        def refresh():
            editor.setKeySequence(self.actions[choice.currentText()].shortcut())
        def reset():
            keys = self.defaults[choice.currentText()]
            editor.setKeySequence(keys[0] if keys else QKeySequence())
        def save():
            name, seq = choice.currentText(), editor.keySequence()
            action = self.actions[name]
            other = conflict(s, action, seq) if seq != action.shortcut() else ''
            if other:
                status.setText('Already in use by ' + other)
                return
            if seq != action.shortcut():
                action.setShortcut(seq)
                s.settings.setValue('workspace/key/' + digest(name), seq.toString(QKeySequence.PortableText))
                s.reindex_commands()
            self.scale(scale.value())
            s.settings.setValue('workspace/labelSize', scale.value())
            dialog.accept()
        choice.currentTextChanged.connect(lambda *_:refresh())
        restore.clicked.connect(reset)
        buttons.accepted.connect(save)
        buttons.rejected.connect(dialog.reject)
        refresh()
        dialog.exec()
