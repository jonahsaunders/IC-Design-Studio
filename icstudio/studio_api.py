"""Version 1 local, read-only reporting API. No simulator or network required."""
import argparse
from html import escape
import json
from pathlib import Path

from . import model, run_archive, studio_graph

VERSION=1


def snapshot(project, rows=(), baseline=None, *, reviewer='', decision='Open', notes=''):
    rows=list(rows)
    data=studio_graph.assess(project,rows,baseline)
    return annotate(capture(project,rows,data),reviewer,decision,notes)


def annotate(captured,reviewer='',decision='Open',notes=''):
    if decision not in ('Open','Changes requested','Reviewed'):
        raise ValueError('Unknown review outcome.')
    if decision!='Open' and not (reviewer.strip() and notes.strip()):
        raise ValueError('A reviewer and a reason are required to record a decision.')
    data=model.clone(captured)
    data['review']=dict(reviewer=reviewer.strip(),decision=decision,notes=notes.strip())
    return dict(format='icstudio.review.v1',report=data,sha256=model.digest(data))


def capture(project,rows,assessment):
    data=model.clone(assessment)
    data['waivers']=model.digest(project.get('waivers',[]))
    data['pdk_lock']=model.digest(project['pdk'].get('package_lock',{}))
    data['evidence']=[]
    scopes=data['plans']+data['comparisons']
    groups={plan.get('group') for plan in scopes}-{None}
    for row in rows:
        case=run_archive.case_index(row) or {}
        if case.get('group') in groups:
            job=row.get('job')
            result=row.get('result')
            data['evidence'].append(dict(id=row['id'],group=case['group'],state=row['state'],
                input=model.digest(job),result=model.digest(result) if result else None))
    # Logs may include absolute paths and user-provided text. Keep them private.
    for item in scopes:
        item.pop('detail',None)
    return data


def read(path):
    path=Path(path)
    if path.stat().st_size>16*1024*1024:
        raise ValueError('Review exceeds 16 MiB.')
    packet=json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(packet,dict) or packet.get('format')!='icstudio.review.v1':
        raise ValueError('Expected a version 1 Studio review.')
    data=packet.get('report')
    if not isinstance(data,dict) or data.get('schema')!=VERSION or model.digest(data)!=packet.get('sha256'):
        raise ValueError('Review checksum or schema mismatch.')
    try:
        if (not all(isinstance(data[k],str) for k in ('project','name','design','waivers','pdk_lock'))
                or not all(isinstance(data['review'][k],str) for k in ('reviewer','notes','decision'))
                or type(data['revision'])!=int):
            raise ValueError('Missing review metadata.')
        for key in ('plans','comparisons','evidence'):
            rows=data[key]
            required=('id','group','input','result','state') if key=='evidence' else ('id','name','status','extracted','cases')
            if (not isinstance(rows,list) or any(not isinstance(r,dict) or not set(required)<=r.keys()
                    or not isinstance(r['id'],str) for r in rows) or len(set(r['id'] for r in rows))!=len(rows)):
                raise ValueError('Invalid or duplicate review rows.')
    except (TypeError,KeyError) as exc:
        raise ValueError('Incomplete review record.') from exc
    return data


def reproduce(reference,current):
    """Compare the captured facts. An author's decision is never inherited."""
    keys=('project','revision','design','waivers','pdk_lock','changes','plans','comparisons','evidence')
    return [key for key in keys if reference[key]!=current[key]]


def compare(reference,current):
    if reference['project']!=current['project']:
        raise ValueError('Review belongs to another project.')
    def by_scope(data):
        return {(r['id'],r['extracted']):r for r in data['plans']+data.get('comparisons',[])}
    before=by_scope(reference)
    after=by_scope(current)
    result=[]
    for ident in sorted(set(before)|set(after)):
        a,b=before.get(ident,{}),after.get(ident,{})
        result.append(((b or a)['name']+(' · extracted' if ident[1] else ''),a.get('status','Absent'),b.get('status','Removed'),
            'Regression' if a.get('status')=='Passed' and b.get('status')!='Passed' else
            'Improved' if b.get('status')=='Passed' and a.get('status')!='Passed' else
            'Changed' if {k:v for k,v in a.items() if k not in ('detail','affected')}!=
                         {k:v for k,v in b.items() if k not in ('detail','affected')} else 'Unchanged'))
    return result


def render(packet):
    data=packet['report']
    def html(value):
        return escape(str(value),quote=True)
    def table(headers,values):
        return '<table><tr>'+''.join('<th>'+html(k)+'</th>' for k in headers)+'</tr>'+''.join(
            '<tr>'+''.join('<td>'+html(v)+'</td>' for v in row)+'</tr>' for row in values)+'</table>'
    review=data['review']
    return ('<!DOCTYPE html><meta charset="utf-8"><title>Design review</title>'
            '<style>body{font:16px system-ui;color:#193348;margin:4%}td,th{padding:.5em;text-align:left;'
            'border-bottom:1px solid #bdd}table{width:100%;table-layout:fixed}*{overflow-wrap:anywhere}'
            'small{font:12px monospace}tr{break-inside:avoid}</style>'
            f"<h1>{html(data['name'])}</h1><p>{html(data['process'])} · revision {data['revision']}</p>"
            f"<small>Design SHA-256 {html(data['design'])}</small>"
            f"<h2>{html(review['decision'])} · {html(review['reviewer'])}</h2><p>{html(review['notes'])}</p>"
            '<p>Local review only. External acceptance is required. Checksums do not authenticate authors.</p>'
            +table(['Plan','Cases','State','Run group'],[(p['name'],p['cases'],p['status'],p.get('group','—'))
                                                         for p in data['plans']])
            +('<h2>Additional runs</h2>'+table(['Plan','Mode','State','Run group'],
                [(p['name'],'Extracted' if p['extracted'] else 'Schematic',p['status'],p.get('group','—'))
                for p in data['comparisons']]) if data['comparisons'] else '')
            +'<h2>Retained evidence</h2>'+table(['Run','State','Input SHA-256','Output SHA-256'],
                [(e['id'],e['state'],e['input'],e['result'] or 'Missing') for e in data['evidence']])
            +'<p><small>Review SHA-256 '+html(packet['sha256'])+'</small></p>')


def write(path,packet):
    suffix=Path(path).suffix.lower()
    if suffix not in ('.html','.json'):
        raise ValueError('Choose a .json or .html report.')
    model.atomic_write(path,render(packet) if suffix=='.html' else json.dumps(packet,indent=2,allow_nan=False))


def main(argv=None):
    parser=argparse.ArgumentParser(description='Inspect a saved design without executing any simulation.')
    parser.add_argument('project',type=Path)
    parser.add_argument('--baseline',type=Path)
    parser.add_argument('--check',type=Path,help='Reproduce the recorded design, checks and source evidence')
    parser.add_argument('--runs',type=Path,help='Run root containing per-project directories')
    parser.add_argument('--out',type=Path)
    parser.add_argument('--require-pass',action='store_true',help='Require every saved plan in its saved mode')
    parser.add_argument('--require-extracted',action='store_true',
                        help='Require a passing extracted group for every saved plan, independent of schematic status')
    args=parser.parse_args(argv)
    project=model.load_project(args.project)
    rows,errors=run_archive.restore(args.runs,project['id']) if args.runs else ([],[])
    if errors:
        parser.error('Unreadable history. '+errors[0])
    packet=snapshot(project,rows,model.load_project(args.baseline) if args.baseline else None)
    if args.check:
        changes=reproduce(read(args.check),packet['report'])
        if changes:
            parser.error('Cannot reproduce '+', '.join(changes))
    if args.out:
        dest=args.out.resolve()
        if (dest==args.project.resolve() or (args.baseline and dest==args.baseline.resolve()) or
                (args.check and dest==args.check.resolve()) or
                (args.runs and dest.is_relative_to((args.runs/project['id']).resolve()))):
            parser.error('Write a separate report outside the project and its captured runs.')
        write(args.out,packet)
    else:
        print(json.dumps(packet,indent=2,allow_nan=False))
    plans=packet['report']['plans']
    if args.require_pass and (not plans or any(p['status']!='Passed' for p in plans)):
        return 1
    if args.require_extracted:
        passed={p['id'] for p in plans+packet['report']['comparisons'] if p['extracted'] and p['status']=='Passed'}
        if not plans or passed!={p['id'] for p in plans}:
            return 1
    return 0


if __name__=='__main__':
    raise SystemExit(main())
