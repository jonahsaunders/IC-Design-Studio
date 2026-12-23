"""Exercise both boundaries with real engine output on the Linux source lane."""
import tempfile
import shutil
from pathlib import Path
import unittest

from icstudio import model, mixed_signal, rf_network, studio_signals
from icstudio.sar_example import sar_project
from icstudio.spice_program import find_ngspice


@unittest.skipUnless(all(shutil.which(name) for name in ('ngspice','iverilog','vvp')), 'Native engines required')
class EngineTests(unittest.TestCase):
    def test_native_two_port(self):
        project=model.example('rc')
        project['cells'][0]['devices']=[model.device('R','Rpath',100,100,value='50',nets={'p':'in','n':'out'})]
        settings=dict(ports=rf_network.port_lines('in 0\nout 0'),impedance=50,start=1e6,stop=3e6,
                      points=3,temperature=27,corner='nominal')
        job=rf_network.prepare(project,project['top'],settings,find_ngspice(''))
        with tempfile.TemporaryDirectory() as folder:
            result=rf_network.run(job,folder,lambda *_:None)
        points=studio_signals.rf(result)
        self.assertEqual(len(points),3)
        for point in points:
            self.assertAlmostEqual(point[5],2.)
            self.assertAlmostEqual(point[6],1.)
            self.assertEqual(point[7],'≤ unity')

    def test_native_clocked_replay(self):
        job=mixed_signal.prepare(sar_project())
        with tempfile.TemporaryDirectory() as folder:
            result=mixed_signal.run(job,Path(folder))
            mixed_signal.validate_result(result,job,folder)
        margins=studio_signals.margins(job,result)
        self.assertTrue(margins)
        self.assertGreaterEqual(min(r[-1] for r in margins),0)
        result['mixed_signal']['samples'].pop()
        self.assertRaises(ValueError,studio_signals.margins,job,result)
