"""Timing grid estimated from observed NRZ transitions and a nominal bit period."""
import math
import statistics
from .wave_functions import axis,event_times


def recover(signal,level,nominal):
    axis(signal,'Clock recovery','time')
    if not math.isfinite(nominal) or nominal<=0:raise ValueError('Enter a positive nominal unit interval.')
    times=sorted(event_times(signal,level,True)+event_times(signal,level,False))
    if len(times)<3:raise ValueError('Clock recovery requires three or more data transitions.')
    indices=[0]
    for left,right in zip(times,times[1:]):
        span=(right-left)/nominal
        steps=round(span)
        if steps<1 or abs(span-steps)>.4:
            raise ValueError('Transitions do not resolve to the nominal bit grid. Check the threshold and period.')
        indices.append(indices[-1]+steps)
    ix=statistics.fmean(indices);tx=statistics.fmean(times)
    period=math.fsum((i-ix)*(t-tx) for i,t in zip(indices,times))/math.fsum((i-ix)**2 for i in indices)
    origin=tx-ix*period
    if any(abs(t-(origin+i*period))>.45*period for t,i in zip(times,indices)):
        raise ValueError('The observed edge drift exceeds the linear clock model.')
    return origin,period,times,indices


def recovered_boundaries(signal,level,nominal):
    origin,period,_,_=recover(signal,level,nominal)
    first=math.ceil((signal.x[0]-origin)/period);last=math.floor((signal.x[-1]-origin)/period)
    if last-first>2048:raise ValueError('Select at most 2048 complete cycles using interval().')
    return [origin+i*period for i in range(first,last+1)]
