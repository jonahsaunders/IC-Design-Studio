"""Exercise the review dialog with real GDS geometry or an archived Actions build."""
import sys
import tempfile
from pathlib import Path
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6.QtWidgets import QApplication,QWidget
from PySide6.QtTest import QTest
from icstudio import model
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
    assert not errors, errors
