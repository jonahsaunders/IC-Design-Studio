"""Views over retained results. No live editor mutation or network access."""
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor,QPainter
from PySide6.QtWidgets import (QWidget,QDialog,QVBoxLayout,QHBoxLayout,QPushButton,QInputDialog,
                                QTabWidget,QLabel,QComboBox,QSplitter)
from . import engineering_metrics as metrics
from .verification_center_ui import fill, table, Task
from .verification_service import current_row
from .model import clone,design_digest,scalar
from .cross_probe import resolve_net


def display(value):
    return '—' if value is None else f'{value:.6g}' if isinstance(value,float) else str(value)


class Histogram(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(110)
        self.bins=[]
        self.setAccessibleName('Measured values by frequency')

    def paintEvent(self,event):
        if not self.bins:
            return
        p=QPainter(self)
        width=self.width()/len(self.bins)
        for i,n in enumerate(self.bins):
            height=(self.height()-26)*n/max(max(self.bins),1)
            p.fillRect(QRectF(i*width+2,self.height()-height,width-4,height),QColor('#228a9a'))
            p.drawText(QRectF(i*width,self.height()-height-24,width,24),Qt.AlignCenter,str(n))
        p.end()


def statistics(parent,campaign):
    dialog=QDialog(parent)
    dialog.setWindowTitle('Monte Carlo · Distributions and failure clusters')
    dialog.resize(960,600)
    box=QVBoxLayout(dialog)
    message=QLabel('Reading completed trial summaries…')
    message.setWordWrap(True)
    box.addWidget(message)
    picker=QComboBox()
    picker.setAccessibleName('Measurement and operating condition')
    box.addWidget(picker)
    bars=Histogram()
    box.addWidget(bars)
    notes=QLabel()
    notes.setWordWrap(True)
    box.addWidget(notes)
    tabs=QTabWidget()
    box.addWidget(tabs)
    correlations=table(['Other measurement','Pearson r','Paired trials'],'Measured correlations')
    failed=table(['Test','Operating condition','Seed','Failed together','Trials'],'Failure clusters')
    tabs.addTab(correlations,'Correlations')
    tabs.addTab(failed,'Repeated failure combinations')
    def read():
        with campaign.connect() as db:
            return metrics.distributions(db.execute('SELECT name,labels,state,summary FROM cases ORDER BY case_index'))
    def show(index):
        if index<0:
            return
        item=dialog.data[index]
        bars.bins=item['bins']
        bars.setAccessibleDescription('Bin counts '+', '.join(map(str,bars.bins)))
        bars.update()
        notes.setText(f"{item['samples']} measured · Min {item['low']:.5g} · Mean {item['mean']:.5g} · "
                      f"Max {item['high']:.5g} {item['unit']} · Equal-width bins from minimum to maximum")
        fill(correlations,[(name,f'{r:+.4f}',n) for name,r,n in item['correlations']])
    picker.currentIndexChanged.connect(show)
    worker=Task(read,parent)
    def finish():
        if worker.error:
            message.setText(worker.error)
        else:
            dialog.data,clusters=worker.value
            message.setText('Only finite completed measurements are plotted. Tests, conditions and seeds stay separate. '
                            'Use the campaign summary for unresolved runs and joint yield.')
            for row in dialog.data:
                picker.addItem(f"{row['test']} · {row['condition']} · seed {row['seed']} · {row['name']} ({row['unit']})")
            fill(failed,[(name,condition,seed,', '.join(group),count) for (name,condition,seed,group),count in clusters])
        worker.deleteLater()
    worker.finished.connect(finish)
    worker.start()
    parent.distributions=dialog
    dialog.show()


def signals(studio):
    result=studio.result or {}
    if 'rf_network' in result:
        headers=['Frequency (Hz)','S21 (dB)','K','|Δ|','µ','Delay (s)','K and |Δ|']
        data=metrics.two_port(result)
        detail=('Two-port power waves. Stability requires K > 1 and |Δ| < 1 at the sampled frequency. '
                'Delay uses the adjacent S21 phase difference and assumes under 180° phase change per step.')
        name='RF stability and group delay'
    elif 'mixed_signal' in result:
        value,ok=QInputDialog.getText(studio,'Crossing analysis','Analog threshold (V)',text='0.9')
        if not ok:
            return
        headers=['Time (s)','Domain','Signal','Before','After','Edge']
        data=metrics.transitions(result,scalar(value))
        detail='Clocked logic transitions and linearly interpolated analog crossings. This replay does not resolve asynchronous events.'
        name='Mixed-signal event timeline'
    else:
        raise ValueError('Open a completed two-port RF network or mixed-signal run first.')
    dialog=QDialog(studio)
    dialog.resize(960,560)
    dialog.setWindowTitle(name)
    box=QVBoxLayout(dialog)
    label=QLabel(detail)
    label.setWordWrap(True)
    box.addWidget(label)
    grid=table(headers,name)
    box.addWidget(grid)
    rows=data[:10000]
    fill(grid,[[display(x) for x in row] for row in rows])
    label.setText(detail+f' Showing {len(rows)} of {len(data)}. Activate a row to mark the sweep.')
    def focus():
        if studio.result is not result:
            label.setText('Active result changed. Reopen the timeline.')
            return
        i=grid.currentRow()
        if i<0:
            return
        studio.results_dock.show()
        studio.results_tabs.setCurrentIndex(0)
        trace = rows[i][2] if 'mixed_signal' in result else 'S21'
        if trace not in result['traces']:
            trace=next(iter(result['traces']))
        studio.plot.set_result(result,[trace])
        studio.plot.add_marker('X',rows[i][0],0,trace)
        studio.plot.update()
    grid.itemActivated.connect(lambda *_:studio.guard(focus))
    studio.signal_review=dialog
    dialog.table=grid
    dialog.show()


def couplings(studio,row=None):
    if row is None:
        row=current_row(studio)
    if not row or 'silicon_report' not in row.get('result',{}):
        raise ValueError('Select a completed extracted verification run first.')
    result=row['result']
    from .canvas import Canvas
    from .analog_run_ui import RunInspector
    p=row['job']['project']
    report=result['silicon_report']
    cell=next(c for c in p['cells'] if c['id']==report['cell_id'])
    dialog=QDialog(studio)
    dialog.resize(1030,630)
    dialog.setWindowTitle('Saved layout · Extracted capacitor pairs')
    box=QVBoxLayout(dialog)
    label=QLabel('Verifying the extracted circuit…')
    label.setWordWrap(True)
    label.setTextFormat(Qt.PlainText)
    box.addWidget(label)
    side=QSplitter()
    grid=table(['Subcircuit','Node A','Node B','Sum (fF)'],'Capacitance by node pair')
    side.addWidget(grid)
    view=Canvas('layout')
    view.dark=studio.dark
    view.set_data(clone(cell),p['pdk'])
    side.addWidget(view)
    side.setSizes([430,600])
    side.setChildrenCollapsible(False)
    box.addWidget(side,1)
    choice=QHBoxLayout()
    box.addLayout(choice)
    end=QComboBox()
    end.setAccessibleName('Capacitor endpoint')
    place=QComboBox()
    place.setAccessibleName('Instance of this subcircuit')
    for title,widget in (('Endpoint',end),('Instance',place)):
        choice.addWidget(QLabel(title))
        choice.addWidget(widget,1)
    tools=QHBoxLayout()
    box.addLayout(tools)
    def overlay():
        dialog.inspector=RunInspector(studio,row)
        dialog.inspector.show()
        dialog.inspector.overlay()
    def ask():
        i=grid.currentRow()
        if i<0:
            return
        name,a,b,value=dialog.rows[i]
        panel=studio.ask_about(row=row)
        if panel:
            panel.note.setText(f"Compare schematic and extracted margins. The checked deck lists {value:.6g} fF "
                f"between {a} and {b} in {name}. What evidence would link this to the observed shift? "
                "Propose a reversible simulation to distinguish causes.")
    def open_live():
        spot=dialog.endpoint
        if spot is None:
            raise ValueError('Choose an endpoint that is highlighted here first.')
        if studio.project['id']!=p['id']:
            raise ValueError('Open the project of this saved run first.')
        studio.go_to_net(spot['net'],root=spot['cell_id'],design=design_digest(p),layout=True)
        studio.raise_()
        studio.activateWindow()
    for title,fn in [('Show net in open design',open_live),('Overlay measured waveforms',overlay),('Ask about this pair…',ask)]:
        button=QPushButton(title)
        button.clicked.connect(lambda checked=False,fn=fn:studio.guard(fn))
        tools.addWidget(button)
        if fn is open_live:dialog.live=button
    NOTE=' · Values are literal capacitor sums. A large value alone does not establish causation.'
    dialog.endpoint=None
    def select_pair():
        """Offer both ends and every recorded instance. Choose no instance for the user."""
        i=grid.currentRow()
        if not 0<=i<len(dialog.pairs):
            return
        pair=dialog.pairs[i]
        for widget in (end,place):
            widget.blockSignals(True)
            widget.clear()
        for title,item in zip('AB',pair['endpoints']):
            end.addItem(f"{title} · {item['node']}",item)
        paths=pair['instance_paths']
        if len(paths)>1:
            place.addItem(f"Choose one of {len(paths)}{'' if pair['paths_complete'] else ' or more'}…",None)
        for path in paths:
            place.addItem(' / '.join(path) or 'Top of the extracted circuit',path)
        place.setEnabled(len(paths)>1)
        # Start on the end that can be shown when the other one cannot.
        end.setCurrentIndex(next((k for k in (0,1) if target(pair,pair['endpoints'][k])[1]),0))
        for widget in (end,place):
            widget.blockSignals(False)
        locate()
    def target(pair,item):
        """Return the saved cell, the exact net to highlight, and the reason for none."""
        owner=next((c for c in p['cells'] if c['name']==pair['subcircuit']),None)
        node=item['node']
        if item['state']!='exact':
            return owner,'',item['reason']
        if owner is None:
            return None,'','This subcircuit is not a cell of the saved project.'
        if node in ('0','gnd'):
            return owner,'','Ground is not one layout net.'
        found=resolve_net(p,owner['id'],node,[])
        if found['state']=='exact' or any(s.get('net')==node for s in owner['shapes']):
            return owner,node,''
        return owner,'','No net of that name is in the saved cell.'
    def locate():
        i=grid.currentRow()
        item=end.currentData()
        if not 0<=i<len(dialog.pairs) or item is None:
            return
        pair=dialog.pairs[i]
        owner,net,reason=target(pair,item)
        shown=owner or cell
        # Always redraw, so an earlier highlight never outlives its endpoint.
        view.set_data(clone(shown),p['pdk'],[],net)
        view.fit()
        path=place.currentData()
        dialog.endpoint=dict(node=item['node'],subcircuit=pair['subcircuit'],cell_id=owner['id'],net=net,instance_path=path,
                             capacitance_fF=pair['capacitance_fF'],run=row.get('id',''),extraction_sha256=dialog.sha256) if net else None
        where=''
        if net and len(pair['instance_paths'])>1:
            where=f" in {' / '.join(path)}" if path else f", shared by {len(pair['instance_paths'])} instances"
        label.setText((f"Highlighting {net}{where}" if net else f"{item['node']} is not highlighted. {reason}")+NOTE)
    grid.itemSelectionChanged.connect(select_pair)
    end.currentIndexChanged.connect(lambda *_:locate())
    place.currentIndexChanged.connect(lambda *_:locate())
    dialog.pairs=[]
    dialog.table,dialog.end,dialog.place,dialog.view,dialog.label=grid,end,place,view,label
    worker=Task(lambda:metrics.capacitor_records(result,250),studio)
    def complete():
        if worker.error:
            label.setText(worker.error)
        else:
            record=worker.value
            dialog.sha256=record['sha256']
            dialog.pairs=record['pairs']
            dialog.rows=[(r['subcircuit'],*(e['node'] for e in r['endpoints']),r['capacitance_fF']) for r in dialog.pairs]
            label.setText(f"{len(dialog.pairs)} of {record['pair_count']} pairs shown, largest first. "
                          f"All pairs add to {record['total_fF']:.4g} fF. Select a row to locate an exact net.")
            fill(grid,[(name,a,b,display(v)) for name,a,b,v in dialog.rows])
            view.fit()
        worker.deleteLater()
    worker.finished.connect(complete)
    worker.start()
    studio.parasitic_review=dialog
    dialog.show()
