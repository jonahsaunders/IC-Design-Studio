"""Engineering measurements on sampled data. Numeric thresholds use signal units."""
import ast
import bisect
import cmath
import math
import statistics

# Templates are Studio expressions. The editor substitutes the selected signal.
SIGNATURES = {
    'time_average': 'time_average($)', 'time_rms': 'time_rms($)',
    'stddev': 'stddev($)', 'variance': 'variance($)', 'median': 'median($)',
    'percentile': 'percentile($, 95)', 'skewness': 'skewness($)', 'kurtosis': 'kurtosis($)',
    'argmax': 'argmax($)', 'argmin': 'argmin($)', 'first': 'first($)',
    'rise_time': 'rise_time($, 0.18, 1.62, 1)', 'fall_time': 'fall_time($, 0.18, 1.62, 1)',
    'period': 'period($, 0.9, 1)', 'frequency': 'frequency($, 0.9, 1)',
    'pulse_width': 'pulse_width($, 0.9, 1)', 'duty_cycle': 'duty_cycle($, 0.9, 1)',
    'edge_delay': 'edge_delay($, 0.9, 1, V("out"), 0.9, -1)',
    'period_error': 'period_error($, 0.9, 1e-9)', 'time_error': 'time_error($, 0.9, 1e-9)',
    'resample': 'resample($, 1e-12)', 'interval': 'interval($, 0, 1e-9)',
    'spectrum': 'spectrum($, "hann")', 'psd': 'psd($, "hann")',
    'snr_db': 'snr_db($, 1e6, 5)', 'sndr_db': 'sndr_db($, 1e6, 5)',
    'sfdr_db': 'sfdr_db($, 1e6, 5)', 'thd_db': 'thd_db($, 1e6, 5)', 'enob': 'enob($, 1e6, 5)',
    'phase_deg': 'phase_deg($)', 'group_delay': 'group_delay($)',
    'lowpass_bw': 'lowpass_bw($, 3)', 'unity_frequency': 'unity_frequency($)',
    'phase_margin': 'phase_margin($)', 'gain_margin_db': 'gain_margin_db($)',
    'conj': 'conj($)', 'db10': 'db10($)', 'log10': 'log10($)', 'tan': 'tan($)',
    'atan': 'atan($)', 'asin': 'asin($)', 'acos': 'acos($)', 'sinh': 'sinh($)',
    'cosh': 'cosh($)', 'tanh': 'tanh($)', 'floor': 'floor($)', 'ceil': 'ceil($)',
    'eye_height':'eye_height($, 1e-9, 0.5, 0.9)', 'eye_width':'eye_width($, 1e-9, 0.5, 0.9)',
    'histogram':'histogram($, 32)', 'digitize':'digitize($, 0.9)', 'logic_voltage':'logic_voltage($, 0, 1.8)',
    'series_l':'series_l($)', 'series_c':'series_c($)', 'series_q':'series_q($)',
    'vswr':'vswr($)', 'return_loss':'return_loss($)', 'quantize':'quantize($, 0, 1.8, 8)',
    'levels':'levels($, 0, 1.8, 8)', 'sample_on':'sample_on($, V("clk"), 0.9, 1)',
    'dac_dnl': 'dac_dnl($)', 'dac_inl': 'dac_inl($)',
    'recovered_ui':'recovered_ui($, 0.9, 1e-9)', 'edge_jitter':'edge_jitter($, 0.9, 1e-9)',
    'cycle_jitter':'cycle_jitter($, 0.9, 1)', 'dft':'dft($)', 'idft':'idft($, 0)', 'slew_rate':'slew_rate($, 0.18, 1.62, 1)',
    'overshoot':'overshoot($, 0, 1.8)', 'undershoot':'undershoot($, 0, 1.8)',
    'integral':'integral($)', 'x_values':'x_values($)', 'shift_x':'shift_x($, 1e-9)',
    'moving_average':'moving_average($, 8)', 'peak_abs':'peak_abs($)',
    'eye_amplitude':'eye_amplitude($, 1e-9, 0.5, 0.9)', 'eye_snr':'eye_snr($, 1e-9, 0.5, 0.9)',
    'eye_high_mean':'eye_high_mean($, 1e-9, 0.5, 0.9)', 'eye_low_mean':'eye_low_mean($, 1e-9, 0.5, 0.9)',
    'eye_high_sigma':'eye_high_sigma($, 1e-9, 0.5, 0.9)', 'eye_low_sigma':'eye_low_sigma($, 1e-9, 0.5, 0.9)',
    'noise_power_bin':'noise_power_bin($, 1e6, 5)', 'noise_density':'noise_density($, 1e6, 5)',
    'harmonic_power':'harmonic_power($, 1e6, 5)', 'peak_harmonic_power':'peak_harmonic_power($, 1e6, 5)',
}
from . import wave_network, wave_operators
SIGNATURES.update(wave_network.SIGNATURES)
SIGNATURES.update(wave_operators.SIGNATURES)
SIGNATURES.update(eye_mask_hits='eye_mask_hits($, 1e-9, 0.4, 0.6, 0.4, 1.4)',
                  eye_ber='eye_ber($, V("reference"), 1e-9, 0.9, 0.9, 64)')

ARITY = {name:len(ast.parse(template.replace('$','signal'),mode='eval').body.args)
         for name,template in SIGNATURES.items()}
MATH = {'conj':lambda z:complex(z).conjugate(), 'phase_deg':lambda z:math.degrees(cmath.phase(z)),
        'db10':lambda z:10*math.log10(float(z)), 'log10':cmath.log10, 'tan':cmath.tan,
        'atan':cmath.atan,'asin':cmath.asin,'acos':cmath.acos,'sinh':cmath.sinh,
        'cosh':cmath.cosh,'tanh':cmath.tanh,'floor':math.floor,'ceil':math.ceil}
STATS = {'stddev','variance','median','percentile','skewness','kurtosis','first'}
COHERENT = {'snr_db','sndr_db','sfdr_db','thd_db','enob','noise_power_bin','noise_density','harmonic_power','peak_harmonic_power'}
LOOP = {'unity_frequency','phase_margin','gain_margin_db'}
TIMING = {'rise_time','fall_time','period','frequency','pulse_width','duty_cycle','edge_delay','period_error','time_error'}


def scalar_arg(arg,unit=None):
    from .wavecalc import ONE,Signal
    if not isinstance(arg,Signal) or arg.x is not None or arg.unit not in (ONE,unit):
        raise ValueError('Enter a real scalar with compatible units.')
    return arg.real_values()[0]


def axis(signal,name,domain=None):
    if not hasattr(signal,'x') or signal.x is None or len(signal.x)<2 or (domain and signal.domain!=domain):
        raise ValueError(name+' needs a sampled '+(domain or 'input')+' waveform.')
    if any(not math.isfinite(x) for x in signal.x) or any(y<=x for x,y in zip(signal.x,signal.x[1:])):
        raise ValueError(name+' needs a finite, strictly increasing axis.')


def edge_number(arg):
    n=scalar_arg(arg)
    if not n or n!=int(n):raise ValueError('Use a nonzero integer edge number; negative selects falling edges.')
    return int(n)


def event_times(signal,level,rising):
    from .testbenches import crossings
    return crossings(signal.x,signal.real_values(),level,'rising' if rising else 'falling')


def transition(name,args,*,crossing_points=False):
    from .wavecalc import Signal,SECOND,ONE
    wave=args[0]
    axis(wave,name,'time')
    threshold=scalar_arg(args[1],wave.unit)
    if name in ('period_error','time_error'):
        nominal=scalar_arg(args[2],SECOND)
        if nominal<=0:raise ValueError('Ideal period must be positive.')
        events=event_times(wave,threshold,True)
        if len(events)<2:raise ValueError('At least two rising crossings are required.')
        values=([b-a-nominal for a,b in zip(events,events[1:])] if name=='period_error'
                else [t-events[0]-i*nominal for i,t in enumerate(events)][1:])
        return Signal(values,events[1:],SECOND,'time')
    dual=name in ('rise_time','fall_time')
    n=edge_number(args[3] if dual else args[2])
    rising=(name=='rise_time') if dual else n>0
    if dual:
        high=scalar_arg(args[2],wave.unit)
        if n<0 or threshold>=high:raise ValueError('Use low < high and a positive transition number.')
        if not rising:threshold,high=high,threshold
    triggers=event_times(wave,threshold,rising)
    i=abs(n)-1
    if i>=len(triggers):raise ValueError('Requested trigger crossing was not observed.')
    t=triggers[i]
    end=triggers[i+1] if i+1<len(triggers) else None
    if name in ('period','frequency','duty_cycle') and end is None:
        raise ValueError('A full cycle after the selected edge is required.')
    if name=='period':return Signal([end-t],unit=SECOND)
    if name=='frequency':return Signal([1/(end-t)],unit=(0,0,-1))
    if name=='edge_delay':
        target=args[3];axis(target,name,'time')
        target_n=edge_number(args[5])
        events=event_times(target,scalar_arg(args[4],target.unit),target_n>0)
        offset=abs(target_n)-1
    else:
        events=event_times(wave,high if dual else threshold,rising if dual else not rising)
        offset=0
    j=bisect.bisect_left(events,t)+offset
    if j>=len(events) or end is not None and events[j]>=end:
        raise ValueError('No corresponding target crossing in this cycle.')
    if crossing_points:
        target_level=scalar_arg(args[4],target.unit) if name=='edge_delay' else high
        return ((t,threshold),(events[j],target_level))
    duration=events[j]-t
    return Signal([duration/(end-t) if name=='duty_cycle' else duration],
                  unit=ONE if name=='duty_cycle' else SECOND)


def statistics_value(name,args):
    from .wavecalc import Signal,ONE
    wave=args[0];unit=wave.unit
    if name=='first':return Signal([wave.values[0]],unit=unit)
    v=wave.real_values()
    if name=='median':result=statistics.median(v)
    elif name=='percentile':
        p=scalar_arg(args[1])
        if not 0<=p<=100:raise ValueError('Percentile must lie between 0 and 100.')
        ordered=sorted(v);k=(len(v)-1)*p/100;lo=math.floor(k);hi=math.ceil(k)
        result=ordered[lo]+(k-lo)*(ordered[hi]-ordered[lo])
    elif name=='stddev':result=statistics.pstdev(v)
    elif name=='variance':
        result=statistics.pvariance(v);unit=tuple(2*u for u in unit)
    else:
        mean=statistics.fmean(v);sd=statistics.pstdev(v)
        if not sd:raise ValueError(name+' needs nonzero variance.')
        order=3 if name=='skewness' else 4
        result=statistics.fmean(((y-mean)/sd)**order for y in v);unit=ONE
    return Signal([result],unit=unit)


def interpolate(wave,x):
    i=max(1,bisect.bisect_left(wave.x,x))
    left,right=wave.x[i-1:i+1];a,b=wave.values[i-1:i+1]
    weight=(math.log(x/left)/math.log(right/left) if wave.domain=='frequency' and left>0
            else (x-left)/(right-left))
    return a+(b-a)*weight


def calculate(name,args,xunit):
    from .wavecalc import Signal,ONE,SECOND,finite
    if len(args)!=ARITY[name] or not isinstance(args[0],Signal):
        raise ValueError('Expected '+SIGNATURES[name].replace('$','waveform')+'.')
    wave=args[0]
    if name in ('eye_mask_hits','eye_ber'):
        from .wave_eye import measure
        return measure(name,args)
    if name in wave_network.SIGNATURES:return wave_network.measure(name,args)
    if name in wave_operators.SIGNATURES:return wave_operators.measure(name,args,xunit)
    if name in TIMING:return transition(name,args)
    if name in ('recovered_ui','edge_jitter'):
        from .wave_clock import recover
        origin,period,times,indices=recover(wave,scalar_arg(args[1],wave.unit),scalar_arg(args[2],SECOND))
        if name=='recovered_ui':return Signal([period],unit=SECOND)
        return Signal([t-(origin+i*period) for t,i in zip(times,indices)],times,SECOND,'time')
    if name=='cycle_jitter':
        axis(wave,name,'time');direction=scalar_arg(args[2])
        if direction not in (-1,1):raise ValueError('Choose +1 for rising edges or -1 for falling edges.')
        hits=event_times(wave,scalar_arg(args[1],wave.unit),direction==1)
        if len(hits)<3:raise ValueError('Three crossings are needed for cycle-to-cycle jitter.')
        return Signal([(c-b)-(b-a) for a,b,c in zip(hits,hits[1:],hits[2:])],hits[2:],SECOND,'time')
    if name=='slew_rate':
        n=edge_number(args[3])
        duration=transition('rise_time' if n>0 else 'fall_time',args[:3]+[Signal([abs(n)])]).values[0]
        swing=scalar_arg(args[2],wave.unit)-scalar_arg(args[1],wave.unit)
        return Signal([(1 if n>0 else -1)*swing/duration],unit=tuple(v-u for v,u in zip(wave.unit,SECOND)))
    if name in ('overshoot','undershoot'):
        low,high=(scalar_arg(arg,wave.unit) for arg in args[1:])
        if high<=low:raise ValueError('Enter increasing low and high reference levels.')
        values=wave.real_values()
        excess=max(values)-high if name=='overshoot' else low-min(values)
        return Signal([100*max(excess,0)/(high-low)])
    if name=='peak_abs':return Signal([max(abs(v) for v in wave.values)],unit=wave.unit)
    if name in STATS:return statistics_value(name,args)
    if name in MATH:
        if name not in ('phase_deg','conj','db10','floor','ceil') and wave.unit!=ONE:
            raise ValueError(name+' requires a dimensionless argument.')
        source=wave.real_values() if name in ('db10','floor','ceil') else wave.values
        unit=wave.unit if name in ('conj','floor','ceil') else ONE
        return Signal([finite(MATH[name](v)) for v in source],wave.x,unit,wave.domain)
    if name in ('quantize','levels'):
        voltage=(1,0,0)
        lo,hi=(scalar_arg(arg,voltage) for arg in args[1:3])
        bits=scalar_arg(args[3])
        if not 1<=bits<=32 or bits!=int(bits) or hi<=lo:raise ValueError('Use 1–32 bits and increasing endpoint voltages.')
        maximum=2**int(bits)-1
        if name=='quantize':
            if wave.unit!=voltage:raise ValueError('Quantization needs a voltage signal.')
            ys=[min(maximum,max(0,math.floor((y-lo)*maximum/(hi-lo)+.5))) for y in wave.real_values()]
            return Signal(ys,wave.x,ONE,wave.domain)
        codes=wave.real_values()
        if wave.unit!=ONE or any(v!=int(v) or not 0<=v<=maximum for v in codes):raise ValueError('Codes must be unsigned integers in range.')
        return Signal([lo+i*(hi-lo)/maximum for i in codes],wave.x,voltage,wave.domain)
    if name=='sample_on':
        axis(wave,name,'time');clock=args[1];axis(clock,name,'time')
        direction=scalar_arg(args[3])
        if direction not in (-1,1):raise ValueError('Choose +1 for rising clock edges or -1 for falling.')
        xx=event_times(clock,scalar_arg(args[2],clock.unit),direction==1)
        xx=[t for t in xx if wave.x[0]<=t<=wave.x[-1]]
        if not xx:raise ValueError('No clock edges in the data interval.')
        return Signal([interpolate(wave,t) for t in xx],xx,wave.unit,'time')
    if name=='logic_voltage':
        if wave.unit!=ONE or any(v not in (0,1) for v in wave.real_values()):
            raise ValueError('Use a binary 0/1 signal.')
        levels=[scalar_arg(arg,(1,0,0)) for arg in args[1:]]
        return Signal([levels[int(v)] for v in wave.real_values()],wave.x,(1,0,0),wave.domain)
    if name=='digitize':
        level=scalar_arg(args[1],wave.unit)
        return Signal([int(y>=level) for y in wave.real_values()],wave.x,ONE,wave.domain)
    axis(wave,name)
    x=wave.x
    if name=='histogram':
        count=scalar_arg(args[1])
        if not 1<=count<=4096 or count!=int(count):raise ValueError('Choose between 1 and 4096 histogram bins.')
        values=wave.real_values();lo,hi=min(values),max(values)
        if hi==lo:raise ValueError('A histogram needs a nonzero data range.')
        bins=[0]*int(count);step=(hi-lo)/count
        for y in values:bins[min(len(bins)-1,int((y-lo)/step))]+=1
        return Signal(bins,[lo+(i+.5)*step for i in range(len(bins))],ONE,'amplitude',wave.unit)
    if name.startswith('eye_'):
        axis(wave,name,'time')
        period=scalar_arg(args[1],SECOND);phase=scalar_arg(args[2]);level=scalar_arg(args[3],wave.unit)
        if period<=0 or not 0<=phase<1:raise ValueError('Use a positive unit interval and a sample phase in [0,1).')
        cycles=(x[-1]-x[0])/period
        if not 2<=cycles<=200000:raise ValueError('Select a window containing 2–200,000 unit intervals.')
        times=[x[0]+(k+phase)*period for k in range(math.floor(cycles))]
        # The first captured sample defines phase zero. Use interval() to align the origin.
        wave.real_values()
        sampled=[complex(interpolate(wave,t)).real for t in times]
        lows=[v for v in sampled if v<level];highs=[v for v in sampled if v>=level]
        if not lows or not highs:raise ValueError('Both symbol levels must occur at the selected sample phase.')
        if name=='eye_height':return Signal([min(highs)-max(lows)],unit=wave.unit)
        if name not in ('eye_height','eye_width'):
            hi,lo=statistics.fmean(highs),statistics.fmean(lows)
            hs,ls=statistics.pstdev(highs),statistics.pstdev(lows)
            if name=='eye_snr':
                if not hs+ls:raise ValueError('Eye SNR needs nonzero level noise.')
                return Signal([(hi-lo)/(hs+ls)])
            value={'eye_amplitude':hi-lo,'eye_high_mean':hi,'eye_low_mean':lo,
                   'eye_high_sigma':hs,'eye_low_sigma':ls}[name]
            return Signal([value],unit=wave.unit)
        edges=event_times(wave,level,True)+event_times(wave,level,False)
        if not edges:raise ValueError('No threshold crossings in this record.')
        offsets=[((t-x[0])/period-phase)%1 for t in edges if x[0]<=t<=x[0]+math.floor(cycles)*period]
        if not offsets:raise ValueError('No threshold crossings in complete unit intervals.')
        width=0 if any(min(f,1-f)<1e-12 for f in offsets) else (1-max(offsets)+min(offsets))*period
        return Signal([width],unit=SECOND)
    if wave.domain=='time':xunit=SECOND
    elif wave.domain=='frequency':xunit=(0,0,-1)
    if name in ('dft','idft'):
        from .wave_spectrum import complex_dft
        return complex_dft(wave,name=='idft',scalar_arg(args[1],SECOND) if name=='idft' else 0.)
    if name=='x_values':return Signal(list(x),x,xunit,wave.domain)
    if name=='shift_x':
        shift=scalar_arg(args[1],xunit)
        return Signal(list(wave.values),[t+shift for t in x],wave.unit,wave.domain)
    if name=='integral':
        result=sum((v+w)*.5*(b-a) for v,w,a,b in zip(wave.values,wave.values[1:],x,x[1:]))
        return Signal([finite(result)],unit=tuple(v+u for v,u in zip(wave.unit,xunit)))
    if name=='moving_average':
        count=scalar_arg(args[1])
        if count!=int(count) or not 1<=count<=len(x):raise ValueError('Choose a whole window length within the record.')
        count=int(count);total=sum(wave.values[:count]);ys=[finite(total/count)]
        for i in range(count,len(x)):
            total+=wave.values[i]-wave.values[i-count];ys.append(finite(total/count))
        return Signal(ys,x[count-1:],wave.unit,wave.domain)
    if name in ('argmin','argmax'):
        values=wave.real_values();y=(min if name=='argmin' else max)(values)
        return Signal([x[values.index(y)]],unit=xunit)
    if name in ('spectrum','psd'):
        from .wave_spectrum import spectrum
        if not isinstance(args[1],str):raise ValueError('Enter a quoted window name.')
        return spectrum(wave,args[1],density=name=='psd')
    if name in COHERENT:
        from .wave_spectrum import converter_metric
        return converter_metric(name,wave,scalar_arg(args[1],(0,0,-1)),scalar_arg(args[2]))
    if name in ('interval','resample'):
        if name=='interval':
            lo,hi=(scalar_arg(arg,xunit) for arg in args[1:])
            if not x[0]<=lo<hi<=x[-1]:raise ValueError('The interval must lie within the saved axis.')
            xx=[lo]+x[bisect.bisect_right(x,lo):bisect.bisect_left(x,hi)]+[hi]
        else:
            step=scalar_arg(args[1],xunit)
            if step<=0:raise ValueError('Enter a positive resampling interval.')
            span=(x[-1]-x[0])/step
            if not 1<=span<200000:raise ValueError('Choose a step producing 2–200,000 samples.')
            n=math.floor(span+1e-12)+1
            xx=[min(x[-1],x[0]+k*step) for k in range(n)]
        return Signal([finite(interpolate(wave,t)) for t in xx],xx,wave.unit,wave.domain)
    if name in ('time_average','time_rms'):
        axis(wave,name,'time');v=wave.real_values();duration=x[-1]-x[0]
        if name=='time_average':
            result=math.fsum((b-a)*(u+w)/2 for a,b,u,w in zip(x,x[1:],v,v[1:]))/duration
        else:
            result=math.sqrt(math.fsum((b-a)*(u*u+u*w+w*w)/3 for a,b,u,w in zip(x,x[1:],v,v[1:]))/duration)
        return Signal([result],unit=wave.unit)
    if name in ('dac_inl','dac_dnl'):
        v=wave.real_values()
        if any(not math.isclose(b-a,1) for a,b in zip(x,x[1:])) or any(i!=int(i) for i in x):
            raise ValueError('Use one transfer sample at each consecutive integer DAC code.')
        lsb=(v[-1]-v[0])/(len(v)-1)
        if not lsb:raise ValueError('Endpoint transfer has zero span.')
        if name=='dac_dnl':return Signal([(b-a)/lsb-1 for a,b in zip(v,v[1:])],x[1:],ONE,'sweep')
        return Signal([(y-v[0])/lsb-i for i,y in enumerate(v)],x,ONE,'sweep')
    axis(wave,name,'frequency')
    if x[0]<=0:raise ValueError(name+' needs positive frequencies.')
    if name in ('series_l','series_c','series_q'):
        if wave.unit!=(1,-1,0):raise ValueError('Select a complex impedance waveform, such as Z(1,1).')
        z=[complex(v) for v in wave.values]
        if name=='series_l':return Signal([v.imag/(2*math.pi*f) for v,f in zip(z,x)],x,(1,-1,1),'frequency')
        if name=='series_c':return Signal([-1/(2*math.pi*f*v.imag) for v,f in zip(z,x)],x,(-1,1,1),'frequency')
        return Signal([v.imag/v.real for v in z],x,ONE,'frequency')
    if name in ('vswr','return_loss'):
        if wave.unit!=ONE:raise ValueError('Select a dimensionless reflection coefficient.')
        magnitudes=[abs(v) for v in wave.values]
        if name=='vswr' and any(m>=1 for m in magnitudes):raise ValueError('Finite passive VSWR needs |Γ| < 1.')
        ys=[(1+m)/(1-m) for m in magnitudes] if name=='vswr' else [-20*math.log10(m) for m in magnitudes]
        return Signal(ys,x,ONE,'frequency')
    if name=='group_delay':
        from .wavecalc import function
        phase=function('unwrap',[Signal([cmath.phase(z) for z in wave.values],x,ONE,'frequency')],xunit).values
        return Signal([-(b-a)/(2*math.pi*(f2-f1)) for a,b,f1,f2 in zip(phase,phase[1:],x,x[1:])],
                      [(a+b)/2 for a,b in zip(x,x[1:])],SECOND,'frequency')
    if name=='lowpass_bw':
        drop=scalar_arg(args[1])
        if drop<=0:raise ValueError('Passband drop must be positive in dB.')
        gain=[20*math.log10(abs(z)) for z in wave.values]
        from .wavecalc import function
        return function('crossing',[Signal(gain,x,ONE,'frequency'),Signal([gain[0]-drop]),Signal([-1])],xunit)
    if name in LOOP:
        if wave.unit!=ONE:raise ValueError('Loop margins require a dimensionless return ratio.')
        from .analog_diagnostics import loop_report
        result={'settings':{'type':'ac'},'x':x,'traces':{'return':[abs(z) for z in wave.values],'ref':[1]*len(x)},
                'phase':{'return':[math.degrees(cmath.phase(z)) for z in wave.values],'ref':[0]*len(x)}}
        report=loop_report(result,'return','ref')
        rows=report['negative_real_crossings' if name=='gain_margin_db' else 'unity_crossings']
        if not rows:raise ValueError('No required loop crossing in the saved band.')
        key={'unity_frequency':'frequency_Hz','phase_margin':'phase_margin_deg','gain_margin_db':'gain_margin_dB'}[name]
        return Signal([min(r[key] for r in rows)],unit=xunit if name=='unity_frequency' else ONE)
    raise ValueError('Unsupported measurement.')
