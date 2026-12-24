"""Nonmodal 3D snapshot of the active layout; never edits project geometry."""
from PySide6.QtCore import QPointF, QSignalBlocker, Qt, QTimer
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (QAbstractItemView, QButtonGroup, QCheckBox,
                               QComboBox, QDialog, QDoubleSpinBox, QFormLayout, QFrame, QGridLayout,
                               QHBoxLayout, QHeaderView, QLabel, QPushButton,
                               QScrollArea, QSplitter, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget)

from .layout_3d import build_mesh
from .layout_3d_view import OpenGLView, PRESETS, SoftwareView, opengl_available
from .view_screenshot import save_view_screenshot, screenshot_name


def display_spin(low, high, value, decimals, step, suffix):
    spin = QDoubleSpinBox()
    spin.setDecimals(decimals)
    spin.setRange(low, high)
    spin.setSingleStep(step)
    spin.setSuffix(suffix)
    spin.setKeyboardTracking(False)
    spin.setValue(value)
    return spin


class Toolbar(QWidget):
    """One row of controls that moves its middle group below when space is short."""
    def __init__(self):
        super().__init__()
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(14, 9, 14, 9)
        self.grid.setSpacing(8)
        self.grid.setColumnStretch(0, 1)
        self.grid.setColumnStretch(2, 1)
        self.groups = []
        for column, side in enumerate((Qt.AlignLeft, Qt.AlignHCenter, Qt.AlignRight)):
            group = QWidget()
            row = QHBoxLayout(group)
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(8)
            self.grid.addWidget(group, 0, column, side)
            self.groups.append(group)
        self.stacked = False

    def arrange(self):
        margins = self.grid.contentsMargins()
        edges, gap = margins.left() + margins.right(), self.grid.horizontalSpacing()
        left, middle, right = (group.sizeHint().width() for group in self.groups)
        # Text size decides the width, so a fixed limit would clip some systems.
        self.setMinimumWidth(edges + max(left + gap + right, middle))
        stacked = self.width() < edges + left + middle + right + 2 * gap
        if stacked != self.stacked:
            self.stacked = stacked
            self.grid.removeWidget(self.groups[1])
            place = (1, 0, 1, 3) if stacked else (0, 1, 1, 1)
            self.grid.addWidget(self.groups[1], *place, Qt.AlignHCenter)

    def showEvent(self, event):
        super().showEvent(event)
        self.arrange()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.arrange()


class Layout3DDialog(QDialog):
    def __init__(self, studio):
        super().__init__(studio)
        self.studio, self.snapshot, self.mesh = studio, None, None
        self.setWindowTitle('3D Layout Viewer')
        self.setWindowFlag(Qt.WindowMaximizeButtonHint)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.resize(1180, 720)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self.make_toolbar())

        self.split = QSplitter()
        self.split.setChildrenCollapsible(False)
        self.split.setHandleWidth(5)
        self.view_host = QWidget()
        canvas = QVBoxLayout(self.view_host)
        canvas.setContentsMargins(0, 0, 0, 0)
        canvas.setSpacing(0)
        self.view_layout = canvas
        self.view = OpenGLView() if opengl_available() else SoftwareView()
        self.view.direction_changed.connect(self.update_direction)
        canvas.addWidget(self.view, 1)
        if isinstance(self.view, OpenGLView):
            self.view.failed.connect(self.use_software)

        footer = QWidget()
        footer.setObjectName('layout3DFooter')
        footer_layout = QVBoxLayout(footer)
        footer_layout.setContentsMargins(14, 8, 14, 9)
        footer_layout.setSpacing(4)
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.PlainText)
        self.status.setTextInteractionFlags(Qt.TextSelectableByMouse)
        footer_layout.addWidget(self.status)
        footer_row = QHBoxLayout()
        hint = QLabel('Drag or arrows to orbit · Shift to pan · Scroll, pinch or +/− to zoom')
        hint.setObjectName('layout3DDetail')
        hint.setWordWrap(True)
        footer_row.addWidget(hint, 1)
        self.backend = QLabel()
        self.backend.setObjectName('layout3DDetail')
        footer_row.addWidget(self.backend)
        footer_layout.addLayout(footer_row)
        canvas.addWidget(footer)

        self.split.addWidget(self.view_host)
        self.inspector = self.make_inspector()
        self.split.addWidget(self.inspector)
        self.split.setStretchFactor(0, 1)
        self.split.setSizes([840, 330])
        self.inspector_button.toggled.connect(self.inspector.setVisible)
        root.addWidget(self.split, 1)

        self.timer = QTimer(self)
        self.timer.setInterval(500)
        self.timer.timeout.connect(self.check_stale)
        self.timer.start()
        self.backend_note()
        self.region.currentIndexChanged.connect(self.refresh_mesh)
        self.refresh_mesh()
        self.view.setFocus()
        QTimer.singleShot(250, self.check_context)

    def button(self, title, tip):
        button = QPushButton(title)
        button.setAutoDefault(False)
        button.setToolTip(tip)
        button.setAccessibleDescription(tip)
        button.setMinimumHeight(28)
        return button

    def make_toolbar(self):
        toolbar = Toolbar()
        toolbar.setObjectName('layout3DToolbar')
        # A QWidget subclass draws its style sheet background only on request.
        toolbar.setAttribute(Qt.WA_StyledBackground)
        left, middle, right = (group.layout() for group in toolbar.groups)
        self.region = QComboBox()
        self.region.setAccessibleName('Snapshot region')
        self.region.addItems(['Whole active cell', 'Current 2D viewport'])
        self.region.setToolTip('Choose which part of the layout to capture')
        left.addWidget(self.region)
        self.refresh_button = self.button('Refresh', 'Update the snapshot from the active layout')
        self.refresh_button.clicked.connect(self.refresh_mesh)
        left.addWidget(self.refresh_button)

        segments = QWidget()
        segments.setObjectName('layout3DCamera')
        row = QHBoxLayout(segments)
        row.setContentsMargins(3, 3, 3, 3)
        row.setSpacing(2)
        self.directions = QButtonGroup(self)
        self.camera_buttons = {}
        for key, name in enumerate(PRESETS, start=1):
            button = self.button(name, f'{name} view ({key})')
            button.setAccessibleName(f'{name} view')
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, direction=name: self.view.preset(direction))
            self.directions.addButton(button)
            self.camera_buttons[name] = button
            row.addWidget(button)
        self.update_direction('Isometric')
        middle.addWidget(segments)
        fit = self.button('Fit', 'Center and fit visible geometry (F)')
        fit.clicked.connect(lambda: self.view.fit())
        middle.addWidget(fit)
        self.inspector_button = self.button('Layers', 'Show or hide the layer inspector')
        self.inspector_button.setCheckable(True)
        self.inspector_button.setChecked(True)
        right.addWidget(self.inspector_button)
        self.save_button = self.button('Screenshot…', 'Save a high-resolution PNG of the current view')
        self.save_button.clicked.connect(self.save_image)
        right.addWidget(self.save_button)
        return toolbar

    def make_inspector(self):
        side = QWidget()
        side.setMinimumWidth(304)
        controls = QVBoxLayout(side)
        controls.setContentsMargins(14, 12, 14, 12)
        controls.setSpacing(8)

        layer_header = QHBoxLayout()
        title = QLabel('Layer Stack')
        title.setObjectName('layout3DHeading')
        layer_header.addWidget(title, 1)
        self.show_all = self.button('Show All', 'Restore visibility for every layer')
        self.show_all.clicked.connect(self.show_all_layers)
        layer_header.addWidget(self.show_all)
        controls.addLayout(layer_header)
        self.populated_only = QCheckBox('Populated layers only')
        self.populated_only.setChecked(True)
        self.populated_only.setToolTip('List layers that contain geometry in this snapshot')
        self.populated_only.toggled.connect(self.populate_layers)
        controls.addWidget(self.populated_only)

        self.table = QTableWidget(0, 2)
        self.table.setAccessibleName('Layer visibility and height source')
        self.table.setHorizontalHeaderLabels(['Layer', 'Height Source'])
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(27)
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(110)
        self.table.itemChanged.connect(self.visibility_changed)
        self.table.currentCellChanged.connect(self.update_layer_editor)
        controls.addWidget(self.table, 1)

        self.layer_title = QLabel('Layer Dimensions')
        self.layer_title.setObjectName('layout3DHeading')
        self.layer_title.setTextFormat(Qt.PlainText)
        self.layer_title.setWordWrap(True)
        controls.addWidget(self.layer_title)
        heights = QFormLayout()
        self.base_spin = display_spin(-100000., 100000., 0., 3, .1, ' µm')
        self.thickness_spin = display_spin(.001, 100000., .2, 3, .1, ' µm')
        self.base_spin.setAccessibleName('Selected layer base elevation in micrometres')
        self.thickness_spin.setAccessibleName('Selected layer thickness in micrometres')
        self.base_spin.valueChanged.connect(lambda value: self.edit_height('z_um', value))
        self.thickness_spin.valueChanged.connect(lambda value: self.edit_height('thickness_um', value))
        heights.addRow('Base elevation', self.base_spin)
        heights.addRow('Thickness', self.thickness_spin)
        controls.addLayout(heights)
        self.stack_note = QLabel()
        self.stack_note.setObjectName('layout3DDetail')
        self.stack_note.setTextFormat(Qt.PlainText)
        self.stack_note.setWordWrap(True)
        controls.addWidget(self.stack_note)

        controls.addStretch()
        display_header = QHBoxLayout()
        display_title = QLabel('Stack Display')
        display_title.setObjectName('layout3DHeading')
        display_header.addWidget(display_title, 1)
        self.reset_button = self.button('Reset Stack', 'Restore layer heights, visibility, scale and gap for this snapshot')
        self.reset_button.clicked.connect(self.reset_stack)
        display_header.addWidget(self.reset_button)
        controls.addLayout(display_header)
        display = QFormLayout()
        self.z_scale_spin = display_spin(.1, 100., 1., 2, .5, '×')
        self.explode_spin = display_spin(0., 1000., 0., 2, .5, ' µm')
        self.z_scale_spin.setAccessibleName('Vertical scale')
        self.explode_spin.setAccessibleName('Explode gap in micrometres')
        self.z_scale_spin.valueChanged.connect(lambda value: self.set_display('z_scale', value))
        self.explode_spin.valueChanged.connect(lambda value: self.set_display('explode', value))
        display.addRow('Vertical scale', self.z_scale_spin)
        display.addRow('Explode gap', self.explode_spin)
        controls.addLayout(display)
        # Larger system text must not stop the window from fitting a small screen.
        scroll = QScrollArea()
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setWidgetResizable(True)
        scroll.setWidget(side)
        scroll.setMinimumWidth(304 + scroll.verticalScrollBar().sizeHint().width())
        return scroll

    def update_direction(self, direction):
        self.directions.setExclusive(False)
        for name, button in self.camera_buttons.items():
            button.setChecked(name == direction)
        self.directions.setExclusive(True)

    def backend_note(self, reason=''):
        software = isinstance(self.view, SoftwareView)
        self.backend.setText('Software Preview' if software else 'OpenGL')
        note = ('Intersecting solids may show face-order artifacts.' if software
                else 'Depth-buffered rendering')
        self.backend.setToolTip(f'{note}\n{reason}' if reason else note)

    def check_context(self):
        if isinstance(self.view, OpenGLView) and self.isVisible() and not self.view.isValid():
            self.use_software('No usable OpenGL widget context.')

    def use_software(self, reason):
        if getattr(self, '_released', False) or isinstance(self.view, SoftwareView):
            return
        old = self.view
        focused = old.hasFocus()
        self.view = SoftwareView(self.view_host)
        self.view.direction_changed.connect(self.update_direction)
        self.view.set_mesh(self.mesh, refit=False)
        self.view.copy_camera(old)
        self.view_layout.replaceWidget(old, self.view)
        old.hide()
        self.view.show()
        if focused:
            self.view.setFocus()
        old.cleanup()
        old.deleteLater()
        self.backend_note(reason)

    def current_revision(self):
        p = self.studio.project
        return p['id'], p['revision'], self.studio.cid

    def check_stale(self):
        if self.snapshot:
            reason = ''
            if self.snapshot != self.current_revision():
                reason = 'Layout changed'
            elif self.mesh.cropped and self.region_key[-1] != self.crop_box():
                reason = '2D viewport changed'
            message = self.snapshot_summary
            if reason:
                message = (f'{self.snapshot_cell_name} · r{self.snapshot[1]} · {reason}. '
                           'Refresh to update the snapshot.')
            if self.status.text() != message:
                self.status.setText(message)

    def crop_box(self):
        canvas = self.studio.layout
        a = canvas.model(QPointF(0, 0))
        b = canvas.model(QPointF(canvas.width(), canvas.height()))
        return a.x(), a.y(), b.x(), b.y()

    def refresh_mesh(self):
        project = self.studio.project
        pdk = project['pdk']
        stack_key = (project['id'], repr(pdk.get('stack_3d')), repr(pdk['layers']))
        previous = {}
        if self.mesh and self.stack_key == stack_key:
            previous = {layer.name: layer for layer in self.mesh.layers}
        box = self.crop_box() if self.region.currentIndex() == 1 else None
        try:
            mesh = build_mesh(project, self.studio.cid, box)
        except (ValueError, RuntimeError) as exc:
            self.mesh, self.snapshot = None, None
            self.view.set_mesh(None)
            self.populate_layers()
            self.save_button.setEnabled(False)
            self.status.setText(str(exc))
            return False

        self.default_heights = [(layer.z_um, layer.thickness_um, layer.illustrative)
                                for layer in mesh.layers]
        for layer in mesh.layers:
            old = previous.get(layer.name)
            if old:
                layer.z_um, layer.thickness_um = old.z_um, old.thickness_um
                layer.visible, layer.illustrative = old.visible, old.illustrative
                layer.custom = old.custom

        region_key = (stack_key, self.studio.cid, box)
        keep_camera = (self.mesh and self.mesh.triangle_count and
                       self.region_key == region_key)
        self.mesh, self.stack_key, self.region_key = mesh, stack_key, region_key
        self.snapshot = self.current_revision()
        self.snapshot_cell_name = self.studio.cell['name']
        self.view.set_mesh(mesh, refit=not keep_camera)
        self.populate_layers()
        self.save_button.setEnabled(bool(mesh.triangle_count))
        x0, y0, x1, y1 = mesh.bounds_um
        detail = (f'{mesh.shape_count:,} shapes · {mesh.triangle_count:,} triangles · '
                  f'{x1-x0:.3f} × {y1-y0:.3f} µm' if mesh.triangle_count
                  else 'No geometry in this region')
        region = ' · Cropped to 2D viewport' if mesh.cropped else ''
        self.snapshot_summary = f'{self.snapshot_cell_name} · r{self.snapshot[1]} · {detail}{region}'
        self.check_stale()
        return True

    def selected_item(self):
        return self.table.item(self.table.currentRow(), 0)

    def populate_layers(self):
        item = self.selected_item()
        selected_name = item.text() if item else None
        layers = self.mesh.layers if self.mesh else []
        rows = [(i, layer) for i, layer in enumerate(layers)
                if layer.triangles or not self.populated_only.isChecked()]
        with QSignalBlocker(self.table):
            self.table.setRowCount(0)
            self.table.setRowCount(len(rows))
            selected_row = 0
            for row, (i, layer) in enumerate(rows):
                item = QTableWidgetItem(layer.name)
                item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsUserCheckable | Qt.ItemIsSelectable)
                item.setCheckState(Qt.Checked if layer.visible else Qt.Unchecked)
                item.setData(Qt.UserRole, i)
                color = QPixmap(10, 10)
                color.fill(QColor(layer.color))
                item.setIcon(QIcon(color))
                item.setToolTip(f'{len(layer.triangles):,} triangles')
                self.table.setItem(row, 0, item)
                basis = QTableWidgetItem('Custom' if layer.custom else
                                         'Illustrative' if layer.illustrative else 'PDK')
                basis.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                self.table.setItem(row, 1, basis)
                if layer.name == selected_name:
                    selected_row = row
            if rows:
                self.table.setCurrentCell(selected_row, 0)
        row_height = self.table.verticalHeader().defaultSectionSize()
        header_height = self.table.horizontalHeader().sizeHint().height()
        self.table.setMaximumHeight(max(self.table.minimumHeight(), header_height + len(rows) * row_height + 2))
        self.update_layer_editor()
        self.update_layer_status()
        self.reset_button.setEnabled(bool(self.mesh))
        self.z_scale_spin.setEnabled(bool(self.mesh))
        self.explode_spin.setEnabled(bool(self.mesh))

    def update_layer_editor(self, *_):
        item = self.selected_item()
        self.base_spin.setEnabled(item is not None)
        self.thickness_spin.setEnabled(item is not None)
        self.layer_title.setText(item.text() + ' Dimensions' if item else 'Layer Dimensions')
        if item:
            layer = self.mesh.layers[item.data(Qt.UserRole)]
            with QSignalBlocker(self.base_spin), QSignalBlocker(self.thickness_spin):
                self.base_spin.setValue(layer.z_um)
                self.thickness_spin.setValue(layer.thickness_um)
        else:
            self.base_spin.clear()
            self.thickness_spin.clear()

    def update_layer_status(self):
        layers = self.mesh.layers if self.mesh else []
        self.show_all.setEnabled(any(not layer.visible for layer in layers))
        populated = [layer for layer in layers if layer.triangles]
        if not self.mesh:
            note = ''
        elif not populated and self.populated_only.isChecked():
            note = 'No populated layers in this region.'
        elif any(layer.custom for layer in layers):
            note = 'Custom heights apply only to this viewer.'
        elif any(layer.illustrative for layer in populated or layers):
            note = 'Illustrative heights show layer order only.'
        else:
            note = 'PDK height source: ' + (self.mesh.source or 'unspecified')
        self.stack_note.setText(note)
        self.stack_note.setVisible(bool(note))

    def visibility_changed(self, item):
        if self.mesh and item.column() == 0:
            self.mesh.layers[item.data(Qt.UserRole)].visible = item.checkState() == Qt.Checked
            self.update_layer_status()
            self.view.update()

    def show_all_layers(self):
        for layer in self.mesh.layers:
            layer.visible = True
        self.populate_layers()
        self.view.update()

    def edit_height(self, name, value):
        item = self.selected_item()
        if item:
            layer = self.mesh.layers[item.data(Qt.UserRole)]
            setattr(layer, name, value)
            layer.illustrative = layer.custom = True
            self.table.item(item.row(), 1).setText('Custom')
            self.update_layer_status()
            self.view.update()

    def set_display(self, attr, value):
        setattr(self.view, attr, value)
        self.view.update()

    def reset_stack(self):
        if self.mesh:
            for layer, defaults in zip(self.mesh.layers, self.default_heights):
                layer.z_um, layer.thickness_um, layer.illustrative = defaults
                layer.custom, layer.visible = False, True
            self.z_scale_spin.setValue(1.)
            self.explode_spin.setValue(0.)
            self.populate_layers()
            self.view.update()

    def save_image(self):
        return save_view_screenshot(self, self.view.screenshot_image,
                                    screenshot_name(self.snapshot_cell_name, 'layout-3d'),
                                    'Save 3D layout screenshot')

    def release_view(self):
        if getattr(self, '_released', False):
            return
        self._released = True
        self.timer.stop()
        if isinstance(self.view, OpenGLView):
            self.view.cleanup()
        if getattr(self.studio, '_layout_3d_dialog', None) is self:
            self.studio._layout_3d_dialog = None

    def done(self, result):
        # Escape/reject uses done() without sending a closeEvent.
        self.release_view()
        super().done(result)

    def closeEvent(self, event):
        self.release_view()
        super().closeEvent(event)


def show(studio):
    dialog = getattr(studio, '_layout_3d_dialog', None)
    if dialog is None:
        dialog = Layout3DDialog(studio)
        studio._layout_3d_dialog = dialog
    dialog.show()
    dialog.raise_()
    dialog.activateWindow()
    return dialog
