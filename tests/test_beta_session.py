import unittest
from icstudio.beta_session import Stopwatch


class BetaTimingTests(unittest.TestCase):
    def test_preserves_first_attempt_and_does_not_infer_outcomes(self):
        times = iter([5,6.875,120,122])
        clock = Stopwatch(lambda:next(times))
        package = dict(sha256='f'*64)
        with self.assertRaises(ValueError):
            clock.start('install',None)
        clock.start('install',package)
        with self.assertRaises(ValueError):
            clock.start('analog',package)
        self.assertNotIn('seconds',clock.records['install'][0])
        self.assertEqual(clock.stop()['seconds'],1.875)
        clock.start('install',package)
        clock.stop()
        self.assertEqual(clock.records['install'],[dict(seconds=x,package_sha256='f'*64) for x in (1.875,2)])
        with self.assertRaises(ValueError):
            clock.stop()
