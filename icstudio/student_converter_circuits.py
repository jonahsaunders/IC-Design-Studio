"""Editable ngspice teaching fixtures for the Student Hub converter paths."""

from .sar_example import primitive

DUTY_PERIOD = 50e-6
PWM_CHANGE = .002
STRING_SLOT = 25e-6
FLASH_SWEEP = .001
FLASH_SLOT = 100e-6
DUAL_START = .001
DUAL_CLOCK = 100e-6
STEERING_SLOT = 50e-9
STEERING_EDGES = (50e-9, 110e-9)

ANALYSIS = {
    'pwm-dac': dict(type='tran', stop='4m', step='500n'),
    'string-dac': dict(type='tran', stop='200u', step='100n'),
    'dual-slope-adc': dict(type='tran', stop='50m', step='10u'),
    'flash-adc': dict(type='tran', stop='1m', step='500n'),
    'current-steering-dac': dict(type='tran', stop='170n', step='50p'),
}


def _pwm(p, c):
    from .student_signal_circuits import _behavior, _c, _pulse, _r, _v

    _v(c, 'VPWM', '0', 'pwm', '0', 140, 250, **_pulse('0', '1.6', '0', '50u', '.4'))
    _r(c, 'RFILT', '10k', 'pwm', 'filtered', 365, 172, rotation=270)
    _c(c, 'CFILT', '10n', 'filtered', '0', 545, 250)
    _behavior(c, 'BFOLLOW', 'drive', {'input': 'filtered'}, 'V({input})', 745, 172)
    _r(c, 'ROUT', '5k', 'drive', 'out', 975, 172, rotation=270)
    _r(c, 'RLOAD', '1meg', 'out', '0', 1170, 250)


def _ladder(c, prefix, resistance):
    from .student_signal_circuits import _r

    for i in range(1, 9):
        upper = f'{prefix}{i}' if i < 8 else 'vref'
        lower = '0' if i == 1 else f'{prefix}{i-1}'
        value = resistance[i-1] if isinstance(resistance, tuple) else resistance
        _r(c, f'R{i}', value, upper, lower, 380, 100 + (8-i)*120)


def _string(p, c):
    from .student_signal_circuits import _behavior, _r, _v

    _v(c, 'VREF', '1.6', 'vref', '0', 130, 130)
    _v(c, 'VCODE', '0', 'code', '0', 130, 400)
    _ladder(c, 'tap', ('10k',)*3 + ('16k',) + ('10k',)*4)
    for i in range(8):
        y = 100 + (7-i)*120
        _behavior(c, f'BSEL{i}', f'sel{i}', {'code': 'code'},
                  f'u(.45-abs(V({{code}})-{i}))', 655, y)
        c['devices'].append(primitive(
            f'STAP{i}', dict(a=f'tap{i}' if i else '0', b='tap', ctrl=f'sel{i}', gnd='0'),
            'slide_switch', 930, y,
            definition='.model slide_switch SW(Ron=1 Roff=1e12 Vt=.5 Vh=.02)' if i == 0 else ''))
    _r(c, 'RRAW', '1t', 'tap', '0', 1160, 795)
    _r(c, 'RIN', '10meg', 'tap', '0', 1160, 550)
    _behavior(c, 'BFOLLOW', 'drive', {'input': 'tap'}, 'V({input})', 1270, 340)
    _r(c, 'ROUT', '1k', 'drive', 'out', 1505, 340, rotation=270)
    _r(c, 'RLOAD', '1g', 'out', '0', 1700, 465)


def _dual_slope(p, c):
    from .student_signal_circuits import _behavior, _c, _pulse, _r, _v

    _v(c, 'VIN', '.4', 'vin', '0', 130, 170)
    _v(c, 'VREF', '1', 'vref', '0', 130, 350)
    start = f'{DUAL_START:.12g}'
    _behavior(c, 'BPHASE', 'phase', {}, 'u(time-'+start+')+u(time-'+start+'-{tint})',
              130, 565, dict(tint='15m'))
    _behavior(c, 'BINT', 'ramp', dict(input='vin', ref='vref', mode='phase'),
              '-V({input})*u(V({mode})-.5)*u(1.5-V({mode}))/{rin}'
              '+V({ref})*u(V({mode})-1.5)/{rref}',
              540, 235, dict(rin='1meg', rref='800k'), output='I')
    _c(c, 'CINT', '100n', 'ramp', '0', 740, 330)
    _r(c, 'RLEAK', '1t', 'ramp', '0', 910, 330)
    _v(c, 'VCLK', '0', 'clk', '0', 800, 585, **_pulse('0', '1', '50u', '100u'))
    _behavior(c, 'BCOMP', 'above', {'ramp': 'ramp'}, 'u(V({ramp}))', 1125, 235)
    _behavior(c, 'BGATE', 'gated', dict(clock='clk', above='above', mode='phase'),
              'V({clock})*V({above})*u(V({mode})-1.5)', 1420, 350)


def _flash(p, c):
    from .student_signal_circuits import _behavior, _v

    _v(c, 'VREF', '1.6', 'vref', '0', 130, 125)
    _v(c, 'VIN', '.7', 'vin', '0', 130, 365)
    _v(c, 'VFAULT', '0', 'fault', '0', 130, 620)
    _ladder(c, 'th', '10k')
    for i in range(1, 8):
        opts = dict(trim='45m') if i == 4 else None
        control = dict(input='vin', threshold=f'th{i}')
        offset = '-{trim}' if i == 4 else ''
        gate = '*(1-V({fault}))' if i == 4 else ''
        if i == 4:
            control['fault'] = 'fault'
        _behavior(c, f'BC{i}', f'cmp{i}', control,
                  '(.5+.5*tanh(15000*(V({input})-V({threshold})'+offset+')))' + gate,
                  665, 100+(8-i)*120, opts)
    control = {f'c{i}': f'cmp{i}' for i in range(1, 8)}
    count = '+'.join(f'u(V({{c{i}}})-.5)' for i in range(1, 8))
    _behavior(c, 'BENC', 'count', control,
              count+'+u({repair}-.5)*u(V({c3})-.5)*u(.5-V({c4}))*u(V({c5})-.5)',
              1000, 465, dict(repair='0'))
    for i in range(3):
        w = 2**i
        _behavior(c, f'BBIT{i}', f'b{i}', {'n': 'count'},
                  f'floor(V({{n}})/{w})-2*floor(V({{n}})/{2*w})', 1255, 260+155*i)
    _behavior(c, 'BWORD', 'code', dict(low='b0', middle='b1', high='b2'),
              'V({low})+{middle_weight}*V({middle})+4*V({high})', 1525, 415,
              dict(middle_weight='1'))


def _steering(p, c):
    from .student_signal_circuits import _behavior, _c, _r, _v

    _v(c, 'VCODE', '0', 'code', '0', 140, 210)
    _behavior(c, 'BUNIT', 'unit', {}, '{iu}', 155, 430, dict(iu='8u'))
    for bank, branches, x in (
        ('BIN', [(i+1, 2**i, False) for i in range(6)], 480),
        ('SEG', [(i, 8, True) for i in range(1, 8)]
         + [(i+8, 2**i, False) for i in range(3)], 1670),
    ):
        out, dump = f'{bank.lower()}_out', f'{bank.lower()}_dump'
        _r(c, f'RL{bank}', '1k', out, '0', x+950, 140)
        _c(c, f'CL{bank}', '2p', out, '0', x+950, 300)
        _v(c, f'VD{bank}', '0', dump, '0', x+960, 480)
        for index, weight, unary in branches:
            prefix = f'{bank}{index}'
            select, gate = f'drive_{prefix.lower()}', f'gate_{prefix.lower()}'
            y = 110 + index*165
            if unary:
                expression = f'u(V({{code}})-{8*index-.5})'
            else:
                expression = (f'floor((V({{code}})+.5)/{weight})'
                              f'-2*floor((V({{code}})+.5)/{weight*2})')
            _behavior(c, f'BS{prefix}', select, {'code': 'code'}, expression, x, y)
            skewed = (bank, index) in (('BIN', 6), ('SEG', 4))
            _r(c, f'RG{prefix}', '20k' if skewed else '1k', select, gate,
               x+205, y, rotation=270)
            _c(c, f'CG{prefix}', '1p', gate, '0', x+390, y+48)
            # The two branches steer a constant weighted current between out and dump.
            pins = dict(gate=gate, bias='unit')
            scale = str(weight)
            if (bank, index) == ('SEG', 4):
                _behavior(c, 'BWSEG4', 'weight_seg4', {}, '{weight}', x+590, y+80, dict(weight='7'))
                pins['weight'] = 'weight_seg4'
                scale = 'V({weight})'
            current = '-V({bias})*'+scale
            _behavior(c, f'BI{prefix}', out, pins, current+'*(.5+.5*tanh(45*(V({gate})-.5)))',
                      x+610, y, output='I')
            _behavior(c, f'BD{prefix}', dump, pins, current+'*(.5-.5*tanh(45*(V({gate})-.5)))',
                      x+805, y, output='I')


BUILDERS = {
    'pwm-dac': _pwm,
    'string-dac': _string,
    'dual-slope-adc': _dual_slope,
    'flash-adc': _flash,
    'current-steering-dac': _steering,
}
