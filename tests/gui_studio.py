"""Qt desktop checks for the unified workspace."""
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
        from tests.test_studio import circuit
        from icstudio import studio_graph
        def wait(check,seconds=35):
            end=time.monotonic()+seconds
            while time.monotonic()<end:
                app.processEvents()
                if errors:
                    raise AssertionError(errors)
                if check():
                    return
                time.sleep(.01)
            raise AssertionError([(r['state'],r.get('log','')[-240:]) for r in s.run_manager.rows])
        p,plan=circuit()
        s.set_project(p)
        w=s.session.open()
        assert w,errors
        for page in s.session.commands:
            w.select_page(page)
            app.processEvents()
            assert not w.note.text(),(page,w.note.text())
            assert not errors,errors
            print('PASS ·',page,flush=True)
        if len(sys.argv)==2:
            captures=Path(sys.argv[1])
            captures.mkdir(parents=True,exist_ok=True)
        def capture(name):
            if len(sys.argv)==2:
                app.processEvents()
                assert w.grab().save(str(captures/(name+'.png')))
        w.select_page('Learning')
        learning=w.extras['Learning']
        assert learning.next and learning.records
        w.select_page('Changes')
        w.pin()
        w.select_page('Verification')
        assert not w.report['plans'][0]['affected']
        w.select_page('Experiments')
        trials=w.extras['Experiments']
        trials.target.setCurrentIndex(trials.target.findData('R1.value'))
        trials.run()
        wait(lambda:not s.run_manager.busy)
        trials.calculate()
        assert len(trials.scores)==3,[(r['state'],r['log'][-240:],trials.table.item(i,4).text())
                                     for i,r in enumerate(trials.rows)]
        assert s.project==w.baseline
        trials.table.selectRow(1)
        trials.plot()
        wave=w.extras['Waveforms']
        a,b=[x[2] for x in wave.panes]
        assert a.peer is b and 'RMS' in wave.info.text(),wave.info.text()
        wave.peak()
        assert a.a==b.a==a.peak_sample and a.a is not None
        assert a.dark==b.dark==s.dark
        a.a=2
        a.sync()
        assert b.a==2
        capture('waveforms')
        w.select_page('Experiments')
        from PySide6.QtWidgets import QMessageBox
        with patch.object(QMessageBox,'question',return_value=QMessageBox.Yes):
            trials.apply()
            assert w.baseline!=s.project
            w.select_page('Verification')
            assert w.report['plans'][0]['affected'],w.report
            w.verify()
        wait(lambda:not s.run_manager.busy)
        w.reload()
        assert w.report['plans'][0]['status']=='Passed',w.report
        capture('verification')
        w.select_page('Review')
        panel=w.extras['Review']
        panel.person.setText('Local test')
        panel.notes.setPlainText('Reviewed the output voltage')
        panel.decision.setCurrentText('Reviewed')
        dest=Path(tmp)/'review.json'
        with patch('icstudio.studio_pages.QFileDialog.getSaveFileName',return_value=(str(dest),'')):
            panel.export('.json')
        assert dest.is_file()
        with patch('icstudio.studio_pages.QFileDialog.getOpenFileName',return_value=(str(dest),'')):
            panel.load()
        panel.reproduce()
        assert 'match' in w.note.text(),w.note.text()
        capture('review')
        print('PASS · Isolated experiments, linked plots, one edit and exact verification',flush=True)
        s.undo()
        w.reload()
        assert panel.decision.currentText()=='Open'
        panel.reproduce()
        assert 'design' in w.note.text(),w.note.text()
        # Undo creates a new revision. Every field except the history metadata must round-trip.
        assert s.project['revision']>w.baseline['revision']
        assert s.project==dict(w.baseline,revision=s.project['revision'],modified=s.project['modified'])
        assert studio_graph.assess(s.project,s.run_manager.rows)['plans'][0]['status']=='Stale'
        # Switch documents while a real nine-case review is pending.
        from tests.test_studio import job,row
        from icstudio.test_plans import prepare
        wide,plan=circuit()
        plan['temperatures']=list(range(9))
        s.set_project(wide)
        s.run_manager.rows.extend(row(j) for j in prepare(s.project,plan,job))
        w.select_page('Verification')
        assert w.evidence.worker and w.report is None
        replacement,_=circuit()
        s.set_project(replacement)
        w.reload()
        wait(lambda:w.evidence.worker is None)
        assert w.report['project']==replacement['id']
        assert w.report['plans'][0]['status']=='Not run'
        w.close()
        project=model.example('rc')
        layer=project['pdk']['layers'][0]['name']
        project['cells'][0]['shapes']=[dict(id=model.uid(),kind='rect',layer=layer,points=[[0,0],[800,800]],net='') for _ in range(2)]
        extra=dict(id=model.uid(),name='child',ports=[],devices=[],shapes=[])
        project['cells'].append(extra)
        s.set_project(project)
        nav=s.session
        nav.deliver()
        nav.open('Layout')
        view=w.extras['Layout']
        view.scan()
        wait(lambda:view.worker is None)
        assert view.result and abs(view.result['area_um2']-.64)<1e-9,view.message.text()
        assert len(view.result['windows'])==64 and all(v['density']==1 for v in view.result['windows'])
        view.map.setCurrentCell(0,0)
        view.locate()
        assert s.mode_combo.currentIndex()==1
        s.mode_combo.setCurrentIndex(0)
        nav.deliver()
        assert nav.visit(extra['id'])
        nav.deliver()
        assert nav.tabs.count()==2 and s.cid==extra['id']
        nav.travel(False)
        assert s.cid==project['top']
        nav.travel(True)
        assert s.cid==extra['id']
        nav.close_tab(nav.tabs.currentIndex())
        assert nav.tabs.count()==1 and s.cid==project['top']
        other=Path(tmp)/'other.icproj'
        model.save_project(model.example('rc'),other)
        child=nav.new_window(other)
        assert child is nav.new_window(other) and child.project['id']!=s.project['id']
        child.maybe_save=lambda:True
        child.close()
        app.processEvents()
        assert not errors,errors
    finally:
        s.saved_hash=model.digest(s.project)
        s.close()
        app.processEvents()
