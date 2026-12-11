"""Exercise keyboard tuning, paired sweeps and reviewed porting in Qt."""
import os
import math
import sys
import tempfile
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def main():
    from PySide6.QtCore import Qt,QSettings,QStandardPaths
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from icstudio.gui import Studio
    from icstudio.model import load_project,scalar
    from icstudio.pdk_switch_ui import PDKSwitchDialog
    from tests.test_analog_iteration import port_inverter,technology
    app=QApplication.instance() or QApplication([])
    with tempfile.TemporaryDirectory() as tmp:
        QSettings.setDefaultFormat(QSettings.IniFormat)
        QSettings.setPath(QSettings.IniFormat,QSettings.UserScope,tmp)
        QStandardPaths.writableLocation=staticmethod(lambda kind:str(Path(tmp)/str(kind.value)))
        window=Studio(recover=False);window.maybe_save=lambda:True;window.live_check.setChecked(False)
        window.settings.setValue('engine/ngspice',os.environ['ICSTUDIO_TEST_NGSPICE'])
        def wait_for(predicate):
            deadline=time.monotonic()+90
            while time.monotonic()<deadline:
                app.processEvents()
                if predicate():return
                QTest.qWait(35)
            raise AssertionError([(row['state'],row.get('log','')[-300:]) for row in window.run_manager.rows])
        try:
            p=load_project(ROOT/'examples/inverter_delay.icproj')
            p['parameters']['Rstudy']='1k';window.set_project(p)
            profiles = window.profiles
            assert profiles.actions and window.schematic.design_text_scale >= 1
            profiles.switch('Professional')
            assert not profiles.review.isHidden()
            profiles.review.refresh()
            profiles.switch('Design')
            assert profiles.review.isHidden()
            profiles.switch('Professional')
            assert not profiles.review.isHidden()
            profiles.switch('Design')
            assert window.project['id'] == p['id']
            bench=window.open_simulation_setup()
            bench.run();wait_for(lambda:window.run_manager.rows and window.run_manager.rows[-1]['state']=='Complete')
            bench.results();hist=bench.history;hist.refresh()
            row=next(i for i in range(hist.table.rowCount()) if hist.table.item(i,3).text()=='tPLH')
            hist.table.setCurrentCell(row,3);hist.inspect()
            assert len(hist.viewer.plot.markers)==2
            tuner=hist.tuner;key=next(i for i in range(tuner.target.count()) if tuner.target.itemData(i)[1].startswith('@') and tuner.target.itemData(i)[1]!='@Rstudy')
            tuner.target.setCurrentIndex(key);variable=tuner.target.itemData(key)[1][1:]
            before=window.project['parameters'][variable]
            tuner.value.setFocus();tuner.value.selectAll();QTest.keyClicks(tuner.value,'40f');QTest.keyClick(tuner.value,Qt.Key_Return)
            wait_for(lambda:tuner.trial and tuner.trial['state']=='Complete');app.processEvents()
            assert window.project['parameters'][variable]==before
            assert tuner.apply.isEnabled() and hist.viewer.plot.compare and 'baseline' in tuner.status.text(),tuner.status.text()
            tuner.apply.click()
            assert math.isclose(scalar(window.project['parameters'][variable]),40e-15), (window.project['parameters'][variable],hist.note.text())
            window.undo();assert window.project['parameters'][variable]==before
            workspace=window.open_analog_workspace();editor=workspace.edit(workspace.plan())
            editor.add_axis();field,values=editor.extra_axes[0];field.setCurrentText('Rstudy');values.setText('1k, 2k, 3k')
            editor.axis_mode.setCurrentIndex(editor.axis_mode.findData('paired'));editor.save()
            assert workspace.plan()['sweep']['mode']=='paired',editor.error.text()
            workspace.preview();preview=workspace.preview_dialog
            assert preview.points.rowCount()==3
            preview.points.selectRow(1);preview.run()
            wait_for(lambda:window.run_manager.rows[-1]['state']=='Complete')
            workspace.refresh();workspace.tabs.setCurrentIndex(1)
            workspace.table.setCurrentCell(0,2);workspace.open_run()
            assert workspace.case_panel.isVisible() and workspace.tuner.target.count()
            tune = workspace.tuner
            index = next(i for i in range(tune.target.count()) if tune.target.itemData(i)[1] == '@'+variable)
            tune.target.setCurrentIndex(index)
            tune.auto_run.setChecked(True)
            trials_before = len(window.run_manager.rows)
            for percent in (-4,1,5):
                tune.slider.setValue(percent)
            assert math.isclose(scalar(tune.value.text()),tune.anchor*1.05)
            wait_for(lambda:tune.trial is not None)
            assert len(window.run_manager.rows) == trials_before+1
            tune.auto_run.setChecked(False)
            wait_for(lambda:tune.trial and tune.trial['state']=='Complete')
            tune.value.setText('42f')
            tune.preview()
            wait_for(lambda:tune.trial and tune.trial['state']=='Complete')
            before_group = workspace.runs.currentData()
            original_count = len(window.run_manager.rows)
            tune.commit(True)
            wait_for(lambda:not window.run_manager.busy)
            new_rows = window.run_manager.rows[original_count:]
            assert len(new_rows) == 4 and all(r['state']=='Complete' for r in new_rows), [
                (r['state'], r.get('log','')[-200:]) for r in new_rows]
            workspace.refresh()
            assert workspace.baseline.currentData()==before_group
            assert workspace.runs.currentData()==new_rows[0]['job']['case']['group']
            assert len(workspace.data['conditions'])==4
            workspace.heat.setChecked(True)
            assert workspace.table.item(0,2).background().color().alpha()>0
            assert math.isclose(scalar(window.project['parameters'][variable]),42e-15)
            window.undo()
            assert window.project['parameters'][variable]==before
            workspace.close();bench.close()
            source,_,_=port_inverter();window.set_project(source)
            port=PDKSwitchDialog(window);target=technology('gf180mcuC');port.install_target(window.project,'gf180mcuC',target)
            assert all(combo.currentData() for combo in port.models.values())
            assert port.apply_button.isEnabled() and port.plan[2] and 'gf180mcuC' in port.preview.toPlainText()
            port.close();print('PASS · keyboard case tuning, baseline overlay, undo, paired sweep preview, inline matrix and reviewed PDK suggestions')
        finally:
            for widget in app.topLevelWidgets():
                if widget is not window:widget.close()
            window.close();app.processEvents()


if __name__=='__main__':main()
