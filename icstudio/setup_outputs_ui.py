"""Pick voltage and fixture branch signals on the saved-analysis schematic."""
import json
from PySide6.QtCore import Qt,Signal
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QLabel,QComboBox,QTableWidgetItem,QSplitter)
from .canvas import Canvas
from .analog_widgets import actions,table
from .model import clone


class ProbeCanvas(Canvas):
    picked=Signal(object)

    def mousePressEvent(self,event):
        if event.button()!=Qt.LeftButton:return super().mousePressEvent(event)
        target=self.wire_target(self.model(event.position()))
        if target:self.picked.emit(target[1])
        event.accept()


class OutputEditor(QWidget):
    fields=('name','expression','unit','min','max')

    def __init__(self,project,cell,rows,analysis,dark=False):
        super().__init__()
        self.project=project;self.analysis=analysis;self.first=None
        layout=QVBoxLayout(self);self.mode=QComboBox();self.mode.addItems(['Voltage','Differential voltage','Voltage-source current'])
        layout.addWidget(self.mode);self.note=QLabel('Select a wire or terminal, or add an expression below.');layout.addWidget(self.note)
        split=QSplitter(Qt.Vertical);layout.addWidget(split,1)
        self.canvas=ProbeCanvas('schematic');self.canvas.dark=dark;split.addWidget(self.canvas)
        self.table=table(['Save','Plot','Name','Expression','Units','Minimum','Maximum'],True);split.addWidget(self.table)
        self.set_cell(cell)
        self.canvas.picked.connect(self.pick);self.mode.currentIndexChanged.connect(self.mode_changed)
        actions(layout,[('Add expression',lambda:self.add({})),('Remove output',self.remove)],lambda fn:fn())
        for row in rows:self.add(row)

    def mode_changed(self):
        self.first=None
        self.note.setText(['Select a wire or terminal.','Select the positive net, then the negative net.',
                           'Select a fixture voltage-source terminal. Positive current enters its + terminal.'][self.mode.currentIndex()])

    def set_cell(self,cell):
        self.first=None;self.cell=cell
        self.canvas.set_data(clone(cell),self.project['pdk']);self.canvas.fit()

    def pick(self,target):
        part=None
        if target[0]=='pin':
            part=next(d for d in self.cell['devices'] if d['id']==target[1]);net=part['nets'][target[2]]
        elif target[0]=='wire':
            net=next(w for w in self.cell.get('wires',[]) if w['id']==target[1]).get('net')
        elif target[0]=='label':
            net=next((l['name'] for l in self.cell.get('labels',[]) if l['id']==target[1]),None)
        else:return
        if not net:return
        mode=self.mode.currentIndex();name=net;unit='V'
        expr='V('+json.dumps(net)+')'
        if mode==2:
            if not part or part['kind']!='V':
                self.note.setText('Select a terminal on a fixture voltage source.');return
            name=part['name'];unit='A';expr='I('+json.dumps(name)+')'
            self.note.setText('Positive current enters '+name+' at its + terminal.')
        elif mode==1:
            if self.first is None:
                self.first=net;self.note.setText('Positive net '+net+' selected. Select the negative net.');return
            name=self.first+' minus '+net;expr='V('+json.dumps(self.first)+') - '+expr;self.first=None
            self.note.setText('Differential voltage: '+name)
        if self.analysis()=='ac':expr='abs('+expr+')'
        self.add(dict(name=name,expression=expr,unit=unit))

    def add(self,output):
        i=self.table.rowCount();self.table.insertRow(i)
        for j,k in enumerate(('save','plot')):
            item=QTableWidgetItem();item.setFlags(Qt.ItemIsSelectable|Qt.ItemIsEnabled|Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if output.get(k,True) else Qt.Unchecked);self.table.setItem(i,j,item)
        for j,k in enumerate(self.fields,2):self.table.setItem(i,j,QTableWidgetItem(str(output.get(k,''))))
        self.table.selectRow(i)

    def remove(self):
        if self.table.currentRow()>=0:self.table.removeRow(self.table.currentRow())

    def rows(self):
        result=[]
        for i in range(self.table.rowCount()):
            row={k:self.table.item(i,j).text().strip() for j,k in enumerate(self.fields,2)}
            row.update({k:self.table.item(i,j).checkState()==Qt.Checked for j,k in enumerate(('save','plot'))})
            for key in ('min','max'):
                if not row[key]:del row[key]
            result.append(row)
        return result
