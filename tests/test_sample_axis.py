"""Cursor snapping must agree with exhaustive lookup on linear and log plots."""
import math
import unittest

from icstudio.sample_axis import SampleAxis, residual


class SampleAxisTests(unittest.TestCase):
    def test_duplicate_descending_and_repeated_sweeps(self):
        for xs in ([1], [1,1,3,6,6,12], [12,6,6,3,1,1], [2,5,10,1,4,15]):
            axis = SampleAxis(xs)
            for x in (0.1,1,1.6,2,3,4.5,5,6,9,10,20):
                with self.subTest(grid=xs,x=x):
                    linear = min(range(len(xs)),key=lambda i:abs(xs[i]-x))
                    self.assertEqual(axis.nearest(x),linear)
                    def log(i):
                        return abs(math.log10(xs[i])-math.log10(x))
                    self.assertEqual(axis.nearest(x,log),min(range(len(xs)),key=log))

    def test_large_axis_uses_bounded_screen_transforms(self):
        xs = list(range(200000))
        axis = SampleAxis(xs)
        calls = []
        def distance(i):
            calls.append(i)
            return abs(xs[i]-104857.25)
        self.assertEqual(axis.nearest(104857.25,distance),104857)
        self.assertLessEqual(len(calls),2)

    def test_one_pass_residual_keeps_first_peak_and_excludes_gaps(self):
        self.assertEqual(residual([1,1],[1,1],set()),(0,0,0,2))
        self.assertIsNone(residual([0],[2],{0}))
        peak,i,rms,count = residual([0]*5,[1,5,-5,28,2],{3})
        self.assertEqual((peak,i,count),(5,1,4))
        self.assertAlmostEqual(rms,math.sqrt(55/4))
        self.assertTrue(math.isfinite(residual([0,0],[1e300,1e301],set())[2]))
        with self.assertRaises(ValueError):
            residual([1],[1,2],set())
        with self.assertRaises(ValueError):
            residual([1],[float('nan')],set())
