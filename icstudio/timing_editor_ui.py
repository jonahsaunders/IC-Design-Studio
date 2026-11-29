"""Edit a timing measurement in setup or against a retained waveform."""
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import (QCheckBox,QComboBox,QDialog,QDoubleSpinBox,QGroupBox,
    QHBoxLayout,QLabel,QLineEdit,QSpinBox,QSplitter,QTabWidget,QVBoxLayout,QWidget)
from .analog_widgets import scroll
from .review_controls import content,finish,form,notice
from .timing_editor import KINDS,crossing_markers,decode,expression,threshold
from .wavecalc import evaluate,parse


def combo(items):
    field=QComboBox()
    field.addItems(list(items))
    return field


class ThresholdValue(QDoubleSpinBox):
    def textFromValue(self,value):
        text=super().textFromValue(float(value))
        separator=self.locale().decimalPoint()
        return text.rstrip(self.locale().zeroDigit()).rstrip(separator) if separator in text else text


class LevelRow(QWidget):
    def __init__(self,nets,variables,rail):
        super().__init__()
        self.nets=nets;self.variables=variables
        layout=QVBoxLayout(self);layout.setContentsMargins(0,0,0,0);layout.setSpacing(3)
        row=QHBoxLayout();layout.addLayout(row)
        self.value=ThresholdValue();self.value.setDecimals(9);self.value.setRange(-1e9,1e9)
        self.unit=combo(['V','mV']+(['% of rail'] if nets else [])+(['% of variable'] if variables else []))
        self.reference=QComboBox()
        for widget,label in [(self.value,'Threshold value'),(self.unit,'Threshold units'),(self.reference,'Threshold reference')]:
            widget.setAccessibleName(label)
        row.addWidget(self.value,1);row.addWidget(self.unit);layout.addWidget(self.reference)
        self.unit.currentTextChanged.connect(self.references)
        self.set_level((50,'% of rail',rail) if rail else (.9,'V',''))

    def references(self):
        self.reference.clear()
        self.reference.addItems(self.variables if self.unit.currentText()=='% of variable' else self.nets)
        self.reference.setVisible(self.unit.currentText().startswith('%'))

    def set_level(self,level):
        val,unit,ref=level
        if self.unit.findText(unit)<0:self.unit.addItem(unit)
        self.unit.setCurrentText(unit);self.references()
        if ref and self.reference.findText(ref)<0:self.reference.addItem(ref)
        if ref:self.reference.setCurrentText(ref)
        self.value.setValue(val)

    def text(self):
        return threshold(self.value.value(),self.unit.currentText(),self.reference.currentText())


class TimingDialog(QDialog):
    def __init__(self,parent,project,cell,source=None,definition=None,dark=False):
        super().__init__(parent.window() if parent else None)
        from .setup_outputs_ui import ProbeCanvas
        self.source=source;self.definition=None
        original=definition or {}
        root=content(self,'Timing measurement',(1000,730),sheet=True)
        split=QSplitter();split.setChildrenCollapsible(False);root.addWidget(split,1)
        panel=QWidget();fields=QVBoxLayout(panel);fields.setContentsMargins(0,0,8,0)
        settings_page=scroll(panel);settings_page.setMinimumWidth(290);split.addWidget(settings_page)
        nets=sorted({n for d in (cell or {}).get('devices',[]) for n in d.get('nets',{}).values()} |
                    set((source or {}).get('traces',{})),key=str.casefold)
        if source is not None:nets=sorted(source.get('traces',{}),key=str.casefold)
        variables=sorted((source or {}).get('design_variables',{}) if source is not None else project.get('parameters',{}))
        rail=next((n for n in nets if n.casefold() in ('vdd','vcc','vdda','avdd')),'')
        self.name=QLineEdit(original.get('name','Propagation delay'))
        self.kind=combo(KINDS)
        top=form();fields.addLayout(top);top.addRow('&Name',self.name);top.addRow('&Measurement',self.kind)
        self.groups=[];self.signals=[];self.levels=[];self.directions=[];self.numbers=[]
        for index,title in enumerate(('Trigger','Target')):
            group=QGroupBox(title);fields.addWidget(group);layout=form();group.setLayout(layout)
            signal=combo(nets);direction=combo(('Rising','Falling'));direction.setCurrentIndex(index)
            preferred='vin' if index==0 else 'vout'
            for n in nets:
                if n.casefold()==preferred:signal.setCurrentText(n);break
            level=LevelRow(nets,variables,rail)
            number=QSpinBox();number.setRange(1,200000)
            layout.addRow('Signal',signal);layout.addRow('Edge',direction);layout.addRow('Occurrence',number);layout.addRow('Threshold',level)
            for widget,label in [(signal,'signal'),(direction,'edge'),(number,'occurrence'),(level.value,'threshold value'),
                                 (level.unit,'threshold units'),(level.reference,'threshold reference')]:
                widget.setAccessibleName(title+' '+label)
            self.groups.append(group);self.signals.append(signal);self.levels.append(level);self.directions.append(direction);self.numbers.append(number)
        self.manual=QCheckBox('Edit expression directly');fields.addWidget(self.manual)
        self.raw=QLineEdit();self.raw.setAccessibleName('Timing expression');fields.addWidget(self.raw)
        fields.addStretch()
        self.tabs=QTabWidget();split.addWidget(self.tabs);split.setSizes([415,545]);split.setStretchFactor(1,1)
        self.canvas=None
        if cell:
            page=QWidget();layout=QVBoxLayout(page)
            self.pick_role=combo(('Trigger signal','Target signal'));layout.addWidget(QLabel('Assign schematic selection to'));layout.addWidget(self.pick_role)
            self.pick_role.setAccessibleName('Assign schematic selection to')
            self.canvas=ProbeCanvas('schematic');self.canvas.dark=dark;self.canvas.set_data(cell,project['pdk'])
            self.canvas.picked.connect(lambda target:self.pick_net(self.canvas.net_at_target(target)))
            layout.addWidget(self.canvas,1);self.tabs.addTab(page,'Schematic')
        if source is not None:
            from .plot import WavePlot
            self.plot=WavePlot();self.plot.dark=dark
            self.tabs.addTab(self.plot,'Crossings');self.tabs.setCurrentWidget(self.plot)
        self.tabs.setVisible(bool(self.tabs.count()))
        self.status=notice();root.addWidget(self.status)
        self.apply_button=finish(self,root,'Use Measurement',self.use)
        decoded=decode(original.get('expression',''))
        if decoded:
            kind,signals,levels,indices=decoded;self.kind.setCurrentText(kind)
            for i,(net,level,n) in enumerate(zip(signals,levels,indices)):
                if self.signals[i].findText(net)<0:self.signals[i].addItem(net)
                self.signals[i].setCurrentText(net);self.levels[i].set_level(level)
                self.numbers[i].setValue(abs(n));self.directions[i].setCurrentIndex(0 if n>0 else 1)
        elif original.get('expression'):
            self.manual.setChecked(True);self.raw.setText(original['expression'])
        self.kind.currentTextChanged.connect(self.change_kind)
        for i in range(2):
            for widget in (self.signals[i],self.directions[i],self.levels[i].unit,self.levels[i].reference):
                widget.currentIndexChanged.connect(self.refresh)
            self.levels[i].value.valueChanged.connect(self.refresh);self.numbers[i].valueChanged.connect(self.refresh)
        self.manual.toggled.connect(self.refresh);self.raw.textEdited.connect(self.refresh);self.name.textChanged.connect(self.refresh)
        self.change_kind()
        if self.canvas:self.canvas.fit()

    def showEvent(self,event):
        super().showEvent(event)
        if self.canvas:QTimer.singleShot(0,self.canvas.fit)

    def pick_net(self,net):
        if not net or self.manual.isChecked():return
        i=self.pick_role.currentIndex() if self.kind.currentText()=='Propagation delay' else 0
        if self.signals[i].findText(net)<0:return
        self.signals[i].setCurrentText(net)
        if i==0 and self.kind.currentText()=='Propagation delay':self.pick_role.setCurrentIndex(1)

    def change_kind(self):
        delay=self.kind.currentText()=='Propagation delay'
        if self.name.text() in KINDS:self.name.setText(self.kind.currentText())
        for i,group in enumerate(self.groups):
            group.setTitle(('Trigger','Target')[i] if delay else ('Lower threshold','Upper threshold')[i])
            layout=group.layout()
            layout.setRowVisible(self.signals[i],delay or i==0)
            layout.setRowVisible(self.directions[i],delay)
            layout.setRowVisible(self.numbers[i],delay or i==0)
        if self.canvas:self.pick_role.setEnabled(delay)
        if not delay and not self.manual.isChecked() and self.levels[0].text()==self.levels[1].text():
            self.levels[0].value.setValue(self.levels[0].value.value()*.2)
            self.levels[1].value.setValue(self.levels[1].value.value()*1.8)
        self.refresh()

    def refresh(self):
        manual=self.manual.isChecked()
        self.raw.setReadOnly(not manual)
        for group in self.groups:group.setEnabled(not manual)
        self.kind.setEnabled(not manual)
        if self.canvas:
            first,second=(w.currentText() for w in self.signals)
            labels={first:'Signal'}
            if self.kind.currentText()=='Propagation delay':
                labels={first:'Trigger',second:'Target'} if first!=second else {first:'Trigger and target'}
            self.canvas.measurement_labels={} if manual else labels
            self.canvas.update()
        if self.source is not None:self.plot.set_result(None);self.plot.markers=[]
        try:
            if not self.name.text().strip():raise ValueError('Give the measurement a name.')
            if not manual:
                expr=expression(self.kind.currentText(),[w.currentText() for w in self.signals],
                                [w.text() for w in self.levels],[w.currentText() for w in self.directions],
                                [w.value() for w in self.numbers])
                if self.kind.currentText()!='Propagation delay':
                    left,right=self.levels
                    if left.unit.currentText()==right.unit.currentText() and left.reference.currentText()==right.reference.currentText() and left.value.value()>=right.value.value():
                        raise ValueError('The upper threshold must exceed the lower threshold.')
                self.raw.setText(expr)
            expr=self.raw.text().strip()
            parse(expr)
            msg=''
            if self.source is not None:
                from .wavecalc import SECOND
                value=evaluate(expr,self.source)
                if value.x is not None or value.unit!=SECOND:raise ValueError('Choose a scalar timing measurement in seconds.')
                markers=crossing_markers(expr,self.source)
                if markers:
                    self.plot.set_result(self.source,list(dict.fromkeys(n for n,x,y in markers)))
                    for net,x,y in markers:self.plot.add_marker('X',x,y,net)
                msg=f'{value.real_values()[0]:.7g} s'
            self.status.setText(msg);self.apply_button.setEnabled(True)
        except (ValueError,ArithmeticError) as exc:
            self.status.setText(str(exc));self.apply_button.setEnabled(False)

    def use(self):
        self.refresh()
        if self.apply_button.isEnabled():
            self.definition=dict(name=self.name.text().strip(),expression=self.raw.text().strip(),unit='s')
            self.accept()
