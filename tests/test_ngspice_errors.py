"""A failed simulation should start with its cause, not a page of solver output."""
import shutil
import tempfile
import unittest
from pathlib import Path

from icstudio.analog_debug import convergence_hints
from icstudio.engines import execute
from icstudio.ngspice_errors import cause

DECKS = {
    'nosuch': 'M1 d g 0 0 nosuch W=1u L=1u\nV1 d 0 1\nV2 g 0 1',
    'missing.lib': '.include "/not/here/missing.lib"\nV1 a 0 1\nR1 a 0 1k',
    'nope': 'V1 a 0 1\nR1 a 0 {nope}',
    'foo': 'V1 a 0 1\nX1 a 0 foo',
    'loop of ideal voltage sources': 'V1 a 0 1\nV2 a 0 2\nR1 a 0 1',
}


class CauseTests(unittest.TestCase):
    def test_recorded_messages(self):
        for log, text in (
                ('Warning: singular matrix:  check node x3.mid\n', 'Net x3.mid has no DC path'),
                ('doAnalyses: TRAN:  Timestep too small; time = 1.2e-09, timestep = 1e-21: trouble with node "out"\n',
                 'at 1.2e-09 s near out'),
                ('doAnalyses: OP:  Timestep too small; cause unrecorded.\n', 'small enough step. Use'),
                ("Error on line 4 : unable to find definition of model pch\n", 'defines model pch'),
                ('Warning: source stepping failed\nNote: No convergence in DC\n', 'did not converge')):
            self.assertIn(text, cause(log))
        self.assertEqual(cause('Total elapsed time (seconds) = 0.1'), '')

    def test_input_problem_outranks_its_consequences(self):
        self.assertIn('Parameter w', cause('singular matrix: check node a\nUndefined parameter [w]\n'))

    def test_hints_cover_missing_inputs(self):
        self.assertEqual(convergence_hints('Could not find include file x.lib')[0]['title'], 'Restore the model files')
        self.assertEqual(convergence_hints('Undefined parameter [w]')[0]['title'], 'Define the parameter')

    @unittest.skipUnless(shutil.which('ngspice'), 'requires ngspice')
    def test_actual_solver_failures(self):
        for expected, body in DECKS.items():
            with self.subTest(expected), tempfile.TemporaryDirectory() as folder:
                deck = Path(folder)/'input.cir'
                deck.write_text('test\n'+body+'\n.op\n.end\n')
                with self.assertRaises(RuntimeError) as raised:
                    execute([shutil.which('ngspice'), '-n', '-b', '-r', Path(folder)/'out.raw', deck], folder)
                first, _, details = str(raised.exception).partition('\n')
                self.assertIn('exited with code', first)
                self.assertIn(expected, first)
                self.assertTrue(details.strip(), 'The original log must stay available')


if __name__ == '__main__':
    unittest.main()
