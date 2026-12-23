"""Occurrence-aware schematic/physical links and explicit net propagation."""
from .physical_cells import terminals,ports

def net_names(p,cid):
    """Offer scalar probe choices for compact buses and project globals."""
    from .native_vectors import devices, ports as scalar_ports, global_nets
    cell=next(c for c in p['cells'] if c['id']==cid)
    return sorted({net for d in devices(cell,p) for net in d['nets'].values()} |
                  set(scalar_ports(cell['ports'])) | set(global_nets(p)))

def occurrences(p,root):
    by={c['id']:c for c in p['cells']};rows=[];pin_cache={}
    def walk(cid,path,names):
        c=by[cid];pin_cache.setdefault(cid,{(t['device_id'],t['pin']) for t in terminals(p,cid)})
        for d in c['devices']:
            if len(rows)>=10000:raise ValueError('Cross-probing exceeds 10,000 instances. Open a smaller subtree.')
            placements=[i['id'] for i in c.get('layout_instances',[]) if i.get('device_id')==d['id']];shapes=[s['id'] for s in c['shapes'] if s.get('device_id')==d['id'] or s.get('generated_device')==d['id']];missing=[pin for pin in d['nets'] if (d['id'],pin) not in pin_cache[cid]]
            status='Testbench source' if d['kind'] in ('V','I') else 'Placed' if placements or shapes else 'Missing placement'
            if status=='Placed' and missing:status='Missing terminals'
            if len(placements)>1:status='Duplicate placement'
            rows.append({'root':root,'cell':cid,'path':list(path),'object':d['id'],'name':' / '.join(names+[d['name']]),'kind':d['kind'],'physical':placements+shapes,'status':status,'missing_pins':missing})
            if d['kind']=='X':walk(d['cell'],path+[d['id']],names+[d['name']])
    walk(root,[],[by[root]['name']]);return rows

def net_occurrences(p,root,name):
    """Resolve a root net through instance terminal mappings; internal names are local."""
    from .native_vectors import devices, ports as scalar_ports, global_nets
    globals_=set(global_nets(p))
    by={c['id']:c for c in p['cells']};rows=[];steps=0
    def walk(cid,path,names,mapping,array_path):
        nonlocal steps
        steps+=1
        if steps>10000:raise ValueError('Net probe exceeds 10,000 hierarchy occurrences.')
        c=by[cid];expanded=devices(c,p)
        localnets={n for d in expanded for n in d['nets'].values()}|set(scalar_ports(c['ports']))
        selected={n for n in localnets if (n=='0' or n in globals_) and n==name or mapping.get(n)==name}
        for net in sorted(selected):
            attached=[d for d in expanded if net in d['nets'].values()]
            row={'root':root,'cell':cid,'path':list(path),'name':' / '.join(names),'net':net,
                 'objects':list(dict.fromkeys(d.get('array_source_id',d['id']) for d in attached))}
            # Navigation uses the real compact capture IDs. Member indices and
            # names distinguish electrical occurrences without inventing editor
            # objects or treating a member as a separately placed physical cell.
            if array_path:row['array_path']=list(array_path)
            members={}
            for d in attached:
                if 'array_source_id' in d:members.setdefault(d['array_source_id'],[]).append(d['array_index'])
            if members:row['array_members']=members
            rows.append(row)
        for d in expanded:
            if d['kind']=='X':
                ident=d.get('array_source_id',d['id'])
                member=[{'device_id':ident,'index':d['array_index']}] if 'array_source_id' in d else []
                walk(d['cell'],path+[ident],names+[d['name']],{pin:name for pin,n in d['nets'].items() if n in selected},array_path+member)
    walk(root,[],[by[root]['name']],{name:name},[]);return rows

def _net_rows(p,root,steps=None):
    """Yield every local net of every occurrence, or only below a given path.

    steps holds (instance ID, array index or None) pairs. Compact capture IDs and
    array indices identify an occurrence; names are for display only.
    """
    from .native_vectors import devices, ports as scalar_ports, global_nets
    globals_=set(global_nets(p))
    by={c['id']:c for c in p['cells']};expanded={};count=0
    if root not in by:raise ValueError('The top cell of this lookup is no longer in the project.')
    def walk(cid,path,names,mapping,array_path):
        nonlocal count
        count+=1
        if count>10000:raise ValueError('Net lookup exceeds 10,000 hierarchy occurrences. Open a smaller subtree.')
        if cid not in expanded:expanded[cid]=devices(by[cid],p)
        parts=expanded[cid];depth=len(path)
        prefix=''.join(n+'/' for n in names[1:])
        def signal(net):return net if net=='0' or net in globals_ else mapping.get(net,prefix+net)
        if steps is None or depth==len(steps):
            local={n for d in parts for n in d['nets'].values()}|set(scalar_ports(by[cid]['ports']))
            for net in sorted(local):
                attached=[d for d in parts if net in d['nets'].values()]
                row={'root':root,'cell':cid,'path':list(path),'name':' / '.join(names),'net':net,
                     'signal':signal(net),'label':prefix+net,
                     'objects':list(dict.fromkeys(d.get('array_source_id',d['id']) for d in attached))}
                if array_path:row['array_path']=list(array_path)
                members={}
                for d in attached:
                    if 'array_source_id' in d:members.setdefault(d['array_source_id'],[]).append(d['array_index'])
                if members:row['array_members']=members
                yield row
        if steps is not None and depth==len(steps):return
        for d in parts:
            if d['kind']!='X':continue
            ident=d.get('array_source_id',d['id'])
            if steps is not None and (ident!=steps[depth][0] or steps[depth][1] not in (None,d.get('array_index'))):continue
            member=[{'device_id':ident,'index':d['array_index']}] if 'array_source_id' in d else []
            yield from walk(d['cell'],path+[ident],names+[d['name']],{pin:signal(n) for pin,n in d['nets'].items()},array_path+member)
    yield from walk(root,[],[by[root]['name']],{},[])

def resolve_net(p,root,net,path=None,indices=None):
    """Find a local net by instance path. Never pick one of several matches.

    path lists instance IDs from root; [] is the root cell and None searches every
    occurrence. indices gives one array index per step, None where the instance is
    not an array. Returns {'state', 'matches', 'reason'}. state is 'exact' for one
    occurrence, 'ambiguous' for several and 'missing' for none. Each match has the
    keys of net_occurrences and 'signal', the net name in flattened results.
    An invalid or outdated path raises ValueError.

        resolve_net(p, top, 'sense', ['x1'])           -> exact, signal 'X1/sense'
        resolve_net(p, top, 'sense')                   -> ambiguous, X1 and X2
        resolve_net(p, top, 'sense', ['bank'], [3])    -> exact, one array member
    """
    from .native_vectors import indices as members
    if path is None:
        if indices is not None:raise ValueError('Array indices need an instance path.')
        steps=None
    else:
        chosen=[None]*len(path) if indices is None else list(indices)
        if len(chosen)!=len(path):raise ValueError('Give one array index, or None, for each instance in the path.')
        by={c['id']:c for c in p['cells']};cid=root
        for ident,index in zip(path,chosen):
            cell=by.get(cid)
            d=next((d for d in cell['devices'] if d['id']==ident and d['kind']=='X'),None) if cell else None
            if d is None:raise ValueError('This instance path no longer exists. Refresh the hierarchy.')
            if index is not None and (type(index) is not int or index not in members(d)):
                raise ValueError(f'{d["name"]} has no array member {index}.')
            cid=d['cell']
        steps=list(zip(path,chosen))
    matches=[r for r in _net_rows(p,root,steps) if r['net']==net]
    if len(matches)==1:return {'state':'exact','matches':matches,'reason':''}
    if matches:return {'state':'ambiguous','matches':matches,'reason':f'{len(matches)} occurrences contain {net}. Choose one.'}
    return {'state':'missing','matches':[],'reason':f'No net {net} at this location.'}

def search_nets(p,root,text):
    """Find a net from typed text: a root net, X1/sense, or a local name anywhere."""
    text=text.strip()
    if not text:return []
    rows=net_occurrences(p,root,text)
    if rows:return rows
    found=[r for r in _net_rows(p,root) if text in (r['label'],r['net'])]
    return [r for r in found if r['label']==text] or found
