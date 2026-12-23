"""Exercise fixture editing, point selection and crossing markers in Qt."""
import os
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtCore import QObject,Qt,Signal
from PySide6.QtWidgets import QApplication,QDialog,QVBoxLayout
from icstudio.model import clone,load_project,validate
from icstudio.simulation_setup_ui import SimulationSetup
from icstudio.setup_outputs_ui import OutputEditor
from icstudio.testbench_ui import editor
from icstudio.run_preview import RunPreview
from icstudio.plot import WavePlot
from icstudio.setup_results_ui import inspect_delay
from icstudio.testbenches import simulate

EXAMPLE=Path(__file__).resolve().parents[1]/'examples'/'inverter_delay.icproj'


class EngineQueue(QObject):
    changed=Signal()
    def __init__(self):
        super().__init__();self.jobs=[];self.rows=[]
    def enqueue_many(self,jobs,directory,names):
        self.jobs.extend(jobs)


class Settings(dict):
    def value(self,key,default=None):return self.get(key,default)
    setValue=dict.__setitem__


class Host(QDialog):
    def __init__(self):
        super().__init__();self.project=load_project(EXAMPLE);self.dark=False
        self.cid=self.project['cells'][0]['id'];self.jobs_dir='';self.run_manager=EngineQueue();self.settings=Settings()

    def flush_inspector(self):return True

    def commit(self,change,title):
        candidate=clone(self.project);change(candidate);validate(candidate);self.project=candidate

    def prepare_simulation(self,settings,engine,project=None,cid=None):
        return dict(project=clone(project or self.project),settings=clone(settings),cell=cid,engine=engine,executable='ngspice')


class FixtureUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        self.host=Host()
        self.win=SimulationSetup(self.host)

    def tearDown(self):
        self.win.close();self.host.close()

    def test_launch_from_dut_toggle_and_run_enabled_analyses(self):
        self.assertEqual(self.win.fixtures.currentText(),'tb_inverter')
        self.win.analyses.item(1,0).setCheckState(Qt.Checked)
        self.win.run()
        self.assertEqual(len(self.host.run_manager.jobs),2)
        self.assertTrue(all(j['cell']==self.host.project['top'] for j in self.host.run_manager.jobs))
        self.win.variables.item(0,1).setText('30f');self.win.run()
        self.assertEqual(self.host.run_manager.jobs[-1]['project']['parameters']['CL'],'30f')
        self.assertEqual(self.host.run_manager.jobs[0]['project']['parameters']['CL'],'20f')

    def test_schematic_outputs_polarity_and_branch_sign(self):
        project=self.host.project;cell=project['cells'][1]
        w=OutputEditor(project,cell,[],lambda:'tran');by={p['name']:p for p in cell['devices']}
        w.mode.setCurrentIndex(1)
        w.pick(('pin',by['XDUT']['id'],'OUT'));w.pick(('pin',by['XDUT']['id'],'IN'))
        w.mode.setCurrentIndex(2);w.pick(('pin',by['VDD']['id'],'p'))
        self.assertEqual([r['expression'] for r in w.rows()],['V("vout") - V("vin")','I("VDD")'])
        self.assertIn('+ terminal',w.note.text())
        self.assertTrue(w.rows()[1]['plot'])
        dlg=editor(self.host,project['testbenches'][0],fixture_id=cell['id'])
        self.assertEqual(dlg.output_page.rows(),project['testbenches'][0]['outputs'])
        dlg.reject();w.close()

    def test_preview_netlist_and_selected_index(self):
        parent=QDialog(self.host);parent.studio=self.host
        dlg=RunPreview(parent,self.host.project['test_plans'][0]);self.assertEqual(dlg.points.rowCount(),3)
        dlg.points.selectRow(2);job=dlg.jobs(True)[0]
        self.assertEqual((job['case']['index'],job['project']['parameters']['CL']),(3,'40f'))
        dlg.netlist()
        from PySide6.QtWidgets import QPlainTextEdit
        netlist=dlg.netlist_dialog.findChild(QPlainTextEdit).toPlainText().lower()
        self.assertIn('.tran',netlist);self.assertIn('4e-14',netlist)
        self.host.project['parameters']['CL']='12f'
        with self.assertRaisesRegex(ValueError,'changed'):dlg.jobs()
        parent.close()

    @unittest.skipUnless(os.environ.get('ICSTUDIO_TEST_NGSPICE'),'requires ngspice')
    def test_inspect_interpolated_crossings_on_waveform(self):
        from PySide6.QtWidgets import QTabWidget,QLabel
        project=self.host.project;bench=project['testbenches'][0]
        with tempfile.TemporaryDirectory() as tmp:
            r=simulate(project,bench,os.environ['ICSTUDIO_TEST_NGSPICE'],tmp)
        view=SimpleNamespace(wave=r,project=project,plot=WavePlot(),tabs=QTabWidget(),note=QLabel())
        inspect_delay(view,bench,bench['measurements'][0])
        self.assertEqual([m['trace'] for m in view.plot.markers],['vin','vout'])
        self.assertAlmostEqual(view.plot.markers[1]['x']-view.plot.markers[0]['x'],
                               r['measurements']['measurements'][0]['value'],places=18)


if __name__=='__main__':unittest.main()
