"""Local evidence handles and read-only connectivity for an assistant investigation."""
import ast
from dataclasses import dataclass
from html import escape
import math
import re

from . import ai_investigation as investigation
from .analog_debug import contexts
from .model import digest
from .native_vectors import devices


@dataclass
class Citation:
    label: str
    row: dict
    definition: dict
    value: object = None


def reading(actual, unit):
    value = actual.get('value')
    number = f'{value:.6g} {unit}'.strip() if isinstance(value, (int, float)) else 'No measured value'
    return ' · '.join(filter(None, (number, actual.get('status'), actual.get('error'))))


def citations(row, selected, probe, related):
    result = {}

    def add(kind, identity, label, definition, value=None):
        key = digest([row['id'], kind, identity])[:20]
        result[key] = Citation(label, row, definition, value)

    checks = investigation.checks(row)
    if selected:
        checks = [selected] + [c for c in checks if c['identity'] != selected['identity']]
    for check in checks[:24]:
        definition, actual = check['definition'], check['actual']
        label = definition['name'] + ' · ' + reading(actual, definition.get('unit', ''))
        limits = [f'{k} {definition[k]} {definition.get("unit","")}'.rstrip() for k in ('min','max')
                  if definition.get(k) not in (None,'')]
        if limits:
            label += ' (' + ', '.join(limits) + ')'
        add('check', check['identity'], label, definition, actual.get('value'))
    probes = ([probe] if probe else []) + [p for c in checks[:24] for p in investigation.references(c['definition'])]
    saved = row.get('result') or {}
    for kind, name in dict.fromkeys(probes):
        traces = saved.get('traces' if kind == 'voltage' else 'currents', {})
        if any(n.casefold() == name.casefold() for n in traces):
            symbol, field = ('V', 'node') if kind == 'voltage' else ('I', 'source')
            add(kind, name, f'{symbol}({name})', {'name':name, field:name})
    for device in related[:12]:
        name = device['name']
        add('device', name, name, {'name':name, 'device':name})
    return result


def mark_sample(plot, citation):
    """Only mark a sample that reproduces the saved scalar check on this plot."""
    expr = citation.definition.get('expression', '')
    if not expr or not plot.result or len(plot.names) != 1 or not isinstance(citation.value, (float, int)):
        return
    try:
        call = ast.parse(expr, mode='eval').body
    except (ValueError, SyntaxError):
        return
    if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name) or len(call.args) != 1:
        return
    if plot.result.get('expression') != ast.unparse(call.args[0]):
        return
    name = plot.names[0]
    values = plot.result['traces'][name]
    axis = plot.result.get('x', [])
    if not values or len(values) != len(axis):
        return
    if call.func.id == 'max':
        index = values.index(max(values))
    elif call.func.id == 'min':
        index = values.index(min(values))
    elif call.func.id == 'final':
        index = len(values) - 1
    else:
        return
    if math.isclose(values[index], citation.value, rel_tol=1e-9, abs_tol=1e-15):
        plot.a = axis[index]
        plot.add_marker('X', axis[index], values[index], name)


TOKENS = re.compile(r'\[\[(review-cell|e:[0-9a-f]{20}|(?:procedure|net|instance):(?:[^\[\]\r\n]|\[[^\[\]\r\n]{1,32}\]){1,240})\]\]')


def answer_html(text, catalog, links):
    parts = []
    end = 0
    for match in TOKENS.finditer(text):
        parts.append(escape(text[end:match.start()]))
        token = match[1]
        if token.startswith('e:'):
            item = catalog.get(token[2:])
            label = item.label if item else 'Unavailable evidence'
        elif token=='review-cell' or token.startswith('procedure:'):
            item = token
            label = 'Review this cell' if token=='review-cell' else 'Preview '+token.split(':',1)[1]
        else:
            item = token
            label = 'Follow ' + token.replace(':', ' ', 1)
        if item:
            key = digest(token)[:20]
            links[key] = item
            parts.append(f'<a href="studio:{key}">{escape(label)}</a>')
        else:
            parts.append(escape(label))
        end = match.end()
    parts.append(escape(text[end:]))
    return ''.join(parts).replace('\n', '<br>')


def follow(project, root, kind, name):
    """Resolve an exact flattened net or hierarchical subcircuit instance in a snapshot."""
    hierarchy = contexts(project, root)
    cells = {c['id']: c for c in project['cells']}
    folded = name.casefold()
    if kind == 'instance':
        targets = [c for c in hierarchy if c['path'] and c['path'][:-1].casefold() == folded]
        if len(targets) != 1:
            raise ValueError('Choose the complete instance path in this revision.')
        ctx = targets[0]
        cell = cells[ctx['cell_id']]
        components = devices(cell, project)
        rows = [dict(instance=ctx['path'] + d['name'], kind=d['kind'], cell_id=cell['id'],
                     object=d.get('array_source_id',d['id']),
                     pins={p:ctx['nets'][n] for p,n in d['nets'].items()}) for d in components[:32]]
        return dict(instance=ctx['path'][:-1], cell=cell['name'], components=rows, omitted=len(components)-len(rows))
    if kind != 'net':
        raise ValueError('Choose a net or instance.')
    matches = {n for c in hierarchy for n in c['nets'].values() if n.casefold() == folded}
    if len(matches) != 1:
        raise ValueError('Choose the complete net name in this revision.')
    net = matches.pop()
    rows, count = [], 0
    for ctx in hierarchy:
        if net not in ctx['nets'].values():
            continue
        cell = cells[ctx['cell_id']]
        for part in devices(cell, project):
            pins = [pin for pin,n in part['nets'].items() if ctx['nets'][n] == net]
            if pins:
                count += 1
                if len(rows) < 32:
                    rows.append(dict(instance=ctx['path']+part['name'], cell=cell['name'], cell_id=cell['id'],
                                     object=part.get('array_source_id',part['id']), kind=part['kind'], pins=pins))
    return dict(net=net, connected=rows, omitted=count-len(rows))


def comparison(target, original, proposed, rows):
    runs = []
    baseline = {}
    for row in rows:
        checks = investigation.checks(row)
        measurements = []
        for check in checks[:32]:
            actual, definition = check['actual'], check['definition']
            item = dict(name=definition['name'], unit=definition.get('unit',''),
                        **{k:v for k,v in actual.items() if k in ('value','status','error')})
            key = check['identity']
            value = actual.get('value')
            if isinstance(value,(int,float)):
                if not runs:
                    baseline[key] = value
                elif key in baseline:
                    item['delta'] = value - baseline[key]
            measurements.append(item)
        runs.append(dict(id=row['id'], run=row['name'], revision=row['job']['project']['revision'],
                         state=row['state'], conditions=investigation.conditions(row['job']),
                         measurements=measurements, omitted=max(0,len(checks)-32)))
    return dict(parameter=target, original=original, proposed=proposed, baseline=runs[0], variant=runs[1])
