"""Read actual OpenSTA path detail. Never infer a path from an aggregate."""
import math
import re


def parse(text, mode):
    paths = []
    for section in re.split(r'(?m)^\s*Startpoint:\s*', text)[1:]:
        def field(label):
            match = re.search(r'(?m)^' + label + r':\s*(\S+)', section)
            if not match:
                raise ValueError('Missing path ' + label)
            return match[1]
        if field('Path Type') != mode:
            raise ValueError('Unexpected path type in ' + mode + ' report')
        slack = re.search(r'(?m)^\s*([+\-.\deE]+)\s+slack\s+\((MET|VIOLATED)\)', section)
        if not slack or not math.isfinite(float(slack[1])):
            raise ValueError('Missing path slack')
        steps = []
        for row in section.splitlines():
            net = re.fullmatch(r'\s*(\S+)\s+\(net\)\s*', row)
            if net and steps:
                steps[-1]['net'] = net[1]
            match = re.search(r'([+-]?[\d.eE+-]+)\s+([+-]?[\d.eE+-]+)\s+[\^v]\s+(\S+)\s+\(([^)]+)\)', row)
            if match:
                delay, arrival = float(match[1]), float(match[2])
                if not all(map(math.isfinite, (delay, arrival))):
                    raise ValueError('Nonfinite path delay')
                steps.append(dict(pin=match[3], cell=match[4], delay_ns=delay, arrival_ns=arrival))
        paths.append(dict(start=section.split()[0], end=field('Endpoint'), group=field('Path Group'),
                          slack_ns=float(slack[1]), violated=slack[2]=='VIOLATED', steps=steps))
    if not paths:
        raise ValueError('No timed paths in ' + mode + ' report')
    return min(paths, key=lambda path: path['slack_ns'])


def power(text):
    # OpenSTA report_power columns are internal, switching, leakage and total in watts.
    for line in text.splitlines():
        fields = line.split()
        if len(fields) >= 5 and fields[0] == 'Total':
            values = [float(v) for v in fields[1:5]]
            if all(math.isfinite(v) and v >= 0 for v in values):
                if not math.isclose(sum(values[:3]), values[3], rel_tol=1e-5, abs_tol=1e-15):
                    raise ValueError('OpenSTA power components disagree with total')
                return dict(zip(('internal_w','switching_w','leakage_w','total_w'), values))
    raise ValueError('Missing finite OpenSTA power totals')


def read_paths(read, corners, timing, observed=None):
    output = {} if observed is None else observed
    errors = []
    for corner in sorted(corners):
        def report(name):
            path = read('timing_paths/' + corner + '/' + name + '.rpt')
            if path.stat().st_size > 32_000_000:
                raise ValueError('Unexpectedly large path report')
            return path.read_text(encoding='utf-8')
        try:
            row = output[corner] = dict(power=power(report('power')))
            for mode, kind in [('max','setup'), ('min','hold')]:
                path = parse(report(mode), mode)
                if not path['steps']:
                    raise ValueError('Missing ' + kind + ' cell path')
                row[kind] = path
                expected = timing['timing__' + kind + '__ws__corner:' + corner]
                if path['violated'] or path['slack_ns'] < 0 or abs(path['slack_ns'] - expected) > 0.00001:
                    errors.append(f"{corner} {kind} path slack {path['slack_ns']:g} ns ({path['start']} to {path['end']}) violates or disagrees with final metrics")
        except (OSError, KeyError, ValueError) as exc:
            errors.append(corner + ' · ' + str(exc))
    if errors:
        raise ValueError('. '.join(errors))
    return output
