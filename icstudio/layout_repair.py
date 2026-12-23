"""Repair previews for width and spacing findings reported by a process deck.

A deck marker covers part of a shape, not the measured edges. Measure the same
rule again on the saved polygons and accept a finding only when one edge pair
explains it. The preview runs on an isolated copy. The process deck has to run
again before the repair counts as verified.
"""
from .ai_rule_repairs import rule_repair, supporting_edge
from .design_ops import flatten_layout
from .layout import drc, kdb, polygon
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
