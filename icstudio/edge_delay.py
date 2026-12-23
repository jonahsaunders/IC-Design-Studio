"""Directional propagation delay on captured transient waveforms."""
from .design_ops import parameters, value
from .model import scalar


def thresholds(project, bench, measurement):
    fixture = next(cell for cell in project['cells'] if cell['id'] == bench['bench_cell'])
    scope = parameters(fixture.get('parameters', {}), parameters(project.get('parameters', {})))
    requested = [measurement.get(k,measurement.get('threshold','0.9')) for k in ('trigger_threshold','target_threshold')]
    try:return tuple(scalar(t) for t in requested)
    except ValueError:pass
    rails = {}
    for part in fixture['devices']:
        if part['kind'] == 'V' and part['source']['type'] == 'dc' and part['nets']['n'] == '0':
            try:
                if part.get('native_spice',{}).get('type')=='device':
                    from .native_analysis import dc_parameter
                    voltage=dc_parameter(part)
                else:voltage=value(part['value'],scope)
            except ValueError:continue
            rails[part['name']] = voltage
            rails[part['nets']['p']] = voltage
            rails.setdefault(part['nets']['p'].upper(),voltage)
    def resolve(text):
        try:
            return scalar(text)
        except ValueError:
            return value('{' + str(text).strip().strip('{}') + '}', {**scope, **rails})
    return tuple(resolve(measurement.get(key, measurement.get('threshold', '0.9')))
                 for key in ('trigger_threshold', 'target_threshold'))


def measure(result, spec, levels, start, stop):
    from .testbenches import crossings
    trigger_level, target_level = levels
    traces = {name.casefold(): values for name, values in result['traces'].items()}
    times = result['x']
    rising = spec['kind'] == 'tPHL'
    trigger = crossings(times, traces[spec['input'].casefold()], trigger_level,
                        'rising' if rising else 'falling', start, stop)
    target = crossings(times, traces[spec['node'].casefold()], target_level,
                       'falling' if rising else 'rising', start, stop)
    number = int(str(spec.get('edge_number', 1)))
    if number < 1 or number > len(trigger):
        raise ValueError('The requested trigger edge was not observed in this window.')
    first = trigger[number - 1]
    # Do not borrow a later cycle's output when this input had no response.
    end = trigger[number] if number < len(trigger) else None
    last = next((x for x in target if x >= first and (end is None or x < end)), None)
    if last is None:
        raise ValueError('No target crossing followed this trigger in the selected cycle.')
    return dict(value=last-first, unit='s', trigger_time=first, target_time=last,
                trigger_voltage=trigger_level, target_voltage=target_level)
