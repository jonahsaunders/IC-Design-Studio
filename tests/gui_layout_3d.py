"""Exercise 3D controls, rendering, snapshot lifecycle and a million-instance crop."""
import argparse
import json
import os
from pathlib import Path
import sys
import traceback


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--require-opengl', action='store_true')
    args = parser.parse_args()
    out = args.out.resolve();out.mkdir(parents=True, exist_ok=True)
    os.environ['XDG_CONFIG_HOME'] = str(out/'profile/config')
    os.environ['XDG_DATA_HOME'] = str(out/'profile/data')
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from PySide6.QtCore import QPoint, QPointF, QSettings, Qt
    from PySide6.QtGui import QImage, QNativeGestureEvent, QPointingDevice, QWheelEvent
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
    from unittest.mock import patch
    from icstudio.gui import Studio
    from icstudio.layout import rect
    from icstudio.layout_3d_view import OpenGLView, BACKGROUND
    from icstudio.view_screenshot import screenshot_name, screenshot_size
    from icstudio.model import digest, example
    from test_layout_3d import fixture
    QSettings.setDefaultFormat(QSettings.IniFormat)
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(out/'profile/settings'))
    app = QApplication([]);app.setStyle('Fusion')
    errors = []
    def record_error(kind, value, tb):
        errors.append(''.join(traceback.format_exception(kind, value, tb)))
        sys.__excepthook__(kind, value, tb)
    sys.excepthook = record_error
    studio = Studio(recover=False);studio.maybe_save = lambda: True
    studio.live_check.setChecked(False);studio.show()
    checks = []
    try:
        p = fixture();studio.set_project(p)
        before = digest(studio.project)
        actions = [a for a in studio.task_menus['Layout'].actions() if a.text() == '3D layout viewer…']
        assert len(actions) == 1
        actions[0].trigger();QTest.qWait(350)
        dialog = studio._layout_3d_dialog
        assert dialog is studio.layout_3d_dialog()
        view = dialog.view
        if args.require_opengl:
            assert isinstance(view, OpenGLView), dialog.backend.text() + ': ' + dialog.backend.toolTip()
            assert view.isValid() and not view.error, view.error
        assert dialog.camera_buttons['Isometric'].isChecked()
        dialog.camera_buttons['Top'].click();QTest.qWait(60)
        assert view.direction == 'Top' and dialog.camera_buttons['Top'].isChecked()
        image = view.grabFramebuffer() if isinstance(view, OpenGLView) else view.grab().toImage()
        # The ring's hole must remain background at its center in a top view.
        matrix = view.matrix()
        from PySide6.QtGui import QVector3D, QColor
        origin = dialog.mesh.origin_um
        pt = matrix.map(QVector3D(5-origin[0], 4-origin[1], 0))
        x, y = round((pt.x()+1)*image.width()/2), round((1-pt.y())*image.height()/2)
        assert image.pixelColor(x,y).name() == BACKGROUND.name(), image.pixelColor(x,y).name()
        # Verify actual colored geometry, not only the canvas and text.
        pt = matrix.map(QVector3D(5-origin[0], 1-origin[1], 0))
        x, y = round((pt.x()+1)*image.width()/2), round((1-pt.y())*image.height()/2)
        assert image.pixelColor(x,y).name() != BACKGROUND.name()
        # The export renders only the scene at a higher resolution, with the
        # same projection and no controls, title, axes or navigation help.
        def camera_state():
            return (view.yaw, view.pitch, view.zoom, view.pan.x(), view.pan.y(),
                    view.z_scale, view.explode, view.radius, view.center_z,
                    view.center_xy, view.width(), view.height(),
                    [(l.visible, l.z_um, l.thickness_um, l.color) for l in dialog.mesh.layers])
        camera_before = camera_state()
        image = view.screenshot_image()
        assert image.size() == screenshot_size(view.width(), view.height())
        assert camera_state() == camera_before and digest(studio.project) == before
        pt = matrix.map(QVector3D(5-origin[0], 4-origin[1], 0))
        x, y = round((pt.x()+1)*image.width()/2), round((1-pt.y())*image.height()/2)
        assert image.pixelColor(x,y).name() == BACKGROUND.name()
        pt = matrix.map(QVector3D(5-origin[0], 1-origin[1], 0))
        x, y = round((pt.x()+1)*image.width()/2), round((1-pt.y())*image.height()/2)
        assert image.pixelColor(x,y).name() != BACKGROUND.name()
        visibility = [layer.visible for layer in dialog.mesh.layers]
        for layer in dialog.mesh.layers:layer.visible = False
        hidden = view.screenshot_image()
        # A completely hidden mesh has no HUD burned into its screenshot.
        background = QImage(hidden.size(), hidden.format());background.fill(BACKGROUND)
        assert hidden == background
        for layer, visible in zip(dialog.mesh.layers, visibility):layer.visible = visible
        view.update();QTest.qWait(30)
        checks.append('high-resolution viewport export preserves projection and omits overlays')
        # Draw the higher solid first, then the lower solid: occlusion must
        # follow Z rather than layer submission order, including after repaint.
        from icstudio.layout_3d_view import shade
        metal1 = next(l for l in dialog.mesh.layers if l.name == 'metal1')
        original_z = metal1.z_um;metal1.z_um = 10;view.fit();QTest.qWait(50)
        image = view.grabFramebuffer() if isinstance(view, OpenGLView) else view.grab().toImage()
        pt = view.matrix().map(QVector3D(5-origin[0], 1-origin[1], 10))
        x, y = round((pt.x()+1)*image.width()/2), round((1-pt.y())*image.height()/2)
        expected = shade(QColor(metal1.color), (0,0,1));actual = image.pixelColor(x,y)
        assert max(abs(a-b) for a,b in zip(actual.getRgb()[:3], expected.getRgb()[:3])) <= 2, (actual.name(),expected.name())
        image = view.screenshot_image()
        x, y = round((pt.x()+1)*image.width()/2), round((1-pt.y())*image.height()/2)
        actual = image.pixelColor(x,y)
        assert max(abs(a-b) for a,b in zip(actual.getRgb()[:3], expected.getRgb()[:3])) <= 2, (actual.name(),expected.name())
        metal1.z_um=original_z;view.fit()
        checks.append('rendered material and open hole')
        view.preset('Isometric');view.setFocus();QTest.qWait(30)
        yaw = view.yaw
        QTest.mousePress(view, Qt.LeftButton, pos=QPoint(200,200))
        QTest.mouseMove(view, QPoint(260,230), delay=30)
        QTest.mouseRelease(view, Qt.LeftButton, pos=QPoint(260,230))
        assert view.yaw != yaw and not dialog.directions.checkedButton()
        QTest.mousePress(view, Qt.RightButton, pos=QPoint(200,200))
        QTest.mouseMove(view, QPoint(240,220), delay=30)
        QTest.mouseRelease(view, Qt.RightButton, pos=QPoint(240,220))
        assert view.pan != QPointF()
        cursor = QPointF(200, 200)
        ndc = QVector3D(2 * cursor.x() / view.width() - 1, 1 - 2 * cursor.y() / view.height(), 0)
        point = view.matrix().inverted()[0].map(ndc)
        wheel = QWheelEvent(cursor, cursor, QPoint(), QPoint(0,120), Qt.NoButton,
                            Qt.NoModifier, Qt.NoScrollPhase, False)
        QApplication.sendEvent(view, wheel)
        assert view.zoom > 1 and view.matrix().map(point).distanceToPoint(ndc) < 0.0001
        scale = view.zoom
        pinch = QNativeGestureEvent(Qt.ZoomNativeGesture, QPointingDevice.primaryPointingDevice(),
                                    2, cursor, cursor, cursor, .2, QPointF())
        QApplication.sendEvent(view, pinch)
        assert abs(view.zoom / scale - 1.2) < 0.0001
        QTest.keyClick(view, Qt.Key_F);assert view.zoom == 1 and view.pan == QPointF()
        QTest.keyClick(view, Qt.Key_4)
        assert view.direction == 'Right' and dialog.camera_buttons['Right'].isChecked()
        QTest.keyClick(view, Qt.Key_Left)
        assert not dialog.directions.checkedButton()
        QTest.keyClick(view, Qt.Key_Right, Qt.ShiftModifier)
        QTest.keyClick(view, Qt.Key_Plus)
        assert view.pan.x() != 0 and view.zoom > 1
        QTest.keyClick(view, Qt.Key_Minus)
        assert abs(view.zoom - 1.) < 0.0001
        checks.append('toolbar presets, keyboard orbit and pan, cursor-anchored wheel and pinch zoom')
        width = view.width()
        dialog.inspector_button.click();QTest.qWait(40)
        assert not dialog.inspector.isVisible() and view.width() > width
        dialog.inspector_button.click();QTest.qWait(40)
        assert dialog.inspector.isVisible()
        original_size = dialog.size()
        dialog.resize(860, 590);QTest.qWait(40)
        assert dialog.width() <= 900 and dialog.height() <= 620, (dialog.size().toTuple(), dialog.minimumSizeHint().toTuple())
        assert view.width() >= view.minimumWidth() and dialog.save_button.isVisible()
        dialog.resize(original_size);QTest.qWait(40)
        populated_rows = dialog.table.rowCount()
        assert 0 < populated_rows < len(dialog.mesh.layers)
        dialog.populated_only.setChecked(False)
        assert dialog.table.rowCount() == len(dialog.mesh.layers)
        dialog.populated_only.setChecked(True)
        assert dialog.table.rowCount() == populated_rows
        metal_row = next(i for i in range(populated_rows) if dialog.table.item(i, 0).text() == 'metal2')
        metal_index = dialog.table.item(metal_row, 0).data(Qt.UserRole)
        dialog.table.setCurrentCell(metal_row, 0)
        QTest.keyClick(dialog.table, Qt.Key_Space)
        assert not dialog.mesh.layers[metal_index].visible
        dialog.show_all.click()
        assert dialog.mesh.layers[metal_index].visible and not dialog.show_all.isEnabled()
        assert dialog.table.currentRow() == metal_row
        framing = camera_state()[:5] + camera_state()[7:10]
        dialog.base_spin.setValue(4.25)
        dialog.thickness_spin.setValue(.55)
        dialog.z_scale_spin.setValue(1.5);dialog.explode_spin.setValue(.2)
        assert dialog.mesh.layers[metal_index].z_um == 4.25
        assert camera_state()[:5] + camera_state()[7:10] == framing
        assert digest(studio.project) == before and not studio.history.undo_stack
        view.preset('Isometric');view.fit()
        QTest.qWait(40);dialog.grab().save(str(out/'layout-3d.png'))
        with patch.object(QFileDialog, 'getSaveFileName', return_value=(str(out/'saved-view'), 'PNG')), \
                patch.object(QMessageBox, 'question', return_value=QMessageBox.Yes):
            dialog.save_button.click()
        assert (out/'saved-view.png').is_file()
        image = QImage(str(out/'saved-view.png'))
        assert image.size() == screenshot_size(view.width(), view.height())
        camera_before = camera_state()
        with patch.object(QFileDialog, 'getSaveFileName', return_value=('', 'PNG')), \
                patch.object(view, 'screenshot_image') as render:
            dialog.save_button.click()
            render.assert_not_called()
        with patch.object(QFileDialog, 'getSaveFileName', return_value=(str(out/'failed-view.png'), 'PNG')), \
                patch.object(view, 'screenshot_image', side_effect=RuntimeError('Screenshot fixture failure')), \
                patch.object(QMessageBox, 'warning') as warning:
            dialog.save_button.click()
            warning.assert_called_once()
            assert 'Screenshot fixture failure' in warning.call_args.args[2]
        assert not (out/'failed-view.png').exists()
        assert camera_state() == camera_before and digest(studio.project) == before
        checks.append('PNG screenshot button, cancellation and export failure preserve the view')
        studio.commit(lambda p:p['cells'][0]['shapes'].append(rect('metal1',12000,0,1000,1000)), '3D refresh fixture')
        dialog.check_stale();assert 'changed' in dialog.status.text()
        snapshot = dialog.snapshot
        dialog.reset_stack()
        assert dialog.snapshot == snapshot and dialog.mesh.shape_count == 5
        assert 'changed' in dialog.status.text()
        assert dialog.mesh.layers[metal_index].z_um != 4.25
        dialog.base_spin.setValue(4.25)
        view.zoom_at(.2, QPointF(200, 200))
        framing = camera_state()[:10]
        dialog.refresh_button.click()
        assert dialog.mesh.shape_count == 6 and dialog.mesh.layers[metal_index].z_um == 4.25
        assert dialog.table.item(metal_row, 1).text() == 'Custom'
        assert camera_state()[:10] == framing
        # The new distant metal1 rectangle should stop influencing Fit when hidden.
        view.fit()
        full_radius = view.radius
        metal1_row = next(i for i in range(populated_rows) if dialog.table.item(i, 0).text() == 'metal1')
        dialog.table.item(metal1_row, 0).setCheckState(Qt.Unchecked)
        view.fit()
        assert view.radius < full_radius
        dialog.reset_stack()
        checks.append('collapsible inspector, selected layer controls, visible-only fit, and read-only refresh/reset')
        # Reuse a mirrored/rotated cell as an array, then exercise the same window
        # on a million-instance design without retaining an old successful view.
        p = fixture();tile = p['cells'][0]
        top = dict(id='top3d',name='array_top',ports=[],devices=[],shapes=[],layout_instances=[
            dict(id='array',name='array',cell=tile['id'],x=0,y=0,rotation=90,mirror=True,
                 nx=2,ny=2,a=[16000,0],b=[0,16000])])
        p['cells'].append(top);p['top']=top['id'];studio.set_project(p)
        with patch('icstudio.layout_3d_ui.save_view_screenshot') as save:
            dialog.save_image()
            assert save.call_args.args[2] == screenshot_name(dialog.snapshot_cell_name, 'layout-3d')
            assert dialog.snapshot_cell_name != studio.cell['name']
        dialog.refresh_button.click();assert dialog.mesh.shape_count == 20
        QTest.qWait(40);dialog.grab().save(str(out/'layout-3d-hierarchy.png'))
        p = example('empty');top=p['cells'][0]
        p['cells'].append(dict(id='tile',name='tile',ports=[],devices=[],shapes=[rect('metal1',0,0,600,600)]))
        top['layout_instances']=[dict(id='array',name='array',cell='tile',x=0,y=0,nx=1000,ny=1000,a=[2000,0],b=[0,2000])]
        studio.set_project(p);dialog.refresh_button.click()
        assert dialog.mesh is None and dialog.view.mesh is None
        assert 'detail budget' in dialog.status.text() and not dialog.save_button.isEnabled()
        studio.layout.auto_fit=False;studio.layout.scale=.5;studio.layout.offset=QPointF(20,20)
        dialog.region.setCurrentIndex(1)
        assert dialog.mesh and dialog.mesh.cropped and dialog.mesh.shape_count < 20
        studio.layout.offset += QPointF(10, 10)
        dialog.check_stale()
        assert '2D viewport changed' in dialog.status.text()
        dialog.refresh_button.click()
        assert 'Cropped to 2D viewport' in dialog.status.text()
        checks.append('hierarchical transforms and bounded million-instance viewport')
        dialog.close();QTest.qWait(30);assert studio._layout_3d_dialog is None
        # Reopening must allocate a fresh renderer and release the previous GL buffers.
        studio.set_project(fixture());dialog=studio.layout_3d_dialog();QTest.qWait(350)
        assert dialog.mesh.triangle_count > 0
        if args.require_opengl:
            assert isinstance(dialog.view, OpenGLView) and not dialog.view.error
        renderer = type(dialog.view).__name__
        if isinstance(dialog.view, OpenGLView):
            view = dialog.view
            view.preset('Right')
            view.pan = QPointF(27, 12)
            view.zoom_at(.2)
            camera_before = camera_state()[:10]
            dialog.use_software('Test context loss')
            view = dialog.view
            assert type(view).__name__ == 'SoftwareView' and camera_state()[:10] == camera_before
            assert dialog.camera_buttons['Right'].isChecked()
            checks.append('renderer fallback preserves camera and preset selection')
        QTest.keyClick(dialog, Qt.Key_Escape);QTest.qWait(30)
        assert studio._layout_3d_dialog is None
        checks.append('close Escape and reopen resource lifecycle')
        assert not errors, errors
        report = dict(status='passed', renderer=renderer, qt_platform=app.platformName(), checks=checks)
        (out/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
    except Exception:
        (out/'report.json').write_text(json.dumps(dict(status='failed',error=traceback.format_exc()),indent=2))
        if getattr(studio, '_layout_3d_dialog', None):
            studio._layout_3d_dialog.grab().save(str(out/'failure.png'))
        raise
    finally:
        if getattr(studio, '_layout_3d_dialog', None):studio._layout_3d_dialog.close()
        studio.close();app.processEvents()


if __name__ == '__main__':
    main()
