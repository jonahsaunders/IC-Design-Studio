"""Read portable tabular or logic samples into the calculator's result interface."""
import cmath
import csv
import math
import re
from pathlib import Path
from .wavecalc import UNITS


def read_csv(path):
    path=Path(path)
    if path.stat().st_size>32*1024*1024:raise ValueError('Select a CSV up to 32 MiB.')
    with path.open(encoding='utf-8-sig',newline='') as stream:
        rows=csv.reader(stream);header=[s.strip() for s in next(rows,[])]
        if not 2<=len(header)<=257:raise ValueError('CSV needs one X column and 1–256 signal columns.')
        xlabel=header[0]
        scale=1.;xunit=None
        xname=re.sub(r'[\s_()\[\]]+','',xlabel).lower()
        time=re.fullmatch(r'(?:time|t)(fs|ps|ns|us|µs|ms|s)?',xname)
        frequency=re.fullmatch(r'(?:frequency|freq|f)(hz|khz|mhz|ghz)?',xname)
        if time:
            kind='tran';scale={'fs':1e-15,'ps':1e-12,'ns':1e-9,'us':1e-6,'µs':1e-6,'ms':1e-3,'s':1,None:1}[time[1]]
            xlabel='Time (s)'
        elif frequency:
            kind='ac';scale={'hz':1,'khz':1e3,'mhz':1e6,'ghz':1e9,None:1}[frequency[1]]
            xlabel='Frequency (Hz)'
        else:
            kind='dc';m=re.search(r'\(([^()]+)\)$',xlabel)
            if m and m[1] in UNITS:xunit=UNITS[m[1]]
        columns={}
        for i,field in enumerate(header[1:]):
            m=re.fullmatch(r'(.*?)(?:\s+\(([^()]*)\))?',field)
            name=m[1].strip();unit=m[2] if m[2] is not None else 'V'
            if not name or unit not in UNITS:raise ValueError('Use a signal name and a supported unit in parentheses.')
            base,sep,part=name.rpartition('.')
            if not sep or part not in ('real','imag'):base,part=name,'value'
            if not base:raise ValueError('Give every complex signal a name.')
            entry=columns.setdefault(base,{'unit':unit})
            if part in entry or entry['unit']!=unit:raise ValueError('Repeated column or incompatible signal units for '+base)
            entry[part]=i
        if len({name.casefold() for name in columns})!=len(columns):raise ValueError('Use distinct signal names.')
        for name,col in columns.items():
            if set(col) not in ({'unit','value'},{'unit','real','imag'}):
                raise ValueError('Supply matching .real and .imag columns for '+name)
        x=[];traces={name:[] for name in columns};phases={name:[] for name,col in columns.items() if 'imag' in col}
        for row in rows:
            if not row:continue
            try:
                if len(row)!=len(header):raise ValueError()
                values=list(map(float,row));t=values.pop(0)*scale
                if not math.isfinite(t) or not all(map(math.isfinite,values)) or x and t<=x[-1]:raise ValueError()
            except ValueError:raise ValueError(f'Expected finite numbers and increasing coordinates on CSV line {rows.line_num}.') from None
            x.append(t)
            if len(x)>200000 or len(x)*len(columns)>4_000_000:raise ValueError('Reduce the CSV sampling rate or signal count.')
            for name,col in columns.items():
                if 'value' in col:traces[name].append(values[col['value']])
                else:
                    z=complex(values[col['real']],values[col['imag']])
                    traces[name].append(abs(z));phases[name].append(math.degrees(cmath.phase(z)))
        if len(x)<2:raise ValueError('Select at least two rows of samples.')
    return dict(x=x,x_label=xlabel,x_axis_unit=xunit,settings={'type':kind},traces=traces,phase=phases,
                trace_units={name:UNITS[col['unit']] for name,col in columns.items()},imported_from=path.name)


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
