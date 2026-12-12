"""Qt desktop checks for the engineering dock and coordinated views."""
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
    try:
        from icstudio.engineering_probe import run as check_workspace
        probe=check_workspace(s,tmp)
        assert probe['shuttle_acceptance']=='not_run'
        print('PASS ·', *probe['checks'],flush=True)
        dock=engineering_dock.show(s)
        dock.split()
        QTest.qWait(180)
        assert s.mode_combo.currentIndex()==2 and s.results_dock.isVisible()
        s.profiles.save_project_view()
        s.mode_combo.setCurrentIndex(0)
        s.profiles.restore_project_view()
        assert s.mode_combo.currentIndex()==2
        tech=technology()
        if len(sys.argv)==2:
            import json
            path=Path(sys.argv[1]).resolve()
            package=json.loads((path/'package.json').read_bytes())
            tech=package['technology']
            tech.update(package_root=str(path),package_lock={k:package[k] for k in ('id','revision','files')})
            s.settings.setValue('engine/ngspice','/usr/bin/ngspice')
        project,cid,_=two_stage_opamp.reference(tech)
        two_stage_opamp.generate_layout(project,cid)
        s.set_project(project)
        dock.focus_dut()
        assert s.cid==cid and dock.plan.count()==1
        from icstudio.engineering_design import search_index
        index=search_index(project)
        selected=next(ref for label,ref in index if ' / M1 · Device' in label and ref[0]==cid)
        dock.reveal(*selected)
        assert s.selection==[selected[2]]
        dock.tabs.setCurrentIndex(2)
        dock.scan()
        deadline=time.monotonic()+45
        while dock.busy and time.monotonic()<deadline:
            app.processEvents()
            time.sleep(.01)
        assert dock.inventory.rowCount()>=8,dock.note.text()
        dock.inventory.selectRow(0)
        dock.locate()
        assert s.selection
        dock.net()
        assert s.net
        # Compare with the editor's loaded cells, which include migrated
        # schematic wiring. The generator's pre-load project has no such data.
        loaded_cells=model.digest(s.project['cells'])
        if len(sys.argv)!=2:
            from icstudio import engineering_design as design
            initial=model.design_digest(s.project)
            candidate=design.pair_trial(s.project,cid,'1.1u')
            signature=model.design_digest(candidate)
            future=model.clone(candidate)
            future['revision']=s.history.serial+1
            assert s.capture_commit(lambda p:design.install(p,initial,candidate,signature),'Trial geometry')
            assert model.design_digest(s.project)==model.design_digest(future), [
                name for name in future if s.project.get(name)!=future[name]]
            s.undo()
            assert model.digest(s.project['cells'])==loaded_cells
        if len(sys.argv)==2:
            dock.tabs.setCurrentIndex(1)
            captured=model.design_digest(s.project)
            dock.compare()
            deadline=time.monotonic()+600
            while (dock.busy or s.run_manager.busy or not dock.metrics.rowCount()) and time.monotonic()<deadline:
                app.processEvents()
                time.sleep(.02)
                if not dock.busy and not s.run_manager.busy:
                    dock.refresh()
                    break
            assert dock.metrics.rowCount()>=8, (dock.note.text(),[(r['state'],r.get('log','')[-220:]) for r in s.run_manager.rows])
            assert model.design_digest(s.project)==captured
            print('PASS · Real SKY130 matched-pair screen',dock.metrics.rowCount(),'measures, 8 runs, unchanged original')
            from PySide6.QtWidgets import QMessageBox
            # Simulate a missing dependency on the last point, then capture
            # every expanded job without starting the physical workers.
            prepare_case=s.prepare_simulation
            prepared=[]
            def capture(settings,engine,p,cell):
                job=prepare_case(settings,engine,p,cell)
                job['settings'].pop('physical_blocked_reason',None)
                prepared.append(job)
                if len(prepared)==108:
                    job['settings']['physical_blocked_reason']='missing final corner'
                return job
            dock.inspect_metric()
            assert dock.inspector.isVisible()
            dock.inspector.close()
            with patch.object(QMessageBox,'question',return_value=QMessageBox.Yes), \
                    patch.object(s,'prepare_simulation',side_effect=capture), \
                    patch.object(s.run_manager,'enqueue_many',side_effect=lambda jobs,*_:[{'job':jobs[0]}]) as submit, \
                    patch.object(dock,'matrix'):
                dock.call(dock.apply)
                assert dock.note.text()=='missing final corner',(dock.note.text(),len(prepared))
                assert model.design_digest(s.project)==captured
                submit.assert_not_called()
                dock.apply()
                submit.assert_called_once()
                queued=submit.call_args.args[0]
                assert len(queued)==108
                applied=model.design_digest(s.project)
                assert applied!=captured
                assert all(j['settings']['type']=='silicon' and j['case']['base_design_hash']==applied for j in queued)
                s.undo()
                assert model.digest(s.project['cells'])==loaded_cells
            print('PASS · Blocked last point preserved original, 108 physical jobs prepared with queue intercepted, single undo')
        s.result=dict(x=[1e6,2e6],rf_network=dict(matrices={'S':{
            key:[[v,0.0]]*2 for key,v in [('S11',0),('S12',.05),('S21',2.),('S22',0)]}}))
        dock.signals()
        assert s.signal_review.table.rowCount()==2
        s.signal_review.close()
        s.result=None
        app.processEvents()
        assert not errors,errors
        print('PASS · Split view, project restore, SKY130 geometry, M1/M2 links, cross-probe and RF review')
    finally:
        s.saved_hash=model.digest(s.project)
        s.close()
        app.processEvents()
