import math
from PySide6.QtCore import Qt,QRectF,QPointF,Signal,QEvent
from PySide6.QtGui import QPainter,QPen,QColor,QPainterPath,QFont
from PySide6.QtWidgets import QWidget

from .ui_style import palette
COLORS=['#315fcd','#a76713','#8b4cb8','#17755e','#b34661','#626e25']
def trace_colors(dark=False):return ['#86a8ff','#e7ba75','#cea5f3','#76c9b1','#ef99ae','#bdcd83'] if dark else COLORS
def engineering(value,digits=3):
    if value==0:return '0'
    for scale,suffix in [(1e9,'G'),(1e6,'M'),(1e3,'k'),(1,''),(1e-3,'m'),(1e-6,'µ'),(1e-9,'n'),(1e-12,'p')]:
        if abs(value)>=scale:return f'{value/scale:.{digits}g}{suffix}'
    return f'{value:.{digits-1}g}'
def tick_labels(values,fmt=lambda value,digits:f'{value:.{digits}g}'):
    """Shortest labels that place every tick within a tenth of the tick spacing."""
    gaps=[abs(b-a) for a,b in zip(values,values[1:]) if a!=b];step=min(gaps,default=0)
    values=[0. if abs(value)<1e-9*step else value for value in values]
    digits=next((n for n in range(3,12) if all(abs(float(f'{value:.{n}g}')-value)<=.1*step for value in values)),3)
    return [fmt(value,digits) for value in values]
def unit_scale(value):
    for scale,suffix in [(1e9,'G'),(1e6,'M'),(1e3,'k'),(1,''),(1e-3,'m'),(1e-6,'µ'),(1e-9,'n'),(1e-12,'p')]:
        if abs(value)>=scale:return scale,suffix
    return 1,''
def analysis_kind(result):
    s=result['settings'];kind=s['type']
    if kind in ('xschem','program','student_signal_lab','student_bench_lab'):return result.get('plot_kind','op')
    if kind in ('post_layout','rc_compare','student_cell_layout_lab'):return s['analysis']['type']
    if kind=='deck':return {'frequency':'ac','time':'tran'}.get(result['x_label'],'op')
    return kind

class WavePlot(QWidget):
    cursor_changed=Signal(str)
    markers_changed=Signal()
    result_changed=Signal()
    def event(self,event):
        if event.type()==QEvent.ShortcutOverride and event.key() in (Qt.Key_F,Qt.Key_Delete,Qt.Key_Backspace,Qt.Key_Escape):
            event.accept();return True
        return super().event(event)
    def __init__(self,parent=None):
        super().__init__(parent);self.result=None;self.compare=None;self.names=[];self.dark=False;self.a=None;self.b=None;self._bounds=None;self.empty_message="Run an analysis to inspect voltages and measurements";self.setMinimumHeight(155);self.setMouseTracking(True);self.setFocusPolicy(Qt.StrongFocus);self.setAccessibleName('Waveform plot; place and drag X cursors, Y limits and X/Y checks')
        self.markers=[];self.marker_mode='Inspect';self.marker_trace='';self.marker_rule='<=';self.nearest_sample=False;self.selected_marker=None;self._drag_marker=None;self._pan=None;self._view_bounds=None;self._drawn={};self._checks={}
    def set_result(self,result,names=None,compare=None,overlays=None):
        changed=self.result is not result
        self.result=result;self.names=list(names if names is not None else result['traces'] if result else []);self.compare=compare;self.overlays=list(overlays or []);self._bounds=None;self._drawn={};self._checks={}
        if changed:
            self._sample_axis=None
            self.a=None;self.b=None;self.markers=[];self.selected_marker=None;self._view_bounds=None;self.result_changed.emit()
        self.update()
    def sample_axis(self):
        from .sample_axis import SampleAxis
        xs=self.result['x']
        axis=getattr(self,'_sample_axis',None)
        if axis is None or axis.xs is not xs or axis.size!=len(xs):
            self._sample_axis=axis=SampleAxis(xs)
        return axis

    def drawn_indices(self,slot,result,name):
        """Samples to draw for the visible X range. Zooming in restores every sample."""
        from .sample_axis import SampleAxis,envelope
        xs=result['x'];ys=result['traces'][name];gaps=result.get('trace_gaps',{}).get(name,())
        x0,x1,*_=self.bounds();key=(id(xs),id(ys),len(xs),x0,x1,self.width())
        axis,previous,indices=self._drawn.get((slot,name),(None,None,None))
        if previous==key:return indices
        if axis is None or axis.xs is not xs or axis.size!=len(xs):axis=SampleAxis(xs)
        indices=envelope(ys,*axis.window(x0,x1),max(200,self.width()),gaps)
        self._drawn[(slot,name)]=(axis,key,indices);return indices

    def bounds(self):
        if self._view_bounds is not None:return self._view_bounds
        if self._bounds is not None:return self._bounds
        xs=list(self.result['x']);values=[v for n in self.names for v in self.result['traces'].get(n,[])]
        for r in getattr(self,'overlays',[]):
            xs+=r['x'];values += [v for n in self.names for v in r['traces'].get(n,[])]
        if self.compare:xs+=self.compare['x'];values += [v for n in self.names for v in self.compare['traces'].get(n,[])]
        if self.result.get('plot_include_zero',True) or not values:
            values.append(0)
        if not self.result.get('plot_include_zero',True) and self.result.get('y_reference') is not None:
            values.append(self.result['y_reference'])
        ymin=min(values);ymax=max(values);padding=(ymax-ymin)*.1 or 1
        self._bounds=(min(xs),max(xs) if max(xs)>min(xs) else min(xs)+1,ymin-padding,ymax+padding);return self._bounds
    def screen(self,x,y):
        x0,x1,y0,y1=self.bounds();log=analysis_kind(self.result) in ('ac','noise')
        frac=(math.log10(max(x,1e-99))-math.log10(x0))/(math.log10(x1)-math.log10(x0)) if log else (x-x0)/(x1-x0)
        return QPointF(self.box.left()+frac*self.box.width(),self.box.bottom()-(y-y0)/(y1-y0)*self.box.height())
    def paintEvent(self,e):
        scale=getattr(self,'share_text_scale',1)
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);p.fillRect(self.rect(),QColor(palette(self.dark)['canvas'] if self.dark else '#ffffff'));fg=palette(self.dark)['muted'];p.setPen(QColor(fg));p.setFont(QFont('Sans Serif',round(9*scale)))
        if not self.result or not self.result['x']:p.drawText(self.rect(),Qt.AlignCenter,self.empty_message);return
        x0,x1,y0,y1=self.bounds();log=analysis_kind(self.result) in ('ac','noise')
        yscale,yprefix=unit_scale(max(abs(y0),abs(y1)));ylabels=tick_labels([(y1-i*(y1-y0)/5)/yscale for i in range(6)])
        left=max(48*scale,8*scale+max(p.fontMetrics().horizontalAdvance(text) for text in ylabels))
        self.box=QRectF(left,20*scale,max(10,self.width()-left-18*scale),max(10,self.height()-58*scale))
        xscale,xprefix=unit_scale(x1) if analysis_kind(self.result)=='tran' else (1,'')
        for i in range(6):
            y=self.box.top()+i*self.box.height()/5;p.setPen(QColor('#26313e' if self.dark else '#e8edf2'));p.drawLine(QPointF(self.box.left(),y),QPointF(self.box.right(),y));p.setPen(QColor(fg));p.drawText(QRectF(0,y-8*scale,left-8*scale,18*scale),Qt.AlignRight|Qt.AlignVCenter,ylabels[i])
        decades=[value for value in self.result.get('frequency_ticks',()) if x0<=value<=x1] if log else []
        ticks=decades if len(decades)>=2 else [x0*(x1/x0)**(i/5) if log else x0+(x1-x0)*i/5 for i in range(6)]
        xlabels=tick_labels(ticks,engineering) if log else tick_labels([value/xscale for value in ticks])
        for value,text in zip(ticks,xlabels):
            x=self.screen(value,0).x()
            if len(decades)>=2:
                p.setPen(QColor('#26313e' if self.dark else '#e8edf2'))
                p.drawLine(QPointF(x,self.box.top()),QPointF(x,self.box.bottom()))
            p.setPen(QColor(fg));p.drawText(QRectF(x-30*scale,self.box.bottom()+8*scale,60*scale,18*scale),Qt.AlignCenter,text)
        reference=self.result.get('y_reference')
        if reference is not None and y0<=reference<=y1:
            y=self.screen(x0,reference).y()
            p.setPen(QPen(QColor(fg),1,Qt.DashLine))
            p.drawLine(QPointF(self.box.left(),y),QPointF(self.box.right(),y))
        p.setPen(QColor(fg))
        p.drawText(QRectF(self.box.left(),self.height()-18*scale,self.box.width(),17*scale),Qt.AlignCenter,('Time ('+xprefix+'s)') if analysis_kind(self.result)=='tran' else self.result['x_label']);p.drawText(QPointF(7,12*scale),yprefix+self.result.get('plot_unit',('V/√Hz' if analysis_kind(self.result)=='noise' else 'Hz' if self.result['settings'].get('study',{}).get('measurement',{}).get('metric')=='peak_x' else 'V')))
        p.save();p.setClipRect(self.box)
        for nindex,name in enumerate(self.names):
            for series,(result,is_old) in enumerate([(self.result,False)]+[(r,False) for r in getattr(self,'overlays',[])]+[(self.compare,True)]):
                if not result or name not in result['traces']:continue
                color_index=result.get('color_index',series if getattr(self,'overlays',[]) else list(self.result['traces']).index(name))
                pen=QPen(QColor(trace_colors(self.dark)[color_index%6]),1.1 if is_old else 2);pen.setStyle(Qt.DashLine if is_old else Qt.SolidLine);p.setPen(pen);path=QPainterPath();xs=result['x'];ys=result['traces'][name]
                gaps=set(result.get('trace_gaps',{}).get(name,()))
                started=False
                for j in self.drawn_indices(series,result,name) if xs else ():
                    if j in gaps:
                        started=False
                        continue
                    pos=self.screen(xs[j],ys[j]);path.lineTo(pos) if started else path.moveTo(pos)
                    started=True
                if len(xs)==1 and started:p.drawEllipse(self.screen(xs[0],ys[0]),4,4)
                else:p.drawPath(path)
        p.restore()
        for index,label in [(self.a,'A'),(self.b,'B')]:
            if index is not None:
                x=self.screen(self.result['x'][index],0).x();p.setPen(QPen(QColor(palette(self.dark)['accent']),1,Qt.DashLine));p.drawLine(QPointF(x,self.box.top()),QPointF(x,self.box.bottom()));p.drawText(QPointF(x+4,self.box.top()+12),label)
        self.paint_markers(p)

    def data_point(self,pos):
        x0,x1,y0,y1=self.bounds();fx=(pos.x()-self.box.left())/self.box.width();fy=(self.box.bottom()-pos.y())/self.box.height()
        x=x0*(x1/x0)**fx if analysis_kind(self.result) in ('ac','noise') else x0+(x1-x0)*fx
        return x,y0+(y1-y0)*fy

    def fit_plot(self):self._view_bounds=None;self._bounds=None;self.update()

    def add_marker(self,kind,x,y,trace=None):
        from .model import uid
        if len(self.markers)>=200:self.cursor_changed.emit('Remove a marker before adding more than 200.');return None
        marker={'id':uid(),'kind':kind,'x':float(x),'y':float(y),'trace':trace or self.marker_trace or (self.names[0] if self.names else ''),'rule':self.marker_rule,'nearest':self.nearest_sample}
        self.markers.append(marker);self.selected_marker=marker['id'];self.markers_changed.emit();self.marker_readout();self.update();return marker

    def evaluated(self,marker):
        """Reuse each marker's measurement between repaints. Moving or editing one marker measures only that marker."""
        from .measurements import evaluate
        key=(id(self.result),len(self.result['x']),*(marker.get(k) for k in ('trace','kind','x','y','rule','nearest')))
        if key not in self._checks:
            if len(self._checks)>1000:self._checks.clear()
            self._checks[key]=evaluate(self.result,marker)
        return self._checks[key]

    def marker_readout(self):
        pieces=[]
        for i,m in enumerate(self.markers):
            result=self.evaluated(m);value='—' if result['value'] is None else f"{result['value']:.7g}"
            pieces.append(f"M{i+1} · {m['trace']} · "+(f"X={m['x']:.7g} · " if m['kind']!='Y' else '')+f"Y={value} · {result['verdict']}")
        xs=[m for m in self.markers if m['kind']!='Y']
        if len(xs)>=2:
            a,b=xs[-2:];dt=b['x']-a['x'];ya=self.evaluated(a)['value'];yb=self.evaluated(b)['value'];pieces.append(f'ΔX={dt:.7g}'+(f' · ΔY={yb-ya:.7g}' if ya is not None and yb is not None else ''))
        if pieces:self.cursor_changed.emit('   |   '.join(pieces[-4:]))

    def paint_markers(self,p):
        p.save();p.setClipRect(self.box.adjusted(-1,-1,1,1))
        for i,m in enumerate(self.markers):
            check=self.evaluated(m);color='#e0a33c' if m['id']==self.selected_marker else '#d35d79' if check['verdict']=='FAIL' else '#38a283' if check['verdict']=='PASS' else palette(self.dark)['accent']
            p.setPen(QPen(QColor(color),1.7 if m['id']==self.selected_marker else 1,Qt.DashLine));pos=self.screen(m['x'],m['y'])
            if m['kind']!='Y':p.drawLine(QPointF(pos.x(),self.box.top()),QPointF(pos.x(),self.box.bottom()))
            if m['kind']!='X':p.drawLine(QPointF(self.box.left(),pos.y()),QPointF(self.box.right(),pos.y()))
            if m['kind']!='Y' and check['value'] is not None:
                at=self.screen(m['x'],check['value']);p.setBrush(QColor(color));p.drawEllipse(at,4,4);p.setBrush(Qt.NoBrush)
            text=f"M{i+1}"+(f" · {check['verdict']}" if m['kind']!='X' else '')
            x=max(self.box.left()+4,min(self.box.right()-110,pos.x()+6)) if m['kind']!='Y' else self.box.left()+6
            y=max(self.box.top()+14,min(self.box.bottom()-4,pos.y()-6)) if m['kind']!='X' else self.box.top()+14+(i%3)*15
            p.drawText(QPointF(x,y),text)
        p.restore()

    def marker_hit(self,pos):
        hits=[]
        for m in self.markers:
            screen=self.screen(m['x'],m['y']);dx=abs(pos.x()-screen.x());dy=abs(pos.y()-screen.y())
            distance=dx if m['kind']=='X' else dy if m['kind']=='Y' else min(dx,dy)
            if distance<7:hits.append((distance,m))
        return min(hits,key=lambda pair:pair[0])[1] if hits else None

    def mousePressEvent(self,e):
        if not self.result or not self.result['x'] or not hasattr(self,'box') or not self.box.contains(e.position()):return
        self.setFocus()
        if e.button()==Qt.MiddleButton:self._pan=(e.position(),self.bounds());return
        if e.button()==Qt.LeftButton:
            hit=self.marker_hit(e.position())
            if hit:
                at=self.screen(hit['x'],hit['y']);dx=abs(e.position().x()-at.x());dy=abs(e.position().y()-at.y())
                axis=hit['kind'] if hit['kind']!='XY' else 'XY' if dx<7 and dy<7 else 'X' if dx<dy else 'Y'
                self.selected_marker=hit['id'];self._drag_marker=(hit,dict(hit),axis,self.data_point(e.position()));self.markers_changed.emit();self.update();return
            if self.marker_mode in ('X','Y','XY'):
                x,y=self.data_point(e.position());m=self.add_marker(self.marker_mode,x,y)
                if m:self._drag_marker=(m,dict(m),m['kind'],(x,y))
                return
        x,_=self.data_point(e.position())
        index=self.sample_axis().nearest(x,lambda i:abs(self.screen(self.result['x'][i],0).x()-e.position().x()))
        if e.button()==Qt.RightButton:self.b=index
        else:self.a=index
        pieces=[]
        for i,label in [(self.a,'A'),(self.b,'B')]:
            if i is not None:
                gaps=self.result.get('trace_gaps',{})
                values=[f'{n}=undefined' if i in gaps.get(n,()) else f'{n}={self.result["traces"][n][i]:.6g}' for n in self.names]
                pieces.append(label+f': x={self.result["x"][i]:.6g}  '+', '.join(values))
        if self.a is not None and self.b is not None:
            dt=self.result['x'][self.b]-self.result['x'][self.a];pieces.append(f'Δx={dt:.6g}'+(f'  1/|Δt|={1/abs(dt):.6g} Hz' if dt and analysis_kind(self.result)=='tran' else ''))
        self.cursor_changed.emit('   |   '.join(pieces));self.update()

    def mouseMoveEvent(self,e):
        if not self.result or not self.result['x'] or not hasattr(self,'box'):return
        if self._drag_marker:
            m,old,axis,start=self._drag_marker;x,y=self.data_point(e.position())
            if axis!='Y':m['x']=old['x']+x-start[0]
            if axis!='X':m['y']=old['y']+y-start[1]
            self.marker_readout();self.update();return
        if self._pan:
            start,bounds=self._pan;dx=(e.position().x()-start.x())/self.box.width();dy=(e.position().y()-start.y())/self.box.height();x0,x1,y0,y1=bounds
            if analysis_kind(self.result) in ('ac','noise'):factor=(x1/x0)**(-dx);x0*=factor;x1*=factor
            else:delta=(x1-x0)*dx;x0-=delta;x1-=delta
            delta=(y1-y0)*dy;self._view_bounds=(x0,x1,y0+delta,y1+delta);self.update();return
        self.setCursor(Qt.SizeAllCursor if self.marker_hit(e.position()) else Qt.CrossCursor)

    def mouseReleaseEvent(self,e):
        if self._drag_marker:self._drag_marker=None;self.markers_changed.emit()
        self._pan=None

    def wheelEvent(self,e):
        if not self.result or not self.result['x'] or not hasattr(self,'box') or not self.box.contains(e.position()):return
        x,y=self.data_point(e.position());x0,x1,y0,y1=self.bounds();factor=.8 if e.angleDelta().y()>0 else 1.25
        if not e.modifiers()&Qt.ShiftModifier:
            if analysis_kind(self.result) in ('ac','noise'):x0=x*(x0/x)**factor;x1=x*(x1/x)**factor
            else:x0=x+(x0-x)*factor;x1=x+(x1-x)*factor
        if e.modifiers()&(Qt.ControlModifier|Qt.ShiftModifier):y0=y+(y0-y)*factor;y1=y+(y1-y)*factor
        if x1>x0 and y1>y0:self._view_bounds=(x0,x1,y0,y1);self.update()
        e.accept()

    def mouseDoubleClickEvent(self,e):
        if e.button()==Qt.LeftButton and self.marker_mode=='Inspect':self.fit_plot()

    def keyPressEvent(self,e):
        if e.key()==Qt.Key_Escape:
            if self._drag_marker:
                marker,old,*_=self._drag_marker;marker.clear();marker.update(old);self._drag_marker=None
            self.marker_mode='Inspect';self._pan=None;self.markers_changed.emit();self.update();return
        if e.key() in (Qt.Key_Delete,Qt.Key_Backspace) and self.selected_marker:
            self.markers=[m for m in self.markers if m['id']!=self.selected_marker];self.selected_marker=None;self.markers_changed.emit();self.update();return
        if e.key()==Qt.Key_F:self.fit_plot();return
        super().keyPressEvent(e)
