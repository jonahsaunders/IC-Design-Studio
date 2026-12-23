"""Reopen a previously executed desktop extraction campaign, without resimulating."""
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
    from icstudio import studio_api,run_archive
    from icstudio.hierarchical_flow import VERIFICATION_STAGES
    root=Path(sys.argv[1]).resolve()
    out=Path(sys.argv[2]).resolve()
    out.mkdir(parents=True,exist_ok=True)
    s.live_check.setChecked(False)
    s.error=errors.append
    s.maybe_save=lambda:True
    s.jobs_dir=root/'runs'
    file=root/'applied.icproj'
    try:
        project=model.load_project(file)
        s.set_project(project,file)
        s.show()
        w=s.session.open('Verification')
        assert w and not w.note.text(),errors
        # The GUI must process independent timer events during the full read.
        from PySide6.QtCore import QTimer
        ticks=[]
        timer=QTimer(w)
        timer.timeout.connect(lambda:ticks.append(time.monotonic()))
        timer.start(40)
        start=time.monotonic()
        assert w.evidence.worker is not None
        while not w.report and not errors and not w.note.text() and time.monotonic()-start<420:
            app.processEvents()
            time.sleep(.01)
        timer.stop()
        assert w.report and len(ticks)>5,(w.note.text(),errors,len(ticks))
        print('Evidence review seconds, UI timer ticks',round(time.monotonic()-start,2),len(ticks),flush=True)
        report=w.report
        assert len(report['comparisons'])==1,report
        comparison=report['comparisons'][0]
        assert comparison['extracted'] and comparison['status']=='Passed' and comparison['cases']==108,comparison
        assert report['plans'][0]['status']!='Passed'
        saved=json.loads((root/'points.json').read_text())
        cases=[r for r in s.run_manager.rows if run_archive.case_index(r).get('group')==comparison['group']]
        assert len(cases)==len(saved)==108
        for row in cases:
            point=saved[row['id']]
            assert row['state']=='Complete'
            assert model.file_digest(row['path']/'result.json')==point['checksum']
            report=json.loads((row['path']/'result.json').read_bytes())['silicon_report']
            assert report['status']=='passed' and report['physical_extraction']['mode']=='rc'
            assert all(point['stages'][k]=='passed' for k in VERIFICATION_STAGES)
            assert report['comparison']==point['comparison']
        packet=studio_api.annotate(w.evidence.captured())
        studio_api.write(out/'review.json',packet)
        studio_api.write(out/'review.html',packet)
        assert not studio_api.reproduce(studio_api.read(out/'review.json'),packet['report'])
        app.processEvents()
        assert w.grab().save(str(out/'overview.png'))
        assert not errors,errors
        print('PASS · 108 saved extractions, unchanged checksums and a distinct schematic status')
    finally:
        s.saved_hash=model.digest(s.project)
        s.close()
        app.processEvents()
