"""Native controls shared by measurement, history and import windows."""
import sys
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (QDialogButtonBox, QFormLayout, QHeaderView, QLabel,
                               QMenu, QToolButton, QVBoxLayout)
from .analog_widgets import table


def content(dialog, title, size, sheet=False):
    dialog.setWindowTitle(title)
    available=dialog.screen().availableGeometry()
    dialog.resize(min(size[0],available.width()-32),min(size[1],available.height()-64))
    if sheet and dialog.parentWidget():
        dialog.setWindowModality(Qt.WindowModal)
        if sys.platform=='darwin':
            dialog.setWindowFlags((dialog.windowFlags() & ~Qt.WindowType.WindowType_Mask) | Qt.Sheet)
    layout=QVBoxLayout(dialog)
    layout.setContentsMargins(20,18,20,16)
    layout.setSpacing(12)
    return layout


def heading(text):
    label=QLabel(text)
    font=label.font()
    font.setWeight(QFont.DemiBold)
    label.setFont(font)
    return label


def form():
    layout=QFormLayout()
    layout.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
    layout.setRowWrapPolicy(QFormLayout.WrapLongRows)
    layout.setVerticalSpacing(7)
    return layout


def notice():
    label=QLabel()
    label.setWordWrap(True)
    label.setTextFormat(Qt.PlainText)
    label.setTextInteractionFlags(Qt.TextSelectableByMouse|Qt.TextSelectableByKeyboard)
    return label


def finish(dialog, layout, title, callback):
    buttons=QDialogButtonBox(QDialogButtonBox.Cancel,parent=dialog)
    buttons.button(QDialogButtonBox.Cancel).setAutoDefault(False)
    primary=buttons.addButton(title,QDialogButtonBox.AcceptRole)
    primary.setProperty('role','primary')
    buttons.accepted.connect(callback)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)
    primary.setAutoDefault(True)
    primary.setDefault(True)
    return primary


def result_table(headers):
    widget=table(headers)
    widget.setAlternatingRowColors(True)
    widget.setShowGrid(False)
    widget.horizontalHeader().setDefaultAlignment(Qt.AlignLeft|Qt.AlignVCenter)
    widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
    return widget


def action_menu(title,items,guard):
    button=QToolButton()
    button.setText(title);button.setAccessibleName(title)
    button.setToolButtonStyle(Qt.ToolButtonTextOnly)
    button.setPopupMode(QToolButton.InstantPopup)
    menu=QMenu(button)
    for label,fn in items:
        action=menu.addAction(label)
        action.triggered.connect(lambda checked=False,fn=fn:guard(fn))
    button.setMenu(menu)
    return button
