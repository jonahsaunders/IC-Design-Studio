"""Diagnostic comparisons only. Never alter the bound handoff or a gate result."""
import math
import re


def compare(previous,current,corners):
    for report in (previous,current):
        if report.get('kind')!='sky26e-uart-review' or report.get('schema')!=1:
            raise ValueError('Choose a saved SKY 26e UART review.')
        if not report.get('checks',{}).get('source'):
            raise ValueError('Source identity is missing.')
    before,after=previous['checks'],current['checks']
    if (previous['profile']!=current['profile'] or before['source']['top']!=after['source']['top']
            or not before.get('hardening') or before['hardening']!=after.get('hardening')):
        raise ValueError('Profile, top cell or process and flow revisions differ.')
    def points(report):
        return report['checks'].get('paths',report.get('diagnostic_paths',{}))
    output=[]
    for corner in sorted(corners):
        base,now=points(previous).get(corner,{}),points(current).get(corner,{})
        def difference(group,key,scale):
            a,b=[row.get(group,{}).get(key) for row in (base,now)]
            if any(type(x) not in (float,int) or not math.isfinite(x) for x in (a,b)):
                return None
            return (b-a)*scale
        changes=[difference(k,'slack_ns',1000) for k in ('setup','hold')]
        changes.append(difference('power','total_w',1e6))
        flags=[label for label,d in zip(('Setup','Hold','Power'),changes)
               if d is not None and (d>0 if label=='Power' else d<0)]
        if None in changes:
            flags.append('Incomplete')
        output.append((corner,*changes,', '.join(flags) or 'No decline'))
    return output


def resolve(stage,labels,placements):
    """Only exact port labels are electrical locations. GDS cell names are master types."""
    ports=[i for i,item in enumerate(labels) if item[0]==stage['pin']]
    if len(ports)==1:
        return ports[0],[]
    return None,[box for name,*box in placements if name==stage['cell']]


ORIENTATIONS = ('N', 'S', 'E', 'W', 'FN', 'FS', 'FE', 'FW')
IDENTITY = ('commit', 'manifest', 'workflow', 'attempt', 'top')
MAP_LIMIT = 200_000


def identity(report):
    """Name the exact reviewed build that a placement map has to match."""
    values = {key: report.get(key) for key in IDENTITY[:-1]}
    values['top'] = report.get('checks', {}).get('source', {}).get('top')
    if any(not isinstance(v, str) or not v for v in values.values()):
        raise ValueError('This review does not identify one build.')
    return values


def _plain(name):
    # Verilog, DEF and OpenSTA escape the same characters differently.
    if name.startswith('\\'):
        name = name[1:].rstrip()
    return re.sub(r'\\(.)', r'\1', name)


def split_pin(pin):
    """Split a cell pin into its instance path and terminal. A top pin has no path."""
    cut = re.search(r'(?<!\\)/(?!.*(?<!\\)/)', pin)
    return (_plain(pin[:cut.start()]), _plain(pin[cut.end():])) if cut else ('', _plain(pin))


def check_map(mapping):
    """Validate a version 1 placement map and index it by plain instance path.

        {'schema': 1, 'kind': 'studio-timing-placements', 'units': 'um',
         'identity': {'commit': ..., 'manifest': ..., 'workflow': ..., 'attempt': ..., 'top': ...},
         'instances': [{'path': 'core/_121_', 'master': 'sky130_fd_sc_hd__dfxtp_2',
                        'orientation': 'FS', 'bounds': [left, bottom, right, top],
                        'terminals': ['CLK', 'D', 'Q']}]}
    """
    if not isinstance(mapping, dict) or mapping.get('schema') != 1 or mapping.get('kind') != 'studio-timing-placements':
        raise ValueError('Choose a version 1 timing placement map.')
    if mapping.get('units') != 'um':
        raise ValueError('The placement map must state micrometre units.')
    known = mapping.get('identity')
    if not isinstance(known, dict) or set(known) != set(IDENTITY) or any(not isinstance(v, str) or not v for v in known.values()):
        raise ValueError('The placement map does not identify one build.')
    rows = mapping.get('instances')
    if not isinstance(rows, list) or not 0 < len(rows) <= MAP_LIMIT:
        raise ValueError('The placement map has no usable instance list.')
    index = {}
    for row in rows:
        try:
            left, bottom, right, top = row['bounds']
            valid = (all(type(v) in (int, float) and math.isfinite(v) for v in row['bounds']) and left < right and bottom < top
                     and row['orientation'] in ORIENTATIONS and isinstance(row['master'], str) and row['master']
                     and isinstance(row['path'], str) and row['path']
                     and isinstance(row['terminals'], list) and all(isinstance(t, str) for t in row['terminals']))
        except (KeyError, TypeError, ValueError):
            valid = False
        if not valid:
            raise ValueError('The placement map has an incomplete or invalid instance.')
        index.setdefault(_plain(row['path']), []).append(row)
    return index


def locate(stage, labels, placements, mapping=None, build=None, tolerance=.002):
    """Locate one timing step without guessing.

    state is 'port' for an exact top label, 'exact' for one proven instance,
    'candidates' for every placement of the same cell type, and 'missing' when
    nothing matches. Only 'exact' sets instance. A placement map counts only when
    it names the same build and agrees with the reported cell, terminal and the
    independently read final layout. This is a diagnostic and never a gate.
    """
    label, boxes = resolve(stage, labels, placements)
    result = dict(state='missing', label=label, instance=None, boxes=boxes, reason='')
    path, terminal = split_pin(stage['pin'])
    if label is not None:
        return {**result, 'state': 'port'}
    if not path:
        return {**result, 'boxes': [], 'reason': f"The layout has no single label {stage['pin']}."}
    result['state'] = 'candidates' if boxes else 'missing'

    def unproven(reason):
        return {**result, 'reason': reason}
    if mapping is None:
        return unproven('This review has no instance placement map. Showing every placement of the same cell type.')
    index = check_map(mapping)
    if build is None or mapping['identity'] != build:
        return unproven('The placement map is from another build and was not used.')
    rows = index.get(path, [])
    if not rows:
        return unproven(f'The placement map has no instance {path}.')
    if len(rows) > 1:
        return unproven(f'The placement map lists {path} {len(rows)} times.')
    row = rows[0]
    if row['master'] != stage['cell']:
        return unproven(f"The placement map lists {path} as {row['master']}, but timing reports {stage['cell']}.")
    if terminal not in row['terminals']:
        return unproven(f'The placement map has no terminal {terminal} on {path}.')
    seen = [box for box in boxes if all(abs(a - b) <= tolerance for a, b in zip(box, row['bounds']))]
    if len(seen) != 1:
        return unproven(f'The final layout does not confirm one {row["master"]} at the mapped position of {path}.')
    return {**result, 'state': 'exact', 'boxes': seen,
            'instance': dict(path=path, terminal=terminal, master=row['master'], orientation=row['orientation'], bounds=list(row['bounds']))}
