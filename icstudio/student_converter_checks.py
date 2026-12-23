"""Fixed stimuli, waveform measurements and acceptance criteria for the converter paths."""

import statistics

from . import student_converter_circuits as fixture
from .model import scalar
from .sar_example import primitive


# Field paths refer to the editable project. Stimulus overrides apply to run copies.
CONTROLS = {
    ('pwm-dac', 'duty'): ('Set the duty command', 'VPWM', 'source.duty', 'Duty fraction', .01, .99),
    ('pwm-dac', 'ripple'): ('Size the filter capacitor', 'CFILT', 'value', 'Capacitance (F)', 1e-9, 1e-6),
    ('pwm-dac', 'load-step'): ('Set the buffer output resistance', 'ROUT', 'value', 'Output resistance (Ω)', 1, 1e4),
    ('string-dac', 'tap'): ('Select a code', 'VCODE', 'value', 'Integer code 0–7', 0, 7),
    ('string-dac', 'linearity'): ('Repair the string segment', 'R4', 'value', 'R4 (Ω)', 1e3, 1e5),
    ('string-dac', 'loading'): ('Set the buffer output resistance', 'ROUT', 'value', 'Output resistance (Ω)', 1, 1e4),
    ('dual-slope-adc', 'integrate'): ('Set the integration window', 'BPHASE', 'native_spice.parameters.tint',
                                     'Integration window (s)', .001, .1),
    ('dual-slope-adc', 'count'): ('Balance the reference path', 'BINT', 'native_spice.parameters.rref',
                                 'Reference-path resistance (Ω)', 1e5, 1.2e6),
    ('dual-slope-adc', 'reject'): ('Set the integration window', 'BPHASE', 'native_spice.parameters.tint',
                                  'Integration window (s)', .001, .1),
    ('flash-adc', 'thresholds'): ('Trim comparator 4', 'BC4', 'native_spice.parameters.trim', 'Input offset (V)', -.09, .09),
    ('flash-adc', 'encode'): ('Set the middle-bit weight', 'BWORD', 'native_spice.parameters.middle_weight',
                              'Integer weight 1–4', 1, 4),
    ('flash-adc', 'bubble'): ('Enable the bubble repair', 'BENC', 'native_spice.parameters.repair',
                              'Correction enable (0 or 1)', 0, 1),
    ('current-steering-dac', 'binary'): ('Set the unit current', 'BUNIT', 'native_spice.parameters.iu',
                                         'Unit current (A)', 1e-6, 40e-6),
    ('current-steering-dac', 'segment'): ('Set the fourth unary weight', 'BWSEG4', 'native_spice.parameters.weight',
                                          'Integer current weight 1–16', 1, 16),
    ('current-steering-dac', 'glitch'): ('Align the fourth unary gate', 'RGSEG4', 'value',
                                         'Gate resistance (Ω)', 100, 40e3),
}

TUNABLE = {
    lab: {device: (field,) for (key, _), (_, device, field, _, _, _) in CONTROLS.items() if key == lab}
    for lab in fixture.BUILDERS
}
INTEGER = {('string-dac', 'tap'), ('flash-adc', 'encode'), ('flash-adc', 'bubble'),
           ('current-steering-dac', 'segment')}


def validate_field(lab, step, text):
    _, _, _, label, minimum, maximum = CONTROLS[lab, step]
    value = scalar(text)
    if not minimum <= value <= maximum or ((lab, step) in INTEGER and not value.is_integer()):
        qualifier = 'an integer' if (lab, step) in INTEGER else 'a value'
        raise ValueError(f'{label} needs {qualifier} from {minimum:g} to {maximum:g}.')
    return value


def validate_values(cell, lab):
    from .student_signal_circuits import named

    for (key, step), (_, device, field, _, _, _) in CONTROLS.items():
        if key != lab:
            continue
        value = named(cell, device)
        for token in field.split('.'):
            value = value[token]
        validate_field(lab, step, value)


def _set(c, label, field, value):
    from .student_signal_circuits import named

    part = named(c, label)
    *parents, key = field.split('.')
    for name in parents:
        part = part[name]
    part[key] = str(value)


def _pwl(c, label, points):
    from .student_signal_circuits import named

    old = named(c, label)
    values = ' '.join(f'{time:.12g} {value:.12g}' for time, value in points)
    source = primitive(label, old['nets'], 'DC 0 PWL(' + values + ')', old['x'], old['y'])
    source['id'] = old['id']
    # The replacement has a different symbol. Use the resolved nets on the run copy,
    # so drawing coordinates from the source symbol cannot disconnect its terminals.
    for key in ('wires', 'labels', 'junctions', 'electrical', 'example_drawing'):
        c.pop(key, None)
    c['devices'][c['devices'].index(old)] = source


def _steps(samples, slot, edge):
    points = [(0., samples[0])]
    for i, value in enumerate(samples[1:], 1):
        points.extend(((i*slot-edge, samples[i-1]), (i*slot, value)))
    return points


def _pwm_train():
    period = fixture.DUTY_PERIOD
    rise = 50e-9
    points = []
    for i in range(round(.004/period)):
        edge = i*period
        duty = .25 if edge < fixture.PWM_CHANGE else .75
        fall = edge+period*duty
        points.extend(((edge, 0.), (edge+rise, 1.6), (fall-rise, 1.6), (fall, 0.)))
    return points


def _pwm_cases(p, step, analysis, case):
    if step == 'duty':
        return [case(p, 'student-command', analysis)]
    if step == 'ripple':
        return [case(p, 'student-command', analysis)] + [
            case(p, name, analysis, lambda c, d=duty: _set(c, 'VPWM', 'source.duty', d))
            for name, duty in (('half-scale', .5), ('three-quarter-scale', .75))
        ]

    def loaded(c, load):
        _pwl(c, 'VPWM', _pwm_train())
        _set(c, 'RLOAD', 'value', load)

    return [case(p, name, analysis, lambda c, r=load: loaded(c, r))
            for name, load in (('load-100k', '100k'), ('load-10k', '10k'))]


def _string_cases(p, step, analysis, case):
    if step == 'tap':
        return [case(p, 'selected-tap', analysis)]

    def scan(c, terminal):
        _pwl(c, 'VCODE', _steps(tuple(range(8)), fixture.STRING_SLOT, 50e-9))
        if terminal:
            _set(c, terminal, 'value', '10k')

    loads = (('buffered-load', 'RLOAD'), ('direct-load', 'RRAW')) if step == 'loading' else (('unloaded-scan', None),)
    return [case(p, name, analysis, lambda c, r=terminal: scan(c, r)) for name, terminal in loads]


def _dual_cases(p, step, analysis, case):
    if step == 'integrate':
        return [case(p, 'constant-input', analysis)]
    if step == 'count':
        return [case(p, name, analysis, lambda c, v=volts: _set(c, 'VIN', 'value', v))
                for name, volts in (('input-200mv', .2), ('input-500mv', .5), ('input-750mv', .75))]

    def ripple(c, rate, short):
        from .student_signal_circuits import named

        named(c, 'VIN')['source'].update(type='sine', low='.5', high='.7', period=str(1/rate), delay='0')
        if short:
            _set(c, 'BPHASE', 'native_spice.parameters.tint', '20m')

    return [case(p, name, dict(analysis, stop='225m', step='15u'),
                 lambda c, f=rate, s=short: ripple(c, f, s))
            for name, rate, short in (('line-50hz', 50, False), ('line-60hz', 60, False),
                                       ('short-window-60hz', 60, True))]


FLASH_CODES = (0, 1, 2, 3, 4, 5, 6, 7, 6, 5, 4, 3, 2, 1, 0)


def _flash_cases(p, step, analysis, case):
    ramp = case(p, 'ramp', analysis, lambda c: _pwl(c, 'VIN', [(0., 0.), (fixture.FLASH_SWEEP, 1.6)]))
    if step != 'bubble':
        return [ramp]

    def stepped(c, fault, uncorrected):
        _pwl(c, 'VIN', _steps(tuple(.2*i+.1 for i in FLASH_CODES), fixture.FLASH_SLOT, 200e-9))
        if fault:
            _pwl(c, 'VFAULT', _steps(tuple(float(i >= 5) for i in FLASH_CODES), fixture.FLASH_SLOT, 200e-9))
        if uncorrected:
            _set(c, 'BENC', 'native_spice.parameters.repair', 0)

    settings = dict(analysis, stop='1.5m')
    return [ramp] + [case(p, name, settings, lambda c, f=fault, u=uncorrected: stepped(c, f, u))
            for name, fault, uncorrected in (('clean-steps', False, False), ('uncorrected-bubble', True, True),
                                             ('repaired-bubble', True, False))]


def _steering_cases(p, step, analysis, case):
    if step != 'glitch':
        return [case(p, 'code-scan', dict(analysis, stop='3.2u', step='500p'),
                     lambda c: _pwl(c, 'VCODE', _steps(tuple(range(64)), fixture.STEERING_SLOT, 100e-12)))]

    def carry(c, skewed):
        up, down = fixture.STEERING_EDGES
        _pwl(c, 'VCODE', [(0., 31.), (up-100e-12, 31.), (up, 32.), (down-100e-12, 32.), (down, 31.)])
        if skewed:
            _set(c, 'RGSEG4', 'value', '20k')

    return [case(p, name, analysis, lambda c, s=skewed: carry(c, s))
            for name, skewed in (('original-skew', True), ('student-alignment', False))]


CASES = {'pwm-dac': _pwm_cases, 'string-dac': _string_cases, 'dual-slope-adc': _dual_cases,
         'flash-adc': _flash_cases, 'current-steering-dac': _steering_cases}


def _pwm_readings(waves, step):
    from .student_signal_labs import _range, _samples, _settling

    rows = {}
    for name, wave in waves.items():
        node = 'out' if step == 'load-step' else 'filtered'
        values = _range(wave, node, .0037, .00395)[1]
        mean = statistics.mean(_samples(wave, node, .0037, .00395, 500))
        row = {'Steady output (V)': mean, 'Ripple (mV pp)': 1000*(max(values)-min(values))}
        if step == 'load-step':
            before = statistics.mean(_samples(wave, node, .00165, .0019, 500))
            settling = _settling(wave, node, fixture.PWM_CHANGE, .00395, 1.2, .065)
            row.update({'Before command step (V)': before,
                        'Settle to 1.2 V ±65 mV (ms)': None if settling is None else 1000*settling})
        rows[name] = row
    return rows


def _dac_readings(levels, lsb):
    steps = [b-a for a, b in zip(levels, levels[1:])]
    return {'Code levels (V)': levels, 'Smallest step (mV)': 1000*min(steps),
            'Peak |DNL| (LSB)': max(abs(delta/lsb-1) for delta in steps),
            'Worst ideal-level error (mV)': 1000*max(abs(value-i*lsb) for i, value in enumerate(levels))}


def _string_readings(waves, step):
    from .student_signal_labs import _sample

    if step == 'tap':
        wave = waves['selected-tap']
        return {'Selected code': _sample(wave, 'code', 100e-6), 'Tap voltage (V)': _sample(wave, 'tap', 100e-6)}
    return {
        name: _dac_readings([_sample(wave, 'tap' if name == 'direct-load' else 'out', (i+.8)*fixture.STRING_SLOT)
                             for i in range(8)], .2)
        for name, wave in waves.items()
    }


def _crossing(x, y, level, *, after=0., rising=True):
    for i in range(1, len(x)):
        if x[i] < after:
            continue
        a, b = y[i-1], y[i]
        crosses = (a < level <= b) if rising else (a > level >= b)
        if crosses:
            return x[i-1]+(x[i]-x[i-1])*(level-a)/(b-a)
    raise ValueError('A required threshold crossing is absent from the saved waveform.')


def _dual_readings(waves, step):
    from .student_signal_labs import _at, _sample, _series

    rows = {}
    for name, wave in waves.items():
        start = _crossing(*_series(wave, 'phase'), .5)
        end = _crossing(*_series(wave, 'phase'), 1.5)
        duration = end-start
        peak = _sample(wave, 'ramp', end)
        row = {'Integration window (ms)': duration*1000, 'End of integration (V)': peak}
        if step != 'integrate':
            zero = _crossing(*_series(wave, 'ramp'), 0., after=end, rising=False)
            x, y = _series(wave, 'gated')
            # Count high clock pulses on the actual gated waveform at safe mid-high sample points.
            clock = fixture.DUAL_CLOCK
            clicks = (clock*(i+.75) for i in range(int(x[-1]/clock)) if end <= clock*(i+.75) <= zero+clock)
            count = sum(_at(x, y, tick) >= .5 for tick in clicks)
            row.update({'Return to zero (ms)': (zero-end)*1000, 'Clock count': count,
                        'Measured input (V)': count/round(duration/clock)})
        rows[name] = row
    return rows


def _flash_ramp(wave):
    from .student_signal_labs import _sample, _series

    crossings = [_crossing(*_series(wave, f'cmp{i}'), .5) for i in range(1, 8)]
    inputs = [_sample(wave, 'vin', time) for time in crossings]
    midpoints = [(i+.5)*fixture.FLASH_SWEEP/8 for i in range(8)]
    levels = [_sample(wave, 'code', time) for time in midpoints]
    bits = [[round(_sample(wave, f'b{bit}', time)) for bit in (2, 1, 0)] for time in midpoints]
    bounds = [0., *inputs, 1.6]
    return {'Thresholds (V)': inputs, 'Words by bin center': levels, 'Bits b2 b1 b0': bits,
            'Peak |DNL| (LSB)': max(abs((hi-lo)/.2-1) for lo, hi in zip(bounds, bounds[1:]))}


def _flash_readings(waves, step):
    from .student_signal_labs import _sample

    ramp = _flash_ramp(waves['ramp'])
    if step != 'bubble':
        return ramp
    rows = {'ramp': ramp}
    for name, wave in waves.items():
        if name == 'ramp':
            continue
        probes = [(i+.75)*fixture.FLASH_SLOT for i in range(len(FLASH_CODES))]
        for code, time in zip(FLASH_CODES, probes, strict=True):
            expected_high = code >= 4 and (name == 'clean-steps' or code < 5)
            if (_sample(wave, 'cmp4', time) >= .5) != expected_high:
                raise ValueError('Comparator 4 did not produce the expected clean or injected thermometer bit.')
        rows[name] = {'Words (up then down)': [_sample(wave, 'code', time) for time in probes]}
    return rows


def _glitch(wave, node, edge, final):
    from .student_signal_labs import _range, _settling

    time, voltage = _range(wave, node, edge, edge+45e-9)
    error = [max(.31-v, v-.32, 0.) for v in voltage]
    area = sum((b-a)*(e1+e2)/2 for a, b, e1, e2 in zip(time, time[1:], error, error[1:]))
    settle = _settling(wave, node, edge, edge+45e-9, final, .005)
    return {'Glitch area (mV·ns)': area*1e12, 'Peak excursion (mV)': max(error)*1000,
            'Settling to ±5 mV (ns)': None if settle is None else settle*1e9,
            'Final output (V)': voltage[-1]}


def _steering_readings(waves, step):
    from .student_signal_labs import _sample

    nodes = ('bin_out', 'seg_out')
    if step != 'glitch':
        wave = waves['code-scan']
        return {node: _dac_readings([_sample(wave, node, (i+.92)*fixture.STEERING_SLOT) for i in range(64)], .01)
                for node in nodes}
    return {f'{case} / {node} / {direction}': _glitch(wave, node, edge, final)
            for case, wave in waves.items() for node in nodes
            for (direction, final), edge in zip((('31→32', .32), ('32→31', .31)), fixture.STEERING_EDGES, strict=True)}


READOUTS = {'pwm-dac': _pwm_readings, 'string-dac': _string_readings, 'dual-slope-adc': _dual_readings,
            'flash-adc': _flash_readings, 'current-steering-dac': _steering_readings}


def _require(ok, issue):
    if not ok:
        raise ValueError(issue + ' Open Results to compare the captured cases.')


def _pwm_assess(step, rows):
    if step == 'duty':
        _require(abs(rows['student-command']['Steady output (V)']-.4) <= .01,
                 'Set the duty fraction so the filter averages 0.40 V within 10 mV.')
    elif step == 'ripple':
        for case, goal in (('student-command', .4), ('half-scale', .8), ('three-quarter-scale', 1.2)):
            row = rows[case]
            _require(abs(row['Steady output (V)']-goal) <= .01 and row['Ripple (mV pp)'] <= 65,
                     f'At the {goal:g} V level, meet 10 mV DC error and 65 mV peak-to-peak ripple.')
    else:
        for name, row in rows.items():
            delay = row['Settle to 1.2 V ±65 mV (ms)']
            _require(abs(row['Before command step (V)']-.4) <= .025
                     and abs(row['Steady output (V)']-1.2) <= .025
                     and row['Ripple (mV pp)'] <= 65 and delay is not None and delay <= 1.3,
                     f'{name} needs both averages within 25 mV, ≤65 mV ripple and settling within 1.3 ms.')


def _string_assess(step, rows):
    if step == 'tap':
        _require(rows['Selected code'] == 2 and .36 <= rows['Tap voltage (V)'] <= .405,
                 'Select tap 2 and capture the voltage on the physical resistor string.')
    else:
        selected = rows['buffered-load' if step == 'loading' else 'unloaded-scan']
        _require(selected['Smallest step (mV)'] > 0 and selected['Worst ideal-level error (mV)'] <= 8
                 and selected['Peak |DNL| (LSB)'] <= .06,
                 'All eight levels must be monotonic and within 8 mV of ideal with ≤0.06 LSB step error.')
        if step == 'loading':
            _require(rows['direct-load']['Worst ideal-level error (mV)'] >= 200,
                     'Include the significant error from loading the tap directly.')


def _dual_assess(step, rows):
    if step == 'integrate':
        row = rows['constant-input']
        _require(abs(row['Integration window (ms)']-20) <= .03 and abs(row['End of integration (V)']-.08) <= .001,
                 'Integrate 0.40 V for 20 ms and reach 80 mV within 1 mV.')
    elif step == 'count':
        for name, goal in (('input-200mv', 40), ('input-500mv', 100), ('input-750mv', 150)):
            _require(abs(rows[name]['Clock count']-goal) <= 1 and abs(rows[name]['Integration window (ms)']-20) <= .03,
                     f'{name} needs {goal} ±1 gated pulses at the fixed 20 ms window.')
    else:
        for name in ('line-50hz', 'line-60hz'):
            row = rows[name]
            _require(abs(row['Integration window (ms)']-100) <= .03 and abs(row['Measured input (V)']-.5) <= .002,
                     f'{name} needs a 100 ms integration and a reading within 2 mV of 0.50 V.')
        _require(abs(rows['short-window-60hz']['Measured input (V)']-.5) >= .01,
                 'Keep the 20 ms reference case with visible residual 60 Hz error.')


def _flash_assess(step, rows):
    ramp = rows['ramp'] if step == 'bubble' else rows
    _require(all(abs(actual-i*.2) <= .005 for i, actual in enumerate(ramp['Thresholds (V)'], 1))
             and ramp['Peak |DNL| (LSB)'] <= .05,
             'Bring all seven crossing voltages within 5 mV of the 200 mV-spaced thresholds.')
    if step != 'thresholds':
        _require(_codes_match(ramp['Words by bin center'], range(8)), 'Decode all eight binary words in order.')
    if step == 'bubble':
        _require(_codes_match(rows['clean-steps']['Words (up then down)'], FLASH_CODES),
                 'Preserve every clean conversion in both directions.')
        _require(_codes_match(rows['uncorrected-bubble']['Words (up then down)'],
                              (code-(code >= 5) for code in FLASH_CODES)),
                 'Capture the one-code loss on the uncorrected comparator dropout.')
        _require(_codes_match(rows['repaired-bubble']['Words (up then down)'], FLASH_CODES),
                 'Recover the correct words when comparator 4 drops out and its two neighbors remain high.')


def _codes_match(captured, reference):
    return all(abs(actual-goal) <= .05 for actual, goal in zip(captured, reference, strict=True))


def _steering_assess(step, rows):
    if step != 'glitch':
        nodes = ('bin_out',) if step == 'binary' else ('bin_out', 'seg_out')
        for node in nodes:
            row = rows[node]
            _require(row['Smallest step (mV)'] > 0 and row['Worst ideal-level error (mV)'] <= 2
                     and row['Peak |DNL| (LSB)'] <= .2,
                     f'{node} needs all 64 levels within 2 mV of ideal and step error ≤0.20 LSB.')
    else:
        for direction, voltage in (('31→32', .32), ('32→31', .31)):
            binary = rows[f'original-skew / bin_out / {direction}']['Glitch area (mV·ns)']
            skewed = rows[f'original-skew / seg_out / {direction}']['Glitch area (mV·ns)']
            matched = rows[f'student-alignment / seg_out / {direction}']
            settle = matched['Settling to ±5 mV (ns)']
            _require(binary > skewed > 50 and matched['Glitch area (mV·ns)'] <= .25*skewed
                     and abs(matched['Final output (V)']-voltage) <= .002 and settle is not None and settle <= 15,
                     f'{direction} needs at least 75% less segmented glitch area, a valid final level and ≤15 ns settling.')


ASSESS = {'pwm-dac': _pwm_assess, 'string-dac': _string_assess, 'dual-slope-adc': _dual_assess,
          'flash-adc': _flash_assess, 'current-steering-dac': _steering_assess}


def summary(lab, step, rows):
    if lab == 'pwm-dac':
        if step == 'duty':
            row = rows['student-command']
            return f'25% duty produced {row["Steady output (V)"]:.3f} V and {row["Ripple (mV pp)"]:.1f} mV ripple.'
        if step == 'ripple':
            ripple = max(row['Ripple (mV pp)'] for row in rows.values())
            return f'Three duty commands passed with at most {ripple:.1f} mV peak-to-peak ripple.'
        row = rows['load-10k']
        return f'The 10 kΩ case settled in {row["Settle to 1.2 V ±65 mV (ms)"]:.3f} ms.'
    if lab == 'string-dac':
        if step == 'tap':
            return f'Code 2 selected a measured tap voltage of {rows["Tap voltage (V)"]:.3f} V.'
        row = rows['unloaded-scan' if step == 'linearity' else 'buffered-load']
        return f'All eight levels passed with a worst error of {row["Worst ideal-level error (mV)"]:.2f} mV.'
    if lab == 'dual-slope-adc':
        if step == 'integrate':
            row = rows['constant-input']
            return f'The {row["Integration window (ms)"]:.2f} ms window integrated to {row["End of integration (V)"]:.4f} V.'
        if step == 'count':
            counts = ', '.join(str(row['Clock count']) for row in rows.values())
            return f'The three run-down counts were {counts} at the 20 ms window.'
        return f'The 60 Hz case recovered {rows["line-60hz"]["Measured input (V)"]:.3f} V with the long window.'
    if lab == 'flash-adc':
        if step == 'thresholds':
            return f'All seven thresholds passed, including {rows["Thresholds (V)"][3]:.4f} V at comparator 4.'
        if step == 'encode':
            return 'All eight three-bit words matched their expected bin centers.'
        return f'The repaired encoder passed {len(FLASH_CODES)} directed samples in each staircase.'
    if step == 'glitch':
        area = rows['student-alignment / seg_out / 31→32']['Glitch area (mV·ns)']
        return f'The aligned segmented 31→32 transition had {area:.2f} mV·ns of glitch area.'
    node = 'bin_out' if step == 'binary' else 'seg_out'
    return f'All 64 {node} levels passed. The smallest step measured {rows[node]["Smallest step (mV)"]:.2f} mV.'
