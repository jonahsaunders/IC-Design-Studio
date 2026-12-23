"""Exercise the review dialog with real GDS geometry or an archived Actions build."""
import json
import sys
import tempfile
from pathlib import Path
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from unittest.mock import patch
from PySide6.QtWidgets import QApplication,QWidget
from PySide6.QtTest import QTest
from icstudio import model, tapeout_review
from icstudio.verification_center_ui import ReviewWindow
from icstudio.handoff_bundle import build
from icstudio.tapeout_review import PINS


class Window(QWidget):
    def guard(self, fn):
        fn()


def run(package, root, project):
    studio = Window()
    studio.project = project
    studio.cid = project['top']
    studio.path = None
    dialog = ReviewWindow(studio,package)
    dialog.open_folder(root)
    dialog.show()
    start = time.monotonic()
    while dialog.pending and time.monotonic()-start<40:
        # Yield to the Python report worker even on a busy shared runner.
        QApplication.processEvents()
        time.sleep(.01)
    assert dialog.report and dialog.report['status']=='reviewed', dialog.note.text()
    assert dialog.summary.rowCount()>=15 and dialog.bundle.isEnabled()
    for title in ('Setup','Hold'):
        dialog.navigate(next(i for i,r in enumerate(dialog.rows) if r[0]==title),0)
        assert dialog.corners.rowCount()==9 and dialog.steps.rowCount()>0
    dialog.tabs.setCurrentIndex(2)
    dialog.pins.selectRow(0)
    assert dialog.marker is not None and dialog.pins.rowCount()>=45
    assert dialog.checks.rowCount()==17
    dialog.compare(dialog.report)
    assert dialog.delta.rowCount()==9
    assert all(float(dialog.delta.item(i,j).text())==0 for i in range(9) for j in (1,2,3))
    dialog.open_corner(0,2)
    dialog.steps.selectRow(0)
    dialog.probe_stage()
    assert dialog.bundle.isEnabled()
    with tempfile.TemporaryDirectory() as tmp:
        record=build(project,package,root,studio.cid,Path(tmp)/'demo.zip',dialog.report)
        assert record['shuttle_acceptance']=='not_run'
    dialog.close()
    print('PASS · Critical paths, power, GDS pins, 15 prechecks, RTL, gates and bound handoff')


def wait(dialog):
    start = time.monotonic()
    while dialog.pending and time.monotonic()-start<40:
        QApplication.processEvents()
        time.sleep(.01)
    QApplication.processEvents()
    assert not dialog.pending, dialog.note.text()


def run_placements():
    """Generated fixture: separate two flip-flops of one type, and never loosen the review."""
    from tests.test_tapeout_review import ReportTests
    from tests.test_timing_placements import FLOP, TOP, TimingPlacements, routed_def
    data, geometry = ReportTests(), TimingPlacements()
    data.setUp()
    geometry.setUp()
    try:
        sub = data.root/tapeout_review.SUB
        data.gds.write_bytes(geometry.gds.read_bytes())
        (sub/f'{TOP}.v').write_text(geometry.netlist)
        for report in data.root.glob('timing_paths/*/m*.rpt'):
            # clk is a stream label, renamed/ is a block the DEF does not know.
            cells = [('clk','in'),('_121_/D',FLOP),('_125_/D',FLOP),('renamed/state[0]/D',FLOP),('x1/A','absent_cell')]
            lines = ''.join(f'  0.01 0.{i+1} ^ {pin} ({cell})\n  n{i} (net)\n' for i,(pin,cell) in enumerate(cells))
            report.write_text(report.read_text().replace('  0.02 0.4 ^ u1/Q (ff)\n  data (net)\n',lines))
        data.bind()
        final = geometry.home/'uart/final'
        for source, name in ((f'{TOP}.gds',f'gds/{TOP}.gds'),(f'{TOP}.v',f'nl/{TOP}.nl.v'),('commit_id.json','commit_id.json')):
            geometry.write(final/name,(sub/source).read_bytes())
        routed = geometry.write(final/f'def/{TOP}.def',routed_def())
        studio = Window()
        studio.project, studio.cid, studio.path = data.project, data.project['top'], None
        dialog = ReviewWindow(studio,data.package)
        dialog.open_folder(data.root)
        dialog.show()
        wait(dialog)
        assert dialog.report['status']=='reviewed', dialog.note.text()
        before, status = json.dumps(dialog.report,sort_keys=True), dialog.note.text()

        def places():
            return [dialog.steps.item(i,5).text() for i in range(dialog.steps.rowCount())]

        def probe(i):
            dialog.open_corner(0,1)
            dialog.steps.selectRow(i)
            dialog.probe_stage()
            return len(dialog.highlights), dialog.marker is not None, dialog.note.text()

        unknown = ['Exact pin','3 possible','3 possible','3 possible','Not found']
        assert places()==unknown, places()
        assert probe(0)[:2]==(0,True)
        count, marker, note = probe(1)
        assert (count,marker)==(3,False) and 'no instance placement map' in note, note
        # An unresolved stage also clears the earlier highlight.
        assert probe(4)[:2]==(0,False) and dialog.note.text().startswith('No location')

        dialog.load_placements(routed)
        wait(dialog)
        assert '8 cells confirmed' in dialog.map_note.text(), dialog.map_note.text()
        assert places()==['Exact pin','Exact cell','Exact cell','3 possible','Not found'], places()
        seen = []
        for i,name in ((1,'_121_'),(2,'_125_')):
            count, marker, note = probe(i)
            assert (count,marker)==(1,False) and note.startswith('Exact cell · '+name+' '), note
            seen.append(dialog.highlights[0].rect().getRect())
        assert seen[0]!=seen[1]
        count, _, note = probe(3)
        assert count==3 and 'no instance renamed/state[0]' in note, note

        saved = geometry.home/'placements.json'
        with patch('icstudio.verification_center_ui.QFileDialog.getSaveFileName',return_value=(str(saved),'')):
            dialog.save_placements()
        with patch('icstudio.verification_center_ui.QFileDialog.getSaveFileName',return_value=(str(data.root/'map.json'),'')):
            try:
                dialog.save_placements()
            except ValueError as exc:
                assert 'outside the evidence' in str(exc)
            else:
                raise AssertionError('The evidence folder was writable.')
        dialog.load_placements(saved)
        wait(dialog)
        assert places()[1]=='Exact cell'

        # A swapped, foreign or mismatched map is not used, and the older one is dropped.
        mapping = json.loads(saved.read_text())
        rows = mapping['instances']
        rows[0]['bounds'], rows[1]['bounds'] = rows[1]['bounds'], rows[0]['bounds']
        edited = geometry.write(geometry.home/'edited.json',json.dumps(mapping))
        other = geometry.write(geometry.home/'other/final/def/'/f'{TOP}.def',routed_def())
        for path, words in ((edited,'edited'),(other,'not next to the reviewed'),(geometry.home/'none.def','')):
            dialog.load_placements(saved)
            wait(dialog)
            probe(1)
            dialog.load_placements(path)
            assert not dialog.highlights
            wait(dialog)
            text = dialog.map_note.text()
            assert text.startswith('Placement map not used.') and words in text, text
            assert dialog.mapping is None and places()==unknown and dialog.bundle.isEnabled()

        # The map is diagnostic only: the review, its status and the handoff are unchanged.
        dialog.load_placements(saved)
        wait(dialog)
        assert json.dumps(dialog.report,sort_keys=True)==before
        assert 'placement' not in ''.join(r[0].lower() for r in dialog.rows)
        # Rechecking drops the map, and it cannot unlock a blocked handoff.
        (data.root/'precheck_reports/results.xml').write_text('<testsuites/>')
        data.bind()
        dialog.verify()
        assert dialog.mapping is None
        wait(dialog)
        assert dialog.report['status']=='blocked' and not dialog.bundle.isEnabled()
        blocked = dialog.note.text()
        dialog.load_placements(saved)
        wait(dialog)
        assert places()[1]=='Exact cell' and dialog.note.text()==blocked
        assert dialog.report['status']=='blocked' and not dialog.bundle.isEnabled()

        # The archived 10 ns reference has nine corners and no placements.
        archive = json.loads((Path(__file__).resolve().parents[1]/'docs/validation/sky26e-uart-paths-2026-12-11.json').read_text(encoding='utf-8'))
        dialog.present(archive)
        assert dialog.mapping is None and dialog.corners.rowCount()==9
        steps = 0
        for corner in range(9):
            for kind in (1,2):
                dialog.open_corner(corner,kind)
                steps += dialog.steps.rowCount()
                assert 'Exact cell' not in places()
        assert steps==350, steps
        dialog.close()
        assert status.startswith('Local checks passed')
        print('PASS · Exact cells, possible cells, refused maps and an unchanged review (generated fixture)')
    finally:
        geometry.doCleanups()
        data.doCleanups()


if __name__=='__main__':
    app=QApplication([])
    def fail(kind,error,tb):
        import traceback
        traceback.print_exception(kind,error,tb)
        errors.append(str(error))
    errors=[]
    sys.excepthook=fail
    if len(sys.argv)==3:
        run(sys.argv[1],sys.argv[2],model.load_project('examples/digital-uart.icproj'))
    else:
        import klayout.db as db
        from tests.test_tapeout_review import ReportTests
        data=ReportTests()
        data.setUp()
        try:
            layout=db.Layout()
            layout.dbu=.001
            top=layout.create_cell(data.top)
            child=layout.create_cell('gate')
            layer=layout.layer(68,20)
            child.shapes(layer).insert(db.Box(0,0,161000,111520))
            top.insert(db.CellInstArray(child.cell_index(),db.Trans()))
            for i,name in enumerate(sorted(PINS)):
                top.shapes(layer).insert(db.Text(name,db.Trans(i*3000,1000)))
            layout.write(str(data.gds))
            data.bind()
            run(data.package,data.root,data.project)
        finally:
            data.doCleanups()
        run_placements()
    assert not errors, errors
