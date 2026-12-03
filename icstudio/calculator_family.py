"""Evaluate a calculator expression across the recorded points of one test plan."""
import math
from .calculator_charts import Chart
from .wavecalc import evaluate, display_unit
from .wave_functions import axis, interpolate


def coordinates(labels):
    axes = {k:labels[k] for k in ('corner','temperature','voltage','trial','seed') if labels.get(k) is not None}
    from .plan_sweeps import coordinates as sweep_coordinates
    axes.update(('variable '+name, value) for name,value in sweep_coordinates(labels).items())
    return axes


def slices(records, sweep):
    groups = {}
    for name, labels, source in records:
        if sweep not in labels:
            continue
        fixed = tuple(sorted((k,v) for k,v in labels.items() if k!=sweep))
        groups.setdefault(fixed, []).append((labels[sweep],name,source))
    return groups


def family_chart(points, expression, mode):
    """Points in a slice differ only in the selected coordinate."""
    if not points:raise ValueError('No saved points for this selection.')
    points=sorted(points,key=lambda row:row[0])
    if len({p[0] for p in points})!=len(points):
        raise ValueError('This slice repeats a coordinate. Select a single campaign and test.')
    signals=[]
    total=0
    for coord,name,source in points:
        sig=evaluate(expression,source)
        total+=len(sig.values)
        if total>4_000_000:raise ValueError('Select a smaller family or a coarser interval.')
        signals.append(sig)
    first=signals[0]
    if any(sig.unit!=first.unit or sig.domain!=first.domain or (sig.x is None)!=(first.x is None) for sig in signals):
        raise ValueError('The family has incompatible units or domains.')
    unit=display_unit(expression,first)
    if first.x is None:
        if mode!='Individual curves':raise ValueError('Envelope modes require waveforms.')
        numeric=all(isinstance(x,(int,float)) for x,_,_ in points)
        coords=[row[0] for row in points] if numeric else list(range(len(points)))
        labels=[] if numeric else [f'{i} = {row[0]}' for i,row in enumerate(points)]
        return Chart([list(zip(coords,[s.real_values()[0] for s in signals]))],'Sweep coordinate',
                     expression+' ('+unit+')'),labels
    for signal in signals:axis(signal,'Family plot')
    if mode=='Individual curves':
        return Chart([list(zip(signal.x,signal.real_values())) for signal in signals],
                     first.domain,expression+' ('+unit+')',colored=True),[f'{coord} · {name}' for coord,name,_ in points]
    if len(signals)<2:raise ValueError('An envelope needs two or more waveforms.')
    left=max(sig.x[0] for sig in signals);right=min(sig.x[-1] for sig in signals)
    if right<=left:raise ValueError('The saved waveforms have no common interval.')
    xs=sorted({left,right}|{x for x in first.x if left<x<right})
    if len(xs)*len(signals)>4_000_000:raise ValueError('Select a smaller family or resample to a coarser interval.')
    reductions={'Minimum envelope':min,'Maximum envelope':max,'Mean envelope':lambda ys: math.fsum(ys)/len(ys)}
    if mode not in reductions:raise ValueError('Unknown family reduction.')
    for signal in signals:signal.real_values()
    ys=[reductions[mode]([complex(interpolate(signal,x)).real for signal in signals]) for x in xs]
    return Chart([list(zip(xs,ys))],first.domain,mode+' ('+unit+')'),[]
