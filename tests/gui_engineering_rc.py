"""Full physical PVT acceptance through the regular desktop edit and process queue."""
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
    import json
    import itertools
    from PySide6.QtWidgets import QMessageBox
    from icstudio.hierarchical_flow import VERIFICATION_STAGES
    path,tools,out=map(lambda x:Path(x).resolve(),sys.argv[1:])
    out.mkdir(parents=True,exist_ok=False)
    s.jobs_dir=out/'runs'
    s.live_check.setChecked(False)
    s.error=errors.append
    s.maybe_save=lambda:True
    s.parallel_jobs.setValue(4)
    for tool in ('magic','netgen','ngspice'):
        binary=(Path('/usr/bin') if tool=='ngspice' else tools)/tool
        assert binary.is_file(),binary
        s.settings.setValue('engine/'+tool,str(binary))
    s.settings.setValue('physical/toolchain','custom')
    package=json.loads((path/'package.json').read_bytes())
    tech=package['technology']
    tech.update(package_root=str(path),package_lock={k:package[k] for k in ('id','revision','files')})
    project,cid,_=two_stage_opamp.reference(tech)
    two_stage_opamp.generate_layout(project,cid)
    for bench in project['testbenches']:
        bench['physical_extraction']={'mode':'rc'}
    s.set_project(project)
    s.show()
    dock=engineering_dock.show(s,1)
    def wait_for(test,seconds):
        limit=time.monotonic()+seconds
        while not test():
            if errors or time.monotonic()>limit:
                raise RuntimeError((errors,dock.note.text(),[(r['state'],r['log'][-250:]) for r in s.run_manager.rows[-3:]]))
            app.processEvents()
            time.sleep(.02)
    try:
        dock.focus_dut()
        before=model.design_digest(s.project)
        dock.compare()
        wait_for(lambda:not dock.busy and not s.run_manager.busy,600)
        dock.refresh()
        assert dock.metrics.rowCount()==10,(dock.note.text(),errors)
        assert before==model.design_digest(s.project)
        print('PASS · Eight baseline/candidate simulations, ten paired measurements')
        with patch.object(QMessageBox,'question',return_value=QMessageBox.Yes):
            dock.apply()
        if hasattr(s,'analog_workspace') and s.analog_workspace:
            s.analog_workspace.hide()
        rows=s.run_manager.rows[8:]
        assert len(rows)==108,len(rows)
        stamp=model.design_digest(s.project)
        assert stamp!=before
        model.save_project(s.project,out/'applied.icproj')
        saved={}
        def collect():
            for row in rows:
                if row['id'] in saved or row['state'] in ('Running','Queued','Stopping'):
                    continue
                report=(row.get('result') or {}).get('silicon_report',{})
                job=row['job']
                case=job['case']
                assert case['base_design_hash']==stamp
                assert report.get('status')=='passed',(row['name'],report.get('error'),row['log'][-1000:])
                assert report['physical_extraction']['mode']=='rc'
                assert report['provenance']['design_hash']==model.design_digest(job['project'])
                stages={stage['name']:stage['status'] for stage in report['stages']}
                assert all(stages.get(k)=='passed' for k in VERIFICATION_STAGES),stages
                assert report['comparison'] and len(report['comparison'])==len(report['measurement_comparison'])
                saved[row['id']]=dict(test=case['test_name'],labels=case['labels'],stages=stages,
                    comparison=report['comparison'],checksum=model.file_digest(row['path']/'result.json'))
                model.atomic_write(out/'points.json',json.dumps(saved,indent=2,allow_nan=False))
                print(len(saved),case['test_name'],case['labels'])
            return not s.run_manager.busy and len(saved)==108
        wait_for(collect,5100)
        plan=s.project['test_plans'][0]
        expected=set(itertools.product([e['name'] for e in plan['entries']],plan['corners'],plan['temperatures'],plan['voltages']))
        assert {(v['test'],v['labels']['corner'],v['labels']['temperature'],v['labels']['voltage']) for v in saved.values()}==expected
        s.set_project(model.load_project(out/'applied.icproj'),out/'applied.icproj')
        assert model.design_digest(s.project)==stamp
        restored={r['id']:r for r in s.run_manager.rows}
        for ident,point in saved.items():
            row=restored[ident]
            assert row.get('result')['silicon_report']['status']=='passed'
            assert model.file_digest(row['path']/'result.json')==point['checksum']
        assert not errors,errors
        print('PASS · 108 distinct RC points executed, evidence checked and restored through Studio')
    finally:
        if s.run_manager.busy:
            s.run_manager.cancel(s.run_manager.rows)
            deadline=time.monotonic()+15
            while s.run_manager.busy and time.monotonic()<deadline:
                QTest.qWait(50)
        s.saved_hash=model.digest(s.project)
        s.close()
        app.processEvents()
