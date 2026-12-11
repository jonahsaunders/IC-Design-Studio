"""Summaries of measured data, without rerunning a simulation or pooling PVT cases."""
import cmath
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
from statistics import correlation, fmean, StatisticsError

from .model import file_digest, scalar


def worst(values):
    ranked = []
    for key, cell in values.items():
        state = cell.get('status')
        margin = cell.get('margin')
        if state == 'FAIL':
            rank = 0
        elif state in ('ERROR','INTERRUPTED','NOT RUN','CANCELLED'):
            rank = 1
        elif state == 'PASS' and margin is not None:
            rank = 2
        else:
            continue
        ranked.append(((rank, margin if margin is not None else math.inf),key))
    return min(ranked,key=lambda x:x[0])[1] if ranked else None


def distributions(cases):
    """Descriptive distributions and Pearson r within one test, seed and PVT point."""
    from .test_plans import condition_key, condition_name
    groups = defaultdict(dict)
    failures = Counter()
    for case in cases:
        if case['state']!='Complete' or not case.get('summary'):
            continue
        labels = json.loads(case['labels'])
        trial = labels.pop('trial',None)
        seed = labels.pop('seed',None)
        if not isinstance(trial,int) or seed is None:
            continue
        key = (labels['entry_id'],condition_key(labels),seed)
        if trial in groups[key]:
            raise ValueError('Duplicate trial in one test and condition')
        values = {}
        failed = []
        for item in json.loads(case['summary'])['requirements']:
            name = (item['name'],item.get('unit',''))
            if item['status']=='FAIL':
                failed.append(name[0])
            v = item.get('value')
            if item['status'] in ('PASS','FAIL') and type(v) in (int,float) and math.isfinite(v):
                values[name] = v
        if failed:
            failures[(case['name'],condition_name(key[1]),seed,tuple(sorted(failed)))] += 1
        groups[key][trial] = (case['name'],values)
    result = []
    for (_,point,seed), data in groups.items():
        records = list(data.values())
        keys = sorted({key for _, sample in records for key in sample})
        for key in keys:
            seen = [sample[key] for _,sample in records if key in sample]
            low, high = min(seen), max(seen)
            bins = [0] * (1 if high==low else min(12,math.ceil(math.sqrt(len(seen)))))
            for v in seen:
                ix = int((v-low)/(high-low)*len(bins)) if low!=high else 0
                bins[min(ix,len(bins)-1)] += 1
            relationships = []
            for other in keys:
                if other==key:
                    continue
                pairs = [(s[key],s[other]) for _,s in records if key in s and other in s]
                if len(pairs)<3:
                    continue
                try:
                    coefficient = correlation(*zip(*pairs))
                except StatisticsError:
                    continue
                if math.isfinite(coefficient):
                    relationships.append((other[0],coefficient,len(pairs)))
            result.append(dict(test=records[0][0], condition=condition_name(point),seed=seed,
                               name=key[0],unit=key[1],samples=len(seen),mean=fmean(seen),low=low,high=high,
                               bins=bins,correlations=sorted(relationships,key=lambda x:-abs(x[1]))))
    return result, failures.most_common()


def parasitics(result):
    """Sum literal capacitors by subcircuit and node pair in the verified netlist."""
    base = Path(result['evidence_directory']).resolve()
    key = 'parasitics/extracted.spice'
    path = (base / key).resolve()
    expected = result['silicon_report']['provenance']['files'].get(key)
    if not expected or not path.is_relative_to(base) or not path.is_file() or file_digest(path)!=expected:
        raise ValueError('Missing or changed extraction. Verify the layout again.')
    groups = Counter()
    cell = ''
    with path.open(encoding='utf8',errors='replace') as stream:
        for line in stream:
            parts = line.split()
            if len(parts)>1 and parts[0].lower()=='.subckt':
                cell = parts[1]
            if parts and parts[0].lower()=='.ends':
                cell = ''
            if len(parts)<4 or parts[0][0].upper() != 'C':
                continue
            try:
                value = scalar(parts[3])
            except ValueError:
                continue
            if value>0 and math.isfinite(value):
                a,b = sorted(parts[1:3])
                groups[(cell,a,b)] += value
    return [(cell,a,b,c*1e15) for (cell,a,b),c in groups.most_common(250)]


def two_port(result):
    """Two-port power-wave stability criteria and local S21 group delay."""
    s = result['rf_network']['matrices']['S']
    f = result['x']
    if set(s)!=set(('S11','S12','S21','S22')) or len(f)<2 or any(len(v)!=len(f) for v in s.values()):
        raise ValueError('Select a full two-port sweep with at least two frequencies.')
    if any(not math.isfinite(x) or x<=0 for x in f) or any(a>=b for a,b in zip(f,f[1:])):
        raise ValueError('Expected positive increasing frequencies.')
    rows = []
    prev = None
    for i,hz in enumerate(f):
        a,b,c,d = [complex(*s[k][i]) for k in ('S11','S12','S21','S22')]
        if not all(math.isfinite(abs(v)) for v in (a,b,c,d)):
            raise ValueError('Invalid complex scattering data')
        det = a*d-b*c
        cross = abs(b*c)
        k = (1-abs(a)**2-abs(d)**2+abs(det)**2)/(2*cross) if cross else None
        denominator = abs(d-det*a.conjugate())+cross
        mu = (1-abs(a)**2)/denominator if denominator else None
        delay = -cmath.phase(c/prev)/(2*math.pi*(hz-f[i-1])) if prev and c else None
        prev = c
        status = 'Undefined' if k is None else 'Stable' if k>1 and abs(det)<1 else 'Conditional'
        rows.append((hz,20*math.log10(abs(c)) if c else None,k,abs(det),mu,delay,status))
    return rows


def transitions(result, threshold):
    """Return captured logic transitions and measured analog crossings in seconds."""
    if not math.isfinite(threshold):
        raise ValueError('Enter a finite voltage')
    samples = result['mixed_signal']['samples']
    events = []
    for old,new in zip(samples,samples[1:]):
        for side in ('inputs','outputs'):
            for name,value in new[side].items():
                if name in old[side] and old[side][name]!=value:
                    events.append((new['time'],side,name,old[side][name],value,new['edge']))
    times = result['x']
    for name, values in result['traces'].items():
        if len(values)!=len(times):
            raise ValueError('Mismatched analog sample count')
        for i,(a,b) in enumerate(zip(values,values[1:])):
            if (a<threshold<=b) or (a>=threshold>b):
                t = times[i]+(times[i+1]-times[i])*(threshold-a)/(b-a)
                events.append((t,'analog',name,a,b,'↑' if b>a else '↓'))
    return sorted(events,key=lambda row:row[0])
