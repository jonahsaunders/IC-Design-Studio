"""Exercise schematic timing, corner reductions, history comparison and CSV migration."""
import argparse
import os
import shutil
import sys
import tempfile
import time
import traceback
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

def main():
    from PySide6.QtCore import Qt,QPointF,QSettings,QStandardPaths,QTimer
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication,QDialog,QDialogButtonBox,QFileDialog
    from icstudio.gui import Studio
    from icstudio.model import load_project
    from icstudio.run_preview import RunPreview
    from icstudio.timing_editor_ui import TimingDialog
    from icstudio.import_preview_ui import ImportPreview
    parser=argparse.ArgumentParser()
    parser.add_argument('--screenshots',type=Path)
    parser.add_argument('--appearance',choices=('light','dark'))
    args=parser.parse_args()
    executable=os.environ.get('ICSTUDIO_TEST_NGSPICE') or shutil.which('ngspice')
    if not executable:raise RuntimeError('ngspice is required for the measurement review desktop test.')
    os.environ['ICSTUDIO_NGSPICE']=executable
    with tempfile.TemporaryDirectory() as tmp:
        profile=Path(tmp)
        QSettings.setDefaultFormat(QSettings.IniFormat)
        QSettings.setPath(QSettings.IniFormat,QSettings.UserScope,tmp)
        QStandardPaths.writableLocation=staticmethod(lambda kind:str(profile/str(kind.value)))
        app=QApplication.instance() or QApplication([])
        w=Studio(recover=False);w.maybe_save=lambda:True;w.live_check.setChecked(False)
        w.settings=QSettings(str(profile/'review.ini'),QSettings.IniFormat)
        if args.appearance:
            dark=args.appearance=='dark'
            if sys.platform=='darwin':
                assert app.platformName()=='cocoa' and app.style().name().lower() in ('macos','macintosh')
                app.styleHints().setColorScheme(Qt.ColorScheme.Dark if dark else Qt.ColorScheme.Light)
                QTest.qWait(120)
                assert (app.styleHints().colorScheme()==Qt.ColorScheme.Dark)==dark
            w.dark=dark;w.apply_theme()
        w.settings.setValue('engine/ngspice',executable)
        errors=[];w.error=lambda msg:errors.append(str(msg))
        def capture(widget,name):
            app.processEvents()
            if args.screenshots:
                args.screenshots.mkdir(exist_ok=True,parents=True)
                assert widget.grab().save(str(args.screenshots/(name+'.png')))
        def modal(typ,work):
            def act():
                d=app.activeModalWidget()
                try:
                    assert isinstance(d,typ),type(d)
                    work(d)
                except BaseException as exc:
                    errors.append(traceback.format_exc())
                    if isinstance(d,QDialog):d.reject()
            QTimer.singleShot(100,act)
        try:
            p=load_project(ROOT/'examples'/'inverter_delay.icproj')
            p['test_plans'][0]['temperatures']=[0,80]
            w.set_project(p);w.show()
            b=p['testbenches'][0];setup=w.open_simulation_setup()
            def configure(d):
                if sys.platform=='darwin':assert d.windowType()==Qt.Sheet and d.isModal()
                d.name.setText('Measured falling delay');d.numbers[0].setValue(2)
                d.canvas.fit()
                for dev in ('VIN','CL'):
                    d.signals[d.pick_role.currentIndex()].setCurrentText('0')
                    part=next(v for v in d.canvas.cell['devices'] if v['name']==dev)
                    pin=next(xy for (key,xy) in d.canvas.wire_spatial()[0] if key==(part['id'],'p'))
                    pos=(d.canvas.offset+QPointF(*pin)*d.canvas.scale).toPoint()
                    hit=d.canvas.wire_target(d.canvas.model(QPointF(pos)))
                    assert hit and d.canvas.net_at_target(hit[1])==part['nets']['p'],(dev,pin,pos,hit,d.canvas.scale,d.canvas.offset)
                    QTest.mouseClick(d.canvas,Qt.LeftButton,pos=pos)
                    assert d.signals[0 if dev=='VIN' else 1].currentText()==part['nets']['p'],(dev,pin,pos,hit,d.canvas.size(),d.canvas.scale,d.canvas.offset)
                assert [s.currentText() for s in d.signals]==['vin','vout'],([s.currentText() for s in d.signals],d.pick_role.currentIndex(),pos,d.canvas.size())
                assert d.levels[0].unit.currentText()=='% of rail'
                d.name.setFocus();app.processEvents();capture(d,'timing-editor')
                assert d.apply_button.isEnabled(),d.status.text()
                assert d.apply_button.isDefault(),('Default action',type(app.focusWidget()).__name__)
                QTest.keyClick(d,Qt.Key_Return)
                assert d.result()==QDialog.Accepted,'Return did not apply the timing measurement.'
            def edit_fixture(d):
                modal(TimingDialog,configure)
                d.output_page.timing(False)
                assert not errors,errors
                d.buttons.button(QDialogButtonBox.Save).click()
            modal(QDialog,edit_fixture);setup.outputs();assert not errors,errors
            saved=next(t for t in w.project['testbenches'] if t['id']==b['id'])['outputs'][-1]
            assert saved['name']=='Measured falling delay' and 'max(V("vdd"))' in saved['expression']
            workspace=w.open_analog_workspace()
            def sweep(skip_last):
                preview=RunPreview(workspace,w.project['test_plans'][0]);preview.show();preview.points.selectAll()
                if skip_last:
                    from PySide6.QtCore import QItemSelectionModel
                    model=preview.points.selectionModel()
                    model.select(preview.points.model().index(5,0),QItemSelectionModel.Deselect|QItemSelectionModel.Rows)
                start=len(w.run_manager.rows);preview.run()
                deadline=time.monotonic()+150
                while time.monotonic()<deadline:
                    app.processEvents()
                    runs=w.run_manager.rows[start:]
                    if len(runs)==6-int(skip_last) and all(r['state'] in ('Complete','Failed') for r in runs):break
                    QTest.qWait(35)
                assert len(runs)==6-int(skip_last) and all(r['state']=='Complete' for r in runs),[(r['state'],r.get('log','')[-400:]) for r in runs]
                return runs
            baseline=sweep(False)
            def size_pull_down(p):p['cells'][0]['devices'][1]['params']['w']='4u'
            w.commit(size_pull_down,'Resize inverter pull-down');candidate=sweep(True)
            setup.results();history=setup.history;history.refresh()
            history.table.selectRow(next(i for i in range(history.table.rowCount())
                                         if history.table.item(i,0).data(Qt.UserRole)[0]==candidate[0]['id']
                                         and history.table.item(i,3).text()==saved['name']))
            from PySide6.QtWidgets import QPushButton
            calc=history.calculator()
            assert calc.expression_table.item(0,1).text()==saved['expression']
            def check_reopened(d):
                assert len(d.plot.markers)==2 and d.numbers[0].value()==2
                QTest.keyClick(d,Qt.Key_Escape)
            modal(TimingDialog,check_reopened)
            next(b for b in calc.findChildren(QPushButton) if b.text()=='Timing measurement…').click()
            assert not errors,errors
            calc.close()
            review=history.review();review.show();app.processEvents()
            assert len(review.summary)==3 and review.summary[-1]['status']=='Partial · 1/2',review.summary
            capture(review,'sweep-measurements');review.open_winner(1)
            assert len(review.viewer.plot.markers)==2 and review.viewer.result['case']['group']==candidate[0]['job']['case']['group']
            capture(review.viewer,'responsible-crossings');review.viewer.close()
            review.tabs.setCurrentIndex(1)
            i=next(i for i,d in enumerate(review.diffs) if d['metric']==saved['name'] and d['delta'] is not None)
            review.compare_table.selectRow(i)
            assert review.diffs[i]['delta']<0
            assert any('MN1' in review.changes.item(i,0).text() for i in range(review.changes.rowCount()))
            capture(review,'compare-revisions')
            for side,group in [('before',baseline),('after',candidate)]:
                review.open_side(side)
                assert review.viewer.result['case']['group']==group[0]['job']['case']['group']
                assert len(review.viewer.plot.markers)==2
                review.viewer.close()
            review.close()
            csv=profile/'ac.csv';csv.write_text('f,gain,angle\n1,2,-90\n2,1,-45\n')
            def map_columns(d):
                if sys.platform=='darwin':assert d.windowType()==Qt.Sheet and d.isModal()
                d.kind.setCurrentText('Frequency');d.unit.setCurrentText('MHz')
                for key,role in [('gain','Magnitude'),('angle','Phase (°)')]:
                    r,n,u=d.editors[key];r.setCurrentText(role);n.setText('out');u.setCurrentText('1')
                d.save_name.setText('AC sweep');d.refresh()
                assert d.import_button.isEnabled(),d.message.text()
                capture(d,'import-preview')
                QTest.keyClick(d,Qt.Key_Return)
                assert d.result()==QDialog.Accepted,d.message.text()
                assert 'AC sweep' in d.settings.value('calculator/csvMappingsV1',''),(d.save_name.text(),d.settings.status(),d.message.text())
            modal(ImportPreview,map_columns)
            with patch.object(QFileDialog,'getOpenFileName',return_value=(str(csv),'CSV')):calc=w.calculator_file()
            assert calc and calc.plots[0].result['x']==[1e6,2e6],errors
            calc.close()
            csv.write_text('angle,gain,f\n-90,2,1\n-45,1,2\n')
            again=ImportPreview(w,csv,w.settings);again.profile.setCurrentText('AC sweep');again.use()
            assert 'out' in again.source['phase'],(again.profiles,again.source['import_mapping'],again.profile.currentText(),again.message.text())
            assert again.source['phase']['out']==[-90,-45] and again.source['x']==[1e6,2e6]
            assert not errors,errors
            print('PASS · two schematic picks, 11 ngspice points, worst-corner crossings, revision changes and reusable import mapping')
        finally:
            for child in app.topLevelWidgets():
                if child is not w:child.close()
            w.close();app.processEvents()

if __name__=='__main__':main()
