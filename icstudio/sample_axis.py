"""Exact cursor selection and trace thinning for immutable sampled data and repeated sweep axes."""
from bisect import bisect_left, bisect_right
from itertools import pairwise
from math import isfinite, sqrt


class SampleAxis:
    def __init__(self, xs):
        if not xs:
            raise ValueError('No samples to inspect.')
        self.xs, self.size = xs, len(xs)
        self.order = 1 if xs[0] <= xs[-1] else -1
        if not all(a<=b if self.order>0 else a>=b for a,b in pairwise(xs)):
            self.order = 0
        self.low, self.high = min(xs), max(xs)

    def nearest(self, x, distance=None):
        xs = self.xs
        if distance is None:
            distance = lambda i: abs(xs[i]-x)
        if not self.order:
            return min(range(len(xs)), key=distance)
        # Select in the plotted coordinate space, including log axes. Keep
        # the original first-sample tie break on duplicate time points.
        def lower(value):
            if self.order > 0:
                return bisect_left(xs,value)
            return bisect_left(xs,-value,key=lambda t:-t)
        i = lower(x)
        if i==0:
            return 0
        j = lower(xs[i-1])
        return j if i==len(xs) or distance(j)<=distance(i) else i


    def window(self, low, high):
        """Half-open index range covering [low, high] plus one neighbor on each side."""
        if not self.order:
            return 0, self.size
        if self.order > 0:
            start, stop = bisect_left(self.xs, low), bisect_right(self.xs, high)
        else:
            start = bisect_left(self.xs, -high, key=lambda t: -t)
            stop = bisect_right(self.xs, -low, key=lambda t: -t)
        return max(0, start-1), min(self.size, stop+1)


def envelope(ys, start, stop, buckets, gaps=()):
    """Indices that draw ys[start:stop] without losing a peak, dip or gap.

    Taking every nth sample hides pulses narrower than n samples. Each bucket
    keeps its first, lowest, highest and last defined sample instead.
    """
    hidden = {i for i in gaps if start <= i < stop}
    if stop-start <= 4*buckets:
        return list(range(start, stop))
    kept = set(hidden)
    for k in range(buckets):
        a = start+(stop-start)*k//buckets
        b = start+(stop-start)*(k+1)//buckets
        if hidden:
            defined = [i for i in range(a, b) if i not in hidden]
            if not defined:
                continue
            kept.update((defined[0], defined[-1], min(defined, key=ys.__getitem__), max(defined, key=ys.__getitem__)))
        else:
            part = ys[a:b]
            kept.update((a, b-1, a+part.index(min(part)), a+part.index(max(part))))
    return sorted(kept)


def residual(a,b,gaps):
    """Scaled sum of squares without allocating an extra array per sample."""
    if len(a)!=len(b):
        raise ValueError('Trace lengths differ.')
    peak, index, total, count = 0., None, 0., 0
    for i,(left,right) in enumerate(zip(a,b)):
        if i in gaps:
            continue
        delta = abs(right-left)
        if not isfinite(delta):
            raise ValueError('Undefined difference. Check the sampled values and trace gaps.')
        if index is None:
            index = i
        if delta > peak:
            total = total*(peak/delta)**2 + 1
            peak, index = delta, i
        elif peak:
            total += (delta/peak)**2
        count += 1
    return (peak,index,peak*sqrt(total/count),count) if count else None
