"""Repair previews for width and spacing findings reported by a process deck.

A deck marker covers part of a shape, not the measured edges. Measure the same
rule again on the saved polygons and accept a finding only when one edge pair
explains it. The preview runs on an isolated copy. The process deck has to run
again before the repair counts as verified.
"""
from .ai_rule_repairs import rule_repair, supporting_edge
from .design_ops import flatten_layout
from .layout import drc, kdb, polygon
from .layout_graph import ContactSession
from .model import design_digest
from .verification_navigation import deck_rules

RECHECK = 'Run physical verification again to confirm this repair with the process deck.'


def with_deck_rules(project, only=None):
    """Copy the project with the reviewed deck limits on its layers."""
    limits = {}
    for kind, layer, minimum in deck_rules(project['pdk']).values():
        limits.setdefault(layer, {})['width' if kind == 'WIDTH' else 'space'] = minimum
    layers = []
    for layer in project['pdk']['layers']:
        rules = limits.get(layer['name'], {})
        if only is None:
            values = {k: max(layer[k], rules.get(k, 0)) for k in ('width', 'space')}
        else:
            values = {k: rules.get(k, 0) if (layer['name'], k) == only else 0 for k in ('width', 'space')}
        layers.append({**layer, **values})
    return {**project, 'pdk': {**project['pdk'], 'layers': layers}}


def is_deck_finding(issue):
    return bool(issue and issue.get('code') == 'MAGIC.DRC' and issue.get('rule_kind'))


def measure(project, issue):
    """Return the Studio finding for one deck marker, or raise with the reason."""
    if not is_deck_finding(issue):
        raise ValueError('Studio has no reviewed repair for this rule. Edit the layout and run verification again.')
    if issue.get('source_design_hash') != design_digest(project):
        raise ValueError('This finding is from another revision. Run verification on the current design.')
    if not issue.get('bbox'):
        raise ValueError('This finding has no location in the current project.')
    cid = issue['cell_id']
    field = 'width' if issue['rule_kind'] == 'WIDTH' else 'space'
    trial = with_deck_rules(project, (issue['layer'], field))
    db = kdb()
    # Magic marks the area beside one edge, so the marker touches that edge.
    region = db.Region(db.Box(*issue['bbox']))
    found = [i for i in drc(trial, cid) if i['code'] == issue['rule_kind'] and i['layer'] == issue['layer'] and
             any(not db.Edges(db.Edge(db.Point(*a), db.Point(*b))).interacting(region).is_empty() for a, b in i['edges'])]
    if not found:
        raise ValueError('The saved polygons do not reproduce this finding. Inspect the marker in the layout editor.')
    if len(found) > 1:
        raise ValueError(f'{len(found)} edge pairs touch this marker. Choose a finding that marks one of them.')
    marker = found[0]
    shapes = [s for s in flatten_layout(project, cid) if s['layer'] == marker['layer']]
    owners = {}
    for a, b in marker['edges']:
        edge = db.Edge(db.Point(*a), db.Point(*b))
        # A merged edge can span overlapping shapes, none of which supports all of it.
        for s in ([s for s in shapes if supporting_edge(s, edge)] or
                  [s for s in shapes if not db.Edges(edge).interacting(db.Region(polygon(s))).is_empty()]):
            owners[s['id']] = None
    owners = list(owners)
    return {**marker, 'object': owners[0] if len(owners) == 1 else '', 'objects': owners,
            'rule': issue['rule'], 'source': issue.get('source', ''), 'source_design_hash': issue['source_design_hash'],
            'deck': 'Magic ' + issue['rule'], 'rule_source': 'Process deck limit, measured again by Studio',
            'reported': {k: issue[k] for k in ('code', 'message', 'rule_text', 'bbox', 'cell_id', 'layer', 'rule',
                                               'rule_kind', 'minimum_nm', 'source', 'source_design_hash') if k in issue}}


def preview(project, cid, issue, locked=()):
    """Propose one checked shape edit. The project is never changed here."""
    reported = issue.get('reported', issue)
    marker = measure(project, reported)
    if marker['cell_id'] != cid:
        raise ValueError('Open the cell that holds this finding.')
    # Every reviewed deck limit applies, so an edit cannot trade one for another.
    trial = with_deck_rules(project)
    native = {k: marker[k] for k in ('code', 'layer', 'bbox', 'message', 'measured_nm', 'minimum_nm', 'edges', 'cell_id')}
    repair = rule_repair(trial, cid, native, locked)
    return {**repair, 'origin': design_digest(project), 'recheck': RECHECK}


# --- Open nets -------------------------------------------------------------

def is_open_finding(issue):
    return bool(issue and issue.get('net') and issue.get('code') in ('LVS.OPEN', 'NETGEN.NET', 'NETGEN.PIN'))


def _groups(project, cid, net, contacts):
    """Return the shapes of each separate conductor group that has a terminal of net."""
    from .physical import connectivity
    check = connectivity(project, cid, contacts.at(project, cid))
    return [g['shapes'] for g in check['net_regions'] if g['net'] == net]


def _edges(shape):
    """Yield (axis, position, low, high, outward sign) for each straight side."""
    for e in polygon(shape).each_edge():
        (x, y), (r, t) = (e.p1.x, e.p1.y), (e.p2.x, e.p2.y)
        # KLayout hulls run clockwise, so the inside is to the right of an edge.
        if x == r and y != t:
            yield 0, x, min(y, t), max(y, t), -1 if t > y else 1
        elif y == t and x != r:
            yield 1, y, min(x, r), max(x, r), 1 if r > x else -1


def _facing(first, second):
    """Closest facing sides of two shapes as (gap, axis, sides, overlap), or None.

    Actual sides matter: the bounding box of a bent route is mostly empty.
    """
    best = None
    others = list(_edges(second))
    for axis, at, lo, hi, sign in _edges(first):
        for axis2, to, lo2, hi2, sign2 in others:
            gap = (to - at) * sign
            low, high = max(lo, lo2), min(hi, hi2)
            if axis == axis2 and sign2 == -sign and gap > 0 and high > low:
                row = (gap, axis, (at, to), (low, high))
                if best is None or (gap, low - high) < (best[0], best[3][0] - best[3][1]):
                    best = row
    return best


def _routing_layers(tech):
    reviewed = {layer for _, layer, _ in deck_rules(tech).values()}
    if reviewed:
        # A poly route can form a transistor. Reconnect only interconnect layers.
        poly = {layer['name'] for layer in tech['layers'] if (layer['gds'], layer['datatype']) == (66, 20)}
        return reviewed - poly
    return {layer['name'] for layer in tech['layers'] if layer['name'].casefold().startswith('metal')}


def measure_open(project, cid, issue, contacts=None, trial=None):
    """Describe an open as Studio sees it, or raise if the drawing has no such open.

    trial is the same drawing with other width and space limits, which do not affect contact.
    """
    if issue.get('source_design_hash', design_digest(project)) != design_digest(project):
        raise ValueError('This finding is from another revision. Run verification on the current design.')
    if issue.get('cell_id', cid) != cid:
        raise ValueError('Open the cell that holds this finding.')
    net = issue['net']
    groups = _groups(trial or project, cid, net, contacts or ContactSession())
    if len(groups) < 2:
        raise ValueError(f'Studio finds no gap between the assigned terminals of {net}. Inspect the saved netlist comparison.')
    pieces = _gaps(project, groups)
    if pieces:
        (_, axis, (at, to), (low, high)) = pieces[0][2]
        near, far = sorted((at, to))
        box = [near, low, far, high] if axis == 0 else [low, near, high, far]
    else:
        boxes = [polygon(s).bbox() for g in groups for s in g]
        box = [min(b.left for b in boxes), min(b.bottom for b in boxes), max(b.right for b in boxes), max(b.top for b in boxes)]
    return {'severity': 'error', 'code': 'OPEN', 'cell_id': cid, 'object': '', 'net': net, 'bbox': box,
            'objects': [], 'disconnected_groups': len(groups),
            'message': f'Net {net} has {len(groups)} disconnected conductor groups.',
            'source': issue.get('source', 'Studio terminal connectivity'), 'source_design_hash': design_digest(project),
            'reported': {k: issue[k] for k in ('code', 'message', 'net', 'cell_id', 'source', 'source_design_hash') if k in issue}}


def _gaps(project, groups, limit=24):
    """Facing same-layer shapes of different groups, nearest first."""
    allowed = _routing_layers(project['pdk'])
    # Local interconnect is far more resistive than metal, so it is the last choice.
    resistive = {layer['name'] for layer in project['pdk']['layers'] if (layer['gds'], layer['datatype']) == (67, 20)}
    usable = [[s for s in group if s['layer'] in allowed] for group in groups]
    pairs = []
    for i, first in enumerate(usable):
        for second in usable[i + 1:]:
            for s in first:
                for t in second:
                    facing = _facing(s, t) if s['layer'] == t['layer'] else None
                    if facing:
                        pairs.append((s['layer'] in resistive, facing[0], s, t, facing))
    pairs.sort(key=lambda r: r[:2])
    return [(s, t, facing) for _, _, s, t, facing in pairs[:limit]]


def _depth(shape, axis, at, along):
    """How far the shape continues inward from a side, at one position along it."""
    db = kdb()
    box = polygon(shape).bbox()
    line = (db.Edge(box.left, along, box.right, along) if axis == 0 else db.Edge(along, box.bottom, along, box.top))
    for part in db.Edges(line).inside_part(db.Region(polygon(shape))).each():
        ends = sorted((part.p1.x, part.p2.x) if axis == 0 else (part.p1.y, part.p2.y))
        if at in ends:
            return ends[1] - ends[0]
    return 0


def _unlanded_port(project, cid, net):
    """Name a port of this net whose label point is on no conductor."""
    cell = next(c for c in project['cells'] if c['id'] == cid)
    db = kdb()
    for port in cell.get('layout_ports', []):
        if port['name'] == net and not any(
                s['layer'] == port['layer'] and polygon(s).inside(db.Point(*port['point'])) for s in flatten_layout(project, cid)):
            return port
    return None


def _joins_only(before, after, cid, first, second, contacts):
    """Require one join between the two groups and no other connection change."""
    from .layout_topology import partition, shape_key
    a, b = partition(before, cid, contacts), partition(after, cid, contacts)
    ends = {a[shape_key(first)], a[shape_key(second)]}
    old = set(a.values())
    new = {frozenset(group & set(a)) for group in set(b.values())}
    new.discard(frozenset())
    return len(ends) == 2 and new == (old - ends) | {frozenset().union(*ends)}


def preview_open(project, cid, issue, locked=()):
    """Propose one checked route that joins two groups of an open net."""
    from .ai_rule_repairs import finding_key
    from .live_geometry import full
    from .physical import route
    from .route_constraints import enforce
    contacts, trial = ContactSession(), with_deck_rules(project)
    marker = measure_open(project, cid, issue.get('reported', issue), contacts, trial)
    if any(i['cell'] == cid for c in project['cells'] for i in c.get('layout_instances', [])):
        raise ValueError('This cell has parent instances. A local review cannot check every placement.')
    net = marker['net']
    groups = _groups(trial, cid, net, contacts)
    limits = {layer['name']: layer for layer in trial['pdk']['layers']}
    step = 2 * project['pdk']['grid']
    known = {(finding_key(i), i.get('object')) for i in full(trial, cid, contacts)['issues']}
    reason = 'The two groups share no routing layer. Add a via or a route in the layout editor.'
    db = kdb()
    grid = project['pdk']['grid']
    for s, t, (gap, axis, sides, (low, high)) in _gaps(trial, groups):
        layer = s['layer']
        if layer in locked:
            reason = 'Unlock the affected layer before reviewing a change.'
            continue
        # Match the facing sides and any narrower route, never below the minimum.
        narrow = min([high - low] + [x['width'] for x in (s, t) if x['kind'] == 'path'])
        width = -(-max(limits[layer]['width'], narrow) // step) * step
        middle = (low + high) // 2 // grid * grid
        ends = []
        for shape, at, other in ((s, sides[0], sides[1]), (t, sides[1], sides[0])):
            inset = min(width // 2, _depth(shape, axis, at, middle)) // grid * grid
            position = at - inset if other > at else at + inset
            ends.append([position, middle] if axis == 0 else [middle, position])
        start, end = ends
        if start == end or not (polygon(s).inside(db.Point(*start)) and polygon(t).inside(db.Point(*end))):
            reason = 'The nearest shapes need a manual route.'
            continue
        try:
            added = route(trial, cid, layer, start, end, width, net)
        except ValueError as exc:
            reason = str(exc)
            continue
        after = {**trial, 'cells': [{**c, 'shapes': [*c['shapes'], added]} if c['id'] == cid else c for c in trial['cells']]}
        try:
            enforce(trial, after, cid)
            if not _joins_only(trial, after, cid, s, t, contacts):
                raise ValueError('A direct route would also touch another conductor.')
            findings = full(after, cid, contacts)['issues']
        except ValueError as exc:
            reason = str(exc)
            continue
        if any((finding_key(i), i.get('object')) not in known and not (i['code'] == 'LVS.OPEN' and i.get('net') == net) for i in findings):
            reason = 'A direct route would introduce another layout finding.'
            continue
        remaining = len(groups) - 1
        port = _unlanded_port(after, cid, net)
        note = f'The {net} port label is on no conductor, so LVS will still report that port. Move the label. ' if port else ''
        length = sum(abs(p[0] - q[0]) + abs(p[1] - q[1]) for p, q in zip(added['points'], added['points'][1:]))
        return dict(original=None, proposed=added, reference=t['id'], before_groups=len(groups), after_groups=remaining,
                    description=f'Add a {width} nm wide route of {length / 1000:g} µm on {layer}.',
                    before_count=len(known), after_count=len(findings), origin=design_digest(project), recheck=note + RECHECK)
    raise ValueError('No checked repair is available. ' + reason)
