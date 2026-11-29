"""Compact numerical and trace experiments for the Student Hub system paths."""
import cmath
import math


SETTINGS = {
    'bringup-rails': ('reset_ms', 'Time to release reset (ms)', 1, 0, 20),
    'bringup-clock': ('divider', 'UART clock divider', 62, 1, 128),
    'bringup-loopback': ('correct_mux', 'Pad route (0 alternate, 1 UART)', 0, 0, 1),
    'bringup-triage': ('cause', 'Cause (1 rail, 2 reset, 3 pin route, 4 UART)', 1, 1, 4),
    'control-plant': ('tau_ms', 'Estimated thermal time constant (ms)', 500, 20, 1000),
    'control-pi': ('kp', 'Proportional gain', .1, .05, 5),
    'control-windup': ('antiwindup', 'Conditional integration (0 off, 1 on)', 0, 0, 1),
    'jitter-separate': ('drift_ppm', 'Predicted mean clock period error (ppm)', 0, -500, 500),
    'jitter-measure': ('period_jitter_ps', 'Estimated RMS period jitter (ps)', 5, 0, 200),
    'jitter-sample': ('snr_estimate', 'Predicted jitter-only SNR (dB)', 30, 10, 120),
    'jitter-budget': ('clock_ps', 'Clock RMS jitter budget (ps)', 35, 1, 100),
    'receiver-mix': ('lo_mhz', 'Local oscillator (MHz)', 105, 80, 109),
    'receiver-image': ('image_mhz', 'Predicted image frequency (MHz)', 110, 70, 130),
    'receiver-iq': ('polarity', 'Q polarity (−1 reverses, +1 preserves)', -1, -1, 1),
    'receiver-tolerance': ('gain_error_db', 'I/Q gain mismatch (dB)', 1, -3, 3),
    'package-bond': ('bond_nh', 'Estimated signal bond inductance (nH)', .5, .1, 8),
    'package-ringing': ('overshoot_pct', 'Predicted unterminated overshoot (%)', 0, 0, 100),
    'package-damp': ('termination_ohm', 'Additional source resistance (Ω)', 0, 0, 45),
    'package-return': ('return_nh', 'Shared return inductance (nH)', 8, .2, 10),
}

SECONDARY = {
    'control-pi': ('ki', 'Integral gain (per second)', .2, .02, 25),
    'receiver-tolerance': ('phase_error_deg', 'I/Q phase mismatch (degrees)', 5, -15, 15),
}
DISCRETE = {'divider', 'correct_mux', 'cause', 'antiwindup', 'polarity'}

CONTEXT = {
    'bringup': 'Teaching UART board with a fixed, reproducible bring-up trace. The fault cases emulate bench observations.',
    'control': 'A first-order normalized heater model with a 10 ms control interval. Fixed-point arithmetic is modeled with explicit rounding.',
    'jitter': 'Deterministic clock timestamps and a known sinusoidal ADC input. Quantization noise is excluded from the jitter-only SNR.',
    'receiver': 'Ideal complex mixers and a two-tone RF input. The mismatch model includes gain imbalance and phase offset.',
    'package': 'A lumped bond-and-pad model with an 8 Ω source, a 10 pF pad and 1 nH/mm of signal bond length.',
}


def bringup(step, v, r):
    # Values represent time-stamped readings from the same teaching fixture.
    if step == 'bringup-rails':
        core_ready, io_ready, clock_ready = 2.5, 4.0, 4.4
        r.add('Core rail ready', core_ready, 'ms')
        r.add('I/O rail ready', io_ready, 'ms')
        r.add('Stable reference clock', clock_ready, 'ms')
        r.add('Reset release margin', v['reset_ms']-max(core_ready,io_ready,clock_ready), 'ms',low=.5)
        r.add('Reset released by', v['reset_ms'], 'ms',high=12)
    elif step == 'bringup-clock':
        baud = 8e6/v['divider']
        r.add('Clock measured at the test pad', 8, 'MHz')
        r.add('Read-only ID word (0x4943)', 0x4943)
        r.add('UART baud rate', baud, 'baud',low=115200*.99,high=115200*1.01)
    elif step == 'bringup-loopback':
        sent = (0x00, 0x5a, 0xa5, 0xff)
        internal = sent
        external = sent if v['correct_mux'] else (0xff,)*4
        r.add('Internal loopback bytes matched', sum(a==b for a,b in zip(sent,internal)), 'bytes',low=4)
        r.add('External loopback bytes matched', sum(a==b for a,b in zip(sent,external)), 'bytes',low=4)
    else:
        # The GPIO input activity remains at zero although clock, reset, and
        # the internal loopback all pass in this independent failing capture.
        r.add('Clock cycles measured in 100 µs',800,'cycles')
        r.add('Reset was released',1)
        r.add('Internal bytes returned',4,'bytes')
        r.add('Transitions on expected RX pad',0,'edges')
        r.add('Selected cause matches trace',int(v['cause']==3),low=1)


CONTROL_DT = .01
CONTROL_TAU = .24


def control_trace(v, *, stress=False):
    actuator = integral = measured = 0.0
    output, drive = [], []
    alpha = 1-math.exp(-CONTROL_DT/CONTROL_TAU)
    for i in range(360):
        target = .65 if not stress or i>=90 else 1.35
        disturbance = .12 if not stress and i>=150 else 0
        error = target-measured
        draft = integral+v['ki']*CONTROL_DT*error
        request = v['kp']*error+draft
        if not v['antiwindup'] or 0<=request<=1 or (request>1 and error<0) or (request<0 and error>0):
            integral = draft
        actuator = min(1,max(0,v['kp']*error+integral))
        measured += alpha*(actuator-disturbance-measured)
        output.append(measured)
        drive.append(actuator)
    return output, drive


def control(step, v, r):
    if step == 'control-plant':
        tau = v['tau_ms']/1000
        capture = [(t,1-math.exp(-t/CONTROL_TAU)) for t in (.12,.24,.48)]
        r.add('Output at the recorded 240 ms',capture[1][1]*100,'%')
        r.add('Maximum fitted response error',max(abs(1-math.exp(-t/tau)-y)
                                                for t,y in capture)*100,'percentage points',high=3)
    elif step == 'control-pi':
        output, _ = control_trace(v)
        r.add('Tracking error at 1.4 s',abs(output[140]-.65)*100,'percentage points',high=2)
        r.add('Disturbance recovery error at 2.6 s',abs(output[260]-.65)*100,'percentage points',high=2)
        r.add('Startup overshoot',max(0,max(output[:150])-.65)*100,'percentage points',high=6)
    elif step == 'control-windup':
        output, drive = control_trace(v,stress=True)
        r.add('Actuator command 10 ms after leaving overload',drive[91]*100,'%',high=80)
        r.add('Error 900 ms after leaving overload',abs(output[180]-.65)*100,'percentage points',high=4)


def jitter_timestamps():
    period = 10e-9
    return [n*period*(1+80e-6)+30e-12*math.sin(math.tau*n/16) for n in range(129)]


def _rms(values):
    return math.sqrt(sum(value*value for value in values)/len(values))


def jitter(step, v, r):
    timestamps = jitter_timestamps()
    if step == 'jitter-separate':
        mean = (timestamps[-1]-timestamps[0])/(len(timestamps)-1)
        drift = (mean/10e-9-1)*1e6
        r.add('Mean clock period error',drift,'ppm')
        r.add('Mean error estimate deviation',abs(drift-v['drift_ppm']),'ppm',high=2)
    elif step == 'jitter-measure':
        intervals = [end-start for start,end in zip(timestamps,timestamps[1:])]
        mean = sum(intervals)/len(intervals)
        rms = _rms([t-mean for t in intervals])*1e12
        r.add('Mean-removed RMS period jitter',rms,'ps')
        r.add('Period jitter estimate deviation',abs(rms-v['period_jitter_ps']),'ps',high=.6)
    elif step == 'jitter-sample':
        # Coherent data tones at bins 5 and 47; aperture error at bin 13.
        n = 256
        jitter_values = [30e-12*math.sin(math.tau*13*i/n) for i in range(n)]
        for bin_number in (5,47):
            frequency = bin_number*100e6/n
            ideal = [math.sin(math.tau*bin_number*i/n) for i in range(n)]
            error = [math.sin(math.tau*(bin_number*i/n+frequency*delta))-x
                     for i,(delta,x) in enumerate(zip(jitter_values,ideal))]
            snr = 20*math.log10(_rms(ideal)/_rms(error))
            r.add(f'Jitter-only SNR at {frequency/1e6:.3g} MHz',snr,'dB')
            if bin_number==47:
                r.add('High-frequency SNR estimate error',abs(snr-v['snr_estimate']),'dB',high=1)
    else:
        sigma = math.hypot(v['clock_ps'],12)*1e-12
        snr = -20*math.log10(math.tau*20e6*sigma)
        r.add('Aperture RMS budget',sigma*1e12,'ps')
        r.add('Jitter-limited ADC SNR',snr,'dB',low=53)
        r.add('Available clock option',v['clock_ps'],'ps',low=8)


def receiver(step, v, r):
    wanted = 110
    intermediate = wanted-v['lo_mhz']
    image = v['lo_mhz']-intermediate
    if step == 'receiver-mix':
        r.add('Wanted tone intermediate frequency',intermediate,'MHz',low=10,high=10)
    elif step == 'receiver-image':
        r.add('Low-side image',image,'MHz')
        r.add('Image prediction error',abs(v['image_mhz']-image),'MHz',high=.1)
    elif step == 'receiver-iq':
        r.add('Wanted tone at complex mixer output',v['polarity']*intermediate,'MHz',low=10,high=10)
        r.add('Image at complex mixer output',-v['polarity']*intermediate,'MHz',low=-10,high=-10)
        r.add('Wanted tone retained by positive-frequency selector',int(v['polarity']>0),low=1)
        r.add('Image retained by positive-frequency selector',int(v['polarity']<0),high=0)
    else:
        iq = 10**(v['gain_error_db']/20)*cmath.exp(1j*math.radians(v['phase_error_deg']))
        rejection = 20*math.log10(abs(1+iq)/max(abs(1-iq),1e-12))
        r.add('Wanted-to-image rejection',rejection,'dB',low=36)
        r.add('Residual image amplitude',abs(1-iq)/2*100,'%',high=1.6)


def package_edge(resistance, inductance, capacitance=10e-12):
    natural = 1/math.sqrt(inductance*capacitance)
    alpha = resistance/(2*inductance)
    response = []
    for i in range(401):
        t = i*10e-12
        if math.isclose(alpha,natural,rel_tol=1e-9):
            y = 1-math.exp(-alpha*t)*(1+alpha*t)
        elif alpha<natural:
            damped = math.sqrt(natural**2-alpha**2)
            y = 1-math.exp(-alpha*t)*(math.cos(damped*t)+alpha/damped*math.sin(damped*t))
        else:
            split = math.sqrt(alpha**2-natural**2)
            slow, fast = -alpha+split, -alpha-split
            y = 1-(slow*math.exp(fast*t)-fast*math.exp(slow*t))/(slow-fast)
        response.append(y)
    overshoot = max(0,max(response)-1)*100
    crossings = [next((i for i,y in enumerate(response) if y>=limit),400) for limit in (.1,.9)]
    last_bad = max((i for i,y in enumerate(response) if abs(y-1)>.02),default=-1)
    return overshoot, (crossings[1]-crossings[0])*10, (last_bad+1)*10


def package(step, v, r):
    fixture_bond = 2.0
    if step == 'package-bond':
        r.add('Two-millimeter bond estimate',fixture_bond,'nH')
        r.add('Bond estimate error',abs(v['bond_nh']-fixture_bond),'nH',high=.1)
        r.add('Undamped bond-pad resonance',1/(math.tau*math.sqrt(fixture_bond*1e-9*10e-12))*1e-9,'GHz')
    elif step == 'package-ringing':
        overshoot, rise, _ = package_edge(8,v['bond_nh']*1e-9)
        r.add('Unterminated edge overshoot',overshoot,'%')
        r.add('Prediction error',abs(v['overshoot_pct']-overshoot),'percentage points',high=3)
        r.add('10–90% rise time',rise,'ps')
    elif step == 'package-damp':
        overshoot, rise, settling = package_edge(8+v['termination_ohm'],v['bond_nh']*1e-9)
        r.add('Terminated edge overshoot',overshoot,'%',high=10)
        r.add('10–90% rise time',rise,'ps',high=850)
        r.add('Settling within 2%',settling,'ps',high=1300)
    else:
        bounce = v['return_nh']*1e-9*.02/.4e-9
        r.add('Return bounce on 20 mA step',bounce*1000,'mV',high=100)
        r.add('Signal termination retained',v['termination_ohm'],'Ω',low=10)


MODELS = {'bringup': bringup, 'control': control, 'jitter': jitter, 'receiver': receiver, 'package': package}
