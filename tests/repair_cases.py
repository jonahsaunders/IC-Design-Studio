"""Fresh inverter copies with one known layout fault each.

The marker rows are what the pinned Magic 8.3.684 and SKY130A deck reported for
these exact shapes on 2026-12-23. Coordinates in the rows are Magic grid units.
Keep the expected locations here, out of application code.
"""
from pathlib import Path

from icstudio.layout import rect
from icstudio.model import clone, design_digest
from icstudio.physical import erase
from icstudio.sky130_layout import generate_inverter, layers, reference_project

SCALE = '0.005'
MARKERS = {
    'clean': [],
    'spacing': ['Metal1 spacing < 28 (met1.2)\t-328,120,-300,134', 'Metal1 spacing < 28 (met1.2)\t-328,120,-72,134',
                'Metal1 spacing < 28 (met1.2)\t-100,120,-72,134', 'Metal1 spacing < 28 (met1.2)\t-300,148,-100,162'],
    'width': ['Metal1 width < 28 (met1.1)\t600,220,800,228'],
    'three': ['Metal1 spacing < 28 (met1.2)\t696,200,708,280', 'Metal1 spacing < 28 (met1.2)\t668,200,680,280',
              'Metal1 spacing < 28 (met1.2)\t792,200,804,280', 'Metal1 spacing < 28 (met1.2)\t764,200,776,280'],
}


def cell_of(project, cid):
    return next(c for c in project['cells'] if c['id'] == cid)


def cases(technology):
    """Return the unchanged inverter and one copy per fault, with expected results."""
    clean, cid = reference_project(technology)
    generate_inverter(clean, cid)
    names = layers(clean['pdk'])

    def metal(x, y, w, h):
        return rect(names['m1'], x, y, w, h)
    added = {
        'clean': [],
        # 70 nm above the VGND route, which overlaps its own terminal pads.
        'spacing': [metal(-1500, 740, 1000, 300)],
        'width': [metal(3000, 1000, 1000, 100)],
        'three': [metal(3000, 1000, 400, 400), metal(3480, 1000, 400, 400), metal(3960, 1000, 400, 400)],
    }
    result = {'digest': design_digest(clean), 'cid': cid, 'layer': names['m1']}
    for name, shapes in added.items():
        project = clone(clean)
        cell_of(project, cid)['shapes'].extend(shapes)
        result[name] = {'project': project, 'added': [s['id'] for s in shapes]}
    opened = clone(clean)
    cell = cell_of(opened, cid)
    cell['shapes'] = [s for s in cell['shapes'] if not (s.get('generated_route') and s.get('net') == 'Y')]
    result['open'] = {'project': opened, 'net': 'Y', 'removed': 1}
    # A 600 nm cut across the vertical part of the metal 1 output route.
    cut = clone(clean)
    erase(cell_of(cut, cid), names['m1'], [1400, 3000, 1900, 3600])
    result['cut'] = {'project': cut, 'net': 'Y', 'gap': [1480, 3000, 1820, 3600]}
    return result


def write_report(folder, name, rows, *, scale=SCALE, count=None):
    """Write the single-cell report files that the desktop worker retains."""
    drc = Path(folder) / 'drc'
    drc.mkdir(parents=True, exist_ok=True)
    (drc / 'navigation.tsv').write_text(''.join(f'{name}\t{row}\t{scale}\n' for row in rows), encoding='utf-8')
    (drc / 'console.log').write_text(f'STUDIO_DRC_COUNT {len(rows) if count is None else count}\n', encoding='utf-8')
    return Path(folder)
