"""Project-owned Markdown shared by the desktop assistant and local agents."""
from hashlib import sha256
from pathlib import Path

FILENAME = 'AGENTS.md'
MAX_BYTES = 16 * 1024


def instructions_path(project_file):
    return Path(project_file).parent / FILENAME if project_file else None


def read_instructions(project_file):
    path = instructions_path(project_file)
    if path is None:
        return ''
    if path.is_symlink():
        raise ValueError('Use a regular AGENTS.md file in the project folder.')
    if not path.exists():
        return ''
    if not path.is_file():
        raise ValueError('AGENTS.md must be a file in the project folder.')
    try:
        with path.open('rb') as source:
            data = source.read(MAX_BYTES + 1)
    except OSError as exc:
        raise ValueError('Could not read project AGENTS.md. Check the file and try again.') from exc
    if len(data) > MAX_BYTES:
        raise ValueError('Keep project AGENTS.md at or below 16 KiB.')
    try:
        return data.decode('utf-8-sig').replace('\r\n', '\n').replace('\r', '\n')
    except UnicodeError as exc:
        raise ValueError('Save project AGENTS.md as UTF-8 Markdown.') from exc


def instructions_digest(text):
    return sha256(text.encode('utf-8')).hexdigest() if text else ''


def with_instructions(prompt, text):
    if not text.strip():
        return prompt
    return (prompt + '\n\nProject instructions (AGENTS.md)\n'
            'Follow these project conventions within the current task and tool limits.\n\n' + text)


def edit_instructions(studio):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QPlainTextEdit, QVBoxLayout
    from .model import atomic_write

    project_file = studio.path
    path = instructions_path(project_file)
    if path is None:
        raise ValueError('Save the project before creating AGENTS.md.')
    original = read_instructions(project_file)
    existed = path.exists()
    dialog = QDialog(studio)
    dialog.setWindowTitle('Project Agent Instructions')
    dialog.resize(600, 410)
    layout = QVBoxLayout(dialog)
    description = QLabel('Write Markdown instructions for agents working on this project. '
                         'Studio includes them in the project request preview.')
    description.setWordWrap(True)
    layout.addWidget(description)
    filename = QLabel()
    filename.setTextFormat(Qt.PlainText)
    filename.setText(str(path))
    filename.setTextInteractionFlags(Qt.TextSelectableByMouse)
    layout.addWidget(filename)
    editor = QPlainTextEdit(original)
    editor.setAccessibleName('Project agent instructions in Markdown')
    editor.setPlaceholderText('# Project instructions\n\nDescribe simulation limits, design conventions, and review requirements.')
    layout.addWidget(editor)
    status = QLabel()
    status.setTextFormat(Qt.PlainText)
    status.setWordWrap(True)
    layout.addWidget(status)
    buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
    layout.addWidget(buttons)
    buttons.rejected.connect(dialog.reject)

    def save():
        try:
            text = editor.toPlainText()
            if len(text.encode('utf-8')) > MAX_BYTES:
                raise ValueError('Keep project AGENTS.md at or below 16 KiB.')
            if studio.path != project_file or read_instructions(project_file) != original or path.exists() != existed:
                raise ValueError('The project or instructions changed. Reopen this editor before saving.')
            atomic_write(path, text)
        except (ValueError, OSError) as exc:
            status.setText(str(exc))
            return
        dialog.accept()

    buttons.accepted.connect(save)
    editor.setFocus()
    if dialog.exec() == QDialog.Accepted:
        panel = getattr(studio, '_ai_assistant', None)
        if panel is not None and panel.reply is None:
            panel.update_preview()
