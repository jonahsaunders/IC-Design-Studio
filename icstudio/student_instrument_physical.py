"""Phase sampling and a series filter driven by retained physical evidence."""

import bisect
import math

from .model import device, scalar, validate

APERTURES_NS = (0.9, 1.045, 1.15, 1.30, 2.8)
INPUT_V = .630
LSB_V = .1
TUNE_HZ = 2e9
PORT_OHM = 2.0
EM_COMPARISON_SETTINGS = ('mesh_um', 'margin_um', 'reference_clearance_um', 'end_db', 'mesh_tolerance')


def phase_sweep(before, after, step, *, coupling_ff):
    from .student_hub import at

    def sample(wave):
        held = [INPUT_V + at(wave, 'sense', t * 1e-9) for t in APERTURES_NS]
        if any(not math.isfinite(v) for v in held):
            raise ValueError('Capture the sense waveform across all five ADC apertures.')
        return held, [min(15, max(0, math.floor(v / LSB_V + 1e-12))) for v in held]

    _, schematic = sample(before)
    held, codes = sample(after)
    expected = math.floor(INPUT_V / LSB_V)
    if any(code != expected for code in schematic):
        raise ValueError('Restore the undisturbed schematic sense input.')
    if not math.isfinite(coupling_ff) or coupling_ff <= 0:
        raise ValueError('The extractor reported no clock-to-sense coupling. Keep the route edge gap within 5 µm and run again.')
    if step == 'close' and (codes[0] != expected or codes[-1] != expected or
                            all(code == expected for code in codes[1:-1])):
        raise ValueError(f'Codes {codes}. Keep the close clock route so a sample near the edge changes code.')
    if step == 'space' and any(code != expected for code in codes):
        raise ValueError(f'Codes {codes}. Increase clock separation and repeat the same sweep.')
    upper_margin_mv = ((expected + 1) * LSB_V - max(held)) * 1000
    return {'Apertures (ns)': list(APERTURES_NS), 'Held voltages (V)': [round(v, 4) for v in held],
            'Schematic codes': schematic, 'Extracted codes': codes,
            'Clock-to-sense coupling (fF)': round(coupling_ff, 3),
            'Minimum upper-boundary margin (mV)': round(upper_margin_mv, 2)}


def spiral_project():
    from .em_technology import bind_stackup
    from .layout_vias import technology
    from .student_layout_labs import _cell
    from .student_layout_signoff import project

    p = project('spiral')
    p['name'] = 'Student lab · Spiral band-pass filter'
    p['student_layout_signoff']['fixture'] = 'spiral-filter'
    # Explicit synthetic materials for this teaching process. The two layouts
    # and both EM runs share these material assumptions.
    physical = [
        dict(name='metal1', kind='conductor', z_um=1, thickness_um=.5, conductivity_s_m=3e7),
        dict(name='via1', kind='via', z_um=1.5, thickness_um=.5, conductivity_s_m=3e7),
        dict(name='metal2', kind='conductor', z_um=2, thickness_um=1, conductivity_s_m=3e7),
        dict(name='oxide', kind='dielectric', z_um=0, thickness_um=10, epsilon_r=3.9, loss_tangent=0),
        dict(name='substrate', kind='substrate', z_um=-100, thickness_um=100,
             epsilon_r=11.7, conductivity_s_m=10),
    ]
    p['pdk']['em_stackup'] = bind_stackup(technology(p), dict(
        schema=2, source='IC Design Studio spiral-filter lab, synthetic two-metal teaching stack',
        layers=physical, layout_map={m['name']: m['name'] for m in physical[:3]}, excluded_layers={},
    ))
    c = _cell('filter_fixture')
    c['devices'] = [
        device('V', 'VIN', 160, 240, value='0', nets={'p': 'in', 'n': '0'}),
        device('R', 'RSOURCE', 300, 180, value=str(PORT_OHM), rotation=270, nets={'p': 'in', 'n': 'series'}),
        device('C', 'CTUNE', 450, 180, value='500f', rotation=270, nets={'p': 'series', 'n': 'coil'}),
        device('L', 'LREF', 600, 180, value='2n', rotation=270, nets={'p': 'coil', 'n': 'out'}),
        device('R', 'RLOAD', 750, 240, value=str(PORT_OHM), nets={'p': 'out', 'n': '0'}),
    ]
    p['cells'].append(c)
    p['analysis'].update(type='ac', start='1G', end='3G', points=201)
    return validate(p)


def filter_cell(p):
    cell = next((c for c in p['cells'] if c['name'] == 'filter_fixture'), None)
    if cell is None:
        raise ValueError('Restore the original filter schematic.')
    return cell


def spiral_focus(p, step):
    if p.get('student_layout_signoff') != dict(version=1, fixture='spiral-filter'):
        raise ValueError('Open or resume the spiral-filter lesson from Student Hub.')
    if step == 'compare':
        return filter_cell(p)['id']
    coil = next((c for c in p['cells'] if c['name'] == 'spiral_' + step), None)
    if coil is None:
        raise ValueError('Restore the reference and candidate spiral cells.')
    return coil['id']


def _interpolate(x, xs, values):
    i = bisect.bisect_left(xs, x)
    if i < len(xs) and xs[i] == x:
        return values[i]
    if i == 0 or i >= len(xs):
        raise ValueError('Use a verified sweep that covers 2 GHz.')
    return values[i-1] + (values[i] - values[i-1]) * (x - xs[i-1]) / (xs[i] - xs[i-1])


def _impedance(record):
    evidence = record['evidence']
    return evidence['frequency_hz'], [complex(r, x) for r, x in
                                     zip(evidence['z_real_ohm'], evidence['z_imag_ohm'], strict=True)]


def filter_response(xs, impedance, capacitance):
    """Sample insertion loss of a series impedance between equal real ports."""
    gains = [20 * math.log10(abs(2 * PORT_OHM / (2 * PORT_OHM + coil + 1/(2j*math.pi*f*capacitance))))
             for f, coil in zip(xs, impedance, strict=True)]
    peak = max(range(len(gains)), key=gains.__getitem__)
    cutoff = gains[peak] - 3
    left = next((i for i in range(peak-1, -1, -1) if gains[i] <= cutoff), None)
    right = next((i for i in range(peak+1, len(gains)) if gains[i] <= cutoff), None)
    if left is None or right is None:
        raise ValueError('The filter sweep must contain both 3 dB crossings. Adjust CTUNE and use matching sweeps.')

    def crossing(i, j):
        return xs[i] + (xs[j] - xs[i]) * (cutoff - gains[i]) / (gains[j] - gains[i])

    return xs[peak], -gains[peak], crossing(right-1, right) - crossing(left, left+1)


def _coil(p, step):
    from .inductor import current_spec
    from .inductor_em import result_status

    cell = next(c for c in p['cells'] if c['id'] == spiral_focus(p, step))
    devices = cell.get('parametric_devices', [])
    if len(devices) != 1:
        raise ValueError('Keep one generated spiral per coil cell.')
    generator = devices[0]
    rec, status = result_status(p, cell['id'], generator['device_id'])
    if rec is None:
        raise ValueError(status + ' Run openEMS with Verified result for the current coil.')
    solver = rec['evidence'].get('solver_run', {})
    if solver.get('backend') != 'openEMS' or not solver.get('convergence', {}).get('mesh_checked'):
        raise ValueError('Run openEMS with Verified result to compare the two meshes.')
    settings = solver.get('settings')
    if not isinstance(settings, dict) or not all(key in settings for key in EM_COMPARISON_SETTINGS):
        raise ValueError('Rerun openEMS to capture the mesh and boundary settings for this coil.')
    xs, z = _impedance(rec)
    if len(xs) < 51 or xs[0] > 1e9 or xs[-1] < 3e9:
        raise ValueError('Use at least 51 points over a shared sweep covering 1–3 GHz.')
    point = _interpolate(TUNE_HZ, xs, z)
    if point.real <= 0 or point.imag <= 0:
        raise ValueError('The coil must have positive resistance and inductive reactance at 2 GHz.')
    return rec, current_spec(cell, generator), point


def _capacitance(p):
    devices = filter_cell(p)['devices']
    parts = {d['name']: d for d in devices}
    expected = {
        'VIN': ('V', 'in', '0'), 'RSOURCE': ('R', 'in', 'series'),
        'CTUNE': ('C', 'series', 'coil'), 'LREF': ('L', 'coil', 'out'), 'RLOAD': ('R', 'out', '0'),
    }
    if len(devices) != len(expected) or parts.keys() != expected.keys():
        raise ValueError('Keep the original five filter components.')
    for name, (kind, pos, neg) in expected.items():
        if (parts[name]['kind'], parts[name]['nets']) != (kind, {'p': pos, 'n': neg}):
            raise ValueError('Keep the original series filter connections.')
    if any(scalar(parts[name]['value']) != PORT_OHM for name in ('RSOURCE', 'RLOAD')):
        raise ValueError('Keep both 2 Ω port resistances fixed for this comparison.')
    cap = scalar(parts['CTUNE']['value'])
    if not 1e-13 <= cap <= 1e-10:
        raise ValueError('Set CTUNE between 0.1 and 100 pF.')
    return cap


def _coil_readings(label, record, point):
    return {f'{label} R at 2 GHz (Ω)': round(point.real, 3),
            f'{label} X at 2 GHz (Ω)': round(point.imag, 3),
            f'{label} L at 2 GHz (nH)': round(point.imag / (2 * math.pi * TUNE_HZ) * 1e9, 3),
            f'{label} Q at 2 GHz': round(point.imag / point.real, 3),
            f'{label} EM run': record['evidence']['solver_run']['run_hash']}


def spiral_check(p, step):
    reference, ref_spec, ref_point = _coil(p, 'reference')
    if step == 'reference':
        return _coil_readings('Reference', reference, ref_point)
    candidate, candidate_spec, candidate_point = _coil(p, 'candidate')
    if any(reference['evidence'].get(k, 'context') != candidate['evidence'].get(k, 'context')
           for k in ('frequency_hz', 'scope')):
        raise ValueError('Use the same frequency points and isolated/context scope for both coils.')
    ref_run, candidate_run = (r['evidence']['solver_run'] for r in (reference, candidate))
    if any(ref_run['settings'][key] != candidate_run['settings'][key] for key in EM_COMPARISON_SETTINGS):
        raise ValueError('Match the reference coil’s mesh, boundary and convergence settings before comparing.')
    if ref_run['driver_sha256'] != candidate_run['driver_sha256']:
        raise ValueError('Characterize both coils with the same openEMS driver revision.')
    dimensions = ('shape', 'turns', 'width', 'spacing', 'inner', 'inner_y')
    if all(ref_spec.get(k) == candidate_spec.get(k) for k in dimensions):
        raise ValueError('Change the candidate winding dimensions and run its new EM simulation.')
    if abs(candidate_point.imag / ref_point.imag - 1) > .25:
        raise ValueError('Keep the candidate 2 GHz inductance within 25% of the reference.')
    if step == 'candidate':
        return _coil_readings('Candidate', candidate, candidate_point)
    cap = _capacitance(p)
    results = {'CTUNE (pF)': round(cap * 1e12, 3)}
    for label, record in (('Reference', reference), ('Candidate', candidate)):
        xs, impedance = _impedance(record)
        peak, loss, width = filter_response(xs, impedance, cap)
        if not 1.5e9 <= peak <= 2.5e9:
            raise ValueError(f'{label} peaks at {peak*1e-9:.3f} GHz. Tune both coils between 1.5 and 2.5 GHz.')
        results.update({f'{label} peak (GHz)': round(peak * 1e-9, 3),
                        f'{label} insertion loss (dB)': round(loss, 3),
                        f'{label} 3 dB bandwidth (MHz)': round(width * 1e-6, 2),
                        f'{label} EM run': record['evidence']['solver_run']['run_hash']})
    return results
