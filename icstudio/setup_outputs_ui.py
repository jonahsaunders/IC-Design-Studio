"""Pick voltage and fixture branch signals on the saved-analysis schematic."""
import json
from PySide6.QtCore import Qt,Signal,QPointF,QRectF
from PySide6.QtGui import QPainter,QPalette,QPen
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QLabel,QComboBox,QTableWidgetItem,QSplitter,QDialog)
from .canvas import Canvas
from .analog_widgets import actions,table
from .model import clone


class ProbeCanvas(Canvas):
    picked=Signal(object)

    def mousePressEvent(self,event):
        if event.button()!=Qt.LeftButton:return super().mousePressEvent(event)
        target=self.wire_target(self.model(event.position()))
        if target:
            if hasattr(self,'measurement_labels'):
                net=self.net_at_target(target[1])
                self.picked_locations=getattr(self,'picked_locations',{})
                if net:self.picked_locations[net]=target[0]
            self.picked.emit(target[1]);self.update()
        event.accept()

    def paintEvent(self,event):
        super().paintEvent(event)
        labels=getattr(self,'measurement_labels',{})
        if not labels or not self.cell:return
        painter=QPainter(self);painter.setRenderHint(QPainter.Antialiasing)
        ink=self.palette().color(QPalette.Text);background=self.palette().brush(QPalette.Base)
        pending=dict(labels)
        nets={d['id']:d['nets'] for d in self.cell['devices']}
        from itertools import chain
        pins=((nets[device].get(terminal),xy) for (device,terminal),xy in self.wire_spatial()[0])
        occupied=[]
        for net,xy in chain(getattr(self,'picked_locations',{}).items(),pins):
            if net not in pending:continue
            point=self.offset+QPointF(*xy)*self.scale
            if not self.rect().contains(point.toPoint()):continue
            caption=pending.pop(net)+' · '+net
            width=painter.fontMetrics().horizontalAdvance(caption)+12
            height=painter.fontMetrics().height()+6
            bounds=QRectF(self.rect()).adjusted(1,1,-1,-1)
            locations=[(point.x()+7,point.y()-height-5),(point.x()-width-7,point.y()-height-5),
                       (point.x()+7,point.y()+5),(point.x()-width-7,point.y()+5)]
            boxes=[QRectF(max(1,min(x,bounds.right()-width)),max(1,min(y,bounds.bottom()-height)),width,height) for x,y in locations]
            box=next((r for r in boxes if not any(r.intersects(other) for other in occupied)),boxes[0])
            occupied.append(box.adjusted(-2,-2,2,2))
            painter.setPen(QPen(ink,1.2));painter.setBrush(background)
            painter.drawEllipse(point,4,4);painter.drawRoundedRect(box,4,4)
            painter.drawText(box,Qt.AlignCenter,caption)
            if not pending:break

    def net_at_target(self,target):
        cell=self.cell
        if not target or not cell:return None
        if target[0]=='pin':
            part=next((d for d in cell['devices'] if d['id']==target[1]),None)
            return part['nets'].get(target[2]) if part else None
        if target[0]=='wire':
            return next((w.get('net') for w in cell.get('wires',[]) if w['id']==target[1]),None)
        if target[0]=='label':
            return next((l['name'] for l in cell.get('labels',[]) if l['id']==target[1]),None)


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
        actions(layout,[('Add timing measurement…',lambda:self.timing(False)),('Edit timing measurement…',lambda:self.timing(True)),('Add expression',lambda:self.add({})),('Remove output',self.remove)],lambda fn:fn())
        for row in rows:self.add(row)

    def timing(self,edit):
        from .timing_editor_ui import TimingDialog
        index=self.table.currentRow()
        if self.analysis()!='tran':
            self.note.setText('Choose a transient analysis to measure timing.');return
        if edit and index<0:
            self.note.setText('Select a timing output to edit.');return
        original=self.rows()[index] if edit else None
        dialog=TimingDialog(self,self.project,self.cell,definition=original,dark=self.canvas.dark)
        if dialog.exec()!=QDialog.Accepted:return
        if edit:
            for col,key in enumerate(('name','expression','unit'),2):
                self.table.item(index,col).setText(dialog.definition[key])
        else:self.add({**dialog.definition,'save':True,'plot':False})

    def mode_changed(self):
        self.first=None
        self.note.setText(['Select a wire or terminal.','Select the positive net, then the negative net.',
                           'Select a fixture voltage-source terminal. Positive current enters its + terminal.'][self.mode.currentIndex()])

    def set_cell(self,cell):
        self.first=None;self.cell=cell
        self.canvas.set_data(clone(cell),self.project['pdk']);self.canvas.fit()

    def pick(self,target):
        net=self.canvas.net_at_target(target)
        if not net:return
        mode=self.mode.currentIndex();name=net;unit='V'
        expr='V('+json.dumps(net)+')'
        if mode==2:
            part=next((d for d in self.cell['devices'] if target[0]=='pin' and d['id']==target[1]),None)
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
