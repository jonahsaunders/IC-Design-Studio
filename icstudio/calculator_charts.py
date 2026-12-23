"""Coordinate series for engineering plots made from saved calculator expressions."""
import bisect
import math
from dataclasses import dataclass

from .wavecalc import ONE, UNITS, display_unit, evaluate
from .wave_functions import axis, event_times, interpolate


@dataclass
class Chart:
    series: list
    xlabel: str
    ylabel: str
    grid: str = ''
    scatter: bool = False
    colored: bool = False


def folded_eye(data, boundaries):
    """Fold complete intervals onto one UI, interpolating both endpoints."""
    axis(data, 'Eye diagram', 'time')
    ys = data.real_values()
    intervals = [(a, b) for a, b in zip(boundaries, boundaries[1:])
                 if data.x[0] <= a < b <= data.x[-1]]
    if not intervals:
        raise ValueError('The capture contains no complete clock interval.')
    if len(intervals) > 2048:
        raise ValueError('Select at most 2048 cycles using interval().')
    series = []
    for a, b in intervals:
        start = bisect.bisect_right(data.x, a)
        stop = bisect.bisect_left(data.x, b)
        points = [(0., float(complex(interpolate(data, a)).real))]
        points.extend(((data.x[i]-a)/(b-a), ys[i]) for i in range(start, stop))
        points.append((1., float(complex(interpolate(data, b)).real)))
        series.append(points)
    return series


def make_chart(result, mode, expression, secondary='', period=0., level=0., impedance=50.):
    if mode in ('Polar','Smith') and result.get('magnitude_only'):
        from .wavecalc import parse
        from .import_mapping import needs_phase
        if needs_phase(parse(expression),{k.casefold() for k in result['magnitude_only']}):
            raise ValueError('This chart needs phase. Map a phase column or a real/imaginary pair.')
    data = evaluate(expression, result)
    axis(data, mode)
    unit = display_unit(expression, data)
    if mode in ('XY', 'Scatter'):
        ref = evaluate(secondary, result)
        if (ref.domain, ref.x) != (data.domain, data.x):
            raise ValueError('X and Y must use the same sample coordinates.')
        return Chart([list(zip(ref.real_values(), data.real_values()))],
                     secondary+' ('+display_unit(secondary, ref)+')', expression+' ('+unit+')',
                     scatter=mode=='Scatter')
    if mode in ('Ideal-clock eye', 'External-clock eye', 'Recovered-clock eye'):
        axis(data, mode, 'time')
        if mode == 'Ideal-clock eye':
            if not math.isfinite(period) or period <= 0:
                raise ValueError('Enter a positive, finite period.')
            n = (data.x[-1]-data.x[0])/period
            if not 1 <= n < 2049:
                raise ValueError('Choose a window of 1 to 2048 complete clock periods.')
            boundaries = [data.x[0]+i*period for i in range(math.floor(n)+1)]
        elif mode == 'Recovered-clock eye':
            from .wave_clock import recovered_boundaries
            boundaries = recovered_boundaries(data,level,period)
        else:
            clock = evaluate(secondary, result)
            axis(clock, mode, 'time')
            boundaries = event_times(clock, level, True)
        return Chart(folded_eye(data, boundaries), 'Clock phase (UI)', expression+' ('+unit+')')
    if mode not in ('Polar', 'Smith'):
        raise ValueError('Unknown chart type.')
    values = [complex(v) for v in data.values]
    if mode == 'Smith':
        if data.unit == UNITS['Ohm']:
            if not math.isfinite(impedance) or impedance <= 0:
                raise ValueError('Enter a positive reference resistance in ohms.')
            if any(v == -impedance for v in values):
                raise ValueError('Reflection coefficient is singular at the negative reference resistance.')
            values = [(v-impedance)/(v+impedance) for v in values]
        elif data.unit != ONE:
            raise ValueError('Select a reflection coefficient or complex impedance.')
        return Chart([[(v.real, v.imag) for v in values]], 'Real reflection coefficient',
                     'Imaginary reflection coefficient', 'smith')
    return Chart([[(v.real, v.imag) for v in values]], 'Real ('+unit+')', 'Imaginary ('+unit+')', 'polar')
