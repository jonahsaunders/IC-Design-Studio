"""Comparable axes, linked cursors and exact-grid residual measurements."""
import math
from .plot import WavePlot,analysis_kind
from .wavecalc import plot_result


def series(row,expression):
    original=row.get('result') or {}
    if not original.get('x') or not original.get('traces'):
        raise ValueError('Select saved analog waveforms with samples.')
    name=expression or next(iter(original['traces']))
    result=original if name in original['traces'] else plot_result(original,name)
    if len(result['traces'][name])!=len(result['x']):
        raise ValueError('Inconsistent trace length.')
    return result,name


def link(a,b):
    a.peer=b.peer=None
    x,y=a.result,b.result
    if (analysis_kind(x),x.get('x_label'))!=(analysis_kind(y),y.get('x_label')):
        return 'Different axes. Independent plots.'
    a.peer=b
    b.peer=a
    message='Linked x zoom and nearest-sample cursors. Left click for A, right click for B.'
    if x['x']!=y['x']:
        return message+' Different sample grids. No interpolation.'
    u,v=a.names[0],b.names[0]
    def unit(result,name):
        return result.get('trace_units',{}).get(name) or result.get('plot_unit') or result.get('y_label')
    if unit(x,u)!=unit(y,v) or (not unit(x,u) and u!=v):
        return message+' Select comparable units to measure differences.'
    gaps=set(x.get('trace_gaps',{}).get(u,()))|set(y.get('trace_gaps',{}).get(v,()))
    diffs=[(abs(j-i),k) for k,(i,j) in enumerate(zip(x['traces'][u],y['traces'][v])) if k not in gaps]
    if not diffs:
        return message+' No jointly defined samples.'
    peak,k=max(diffs,key=lambda t:t[0])
    rms=math.sqrt(math.fsum((d/peak)**2 for d,_ in diffs)/len(diffs))*peak if peak else 0
    return message+f"   Peak |B−A| {peak:.6g} at {x['x'][k]:.6g} · RMS {rms:.6g} · {len(diffs)} samples"


class LinkedPlot(WavePlot):
    peer=None

    def sync(self):
        other=self.peer
        if not other or not other.result:
            return
        other._view_bounds=(*self.bounds()[:2],*other.bounds()[2:])
        pieces=[]
        for attr in ('a','b'):
            pos=getattr(self,attr)
            nearest=None
            if pos is not None:
                x=self.result['x'][pos]
                xs=other.result['x']
                if min(xs)<=x<=max(xs):
                    nearest=min(range(len(xs)),key=lambda i:abs(xs[i]-x))
                    name=other.names[0]
                    value=('undefined' if nearest in other.result.get('trace_gaps',{}).get(name,())
                           else f"{other.result['traces'][name][nearest]:.6g}")
                    pieces.append(f'{attr.upper()} · x={xs[nearest]:.6g} · {name}={value}')
                else:
                    pieces.append(attr.upper()+' outside sample range')
            setattr(other,attr,nearest)
        other.cursor_changed.emit('     '.join(pieces) or other.names[0])
        other.update()

    def mousePressEvent(self,event):
        super().mousePressEvent(event)
        self.sync()

    def mouseMoveEvent(self,event):
        super().mouseMoveEvent(event)
        if self._pan:
            self.sync()

    def wheelEvent(self,event):
        super().wheelEvent(event)
        self.sync()

    def fit_plot(self):
        super().fit_plot()
        if self.peer:
            WavePlot.fit_plot(self.peer)
