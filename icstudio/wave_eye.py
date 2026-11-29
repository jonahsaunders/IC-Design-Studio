"""Empirical eye-mask and bit-error measurements on a captured interval."""
import bisect
import math
from .wave_functions import axis,interpolate,scalar_arg


def measure(name,args):
    from .wavecalc import Signal,SECOND,ONE
    data=args[0];axis(data,name,'time')
    values=data.real_values()
    period=scalar_arg(args[2] if name=='eye_ber' else args[1],SECOND)
    if period<=0:raise ValueError('Choose a positive unit interval.')
    origin=data.x[0];span=(data.x[-1]-origin)/period
    if not 1<=span<200001:raise ValueError('Choose 1–200,000 complete unit intervals.')
    n=math.floor(span)
    if name=='eye_mask_hits':
        left,right=map(scalar_arg,args[2:4]);low,high=(scalar_arg(arg,data.unit) for arg in args[4:])
        if not 0<=left<right<=1 or low>=high:raise ValueError('Use increasing mask phase and level bounds within one UI.')
        hits=0
        for k in range(n):
            a,b=(min(data.x[-1],origin+(k+v)*period) for v in (left,right))
            pts=values[bisect.bisect_right(data.x,a):bisect.bisect_left(data.x,b)]
            pts.extend([complex(interpolate(data,a)).real,complex(interpolate(data,b)).real])
            if min(pts)<=high and max(pts)>=low:hits+=1
        return Signal([hits])
    reference=args[1];axis(reference,name,'time');reference.real_values()
    threshold=scalar_arg(args[3],data.unit);ref_level=scalar_arg(args[4],reference.unit)
    count=scalar_arg(args[5])
    if count!=int(count) or not 2<=count<=1024 or count*n>2_000_000:
        raise ValueError('Choose 2–1024 phase bins and up to two million bit decisions.')
    centers=[origin+(k+.5)*period for k in range(n)]
    if centers[0]<reference.x[0] or centers[-1]>reference.x[-1]:
        raise ValueError('The transmitted reference must cover each expected symbol center.')
    expected=[complex(interpolate(reference,t)).real>=ref_level for t in centers]
    phases=[(j+.5)/int(count) for j in range(int(count))]
    ber=[]
    for phase in phases:
        errors=sum((complex(interpolate(data,origin+(k+phase)*period)).real>=threshold)!=bit for k,bit in enumerate(expected))
        ber.append(errors/n)
    return Signal(ber,phases,ONE,'phase',ONE)
