"""Map retained engine findings to native cells, objects and nets without guessing."""
import json, math, re
from pathlib import Path
from .model import digest, design_digest, flatten, file_digest
from .layout import polygon, kdb


def device_map(p, cid):
    from .catalog import binding_for
    from .interchange import spice_name
    owner={d['id']:c['id'] for c in p['cells'] for d in c['devices']};names={}
    for d in flatten(p,cid):
        b=binding_for(p['pdk'],d);name=d['name'].replace('/','_')
        aliases={spice_name(d)}
        if b:aliases|={b['prefix']+'_'+name,b['model']+'_'+name}
        for alias in aliases:names.setdefault(alias.casefold(),[]).append({'cell_id':owner[d['id']], 'object':d['id'], 'instance_path':d['name']})
    return {name:values[0] for name,values in names.items() if len(values)==1}


# Straight-edge rules whose limit and drawing layer were read from the pinned
# SKY130A Magic deck. Every other rule keeps its text and has no assumed layer.
DECK_RULES = {'sky130A': {
    'poly.1a': ('WIDTH', (66, 20), 150), 'poly.2': ('SPACE', (66, 20), 210),
    'li.1': ('WIDTH', (67, 20), 170), 'li.3': ('SPACE', (67, 20), 170),
    'met1.1': ('WIDTH', (68, 20), 140), 'met1.2': ('SPACE', (68, 20), 140),
    'met2.1': ('WIDTH', (69, 20), 140), 'met2.2': ('SPACE', (69, 20), 140),
    'met3.1': ('WIDTH', (70, 20), 300), 'met3.2': ('SPACE', (70, 20), 300),
    'met4.1': ('WIDTH', (71, 20), 300), 'met4.2': ('SPACE', (71, 20), 300),
    'met5.1': ('WIDTH', (72, 20), 1600), 'met5.2': ('SPACE', (72, 20), 1600)}}
FINDING_LIMIT = 4000


def deck_rules(tech):
    """Return {rule id: (kind, native layer name, minimum nm)} for a reviewed deck."""
    names = {}
    for layer in tech['layers']:
        names.setdefault((layer['gds'], layer['datatype']), []).append(layer['name'])
    return {rule: (kind, names[pair][0], minimum)
            for rule, (kind, pair, minimum) in DECK_RULES.get(tech.get('package_lock', {}).get('id'), {}).items()
            if len(names.get(pair, [])) == 1}


def magic_rule(tech, reason, unit):
    """Read a Magic rule. A bare limit is in Magic grid units, unit nanometres each."""
    match = re.search(r'\b(width|spacing) < ([0-9.]+)\s*(um)? \(([\w.]+)\)\s*$', reason)
    rule = deck_rules(tech).get(match[4]) if match else None
    if not rule:
        return {}
    kind, layer, minimum = rule
    reported = float(match[2]) * (1000 if match[3] else unit)
    # A different limit means the scale or the deck is not the one reviewed.
    if kind != {'width': 'WIDTH', 'spacing': 'SPACE'}[match[1]] or abs(reported - minimum) > .5:
        return {}
    return {'rule': match[4], 'rule_kind': kind, 'layer': layer, 'minimum_nm': minimum}


class ShapeFinder:
    """Find every shape that touches a reported region, including placed cells."""
    def __init__(self, p):
        self.project = p
        self.cells = {}

    def index(self, key):
        if key not in self.cells:
            from .spatial import SpatialIndex
            cell = next(c for c in self.project['cells'] if c['id'] == key)
            shapes = cell['shapes']
            complete = True
            if cell.get('layout_instances'):
                from .design_ops import flatten_layout
                try:
                    shapes = flatten_layout(self.project, key)
                except ValueError:
                    # Too large to expand. Local hits stay candidates, never exact.
                    complete = False
            entries = []
            for shape in shapes:
                poly = polygon(shape)
                box = poly.bbox()
                entries.append(((box.left, box.bottom, box.right, box.top), (shape, poly)))
            self.cells[key] = SpatialIndex(entries), {s['id']: i for i, s in enumerate(cell['shapes'])}, complete
        return self.cells[key]

    def at(self, key, box, layer=None):
        """Return local shape IDs, shapes of placed cells, and if every shape was searched."""
        index, local, complete = self.index(key)
        region = kdb().Region(kdb().Box(*box))
        hits = [shape for shape, poly in index.query(tuple(box))
                if (layer is None or shape['layer'] == layer)
                and not kdb().Region(poly).interacting(region).is_empty()]
        own = sorted({s['id'] for s in hits if s['id'] in local and not s.get('instance_path')}, key=local.get)
        placed = [{'object': s.get('source_id', s['id']), 'layer': s['layer'], 'instance_path': s['instance_path']}
                  for s in hits if s.get('instance_path')]
        return own, placed, complete


def collect(p, cid, directory):
    """Map each reported row to native cells and shapes, or say why it is not mapped.

    resolution is 'exact' for one object or net, 'candidates' when several shapes
    touch the report, and 'unresolved' otherwise. Only an exact finding names an
    object. No row is dropped, so an unreadable report cannot look clean.
    """
    out=Path(directory);by={c['id']:c for c in p['cells']};byname={c['name']:c['id'] for c in p['cells']};issues=[]
    shapes=ShapeFinder(p);source_hash=design_digest(p)
    def add(code,message,source,**location):
        item={'severity':'error','code':code,'cell_id':cid,'object':'','message':message,'source':source,
              'source_design_hash':source_hash,**location}
        item.setdefault('resolution','exact' if item['object'] or item.get('net') else 'candidates' if item.get('objects') else 'unresolved')
        item['fingerprint']=digest(item);issues.append(item)
    def place(code,message,source,name,box,**extra):
        """Add a region finding. Coordinates belong to the reported cell only."""
        key=byname.get(name)
        if key is None:
            add(code,message+' · reported in cell '+str(name)+', which is not in this project.',source,
                reported_cell=str(name),reported_bbox=box,objects=[],**extra)
            return
        objects,placed,complete=shapes.at(key,box,extra.get('layer'))
        one=len(objects)==1 and not placed and complete
        if placed:extra['instances']=placed[:100]
        add(code,message,source,cell_id=key,bbox=box,objects=objects,object=objects[0] if one else '',
            resolution='exact' if one else 'candidates' if objects or placed else 'unresolved',**extra)
    def limited(rows,code,source):
        if len(rows)>FINDING_LIMIT:
            add(code+'.LIMIT',f'{len(rows)-FINDING_LIMIT} more findings are in the saved report. The first {FINDING_LIMIT} are listed.',source)
        return rows[:FINDING_LIMIT]
    for file in ('link-findings.json','connection-findings.json'):
        path=out/file
        if path.is_file():
            for i in json.loads(path.read_text(encoding='utf-8')):
                row={**i,'cell_id':i.get('cell_id',cid),'source':file,'source_design_hash':source_hash};issues.append(row)
    nav=out/'drc/navigation.tsv';legacy=out/'drc/findings.tsv';log=out/'drc/console.log'
    console=log.read_text(encoding='utf-8',errors='replace') if log.is_file() else ''
    if nav.is_file() or legacy.is_file():
        scales=re.findall(r'^STUDIO_MAGIC_SCALE ([0-9.eE+-]+)$',console,re.M)
        factor=scales[0] if len(scales)==1 else ''
        path=nav if nav.is_file() else legacy;source=path.relative_to(out).as_posix()
        rows=[line for line in path.read_text(encoding='utf-8',errors='replace').splitlines() if line.strip()]
        for line in limited(rows,'MAGIC',source):
            parts=line.split('\t')
            if len(parts)==2 and path==legacy:parts=[by[cid]['name'],*parts,factor]
            try:
                name,reason,raw,scale=parts
                unit=float(scale)*1000;coords=[float(v)*unit for v in raw.split(',')]
                if not (math.isfinite(unit) and unit>0 and len(coords)==4 and all(math.isfinite(v) for v in coords)):raise ValueError
                box=[round(v) for v in coords]
                if box[0]>box[2] or box[1]>box[3]:raise ValueError
            except ValueError:
                add('MAGIC.UNREADABLE','Magic reported a violation that Studio could not place. Inspect the saved report: '+line[:300],source,objects=[])
                continue
            rule=magic_rule(p['pdk'],reason,unit)
            if rule:
                # Magic can print its own grid units, for example 28 for 140 nm.
                rule['rule_text']=reason
                reason=re.sub(r'< [0-9.]+\s*(?:um)? \(',f"< {rule['minimum_nm']} nm (",reason)
            place('MAGIC.DRC',reason,source,name,box,**rule)
        counts=re.findall(r'^STUDIO_DRC_COUNT\s+(\d+)\s*$',console,re.M)
        if not rows and counts and int(counts[-1]):
            add('MAGIC.UNREADABLE',f'Magic counted {counts[-1]} violations but the saved report lists none.',source)
    for path in (out/'drc/findings.lyrdb',out/'drc/main/findings.lyrdb',out/'drc/maximal/findings.lyrdb',out/'drc/metal-spacing/findings.lyrdb'):
        if not path.is_file():continue
        from .ihp_klayout_drc import read_report
        data=read_report(path);source=path.relative_to(out).as_posix()
        for finding in limited(data['findings'],'KLAYOUT',source):
            message=finding['rule']+': '+finding['details']
            if not finding['boxes_um']:add('KLAYOUT.DRC',message,source,reported_cell=finding['cell'])
            for coords in finding['boxes_um']:
                place('KLAYOUT.DRC',message,source,finding['cell'],[round(v*1000) for v in coords])
    for filename,code,message in (('ihp-contact-width.json','IHP.Cnt.a','Contact width is below the public 160 nm minimum.'),
                                  ('ihp-varactor-oxide.json','IHP.SVaricap.ThickGateOx','Marked high-voltage varactor gate is missing thick oxide.')):
        path=out/'drc'/filename
        if not path.is_file():continue
        data=json.loads(path.read_text(encoding='utf-8'))
        for box in data.get('boxes_nm',[]):
            place(code,message,path.relative_to(out).as_posix(),by[cid]['name'],box)
    path=out/'drc/npn-native/result.json'
    if path.is_file():
        for finding in json.loads(path.read_text(encoding='utf-8')).get('findings',[]):
            place('IHP.NPN.MAGIC',finding['reason'],path.relative_to(out).as_posix(),by[cid]['name'],finding['bbox_nm'])
    mapping=device_map(p,cid);path=out/'lvs/lvs.json'
    if path.is_file():
        try:data=json.loads(path.read_text(encoding='utf-8'))
        except (ValueError,TypeError):data=None
        if not isinstance(data,list):
            data=[];add('NETGEN.UNREADABLE','The saved layout comparison could not be read. Run verification again or inspect lvs/lvs.log.','lvs/lvs.json')
        try:
            for cell in data:
                pins=cell.get('pins',[]);names=cell.get('name',[])
                key=byname.get(names[0]) if names else None
                if key is not None and len(pins)==2:
                    for left,right in zip(*pins):
                        if left!=right and ('(no matching pin)' in (left,right)):
                            net=left if left in by[key]['ports'] else right if right in by[key]['ports'] else None
                            location={'cell_id':key}
                            if net:location['net']=net
                            add('NETGEN.PIN','Port '+str(net or left)+': extracted and schematic pin lists differ.','lvs/lvs.json',**location)
                for pair in cell.get('properties',[]):
                    if len(pair)!=2 or not pair[0]:continue
                    name=pair[0][0];location=mapping.get(name.casefold(),{})
                    add('NETGEN.PROPERTY',name+': schematic '+str(pair[0][1])+'; layout '+str(pair[1][1]),'lvs/lvs.json',**location)
                for group in cell.get('badelements',[]):
                    for element in group[0]:
                        name=element[0];add('NETGEN.DEVICE',name+': device connectivity differs from the extracted circuit.','lvs/lvs.json',**mapping.get(name.casefold(),{}))
                # Circuit 1 is the exact native schematic reference. Map only exact native net names.
                for group in cell.get('badnets',[]):
                    for element in group[0]:
                        net=element[0];owner=key if key is not None else cid
                        known={n for d in by[owner]['devices'] for n in d['nets'].values()}
                        if net in known:add('NETGEN.NET','Net '+net+': extracted connectivity does not match.','lvs/lvs.json',cell_id=owner,net=net)
                        elif net=='(no matching net)':add('NETGEN.NET','The layout has a net with no match in the schematic. Inspect the retained netlist comparison.','lvs/lvs.json',cell_id=owner)
                        else:add('NETGEN.NET','Unmapped schematic net '+net+': inspect the retained netlist comparison.','lvs/lvs.json')
        except (ValueError,TypeError,KeyError,IndexError,AttributeError):
            add('NETGEN.UNREADABLE','Part of the saved layout comparison could not be read. Inspect lvs/lvs.log.','lvs/lvs.json')
    else:
        path=out/'lvs/lvs.log'
        if path.is_file():
            text=path.read_text(encoding='utf-8',errors='replace')
            for match in re.finditer(r'^([^\s]+) vs\. (.+):\n([^\n]+)',text,re.M):
                name=match[1];add('NETGEN.PROPERTY',name+': '+match[3].strip(),'lvs/lvs.log',**mapping.get(name.casefold(),{}))
    return issues


def waveform(result, stage):
    if stage not in ('schematic','post-layout'):raise ValueError('Choose a saved simulation implementation.')
    name='schematic_simulation' if stage=='schematic' else 'post_layout_simulation'
    ev=next((s.get('evidence',{}) for s in result['silicon_report']['stages'] if s['name']==name),{})
    base=Path(result['evidence_directory']).resolve();path=(base/ev.get('waveform_file','missing')).resolve()
    if not path.is_relative_to(base) or not path.is_file() or file_digest(path)!=ev.get('waveform_sha256'):
        raise ValueError('Saved waveform is missing, changed or has no recorded checksum. Run physical verification again.')
    r=json.loads(path.read_text(encoding='utf-8'));bench=result['silicon_report']['testbench']
    permitted={result['design_hash']}
    if result['silicon_report'].get('execution',{}).get('received_files'):
        permitted.add(result['silicon_report'].get('native_design_hash'))
    if r['project_id']!=result['project_id'] or r['design_hash'] not in permitted or r['cell_id']!=bench['bench_cell']:
        raise ValueError('Saved waveform does not match this physical verification input.')
    r['design_hash']=result['design_hash']
    return r
