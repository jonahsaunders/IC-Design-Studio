"""Bounded analytical teaching fixtures. No subprocesses or simulator jobs."""
import cmath
import math
import random

from . import student_system_models, student_workshop_models


# A setting is (stable key, label with units, starter, minimum, maximum).
SETTINGS = {
    'bridge-zero': ('trim', 'Reference bridge resistor (Ω)', 1080, 900, 1100),
    'bridge-gain': ('gain', 'Instrumentation gain (V/V)', 40, 1, 60),
    'bridge-servo': ('servo', 'Servo corner (Hz)', 20, .001, 40),
    'bridge-ratio': ('tracking', 'Reference tracks excitation (0 fixed, 1 tracks)', 0, 0, 1),
    'rail-budget': ('ramp_ms', 'Target startup ramp (ms)', .5, .1, 30),
    'rail-soft-start': ('soft_ms', 'Programmed soft-start time (ms)', 1, .1, 30),
    'rail-limit': ('limit_ma', 'Current limit (mA)', 380, 20, 600),
    'rail-recovery': ('delay_ms', 'Overload retry delay (ms)', 2, 0, 80),
    'adc-alias': ('prediction', 'Predicted alias of 3.3 kHz (Hz)', 1200, 0, 2000),
    'adc-antialias': ('cutoff', 'Analog filter corner (Hz)', 2500, 10, 5000),
    'adc-oversample': ('batch', 'Samples per output (1, 2, 4 or 8)', 1, 1, 8),
    'io-translate': ('translator', 'Translator present (0 absent, 1 present)', 0, 0, 1),
    'io-isolate': ('isolation', 'Power-off isolation (0 absent, 1 present)', 0, 0, 1),
    'io-interrupt': ('cycles', 'Consecutive high samples for an event', 1, 1, 6),
    'io-cycle': ('wait_ms', 'Wait after receiver rail rises (ms)', 0, 0, 30),
    'kelvin-pickup': ('pickup', 'Sense pickup (0 source-side, 1 load-side)', 0, 0, 1),
    'kelvin-extract': ('resistance', 'Estimated total force resistance (Ω)', 1, 0, 50),
    'kelvin-return': ('estimate_mv', 'Estimated shared-return error (mV)', 0, 0, 25),
    'kelvin-repair': ('separate', 'Dedicated sense return (0 shared, 1 dedicated)', 0, 0, 1),
    'rf-reflection': ('reflection', 'Predicted real reflection coefficient', 0, -1, 1),
    'rf-match': ('inductor_nh', 'Series inductor (nH)', 10, 1, 150),
    'rf-loss': ('quality', 'Inductor Q at 100 MHz', 2, 1, 80),
    'rf-deembed': ('loss_db', 'One fixture insertion loss (dB)', 0, 0, 5),
}

SECONDARY = {
    'rf-match': ('capacitor_pf', 'Input shunt capacitor (pF)', 10, 1, 100),
    'rf-deembed': ('delay_ns', 'One fixture delay (ns)', 0, 0, 10),
}
DISCRETE = {'tracking', 'batch', 'translator', 'isolation', 'cycles', 'pickup', 'separate'}
for authored in (student_system_models, student_workshop_models):
    SETTINGS.update(authored.SETTINGS)
    SECONDARY.update(authored.SECONDARY)
    DISCRETE.update(authored.DISCRETE)


def fields(key):
    return (SETTINGS[key], SECONDARY[key]) if key in SECONDARY else (SETTINGS[key],)


def settings_for(keys):
    return {field[0]: field[2] for key in keys for field in fields(key)}


def update(project, key, values):
    settings = project['student_path_study']['settings']
    for name, label, _, low, high in fields(key):
        try:
            value = float(values[name])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f'Enter a number for {label}.') from exc
        if not math.isfinite(value) or not low <= value <= high or (name in DISCRETE and value != int(value)):
            raise ValueError(f'{label} must be between {low:g} and {high:g} using the specified increments.')
        if name == 'batch' and value not in (1, 2, 4, 8):
            raise ValueError('Choose 1, 2, 4 or 8 samples.')
        settings[name] = value


class Readings:
    def __init__(self):
        self.rows = []

    def add(self, name, value, units='', low=None, high=None):
        if not math.isfinite(value):
            raise ValueError(f'Measurement {name} is unavailable.')
        passed = ((low is None or value >= low) and (high is None or value <= high))
        self.rows.append(dict(name=name, value=value, units=units, low=low, high=high, passed=passed))


def bridge(step, v, r):
    def input_voltage(sensor, excitation):
        return excitation*(sensor/(1000+sensor)-v['trim']/(1000+v['trim']))

    differential = input_voltage(1040, 3.3)
    if step == 'bridge-zero':
        r.add('Zero-load differential', abs(input_voltage(1000, 3.3))*1000, 'mV', high=1)
        r.add('Full-scale differential', differential*1000, 'mV', low=30)
    elif step == 'bridge-gain':
        output = .9+v['gain']*differential
        r.add('Full-scale output', output, 'V', low=1.55, high=1.70)
        r.add('Zero-load output', .9+v['gain']*input_voltage(1000, 3.3), 'V', low=.87, high=.93)
    elif step == 'bridge-servo':
        # First-order high-pass response of an ideal DC restoration loop.
        r.add('0.05 Hz drift passed', .05/math.hypot(.05,v['servo'])*100, '%', high=10)
        r.add('15 Hz signal passed', 15/math.hypot(15,v['servo'])*100, '%', low=98)
    else:
        codes = []
        for supply in (2.7, 3.0, 3.3):
            reference = 1.8*supply/3.3 if v['tracking'] else 1.8
            code = round(4095*v['gain']*input_voltage(1040, supply)/reference)
            codes.append(code)
            r.add(f'Full-scale code at {supply:g} V',code,'LSB',low=1450,high=1900)
        r.add('Code spread', max(codes)-min(codes), 'LSB', high=2)


def rail(step, v, r):
    charge = 47e-6*1.8
    load_ma = 40
    if step in ('rail-budget', 'rail-soft-start'):
        period = v['ramp_ms'] if step=='rail-budget' else v['soft_ms']
        peak = load_ma+charge/(period/1000)*1000
        r.add('Peak startup current', peak, 'mA', high=100)
        r.add('Ramp time', period, 'ms', high=12)
        if step=='rail-soft-start':
            r.add('Time relative to inrush budget', abs(period-v['ramp_ms']), 'ms', high=2)
    elif step=='rail-limit':
        r.add('Delivered peak load', min(v['limit_ma'], 130), 'mA', low=130)
        r.add('Overload current', min(v['limit_ma'], 400), 'mA', high=200)
    else:
        remaining = max(v['limit_ma']-load_ma, 1)
        recovery = v['delay_ms']+max(v['soft_ms'], charge/remaining*1e6)
        r.add('Retries during a 12 ms fault', int(12/max(v['delay_ms'], .01)), 'retries', high=0)
        r.add('Worst-case recovery from fault onset', recovery, 'ms', high=30)


def signal(step, v, r):
    if step == 'adc-alias':
        n = 80
        record = [math.sin(math.tau*250*i/4000)+.7*math.sin(math.tau*3300*i/4000) for i in range(n)]
        frequency = max((k for k in range(1,n//2) if k != 5),
                        key=lambda k: abs(sum(x*cmath.exp(-1j*math.tau*k*i/n)
                                              for i,x in enumerate(record))))*4000/n
        r.add('Interferer in sampled spectrum', frequency, 'Hz')
        r.add('Prediction error', abs(frequency-v['prediction']), 'Hz', high=1)
    elif step == 'adc-antialias':
        r.add('250 Hz signal passed', 100/math.hypot(1,250/v['cutoff']), '%', low=90)
        r.add('3.3 kHz interferer passed', 100/math.hypot(1,3300/v['cutoff']), '%', high=25)
    else:
        rng = random.Random(1729)
        noise = [rng.gauss(0, 1) for _ in range(256)]
        batch = int(v['batch'])
        rms = lambda data: math.sqrt(sum(value*value for value in data)/len(data))
        average = [sum(noise[i:i+batch])/batch for i in range(0,len(noise),batch)]
        r.add('Input noise RMS', rms(noise), 'LSB')
        r.add('Averaged noise RMS', rms(average), 'LSB')
        r.add('RMS noise reduction', (1-rms(average)/rms(noise))*100, '%', low=40)
        r.add('Samples between outputs', batch, 'samples', high=4)


def interface(step, v, r):
    high = 1.65 if v['translator'] else 1.08
    if step == 'io-translate':
        r.add('High margin at 1.8 V receiver', (high-1.17)*1000, 'mV', low=150)
        r.add('Low margin at 1.8 V receiver', (.63-.10)*1000, 'mV', low=150)
    elif step == 'io-isolate':
        clamp_uA = (high-.35)/1000*1e6 if not v['isolation'] else .2
        r.add('Powered-off clamp current', clamp_uA, 'µA', high=5)
        r.add('Powered-off logic output', 0 if v['isolation'] else 1, 'logic', high=0)
    elif step == 'io-interrupt':
        def count(samples):
            chain = [0, 0]
            streak = latched = pulses = 0
            for sample in samples:
                chain = [sample, chain[0]]
                streak = streak+1 if chain[1] else 0
                if not chain[1]:
                    latched = 0
                if streak >= v['cycles'] and not latched:
                    pulses += 1
                    latched = 1
            return pulses
        r.add('Events on one-sample noise', count([0,1,0,0,0]), 'events', high=0)
        r.add('Events on two three-sample requests', count([0,1,1,1,0,0,1,1,1,0,0]), 'events', low=2, high=2)
    else:
        rail_rise_ms = 6
        release = rail_rise_ms+v['wait_ms']
        r.add('Reset release after rail stabilization', release-9, 'ms', low=0)
        r.add('Events while receiver is powered off', 0 if v['isolation'] else 1, 'events', high=0)
        r.add('First valid event after power-on', release+(2+v['cycles'])*.5, 'ms', high=19)


def kelvin(step, v, r):
    # Fixed geometry coupon. Route length/width times sheet resistance.
    force = 2*.04*600/3
    shared = .04*90/4
    force_current = .012
    if step == 'kelvin-pickup':
        r.add('Sensed voltage', 1.2 if v['pickup'] else 1.2+force*force_current, 'V')
        r.add('Force drop included in reading', 0 if v['pickup'] else force*force_current*1000, 'mV', high=3)
    elif step == 'kelvin-extract':
        r.add('Resistance per force route', force/2, 'Ω')
        r.add('Total force route resistance', force, 'Ω')
        r.add('Resistance per sense route', .04*200/2, 'Ω')
        r.add('Estimate error', abs(force-v['resistance']), 'Ω', high=.1)
    elif step == 'kelvin-return':
        shift = shared*.01*1000
        r.add('Shift with 10 mA switched return',shift,'mV')
        r.add('Predicted shift error', abs(shift-v['estimate_mv']), 'mV', high=.1)
    else:
        bias_drop = .04*200/2*2e-6*1000
        error = bias_drop+(0 if v['separate'] else shared*.01*1000)
        r.add('Error with 10 mA switched return',error,'mV',high=.05)
        r.add('Force current remains', force_current*1000, 'mA', low=12)


def _rf_response(frequency, inductance, capacitance, quality):
    angular = math.tau*frequency
    resistance = angular*inductance/quality
    series = resistance+1j*angular*inductance
    admittance = 1j*angular*capacitance
    impedance = 1/(admittance+1/(25+series))
    gamma = (impedance-50)/(impedance+50)
    s21 = 2*math.sqrt(50*25)/((25+series)*(1+50*admittance)+50)
    return gamma, s21


def rf(step, v, r):
    if step == 'rf-reflection':
        gamma = (25-50)/(25+50)
        r.add('Real reflection coefficient',gamma)
        r.add('Coefficient prediction error', abs(v['reflection']-gamma), high=.015)
        r.add('Reflected power', gamma**2*100, '%')
        return
    inductor = v['inductor_nh']*1e-9
    capacitor = v['capacitor_pf']*1e-12
    quality = 10000 if step=='rf-match' else v['quality']
    gamma, s21 = _rf_response(100e6,inductor,capacitor,quality)
    if step == 'rf-match':
        r.add('Reflection magnitude at 100 MHz', abs(gamma), high=.08)
        r.add('Return loss at 100 MHz', -20*math.log10(max(abs(gamma),1e-15)), 'dB')
    elif step == 'rf-loss':
        r.add('Insertion loss at 100 MHz', -20*math.log10(abs(s21)), 'dB', high=.5)
        frequencies = list(range(50,151))
        good = [abs(_rf_response(f*1e6,inductor,capacitor,quality)[0]) <= 10**(-10/20) for f in frequencies]
        distances = [next((index-1 for index, valid in enumerate(half) if not valid), 50)
                     for half in (good[50::-1], good[50:])]
        r.add('Continuous 10 dB return-loss bandwidth', max(0,sum(distances)), 'MHz', low=20)
    else:
        for mhz in (70,100,130):
            f = mhz*1e6
            _, reference = _rf_response(f,inductor,capacitor,quality)
            fixture = 10**(-1.2/20)*cmath.exp(-1j*math.tau*f*1.5e-9)
            estimate = 10**(-v['loss_db']/20)*cmath.exp(-1j*math.tau*f*v['delay_ns']*1e-9)
            recovered = reference * (fixture/estimate)**2
            ratio = recovered/reference
            r.add(f'Magnitude error at {mhz} MHz', abs(20*math.log10(abs(ratio))), 'dB',high=.1)
            r.add(f'Phase error at {mhz} MHz', abs(math.degrees(cmath.phase(ratio))), '°',high=3)


MODELS = {'bridge': bridge, 'rail': rail, 'adc': signal, 'io': interface, 'kelvin': kelvin, 'rf': rf, **student_system_models.MODELS, **student_workshop_models.MODELS}


def measure(project, key):
    study = project.get('student_path_study', {})
    group = key.split('-', 1)[0]
    if study.get('group') != group:
        raise ValueError('Open this learning path’s project before measuring.')
    readings = Readings()
    MODELS[group](key, study['settings'], readings)
    return readings.rows


def check(project, key):
    rows = measure(project, key)
    failures = [row['name'] for row in rows if not row['passed']]
    if failures:
        raise ValueError('Open Edit and measure to review: ' + ', '.join(failures) + '.')
    targets = [row for row in rows if row['low'] is not None or row['high'] is not None]
    summary = ' · '.join(f"{row['name']} {row['value']:.3g} {row['units']}".strip()
                         for row in targets[:2])
    return dict(sequence_summary=summary+'.', experiment_readings=rows)
