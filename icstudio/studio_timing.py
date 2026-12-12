"""Diagnostic comparisons only. Never alter the bound handoff or a gate result."""
import math


def compare(previous,current,corners):
    for report in (previous,current):
        if report.get('kind')!='sky26e-uart-review' or report.get('schema')!=1:
            raise ValueError('Choose a saved SKY 26e UART review.')
        if not report.get('checks',{}).get('source'):
            raise ValueError('Source identity is missing.')
    before,after=previous['checks'],current['checks']
    if (previous['profile']!=current['profile'] or before['source']['top']!=after['source']['top']
            or not before.get('hardening') or before['hardening']!=after.get('hardening')):
        raise ValueError('Profile, top cell or process and flow revisions differ.')
    def points(report):
        return report['checks'].get('paths',report.get('diagnostic_paths',{}))
    output=[]
    for corner in sorted(corners):
        base,now=points(previous).get(corner,{}),points(current).get(corner,{})
        def difference(group,key,scale):
            a,b=[row.get(group,{}).get(key) for row in (base,now)]
            if any(type(x) not in (float,int) or not math.isfinite(x) for x in (a,b)):
                return None
            return (b-a)*scale
        changes=[difference(k,'slack_ns',1000) for k in ('setup','hold')]
        changes.append(difference('power','total_w',1e6))
        flags=[label for label,d in zip(('Setup','Hold','Power'),changes)
               if d is not None and (d>0 if label=='Power' else d<0)]
        if None in changes:
            flags.append('Incomplete')
        output.append((corner,*changes,', '.join(flags) or 'No decline'))
    return output


def resolve(stage,labels,placements):
    """Only exact port labels are electrical locations. GDS cell names are master types."""
    ports=[i for i,item in enumerate(labels) if item[0]==stage['pin']]
    if len(ports)==1:
        return ports[0],[]
    return None,[box for name,*box in placements if name==stage['cell']]
