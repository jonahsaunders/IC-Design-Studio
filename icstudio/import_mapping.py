"""Portable CSV column mappings with explicit axis, units and AC representation."""
import ast
import cmath
import csv
import math
import re
from pathlib import Path
from .wavecalc import UNITS

TIME={'s':1.,'ms':1e-3,'µs':1e-6,'us':1e-6,'ns':1e-9,'ps':1e-12,'fs':1e-15}
FREQUENCY={'Hz':1.,'kHz':1e3,'MHz':1e6,'GHz':1e9}
SCALES={k:(k,1.) for k in UNITS if k}
SCALES.update({'mV':('V',1e-3),'µV':('V',1e-6),'mA':('A',1e-3),'µA':('A',1e-6),'nA':('A',1e-9),'pA':('A',1e-12)})
for canonical,prefixes in [('F',{'p':1e-12,'f':1e-15,'n':1e-9,'µ':1e-6}),('H',{'n':1e-9,'µ':1e-6,'m':1e-3}),('Ohm',{'k':1e3,'M':1e6})]:
    for prefix,factor in prefixes.items():SCALES[prefix+canonical]=(canonical,factor)
AXES={'Time':TIME,'Frequency':FREQUENCY,'Sweep':{'Unspecified':1.,**{u:v[1] for u,v in SCALES.items()}}}
ROLES=('Value','Real','Imaginary','Magnitude','Magnitude (dB)','Phase (°)','Phase (rad)','Ignore')


def header(stream):
    fields=[s.strip() for s in next(stream,[])]
    if not 2<=len(fields)<=257:raise ValueError('CSV needs one coordinate and 1–256 signal columns.')
    if not all(fields) or len(set(fields))!=len(fields):raise ValueError('CSV column headings must be nonempty and unique.')
    return fields


def inspect_csv(path):
    path=Path(path)
    if path.stat().st_size>32*1024*1024:raise ValueError('Select a CSV up to 32 MiB.')
    with path.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.reader(f)
        return header(reader)


def inferred(fields):
    axis=fields[0];name=re.sub(r'[\s_()\[\]]+','',axis).lower()
    kind='Sweep';unit='Unspecified'
    for title,prefix,units in [('Time',r'(?:time|t)',TIME),('Frequency',r'(?:frequency|freq|f)',FREQUENCY)]:
        for key in units:
            if re.fullmatch(prefix+re.escape(key.lower()),name) or re.fullmatch(prefix,name):
                kind=title;unit=key;break
        if kind!='Sweep':break
    if kind=='Sweep':
        m=re.search(r'\(([^()]+)\)$',axis)
        if m and m[1] in SCALES:unit=m[1]
    cols=[]
    for field in fields[1:]:
        m=re.fullmatch(r'(.*?)(?:\s+\(([^()]*)\))?',field)
        base=m[1].strip();u='V' if m[2] is None else m[2] or '1';role='Value'
        for suffix,r in [('.real','Real'),('.imag','Imaginary')]:
            if base.endswith(suffix):base=base[:-len(suffix)];role=r;break
        cols.append(dict(column=field,signal=base,role=role,unit=u))
    return dict(axis=axis,kind=kind,unit=unit,columns=cols)


def layout(fields,mapping):
    axis=mapping.get('axis');kind=mapping.get('kind');unit=mapping.get('unit')
    if axis not in fields or kind not in AXES or unit not in AXES[kind]:raise ValueError('Choose the coordinate column, quantity and unit.')
    groups={};used={axis}
    for col in mapping.get('columns',[]):
        role=col['role']
        if role=='Ignore':continue
        key=col['column'];name=col['signal'].strip();u=col['unit']
        if key not in fields:raise ValueError('Missing mapped column: '+key)
        if key in used or not name or role not in ROLES or (not role.startswith('Phase') and u not in SCALES):
            raise ValueError('Give each mapped column a distinct role, a signal name and a supported unit.')
        used.add(key);part=groups.setdefault(name,{})
        if role in part:raise ValueError('Repeated '+role+' for '+name+'.')
        component=('deg' if role=='Phase (°)' else 'rad',1.) if role.startswith('Phase') else SCALES[u]
        part[role]=(fields.index(key),*component)
    if not groups or len({k.casefold() for k in groups})!=len(groups):
        raise ValueError('Choose at least one signal and give distinct signals unique names.')
    for name,parts in groups.items():
        roles=set(parts);mags=roles&{'Magnitude','Magnitude (dB)'};phase=roles&{'Phase (°)','Phase (rad)'}
        ok=roles=={'Value'} or roles=={'Real','Imaginary'} or len(mags)==1 and len(phase)<=1 and roles==mags|phase
        if not ok:raise ValueError('Choose a value, a real/imaginary pair, or a magnitude with optional phase for '+name+'.')
        if len({v[1] for k,v in parts.items() if k not in phase})!=1:raise ValueError('The component units differ for '+name+'.')
    return fields.index(axis),AXES[kind][unit],groups


def read(path,mapping=None,preview=0):
    path=Path(path)
    fields=inspect_csv(path)
    config=mapping if mapping is not None else inferred(fields)
    xi,scale,groups=layout(fields,config)
    traces={k:[] for k in groups};phases={};units={};missing=[]
    for name,parts in groups.items():
        units[name]=UNITS[next(v[1] for role,v in parts.items() if not role.startswith('Phase'))]
        if 'Real' in parts or any(k.startswith('Phase') for k in parts):phases[name]=[]
        elif any(k.startswith('Magnitude') for k in parts):missing.append(name)
    xs=[]
    with path.open(encoding='utf-8-sig',newline='') as stream:
        reader=csv.reader(stream)
        if header(reader)!=fields:raise ValueError('The CSV headings changed. Reopen the import.')
        for row in reader:
            if not row:continue
            try:
                if len(row)!=len(fields):raise ValueError('The sample has a different column count from the heading.')
                t=float(row[xi])*scale
                if not math.isfinite(t) or xs and t<=xs[-1]:raise ValueError('Coordinates must be finite and strictly increasing.')
                xs.append(t)
                if len(xs)>200000 or len(xs)*len(groups)>4000000:raise ValueError('Reduce the number of samples or signals.')
                for name,parts in groups.items():
                    vals={k:float(row[idx])*factor for k,(idx,_,factor) in parts.items()}
                    if 'Value' in vals:y=vals['Value']
                    elif 'Real' in vals:
                        z=complex(vals['Real'],vals['Imaginary']);y=abs(z);phases[name].append(math.degrees(cmath.phase(z)))
                    else:
                        if 'Magnitude' in vals:y=vals['Magnitude']
                        else:
                            idx,_,factor=parts['Magnitude (dB)'];y=factor*10**(float(row[idx])/20.)
                        if y<0:raise ValueError('Magnitude must be nonnegative.')
                        if name in phases:phases[name].append(vals['Phase (°)'] if 'Phase (°)' in vals else math.degrees(vals['Phase (rad)']))
                    if not math.isfinite(y) or name in phases and not math.isfinite(phases[name][-1]):raise ValueError()
                    traces[name].append(y)
            except (ValueError,OverflowError) as exc:raise ValueError(f'Invalid sample at CSV line {reader.line_num}. '+str(exc)) from None
            if preview and len(xs)>=preview:break
    if len(xs)<2:raise ValueError('Select at least two rows of samples.')
    kind=config['kind'];xu=config['unit'];label=config['axis'];sweep_unit=None
    if kind=='Sweep' and xu!='Unspecified':
        canonical,scale=SCALES[xu]
        sweep_unit=UNITS[canonical]
        if scale!=1.:label=re.sub(r'\s*\([^()]+\)$','',label)+' ('+canonical+')'
    return dict(x=xs,x_label={'Time':'Time (s)','Frequency':'Frequency (Hz)','Sweep':label}[kind],
                x_axis_unit=sweep_unit,settings={'type':{'Time':'tran','Frequency':'ac','Sweep':'dc'}[kind]},
                traces=traces,phase=phases,trace_units=units,magnitude_only=missing,imported_from=path.name,import_mapping=config)


def needs_phase(node,names):
    """Track loss of phase through an expression until magnitude is explicitly selected."""
    if not isinstance(node,ast.AST):return False
    children=[needs_phase(c,names) for c in ast.iter_child_nodes(node)]
    unknown=any(children)
    if isinstance(node,ast.Call):
        fn=node.func.id
        if fn in ('trace','V') and node.args and isinstance(node.args[0],ast.Constant):
            return str(node.args[0].value).casefold() in names
        if fn in ('phase','phase_deg','unwrap','group_delay','phase_margin','gain_margin_db','real','imag','conj','series_l','series_c','series_q','stability_k','stability_mu','maximum_gain','transducer_gain','idft') and unknown:
            raise ValueError('Phase is unavailable. Map real and imaginary columns or add a phase column to the magnitude.')
        if fn in ('abs','db20','db10'):return False
    return unknown
