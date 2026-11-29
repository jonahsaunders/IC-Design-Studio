"""Read portable tabular or logic samples into the calculator's result interface."""
import math
import re
from .wavecalc import UNITS
from .import_mapping import read as read_csv


def digital_signal(vcd,name):
    from .digital_waveform import value_at
    signal=next((s for s in vcd['signals'] if s['name']==name),None)
    if signal is None:raise ValueError('Select a declared VCD signal.')
    if signal['width']>53:raise ValueError('Choose a vector up to 53 bits to retain exact integer codes.')
    events=vcd['changes'][signal['code']]
    width=signal['width'];scale=vcd['timescale']
    m=re.fullmatch(r'(1|10|100)(s|ms|us|ns|ps|fs)',scale)
    step=int(m[1])*{'s':1,'ms':1e-3,'us':1e-6,'ns':1e-9,'ps':1e-12,'fs':1e-15}[m[2]]
    # At one tick several delta cycles can settle to a single visible value.
    settled=dict(events);ticks=sorted(set(settled)|{0,vcd['end_tick']})
    xs=[];ys=[];last=None
    for tick in ticks:
        bits=settled.get(tick) or value_at(events,tick,width)
        if any(b in bits for b in 'xz'):raise ValueError('Numeric measurements require known bits throughout the selected VCD signal.')
        value=int(bits,2);t=tick*step
        if last is not None and value!=last:
            before=math.nextafter(t,-math.inf)
            if before>xs[-1]:xs.append(before);ys.append(last)
        xs.append(t);ys.append(value);last=value
        if len(xs)>200000:raise ValueError('Select a shorter digital capture.')
    if len(xs)<2:raise ValueError('The digital capture has zero duration.')
    return dict(x=xs,x_label='Time (s)',settings={'type':'tran'},traces={name:ys},
                trace_units={name:UNITS['1']},imported_from='VCD')
