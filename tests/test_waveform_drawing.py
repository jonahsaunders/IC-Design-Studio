"""Long waveforms must keep narrow pulses, zoomed detail and readable tick labels."""
import math
import os
import unittest
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtWidgets import QApplication

from icstudio.plot import WavePlot, engineering, tick_labels
from icstudio.sample_axis import SampleAxis, envelope


def result(xs, ys, **extra):
    return dict(x=xs, x_label='Time (s)', traces={'v': ys}, settings={'type': 'tran'}, **extra)


class EnvelopeTests(unittest.TestCase):
    def test_single_sample_pulse_and_dip_survive(self):
        ys = [0.]*100_001
        ys[50_017], ys[73] = 1.8, -.4
        kept = envelope(ys, 0, len(ys), 800)
        self.assertLessEqual(len(kept), 4*800)
        self.assertEqual((kept[0], kept[-1]), (0, len(ys)-1))
        self.assertTrue({50_017, 73} <= set(kept))
        self.assertEqual(kept, sorted(set(kept)))

    def test_short_range_is_complete(self):
        self.assertEqual(envelope(list(range(900)), 100, 300, 200), list(range(100, 300)))

    def test_gaps_break_the_trace_without_becoming_extremes(self):
        ys = [1.]*10_000
        gaps = [4_321, *range(6_000, 6_400)]
        for i in gaps:
            ys[i] = -99.
        kept = envelope(ys, 0, len(ys), 200, gaps)
        self.assertTrue(set(gaps) <= set(kept))
        self.assertTrue(all(ys[i] == 1. for i in kept if i not in gaps))

    def test_window_covers_edges_in_each_direction(self):
        rising = SampleAxis([0, 1, 2, 3, 4, 5])
        self.assertEqual(rising.window(1.5, 3.5), (1, 5))
        self.assertEqual(rising.window(-9, 9), (0, 6))
        falling = SampleAxis([5, 4, 3, 2, 1, 0])
        self.assertEqual(falling.window(1.5, 3.5), (1, 5))
        self.assertEqual(SampleAxis([0, 1, 0, 1]).window(.2, .3), (0, 4))


class PlotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.plot = WavePlot()
        self.plot.resize(800, 400)

    def test_zoom_restores_every_visible_sample(self):
        xs = [i*1e-9 for i in range(100_001)]
        data = result(xs, [math.sin(i/8) for i in range(len(xs))])
        self.plot.set_result(data)
        self.plot.grab()
        self.assertLess(len(self.plot.drawn_indices(0, data, 'v')), 4_000)
        self.plot._view_bounds = (xs[50_000], xs[50_200], -1.2, 1.2)
        self.plot.grab()
        drawn = self.plot.drawn_indices(0, data, 'v')
        self.assertTrue(set(range(50_000, 50_201)) <= set(drawn))
        self.assertLess(len(drawn), 210)

    def test_descending_sweep_and_gap_result_paint(self):
        self.plot.set_result(result([3., 2., 1., 0.], [0., 1., 2., 3.], trace_gaps={'v': [1]}))
        self.assertFalse(self.plot.grab().isNull())
        self.assertEqual(self.plot.drawn_indices(0, self.plot.result, 'v'), [0, 1, 2, 3])


class TickTests(unittest.TestCase):
    def test_zoomed_ticks_are_distinct_and_accurate(self):
        values = [50+i*.04 for i in range(6)]
        labels = tick_labels(values)
        self.assertEqual(labels, ['50', '50.04', '50.08', '50.12', '50.16', '50.2'])
        self.assertEqual(tick_labels([1e6, 1.0004e6, 1.0008e6], engineering), ['1M', '1.0004M', '1.0008M'])

    def test_ordinary_ticks_keep_their_short_form(self):
        self.assertEqual(tick_labels([0, 20, 40, 60, 80, 100]), ['0', '20', '40', '60', '80', '100'])
        self.assertEqual(tick_labels([.4, .2, 5.5e-17, -.2]), ['0.4', '0.2', '0', '-0.2'])
        self.assertEqual(tick_labels([7, 7]), ['7', '7'])


if __name__ == '__main__':
    unittest.main()
