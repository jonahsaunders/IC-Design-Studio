"""Scalar and waveform operators for sampled engineering data."""
import cmath
import math
import statistics

SIGNATURES={
    'asinh':'asinh($)','acosh':'acosh($)','atanh':'atanh($)','atan2':'atan2($, 1)',
    'greater':'greater($, 0.9)','less':'less($, 0.9)','choose':'choose($, 1, 0)',
    'minimum':'minimum($, 0)','maximum':'maximum($, 0)','dbm':'dbm($)',
    'fit_line':'fit_line($)','fit_slope':'fit_slope($)','fit_intercept':'fit_intercept($)',
    'convolution':'convolution($, V("kernel"))','correlation':'correlation($, V("reference"))',
    'evm_rms':'evm_rms($, trace("reference"))','gain_bandwidth':'gain_bandwidth($, 3)',
    'compression_input':'compression_input($, 1)','compression_output':'compression_output($, 1)',
    'intercept_input':'intercept_input($, trace("imd3"), -20)',
    'intercept_output':'intercept_output($, trace("imd3"), -20)',
    'vs':'vs($, x)',
}


def coordinates(wave,xunit):
    from .wavecalc import SECOND
    return SECOND if wave.domain=='time' else (0,0,-1) if wave.domain=='frequency' else xunit


def measure(name,args,xunit):
    from .wavecalc import Signal,ONE,finite,_pair,UNITS
    from .wave_functions import axis,scalar_arg,interpolate
    a=args[0]
    if name in ('asinh','acosh','atanh','dbm'):
        if name=='dbm':
            if a.unit!=UNITS['W']:raise ValueError('dBm needs positive real power in watts.')
            values=[10*math.log10(v/.001) for v in a.real_values()]
        else:
            if a.unit!=ONE:raise ValueError('Inverse hyperbolic functions need dimensionless inputs.')
            values=[finite(getattr(cmath,name)(v)) for v in a.values]
        return Signal(values,a.x,ONE,a.domain)
    if name=='choose':
        if a.unit!=ONE or any(v not in (0,1) for v in a.real_values()):raise ValueError('Choose requires a binary condition.')
        yes,no=args[1:]
        y,n,x,domain=_pair(yes,no)
        if yes.unit!=no.unit:raise ValueError('Choose alternatives need matching units.')
        proxy=Signal([0]*len(y),x,ONE,domain)
        mask,_,xx,domain=_pair(a,proxy)
        if x is None:y*=len(mask);n*=len(mask)
        return Signal([u if keep else v for keep,u,v in zip(mask,y,n)],xx,yes.unit,domain)
    if name in ('atan2','greater','less','minimum','maximum'):
        b=args[1]
        av,bv,x,domain=_pair(a,b)
        if a.unit!=b.unit and not (b.x is None and b.unit==ONE or a.x is None and a.unit==ONE):
            raise ValueError('Use comparable units.')
        a.real_values();b.real_values()
        ops={'atan2':math.atan2,'greater':lambda u,v:int(u>v),'less':lambda u,v:int(u<v),
             'minimum':min,'maximum':max}
        unit=(b.unit if a.x is None and a.unit==ONE else a.unit) if name in ('minimum','maximum') else ONE
        return Signal([ops[name](complex(u).real,complex(v).real) for u,v in zip(av,bv)],x,unit,domain)
    axis(a,name)
    if name=='vs':
        ref=args[1];_pair(a,ref)
        if ref.x is None:raise ValueError('The independent coordinate must be a waveform.')
        xs=ref.real_values()
        if any(b<=a for a,b in zip(xs,xs[1:])):raise ValueError('Choose increasing coordinates, or use an XY chart for a loop.')
        return Signal(list(a.values),xs,a.unit,'sweep',ref.unit)
    if name in ('fit_line','fit_slope','fit_intercept'):
        xs=a.x;ys=a.real_values();mx,my=statistics.fmean(xs),statistics.fmean(ys)
        slope=math.fsum((x-mx)*(y-my) for x,y in zip(xs,ys))/math.fsum((x-mx)**2 for x in xs)
        intercept=my-slope*mx
        if name=='fit_slope':return Signal([slope],unit=tuple(v-u for v,u in zip(a.unit,coordinates(a,xunit))))
        if name=='fit_intercept':return Signal([intercept],unit=a.unit)
        return Signal([intercept+slope*x for x in xs],xs,a.unit,a.domain)
    if name=='gain_bandwidth':
        from .wave_functions import calculate
        if a.unit!=ONE:raise ValueError('Select dimensionless gain.')
        bw=calculate('lowpass_bw',args,xunit).values[0]
        return Signal([abs(a.values[0])*bw],unit=(0,0,-1))
    if name in ('compression_input','compression_output','intercept_input','intercept_output'):
        if a.domain!='sweep' or a.unit!=ONE:
            raise ValueError('Select a scalar power sweep with X in dBm and output power in dBm.')
        xs=a.x;ys=a.real_values()
        if name.startswith('compression'):
            drop=scalar_arg(args[1])
            if drop<=0:raise ValueError('Compression in dB must be positive.')
            gain=ys[0]-xs[0]
            deviations=[gain-(y-x) for x,y in zip(xs,ys)]
            for i in range(1,len(xs)):
                if deviations[i-1]<drop<=deviations[i]:
                    fraction=(drop-deviations[i-1])/(deviations[i]-deviations[i-1])
                    pin=xs[i-1]+fraction*(xs[i]-xs[i-1])
                    return Signal([pin if name.endswith('input') else pin+gain-drop])
            raise ValueError('No compression crossing in this input power sweep.')
        b=args[1];_pair(a,b)
        if b.unit!=ONE or b.x is None:raise ValueError('Supply the third-order product in dBm on the same input-power sweep.')
        pin=scalar_arg(args[2])
        if not xs[0]<=pin<=xs[-1]:raise ValueError('Select a measured input power in the small-signal region.')
        b.real_values();fundamental=complex(interpolate(a,pin)).real;imd=complex(interpolate(b,pin)).real
        return Signal([(pin if name.endswith('input') else fundamental)+(fundamental-imd)/2])
    b=args[1];axis(b,name)
    if name=='evm_rms':
        av,bv,_,_=_pair(a,b)
        if a.unit!=b.unit:raise ValueError('Measured and reference symbols need matching units.')
        return Signal([100*math.sqrt(math.fsum(abs(u-v)**2 for u,v in zip(av,bv))/math.fsum(abs(v)**2 for v in bv))])
    axis(a,name,'time');axis(b,name,'time')
    step=(a.x[-1]-a.x[0])/(len(a.x)-1)
    if any(not math.isclose(hi-lo,step,rel_tol=1e-6) for xs in (a.x,b.x) for lo,hi in zip(xs,xs[1:])):
        raise ValueError('Signals must have equal, uniform sample steps.')
    size=len(a.x)+len(b.x)-1
    if size>200000:raise ValueError('Convolution output exceeds the saved sample limit.')
    from .wave_spectrum import radix2
    n=1<<(size-1).bit_length()
    av=list(a.values)+[0j]*(n-len(a.x))
    bv=([complex(v).conjugate() for v in reversed(b.values)] if name=='correlation' else list(b.values))+[0j]*(n-len(b.x))
    radix2(av);radix2(bv)
    output=[(u*v).conjugate() for u,v in zip(av,bv)]
    radix2(output)
    start=a.x[0]-b.x[-1] if name=='correlation' else a.x[0]+b.x[0]
    unit=tuple(v+w+t for v,w,t in zip(a.unit,b.unit,(0,0,1)))
    return Signal([finite(v.conjugate()*step/n) for v in output[:size]],
                  [start+i*step for i in range(size)],unit,'time')
