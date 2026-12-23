"""Build a version 1 timing placement map from the routed DEF of a reviewed run.

The DEF names every instance, its cell and its position. It is trusted only when it
belongs to the reviewed run and the final stream confirms each mapped position.
"""
import hashlib
import json
import re
from pathlib import Path

from .studio_timing import IDENTITY, MAP_LIMIT, _plain, check_map, identity
from .tapeout_review import SUB, require, sha

READER = 'studio-def-1'
DEF_LIMIT = 128 * 1024 * 1024
BOUNDARY = (236, 0)  # SKY130 standard-cell outline, the LEF SIZE rectangle.
# DEF orientation as (quarter turns, mirrored about the x axis first).
TURNS = {'N': (0, False), 'W': (1, False), 'S': (2, False), 'E': (3, False),
         'FS': (0, True), 'FW': (1, True), 'FN': (2, True), 'FE': (3, True)}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def read_def(path):
    """Read the design, units, placed components and signal connections of a DEF."""
    path = Path(path)
    require(path.is_file(), 'Missing routed DEF ' + path.name)
    require(path.stat().st_size <= DEF_LIMIT, 'The routed DEF exceeds 128 MiB.')
    text = re.sub(r'(?m)^\s*#.*$', '', path.read_text(encoding='utf-8'))

    def one(pattern, title):
        found = re.findall(r'(?m)^\s*' + pattern, text)
        require(len(found) == 1, f'The routed DEF does not state one {title}.')
        return found[0]
    design = one(r'DESIGN\s+(\S+)\s*;', 'design')
    units = int(one(r'UNITS\s+DISTANCE\s+MICRONS\s+(\d+)\s*;', 'distance unit'))
    require(units > 0, 'The routed DEF has an invalid distance unit.')
    require(one(r'DIVIDERCHAR\s+"(.)"\s*;', 'hierarchy divider') == '/', 'The routed DEF uses an unsupported hierarchy divider.')

    def section(name):
        count = int(one(name + r'\s+(\d+)\s*;', name.lower() + ' section'))
        body = re.search(r'(?ms)^\s*' + name + r'\s+\d+\s*;(.*?)^\s*END\s+' + name + r'\b', text)
        require(body, f'The {name} section is incomplete.')
        rows = [r.strip() for r in body[1].split(';') if r.strip()]
        require(len(rows) == count, f'The {name} section states {count} records but holds {len(rows)}.')
        return rows
    components = {}
    rows = section('COMPONENTS')
    require(rows, 'The routed DEF has no components.')
    for row in rows:
        head = re.match(r'-\s+(\S+)\s+(\S+)', row)
        place = re.findall(r'\+\s+(?:PLACED|FIXED|COVER)\s*\(\s*(-?\d+)\s+(-?\d+)\s*\)\s+(\S+)', row)
        require(head and len(place) == 1 and place[0][2] in TURNS, 'A DEF component has no single supported placement: ' + row[:80])
        name = _plain(head[1])
        require(name not in components, 'The routed DEF lists an instance twice: ' + name)
        components[name] = dict(master=head[2], at=(int(place[0][0]), int(place[0][1])), orientation=place[0][2], terminals=set())
    for row in section('NETS'):
        head = re.match(r'-\s+\S+((?:\s*\([^)]*\))*)', row)
        require(head, 'A DEF net is incomplete: ' + row[:80])
        for name, pin in re.findall(r'\(\s*(\S+)\s+(\S+)', head[1]):
            if name == 'PIN':
                continue
            require(_plain(name) in components, 'A DEF net connects an unknown instance ' + name)
            components[_plain(name)]['terminals'].add(_plain(pin))
    return dict(design=design, units=units, components=components)


def read_netlist(path, top):
    """Return {instance: (master, named terminals)} for one flat mapped netlist."""
    text = Path(path).read_text(encoding='utf-8')
    text = re.sub(r'//[^\n]*|/\*.*?\*/|\(\*.*?\*\)', ' ', text, flags=re.S)
    bodies = re.findall(r'\bmodule\s+(\\\S+\s|[\w$]+)(.*?)\bendmodule\b', text, re.S)
    require(len(bodies) == 1 and _plain(bodies[0][0]) == top, 'Expected one flat mapped module ' + top)
    out = {}
    for statement in bodies[0][1].split(';'):
        match = re.fullmatch(r'\s*([A-Za-z_]\w*)\s+(\\\S+\s|[A-Za-z_][\w$]*)\s*\((.*)\)\s*', statement, re.S)
        if not match or not re.match(r'\s*\.', match[3]):
            continue
        name = _plain(match[2])
        require(name not in out, 'The mapped netlist lists an instance twice: ' + name)
        out[name] = (match[1], set(re.findall(r'(?:^|,)\s*\.\s*([\w$]+)\s*\(', match[3])))
    require(out, 'The mapped netlist has no cell instances.')
    return out


def key(trans):
    return trans.angle, trans.is_mirror(), trans.disp.x, trans.disp.y


def read_stream(path, top, masters):
    """Read cell outlines and placed copies of the wanted masters straight from the GDS.

    Copies are indexed as {master: {(turns, mirrored, x, y): [box, ...]}} in database units.
    """
    import klayout.db as db
    layout = db.Layout()
    layout.read(str(path))
    roots = list(layout.top_cells())
    require(len(roots) == 1 and roots[0].name == top, 'Unexpected GDS root cell.')
    layer = layout.find_layer(*BOUNDARY)
    outlines, placed = {}, {}
    for inst in roots[0].each_inst():
        name = inst.cell.name
        if name not in masters:
            continue
        if name not in outlines:
            boxes = [s.bbox() for s in inst.cell.shapes(layer).each() if s.is_box() or s.is_polygon()] if layer is not None else []
            require(len(boxes) == 1, f'The final layout has no single cell outline for {name}.')
            outlines[name] = boxes[0]
        for i in range(max(1, inst.na)):
            for j in range(max(1, inst.nb)):
                move = inst.a * i + inst.b * j if inst.is_regular_array() else db.Vector()
                trans = db.Trans(move) * inst.trans
                placed.setdefault(name, {}).setdefault(key(trans), []).append(inst.cell.bbox().transformed(trans))
    return layout.dbu, outlines, placed


def bind(report, evidence, routed, top):
    """Prove which reviewed files the DEF belongs to. Return them with their checksums."""
    root, routed = Path(evidence).resolve(), Path(routed).resolve()
    receipt = json.loads((root / 'receipt.json').read_bytes())
    build = identity(report)
    known = dict(commit=receipt['commit'], manifest=receipt['manifest'], attempt=receipt['attempt'], top=top,
                 workflow=f"https://github.com/{receipt['repository']}/actions/runs/{receipt['run']}")
    require({k: known[k] for k in IDENTITY} == build, 'This evidence belongs to another review.')
    files = {}
    for key, name in (('stream', f'{top}.gds'), ('netlist', f'{top}.v'), ('commit', 'commit_id.json')):
        path = root / (SUB + name)
        require(path.is_file() and receipt['files'].get(SUB + name) == sha(path), 'Evidence checksum changed for ' + name)
        files[key] = path, receipt['files'][SUB + name]
    if routed.is_relative_to(root):
        name = routed.relative_to(root).as_posix()
        require(receipt['files'].get(name) == sha(routed), 'The receipt does not cover this routed DEF.')
        return files, 'receipt'
    # LibreLane saves one run's final views side by side, in final/def, final/gds and
    # final/nl. The run's submission files are copies, so equal bytes identify the run.
    final = routed.parent.parent
    copies = dict(stream=[final / 'gds' / f'{top}.gds'], commit=[final / 'commit_id.json'],
                  netlist=[final / kind / f'{top}.{kind}.v' for kind in ('nl', 'pnl')])
    for key, options in copies.items():
        require(any(p.is_file() and sha(p) == files[key][1] for p in options),
                f'The routed DEF is not next to the reviewed {key} file. Choose final/def/{top}.def from the build logs of the same run.')
    return files, 'final folder'


def build_map(report, evidence, routed):
    """Return a version 1 map, or raise. The evidence is only read."""
    import klayout.db as db
    build = identity(report)
    top = build['top']
    files, binding = bind(report, evidence, routed, top)
    layout = read_def(routed)
    require(layout['design'] == top, 'The routed DEF describes ' + layout['design'] + ', not ' + top)
    netlist, components = read_netlist(files['netlist'][0], top), layout['components']
    absent = sorted(netlist.keys() - components.keys())
    require(not absent, 'The routed DEF has no placement for ' + ', '.join(absent[:5]))
    for name, (master, _) in netlist.items():
        placed_as = components[name]['master']
        require(placed_as == master, f'The routed DEF lists {name} as {placed_as}, but the netlist has {master}.')
    # Fill, tap and decap cells have no signal connection, so no timing step can name them.
    signal = sorted(name for name in netlist if components[name]['terminals'])
    require(0 < len(signal) <= MAP_LIMIT, f'The routed DEF connects {len(signal)} cells. A map holds 1 to {MAP_LIMIT}.')
    dbu, outlines, placed = read_stream(files['stream'][0], top, {netlist[name][0] for name in signal})
    scale = 1 / layout['units'] / dbu
    instances, used = [], {}
    for name in signal:
        master, terminals = netlist[name]
        row = components[name]
        require(row['terminals'] <= terminals, f'The routed DEF connects a terminal of {name} that the netlist does not have.')
        require(master in outlines, f'The final layout has no {master}.')
        at = [v * scale for v in row['at']]
        require(all(abs(v - round(v)) < 1e-6 for v in at), 'The routed DEF is off the final layout grid at ' + name)
        turns, mirror = TURNS[row['orientation']]
        turn = db.Trans(turns, mirror, 0, 0)
        box = outlines[master].transformed(turn)
        want = db.Trans(turns, mirror, round(at[0]) - box.left, round(at[1]) - box.bottom)
        found = placed[master].get(key(want), [])
        require(len(found) == 1, f'The final layout does not confirm {name} ({master}) at its routed position.')
        other = used.setdefault((master, key(want)), name)
        require(other == name, f'{name} and {other} share one position.')
        bounds = found[0]
        instances.append(dict(path=name, master=master, orientation=row['orientation'], terminals=sorted(terminals),
                              bounds=[round(v * dbu, 6) for v in (bounds.left, bounds.bottom, bounds.right, bounds.top)]))
    mapping = dict(schema=1, kind='studio-timing-placements', units='um', identity=build, instances=instances,
                   producer=dict(reader=READER, binding=binding, def_sha256=sha(Path(routed)), def_units=layout['units'],
                                 stream_sha256=files['stream'][1], netlist_sha256=files['netlist'][1], stream_dbu=dbu,
                                 unconnected=len(components) - len(signal)))
    mapping['digest'] = digest(mapping)
    check_map(mapping)
    return mapping


def load_map(path, report, evidence):
    """Read a saved map for one review. Its digest catches later edits, not a deliberate
    forgery. Compare with a fresh build_map when the routed DEF is at hand."""
    path = Path(path)
    require(path.stat().st_size <= DEF_LIMIT, 'The placement map exceeds 128 MiB.')
    mapping = json.loads(path.read_bytes())
    check_map(mapping)
    require(mapping.get('digest') == digest({k: v for k, v in mapping.items() if k != 'digest'}), 'The placement map was edited.')
    require(mapping['identity'] == identity(report), 'The placement map is from another build.')
    files = json.loads((Path(evidence) / 'receipt.json').read_bytes())['files']
    top, producer = mapping['identity']['top'], mapping['producer']
    require(producer['stream_sha256'] == files.get(f'{SUB}{top}.gds') and producer['netlist_sha256'] == files.get(f'{SUB}{top}.v'),
            'The placement map used different layout or netlist files.')
    return mapping


def main(arguments=None):
    import argparse
    from .model import atomic_write
    parser = argparse.ArgumentParser(description='Build a timing placement map for one reviewed UART run.')
    parser.add_argument('review', help='saved review JSON')
    parser.add_argument('evidence', help='extracted studio-uart-review folder')
    parser.add_argument('routed', help='final/def/<top>.def from the extracted GDS_logs of the same run')
    parser.add_argument('output', help='new JSON file')
    args = parser.parse_args(arguments)
    mapping = build_map(json.loads(Path(args.review).read_bytes()), args.evidence, args.routed)
    atomic_write(Path(args.output), json.dumps(mapping, indent=1) + '\n')
    print(f"Mapped {len(mapping['instances'])} instances of {mapping['identity']['top']}.")


if __name__ == '__main__':
    main()
