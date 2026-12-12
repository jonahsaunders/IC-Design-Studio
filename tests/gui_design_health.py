"""Check both pages and run real nominal ngspice screens when supplied a process tree."""
from pathlib import Path
import sys
import tempfile
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QSettings,QStandardPaths
from PySide6.QtTest import QTest
from icstudio.gui import Studio
from icstudio import model, engineering_dock, two_stage_opamp
from tests.test_two_stage_opamp import technology


app=QApplication([])
errors=[]
def fail(kind,exc,tb):
    import traceback
    traceback.print_exception(kind,exc,tb)
    errors.append(str(exc))
sys.excepthook=fail
with tempfile.TemporaryDirectory() as tmp:
    QStandardPaths.writableLocation=staticmethod(lambda kind:str(Path(tmp)/str(kind.value)))
    QSettings.setDefaultFormat(QSettings.IniFormat)
    QSettings.setPath(QSettings.IniFormat,QSettings.UserScope,tmp)
    from unittest.mock import patch
    settings=QSettings(str(Path(tmp)/'desktop.ini'),QSettings.IniFormat)
    with patch('icstudio.gui.QSettings',return_value=settings):
        s=Studio(False)
    s.mode_combo.setCurrentIndex(0)
    s.results_dock.hide()
    s.save_editor_workspace('Last session')
    s.maybe_save=lambda:True
    s.error=errors.append
    s.live_check.setChecked(False)
    s.show()
    def wait(condition,diagnostic,seconds=15):
        deadline=time.monotonic()+seconds
        while not condition() and time.monotonic()<deadline:
            QTest.qWait(30)
        assert condition(),diagnostic()
        assert not errors,errors
    try:
        s.jobs_dir=Path(tmp)/'runs'
        s.jobs_dir.mkdir(exist_ok=True)
        w=s.session.open('Design library')
        assert w and not w.note.text(),(errors,getattr(w,'note',None))
        library=w.extras['Design library']
        for i in range(library.route.count()):
            library.route.setCurrentIndex(i)
            assert library.steps.rowCount()>=4
        assert library.route.count()==4
        w.select_page('Design health')
        health=w.extras['Design health']
        health.scan()
        wait(lambda:health.task is None and bool(health.report),w.note.text)
        assert health.local,w.note.text()
        health.query.setText('manufacturing')
        assert health.table.rowCount()==1
        health.query.clear()
        original=model.digest(s.project)
        with patch.object(s,'_replace_document',return_value=False):
            library.replace(model.example('rc'))
        assert model.digest(s.project)==original
        print('PASS · navigation, local scan, filtering and declined replacement',flush=True)
        tech=technology()
        if len(sys.argv)==2:
            import json
            path=Path(sys.argv[1]).resolve()
            package=json.loads((path/'package.json').read_bytes())
            tech=package['technology']
            tech.update(package_root=str(path),package_lock={k:package[k] for k in ('id','revision','files')})
            s.settings.setValue('engine/ngspice','/usr/bin/ngspice')
        project,cid,_=two_stage_opamp.reference(tech)
        s.set_project(project)
        w.select_page('Design health')
        wait(lambda:bool(health.report and health.report['project']==s.project['id']),w.note.text)
        assert any(r['area']=='Process' for r in health.rows)
        dock=engineering_dock.show(s)
        dock.focus_dut()
        from icstudio.amplifier_explore_ui import show
        ui=show(dock)
        ui.lengths.setText('1u,1.1u')
        ui.currents.setText('4u,5u')
        before=model.design_digest(s.project)
        ui.start()
        ui.stop()
        wait(lambda:ui.worker is None,ui.note.text)
        assert 'Cancelled' in ui.note.text() and not s.run_manager.busy,ui.note.text()
        if len(sys.argv)==2:
            ui.start()
            def diagnostic():
                return [ui.note.text(),[(r['state'],str(r.get('log',''))[-320:]) for r in s.run_manager.rows[-4:]]]
            wait(lambda:ui.worker is None and not s.run_manager.busy and
                 (ui.done() or ui.run.get('finished') or 'rows' not in ui.run),diagnostic,300)
            assert ui.done(),diagnostic()
            assert len(ui.reviewed()['data'])==4 and ui.points.rowCount()==4
            assert not any(x.get('error') for x in ui.run['data']),[x.get('error') for x in ui.run['data']]
            ui.points.selectRow(1)
            ui.review()
            assert len(dock.trial['cases'])==10
            assert model.design_digest(s.project)==before
            print('PASS · real four-point screen, 16 ngspice jobs, 10 metrics per point and no automatic edit',flush=True)
        ui.hide()
        from icstudio.digital_examples import uart_project
        s.settings.setValue('digital/toolchain','custom')
        s.set_project(uart_project(sky26e=True))
        digital=s.digital_window()
        w=s.session.open('Design health')
        health=w.extras['Design health']
        before=model.design_digest(s.project)
        try:
            digital.editor.insertPlainText('// draft only')
            wait(lambda:any(r['subject']=='Unapplied source edits' for r in health.rows),w.note.text)
            health.query.setText('unapplied')
            health.table.selectRow(0)
            health.open()
            assert digital.dirty and model.design_digest(s.project)==before
        finally:
            digital.load_sources()
        print('PASS · RTL draft blocks saved handoff evidence and navigation keeps edits unapplied',flush=True)
        assert not errors,errors
    finally:
        s.saved_hash=model.digest(s.project)
        s.close()
        app.processEvents()
