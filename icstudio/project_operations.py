"""Headless project edits and layout verification inputs used by the desktop."""
from .model import clone, digest, validate


def review_technology(project, technology, mapping, defaults, corners):
    from .pdk_switch import switch_preview, same_family
    candidate, changes, effects = switch_preview(project, technology, mapping, defaults, corners)
    effects = list(effects)
    if not same_family(project['pdk'], technology):
        effects.append('Check target voltage ratings, bias points and device dimensions. '
                       'Rerun the saved testbenches with the target models.')
    return candidate, changes, effects


def install_technology(project, reviewed):
    """Called inside the same undo transaction as a normal project edit."""
    source_hash, candidate, copy_required = reviewed
    if copy_required:
        raise ValueError('Save this technology change as a separate project.')
    if digest(project) != source_hash or project['id'] != candidate['id']:
        raise ValueError('Project changed since the technology review.')
    replacement = clone(candidate)
    validate(replacement)
    project.clear()
    project.update(replacement)


def with_extraction(plan):
    if not plan.get('entries') or not all(e['settings']['type'] == 'testbench' for e in plan['entries']):
        raise ValueError('Select a plan containing only saved analog testbenches.')
    variant = clone(plan)
    variant['compare_layout'] = True
    return variant


def layout_extent(cell):
    """Return the flat drawing extent in square micrometres, or None for hierarchy."""
    if cell.get('layout_instances'):
        return None
    points = [pt for shape in cell.get('shapes', []) for pt in shape.get('points', [])]
    if not points:
        return None
    xs, ys = zip(*points)
    return (max(xs)-min(xs)) * (max(ys)-min(ys)) * 1e-6
