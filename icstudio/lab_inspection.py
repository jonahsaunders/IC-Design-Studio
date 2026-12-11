"""Views over retained results. No live editor mutation or network access."""
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor,QPainter
from PySide6.QtWidgets import (QWidget,QDialog,QVBoxLayout,QHBoxLayout,QPushButton,QInputDialog,
                                QTabWidget,QLabel,QComboBox,QSplitter)
from . import engineering_metrics as metrics
from .verification_center_ui import fill, table, Task
from .verification_service import current_row
from .model import clone,scalar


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
    view.set_data(clone(cell),p['pdk'])
    side.addWidget(view)
    box.addWidget(side)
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
    for title,fn in [('Overlay measured waveforms',overlay),('Ask about this pair…',ask)]:
        button=QPushButton(title)
        button.clicked.connect(lambda checked=False,fn=fn:studio.guard(fn))
        tools.addWidget(button)
    def locate():
        i=grid.currentRow()
        if i<0:
            return
        scope,a,b,_=dialog.rows[i]
        nets={s.get('net') for s in cell['shapes']} | set(cell['ports'])
        selected=next((n for n in (a,b) if n in nets and n!='0'),None) if scope==cell['name'] else None
        view.set_data(clone(cell),p['pdk'],[],selected or '')
        view.fit()
        label.setText(('Highlighting '+selected if selected else 'No exact layout net for this pair')+
                      ' · Values are literal capacitor sums. A large value alone does not establish causation.')
    grid.itemSelectionChanged.connect(locate)
    worker=Task(lambda:metrics.parasitics(result),studio)
    def complete():
        if worker.error:
            label.setText(worker.error)
        else:
            dialog.rows=worker.value
            label.setText(f'{len(dialog.rows)} pairs shown, up to the largest 250. Select a row to locate an exact net.')
            fill(grid,[(name,a,b,display(v)) for name,a,b,v in dialog.rows])
            view.fit()
        worker.deleteLater()
    worker.finished.connect(complete)
    worker.start()
    studio.parasitic_review=dialog
    dialog.show()
