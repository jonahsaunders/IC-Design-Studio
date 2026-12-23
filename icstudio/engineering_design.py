"""Reviewable device placement and matched-pair changes on isolated projects."""
from .model import clone, design_digest, digest, scalar, uid, validate


def search_index(project):
    """Keep duplicate instance names separate and preserve cell-local nets."""
    choices=[]
    for cell in project['cells']:
        cid,name=cell['id'],cell['name']
        choices.append((name+' · Cell',(cid,'Cell',None)))
        nets=set(cell['ports'])
        for device in cell['devices']:
            choices.append((f"{name} / {device['name']} · Device · {device['kind']}",(cid,'Device',device['id'])))
            nets.update(n for n in device['nets'].values() if n)
        nets.update(s['net'] for s in cell['shapes'] if s.get('net'))
        choices.extend((f'{name} / {net} · Net',(cid,'Net',net)) for net in sorted(nets))
    return choices


class ProjectSearch:
    """Narrow an existing result set as the query grows. Preserve object identities."""
    def __init__(self, project):
        self.items = [(label.casefold(), label, ref) for label,ref in search_index(project)]
        self.previous = ''
        self.hits = self.items

    def find(self, query, limit=200):
        query = query.casefold().strip()
        if query != self.previous:
            source = self.hits if query.startswith(self.previous) else self.items
            terms = query.split()
            self.hits = [row for row in source if all(word in row[0] for word in terms)]
            self.previous = query
        return [(label,ref) for _,label,ref in self.hits[:limit]], len(self.hits)


def dut(project, preferred):
    references = [c for c in project['cells'] if c.get('opamp_reference')]
    if len(references)==1:
        return references[0]
    cell = next(c for c in project['cells'] if c['id']==preferred)
    return cell


def pair_trial(project, cid, length, locked=()):
    from .layout_eco import propose
    trial = clone(project)
    cell = next(c for c in trial['cells'] if c['id']==cid)
    pair = [d for d in cell['devices'] if d['name'] in ('M1','M2')]
    if not cell.get('opamp_reference') or len(pair)!=2 or any(d['kind']!='NMOS' for d in pair):
        raise ValueError('Select the SKY130 two-stage amplifier reference.')
    value = scalar(length)
    if not 0 < value < float('inf'):
        raise ValueError('Choose a finite positive channel length.')
    if all(scalar(d['params']['l'])==value for d in pair):
        raise ValueError('Choose a different length for this trial.')
    for device in pair:
        device['params']['l'] = length
    validate(trial)
    if cell.get('opamp_layout'):
        trial, update = propose(trial,cid,[d['id'] for d in pair],locked=locked,
                                preserve_routes=True,strict_constraints=True)
        if update['after']['connectivity']:
            raise ValueError('The proposed geometry has unresolved connectivity. Review the layout first.')
    elif cell.get('shapes') or cell.get('layout_instances'):
        raise ValueError('Use layout update review for a custom physical implementation.')
    if digest(project['testbenches'])!=digest(trial['testbenches']):
        raise ValueError('Trial changed the original measurement definitions.')
    return trial


def nominal(project, cid, plan, prepare):
    """Use the four captured benches with the nominal 1.8 V and 27 °C operating point."""
    from .test_plans import prepare as expand
    benches = {t['id']:t for t in project['testbenches'] if t['dut_cell']==cid}
    if len(benches)!=4 or {t['name'] for t in benches.values()}!={'opamp_op','opamp_ac','opamp_noise','opamp_startup'}:
        raise ValueError('The four reference benches are required.')
    cfg = clone(plan)
    cfg.update(corners=['nominal'],temperatures=[27],voltages=[1.8],compare_layout=False)
    for key in ('statistics','sweep'):
        cfg.pop(key,None)
    entries = cfg['entries']
    if (len(entries)!=4 or {e['settings'].get('testbench') for e in entries}!=set(benches) or
            any(e.get('supply')!='VDD.value' for e in entries)):
        raise ValueError('Select the four-bench amplifier plan with its VDD supply mapping.')
    return expand(project,cfg,prepare)


def compare_pair(rows):
    from .test_plans import matrix, compare
    if len(rows)!=8 or any(r['state']!='Complete' or not r.get('result') for r in rows):
        raise ValueError('Finish all four baseline and four candidate simulations successfully.')
    previous = matrix(rows[:4],rows[0]['job']['case']['group'])
    trial = matrix(rows[4:],rows[4]['job']['case']['group'])
    comparisons = compare(trial,previous)
    cases = [(row,cell) for row in comparisons['rows'] for cell in row['values'].values()]
    if not cases or any('delta' not in cell or cell['status'] not in ('PASS','FAIL')
                        or cell['baseline_status'] not in ('PASS','FAIL') for row,cell in cases):
        raise ValueError('Missing, incomparable or unresolved measurements. Inspect the saved runs.')
    return cases


def install(project, source_hash, candidate, candidate_hash):
    if design_digest(project)!=source_hash or design_digest(candidate)!=candidate_hash:
        raise ValueError('Design or preview changed. Run the experiment again.')
    if project.get('waivers')!=candidate.get('waivers'):
        raise ValueError('Waivers changed during review. Start a new preview.')
    if project['id']!=candidate['id']:
        raise ValueError('Candidate belongs to a different project.')
    validate(candidate)
    project.clear()
    project.update(clone(candidate))


def placement(project, cid, groups, pitch, pattern, locked=()):
    """Arrange physically instantiated units only. Refuse to detach existing routes."""
    from .analog_constraints import electrical_signature, footprint, move_device, findings
    from .route_constraints import enforce_affected
    p = clone(project)
    cell = next(c for c in p['cells'] if c['id']==cid)
    devices = {d['name']:d for d in cell['devices']}
    if len(groups)!=2 or not groups[0] or len(groups[0])!=len(groups[1]):
        raise ValueError('Choose two equally sized groups of explicit unit devices.')
    if any(n not in devices for g in groups for n in g):
        raise ValueError('Choose existing device names from this cell.')
    names = groups[0]+groups[1]
    if len(names)!=len(set(names)) or len(names)>128:
        raise ValueError('Use distinct unit devices, at most 128 in total.')
    if any(electrical_signature(p,cid,devices[n])!=electrical_signature(p,cid,devices[names[0]]) for n in names):
        raise ValueError('Unit sizes and process models must match.')
    if pattern not in ('Interdigitated','Common centroid'):
        raise ValueError('Unknown placement pattern')
    if pattern=='Common centroid' and len(groups[0])%2:
        raise ValueError('Use an even number of units per group for common centroid.')
    order=[]
    for i,pair in enumerate(zip(*groups)):
        order.extend(reversed(pair) if i%2 and pattern=='Common centroid' else pair)
    ids = [devices[n]['id'] for n in order]
    if any(s['layer'] in locked and (s.get('device_id') in ids or s.get('generated_device') in ids)
           for s in cell['shapes']):
        raise ValueError('The selection contains locked geometry.')
    if any(s['kind']=='path' and not (s.get('device_id') or s.get('generated_device') or s.get('pcell_id'))
           for s in cell['shapes']):
        raise ValueError('Arrange units before routing. Use layout updates to preserve existing routes.')
    centers = [footprint(p,cid,key)[2] for key in ids]
    x,y = centers[0]
    if pitch<=0 or pitch%p['pdk']['grid']:
        raise ValueError('Pitch must be positive and on the process grid.')
    for i,(key,(old_x,old_y)) in enumerate(zip(ids,centers)):
        move_device(p,cid,key,x+i*pitch-old_x,y-old_y)
    boxes = [footprint(p,cid,key)[1] for key in ids]
    if any(a.right>b.left for a,b in zip(boxes,boxes[1:])):
        raise ValueError('Overlapping devices. Increase pitch.')
    if pattern=='Common centroid':
        cell.setdefault('analog_constraints',[]).append(dict(id=uid(),kind='common_centroid',
            name='Interleaved unit groups',members=ids,groups=[[devices[n]['id'] for n in group] for group in groups]))
    if findings(p,cid):
        raise ValueError('Proposed placement conflicts with analog constraints.')
    validate(p)
    enforce_affected(project,p,[cid])
    return p,order
