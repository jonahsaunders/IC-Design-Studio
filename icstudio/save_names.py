"""Add a missing file extension without shortening the chosen name or replacing an unseen file."""
from pathlib import Path


def with_extension(parent, name, suffix, *, other=()):
    """Return the complete path, or None when the user keeps an existing file.

    Path.with_suffix would turn "amp v1.2" into "amp v1.icproj", so versions 1.2
    and 1.3 would silently share one file. A recognized extension in other is
    replaced. The save dialog only confirmed the name it returned, so a changed
    name needs its own confirmation.
    """
    path = Path(name)
    if path.suffix.lower() == suffix:
        return path
    stem = path.stem if path.suffix.lower() in other else path.name
    path = path.with_name(stem+suffix)
    if path.exists():
        from PySide6.QtWidgets import QMessageBox
        if QMessageBox.question(parent, 'Replace file?', path.name+' already exists. Replace it?',
                                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            return None
    return path
