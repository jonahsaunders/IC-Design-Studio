"""Desktop regression for EXP-01, SIM-16 and WAV-08. Requires real ngspice."""
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def main():
    from PySide6.QtCore import QSettings,QStandardPaths,QTimer
    from PySide6.QtWidgets import QApplication,QDialog
    from PySide6.QtTest import QTest
    from icstudio.gui import Studio
    from icstudio.model import load_project,clone
    from icstudio.ai_fixture_ui import FixtureEditor
    from icstudio.run_preview import RunPreview
    os.environ['ICSTUDIO_NGSPICE']=os.environ['ICSTUDIO_TEST_NGSPICE']
    with tempfile.TemporaryDirectory() as tmp:
        profile=Path(tmp)
        QSettings.setDefaultFormat(QSettings.IniFormat)
        QSettings.setPath(QSettings.IniFormat,QSettings.UserScope,str(profile/'settings'))
        QStandardPaths.writableLocation=staticmethod(lambda kind:str(profile/str(kind.value)))
        app=QApplication.instance() or QApplication([])
        window=Studio(recover=False);window.maybe_save=lambda:True;window.live_check.setChecked(False)
        window.settings.setValue('engine/ngspice',os.environ['ICSTUDIO_TEST_NGSPICE'])
        original=load_project(ROOT/'examples'/'inverter_delay.icproj')
        errors=[];window.error=lambda message:errors.append(str(message))
        def wait(predicate):
            until=time.monotonic()+60
            while time.monotonic()<until:
                app.processEvents()
                if predicate():return
                QTest.qWait(25)
            raise AssertionError((errors,[(r['state'],r.get('log','')[-1000:]) for r in window.run_manager.rows]))
        try:
            # Enter through a bare DUT and use the normal create-fixture dialog.
            bare=clone(original);bare['cells']=bare['cells'][:1];bare['top']=bare['cells'][0]['id']
            bare.pop('testbenches');bare.pop('test_plans');window.set_project(bare);window.show()
            setup=window.open_simulation_setup()
            def wire_fixture():
                dialog=app.activeModalWidget()
                try:
                    assert isinstance(dialog,FixtureEditor)
                    for port,kind in [('IN','pulse'),('OUT','capacitor'),('VDD','dc'),('VSS','ground')]:
                        select,fields=dialog.connections[port];select.setCurrentText(kind)
                        if kind=='capacitor':fields['value'].setText('20f')
                        if kind=='dc':fields['value'].setText('1.8')
                    dialog.use()
                except Exception as exc:
                    errors.append(str(exc))
                    if isinstance(dialog,QDialog):dialog.reject()
            QTimer.singleShot(50,wire_fixture);setup.create_fixture()
            assert setup.fixtures.currentText()=='tb_inverter' and len(window.project['testbenches'])==1,errors
            setup.close();window.set_project(original)
            setup=window.open_simulation_setup();setup.run()
            wait(lambda:len(window.run_manager.rows)==1 and window.run_manager.rows[0]['state'] in ('Complete','Failed'))
            nominal=window.run_manager.rows[0]
            assert nominal['state']=='Complete',nominal['log']
            setup.results();history=setup.history
            history.refresh();history.table.selectRow(next(i for i in range(history.table.rowCount()) if history.table.item(i,3).text()=='tPLH'))
            viewer=history.inspect();assert len(viewer.plot.markers)==2;viewer.close()
            workspace=window.open_analog_workspace();preview=RunPreview(workspace,original['test_plans'][0])
            preview.points.selectRow(2);preview.netlist();preview.netlist_dialog.close();preview.run()
            wait(lambda:len(window.run_manager.rows)==2 and window.run_manager.rows[1]['state'] in ('Complete','Failed'))
            slow=window.run_manager.rows[1];assert slow['state']=='Complete',slow['log']
            assert slow['job']['case']['index']==3 and slow['job']['project']['parameters']['CL']=='40f'
            delays=[r['result']['measurements']['measurements'][0]['value'] for r in [nominal,slow]]
            assert delays[1]>delays[0]
            history.refresh();history.baseline.setCurrentIndex(history.baseline.findData(nominal['id']))
            history.table.selectRow(next(i for i in range(history.table.rowCount()) if history.table.item(i,0).text()==slow['name']))
            history.overlay();assert history.viewer.plot.compare is not None
            history.table.selectRow(next(i for i in range(history.table.rowCount()) if history.table.item(i,0).text()==nominal['name']))
            calc=history.calculator()
            panel=calc.expression_table;panel.item(0,0).setText('Output swing')
            panel.item(0,1).setText('pp(V("vout"))');calc.render_plots()
            assert 'V' in calc.scalar_values['Output swing'] and 'Unavailable' not in calc.scalar_values['Output swing']
            calc.compare_runs();assert calc.family_results.findChild(type(history.table)).rowCount()==2
            calc.save_output()
            bench=next(b for b in window.project['testbenches'] if b['id']==nominal['result']['testbench_id'])
            assert any(o['name']=='Output swing' and o['expression']=='pp(V("vout"))' for o in bench['outputs'])
            calc.open_family();assert calc.sweep_family.plot.chart,calc.sweep_family.status.text()
            panel.item(0,1).setText('V("vout")');calc.render_plots();assert len(calc.plots)==1
            calc.open_chart();chart=calc.chart_dialog
            chart.mode.setCurrentText('Ideal-clock eye');chart.period.setText('2n');chart.render()
            assert chart.plot.chart and len(chart.plot.chart.series)>=2,chart.status.text()
            chart.plot.grab();calc.close()
            assert not errors,errors
            print('PASS · fixture creation, ngspice, delay markers, sweep point, overlay, calculator, saved output, sweep family, eye plot')
        finally:
            for widget in app.topLevelWidgets():
                if widget is not window:widget.close()
            window.close();app.processEvents()


if __name__=='__main__':main()
