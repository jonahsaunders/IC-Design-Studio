"""Group saved waveforms by their shape over a common coordinate interval."""
import math
from .calculator_charts import Chart
from .wavecalc import evaluate,display_unit
from .wave_functions import axis,interpolate


def cluster_curves(points,expression,count,normalize=False):
    if not 2<=len(points)<=512 or not 2<=count<=min(12,len(points)):
        raise ValueError('Choose 2–512 curves and 2–12 groups, with at least one curve per group.')
    points=sorted(points,key=lambda row:(row[0],row[1]))
    signals=[];total=0
    for _,_,source in points:
        sig=evaluate(expression,source);axis(sig,'Shape grouping');sig.real_values()
        if signals and (sig.unit,sig.domain)!=(signals[0].unit,signals[0].domain):
            raise ValueError('Grouping needs matching domains and units.')
        total+=len(sig.values)
        if total>4_000_000:raise ValueError('Select fewer curves or a coarser sample interval.')
        signals.append(sig)
    lo=max(s.x[0] for s in signals);hi=min(s.x[-1] for s in signals)
    if hi<=lo:raise ValueError('The curves have no common interval.')
    grid=[lo+(hi-lo)*i/63 for i in range(63)]+[hi]
    vectors=[[complex(interpolate(s,t)).real for t in grid] for s in signals]
    if normalize:
        def normalized(v):
            low,high=min(v),max(v)
            return [(y-low)/(high-low) for y in v] if high!=low else [0.]*len(v)
        vectors=list(map(normalized,vectors))
    def distance(a,b):return math.fsum((x-y)**2 for x,y in zip(a,b))
    centers=[vectors[0]]
    for _ in range(1,count):
        distances=[min(distance(v,c) for c in centers) for v in vectors]
        if max(distances)==0:break
        centers.append(vectors[distances.index(max(distances))])
    previous=None
    for _ in range(40):
        assignments=[min(range(len(centers)),key=lambda k:distance(v,centers[k])) for v in vectors]
        if assignments==previous:break
        previous=assignments
        for k in range(len(centers)):
            group=[v for v,a in zip(vectors,assignments) if a==k]
            if group:centers[k]=[math.fsum(col)/len(group) for col in zip(*group)]
    groups=[]
    for k in range(len(centers)):
        members=[i for i,number in enumerate(assignments) if number==k]
        if not members:continue
        curves=[list(zip(signals[i].x,signals[i].real_values())) for i in members]
        chart=Chart(curves,signals[0].domain,expression+' ('+display_unit(expression,signals[0])+')',colored=True)
        groups.append((chart,[points[i][1] for i in members]))
    return groups
