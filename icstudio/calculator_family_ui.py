"""Choose a campaign, sweep axis and fixed conditions for a family of measurements."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QDialog, QFormLayout, QLabel, QVBoxLayout, QDialogButtonBox, QSpinBox, QCheckBox
from .calculator_charts_ui import CoordinatePlot
from .calculator_family import coordinates, family_chart, slices


class FamilyDialog(QDialog):
    def __init__(self,parent,runs,expressions):
        super().__init__(parent)
        self.setWindowTitle('Calculator sweep families');self.resize(800,600)
        root=QVBoxLayout(self);form=QFormLayout();root.addLayout(form)
        self.campaigns=QComboBox();self.expressions=QComboBox();self.axes=QComboBox();self.fixed=QComboBox();self.mode=QComboBox()
        form.addRow('Saved campaign and test',self.campaigns);form.addRow('Expression',self.expressions)
        form.addRow('Sweep axis',self.axes);form.addRow('Fixed conditions',self.fixed);form.addRow('Display',self.mode)
        self.expressions.setEditable(True);self.expressions.addItems(expressions)
        self.mode.addItems(['Individual curves','Minimum envelope','Maximum envelope','Mean envelope','Group similar waveforms'])
        self.count=QSpinBox();self.count.setRange(2,12);self.count.setValue(2)
        self.normalize=QCheckBox('Ignore differences in offset and amplitude')
        self.clusters=QComboBox();self.cluster_data=[]
        form.addRow('Requested groups',self.count);form.addRow(self.normalize);form.addRow('Show group',self.clusters)
        def change_mode(mode):
            for field in (self.count,self.normalize,self.clusters):form.setRowVisible(field,mode=='Group similar waveforms')
        self.mode.currentTextChanged.connect(change_mode);change_mode(self.mode.currentText())
        self.clusters.currentIndexChanged.connect(self.show_cluster)
        self.plot=CoordinatePlot();root.addWidget(self.plot,1);self.status=QLabel();self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.PlainText);self.status.setTextInteractionFlags(Qt.TextSelectableByMouse);root.addWidget(self.status)
        buttons=QDialogButtonBox(QDialogButtonBox.Close);root.addWidget(buttons)
        buttons.rejected.connect(self.close);buttons.addButton('Plot',QDialogButtonBox.ActionRole).clicked.connect(self.render)
        groups={}
        for row,result in runs:
            case=row['job'].get('case',{})
            if case.get('kind')!='test_plan':continue
            key=(case['group'],case['entry_id'])
            if key not in groups:
                groups[key]=[];self.campaigns.addItem(case['plan_name']+' · '+row['name']+' · '+case['group'][:8],len(groups)-1)
            groups[key].append((row['name'],coordinates(case['labels']),result))
        self.records=list(groups.values())
        self.campaigns.currentIndexChanged.connect(self.choose_campaign)
        self.axes.currentIndexChanged.connect(self.choose_axis)
        self.choose_campaign()

    def choose_campaign(self):
        ix=self.campaigns.currentIndex();rows=self.records[ix] if ix>=0 else []
        self.axes.blockSignals(True);self.axes.clear()
        keys=sorted({k for _,coords,_ in rows for k in coords})
        varying=[k for k in keys if len({coords.get(k) for _,coords,_ in rows})>1]
        self.axes.addItems(varying+[k for k in keys if k not in varying]);self.axes.blockSignals(False)
        self.choose_axis()

    def choose_axis(self):
        ix=self.campaigns.currentIndex()
        groups=slices(self.records[ix],self.axes.currentText()) if ix>=0 else {}
        self.points=list(groups.values());self.fixed.clear()
        for fixed in groups:self.fixed.addItem(', '.join(f'{k}={v}' for k,v in fixed) or 'All points')
        self.render()

    def show_cluster(self):
        ix=self.clusters.currentIndex()
        if 0<=ix<len(self.cluster_data):
            chart,labels=self.cluster_data[ix];self.plot.set_chart(chart);self.status.setText(', '.join(labels))

    def render(self):
        try:
            ix=self.fixed.currentIndex()
            if ix<0:raise ValueError('Run and retain test-plan points to plot a sweep family.')
            expr=self.expressions.currentText()
            if self.mode.currentText()=='Group similar waveforms':
                from .wave_clusters import cluster_curves
                self.cluster_data=cluster_curves(self.points[ix],expr,self.count.value(),self.normalize.isChecked())
                self.clusters.blockSignals(True);self.clusters.clear()
                for i,(_,members) in enumerate(self.cluster_data,1):self.clusters.addItem(f'Group {i} · {len(members)} curves')
                self.clusters.blockSignals(False);self.show_cluster();return
            chart,labels=family_chart(self.points[ix],expr,self.mode.currentText())
            if chart.xlabel=='Sweep coordinate':chart.xlabel=self.axes.currentText()
            self.plot.set_chart(chart)
            self.status.setText(self.plot.accessibleDescription()+('  '+', '.join(labels) if labels else ''))
        except (ValueError,ArithmeticError) as exc:
            self.cluster_data=[];self.clusters.clear()
            self.plot.chart=None;self.plot.setAccessibleDescription('');self.plot.update();self.status.setText(str(exc))
