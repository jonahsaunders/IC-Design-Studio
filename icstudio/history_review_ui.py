"""Review a sweep or compare two immutable fixture histories."""
from PySide6.QtCore import Qt, Signal, QPointF, QRectF
from PySide6.QtGui import QPainter,QPalette,QPen
from PySide6.QtWidgets import (QComboBox,QDialog,QDialogButtonBox,QHBoxLayout,QLabel,
    QPushButton,QSplitter,QTabWidget,QVBoxLayout,QWidget)
from .analog_widgets import fill
from .calculator_charts import Chart
from .calculator_charts_ui import CoordinatePlot
from .history_analysis import compared_points,histories,label_text,measures,reduce_points,snapshot_changes
from .review_controls import content,form,heading,notice,result_table


class PointPlot(CoordinatePlot):
    picked=Signal(int)
    opened=Signal(int)

    def screen_point(self,x,y):
        box=QRectF(self.rect()).adjusted(62,24,-22,-43)
        lo,hi,bottom,top=self.limits
        return QPointF(box.left()+(x-lo)/(hi-lo)*box.width(),box.bottom()-(y-bottom)/(top-bottom)*box.height())

    def paintEvent(self,event):
        super().paintEvent(event)
        if not self.chart:return
        painter=QPainter(self);painter.setRenderHint(QPainter.Antialiasing)
        ink=self.palette().color(QPalette.Text)
        painter.setPen(QPen(ink,1.5))
        for row,x,y in self.rows:
            center=self.screen_point(x,y)
            painter.setBrush(self.palette().brush(QPalette.Base) if row in self.partial else ink)
            painter.drawEllipse(center,3.5,3.5)
            if row==self.selected:
                painter.setBrush(Qt.NoBrush);painter.drawEllipse(center,6.5,6.5)

    def hit(self,pos):
        if not self.chart or not getattr(self,'rows',[]):return None
        def distance(row):
            _,x,y=row
            pixel=self.screen_point(x,y)
            return (pixel.x()-pos.x())**2+(pixel.y()-pos.y())**2
        row=min(self.rows,key=distance)
        return row[0] if distance(row)<=16**2 else None

    def mousePressEvent(self,event):
        i=self.hit(event.position())
        if i is not None:self.picked.emit(i)
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self,event):
        i=self.hit(event.position())
        if i is not None:self.opened.emit(i)
        super().mouseDoubleClickEvent(event)


def options(widget,items,preferred=None):
    widget.blockSignals(True);widget.clear()
    for title,value in items:widget.addItem(str(title),value)
    index=next((i for i in range(widget.count()) if widget.itemData(i)==preferred),0)
    widget.setCurrentIndex(index if widget.count() else -1)
    widget.blockSignals(False)


def choices(layout,*pairs):
    for text,widget in pairs:
        widget.setAccessibleName(text)
        label=QLabel(text);label.setBuddy(widget);layout.addWidget(label);layout.addWidget(widget,1)


class HistoryReview(QDialog):
    def __init__(self,parent,studio,fixture,*,comparison=False,run_id=None,metric_name='',expr=''):
        super().__init__(parent)
        self.studio=studio;self.data=histories(studio.run_manager.rows,studio.project['id'],fixture)
        self.initial_metric=metric_name;self.expression=expr;self.summary=[];self.details=[];self.diffs=[]
        root=content(self,'Testbench histories',(1000,720))
        self.tabs=QTabWidget();root.addWidget(self.tabs,1)
        page=QWidget();v=QVBoxLayout(page);self.tabs.addTab(page,'Sweep measurements')
        self.campaign=QComboBox();self.test=QComboBox();row=QHBoxLayout();v.addLayout(row)
        choices(row,('History',self.campaign),('Test',self.test))
        self.measurement=QComboBox();self.measurement.setEditable(True);self.measurement.setInsertPolicy(QComboBox.NoInsert)
        self.operation=QComboBox();self.operation.addItems(['Maximum','Minimum','Mean'])
        row=QHBoxLayout();v.addLayout(row);choices(row,('Measurement',self.measurement),('Statistic',self.operation))
        self.axis=QComboBox();self.over=QComboBox();self.fixed=QComboBox()
        row=QHBoxLayout();v.addLayout(row);choices(row,('Horizontal axis',self.axis),('Reduce over',self.over),('Fixed conditions',self.fixed))
        split=QSplitter(Qt.Vertical);v.addWidget(split,1)
        self.plot=PointPlot();self.plot.setMinimumHeight(145);split.addWidget(self.plot)
        self.results=result_table(['Coordinate','Value','Unit','Responsible condition','Coverage']);split.addWidget(self.results)
        self.members=result_table(['Condition','Run','Value','Status','Details']);split.addWidget(self.members)
        for table,count in [(self.results,3),(self.members,2)]:
            table.setMinimumHeight(table.horizontalHeader().sizeHint().height()+count*table.verticalHeader().defaultSectionSize()+6)
        split.setChildrenCollapsible(False);split.setSizes([195,145,105])
        self.inspect=QPushButton('Open waveform');self.inspect.clicked.connect(self.open_member);v.addWidget(self.inspect,0,Qt.AlignRight)
        self.page_compare=QWidget();v=QVBoxLayout(self.page_compare);self.tabs.addTab(self.page_compare,'Compare revisions')
        self.before=QComboBox();self.after=QComboBox();row=QHBoxLayout();v.addLayout(row)
        choices(row,('Baseline',self.before),('Candidate',self.after))
        self.compare_table=result_table(['Measurement','Test / condition','Baseline','Candidate','Change','Units','Status','Definition'])
        split=QSplitter(Qt.Vertical);v.addWidget(split,1);split.addWidget(self.compare_table)
        self.changes=result_table(['Setup or model change','Baseline','Candidate']);split.addWidget(self.changes);split.setSizes([360,150])
        row=QHBoxLayout();v.addLayout(row);row.addStretch()
        self.old_button=QPushButton('Open baseline waveform');self.new_button=QPushButton('Open candidate waveform')
        for side,button in [('before',self.old_button),('after',self.new_button)]:
            row.addWidget(button);button.clicked.connect(lambda checked=False,side=side:self.open_side(side))
        self.status=notice();root.addWidget(self.status)
        close=QDialogButtonBox(QDialogButtonBox.Close);root.addWidget(close);close.rejected.connect(self.close)
        groups=[(h.name,i) for i,h in enumerate(self.data)]
        selected=next((i for i,h in enumerate(self.data) if any(p.run and p.run['id']==run_id for p in h.points.values())),len(groups)-1)
        options(self.campaign,groups,selected);options(self.before,groups,max(0,selected-1));options(self.after,groups,selected)
        self.campaign.currentIndexChanged.connect(self.choose_history);self.test.currentIndexChanged.connect(self.choose_test)
        self.axis.currentIndexChanged.connect(self.choose_axis);self.over.currentIndexChanged.connect(self.choose_slice)
        self.fixed.currentIndexChanged.connect(self.calculate);self.measurement.activated.connect(self.calculate)
        self.measurement.lineEdit().editingFinished.connect(self.calculate);self.operation.currentIndexChanged.connect(self.calculate)
        self.results.itemSelectionChanged.connect(self.choose_result);self.members.itemSelectionChanged.connect(self.enable_member)
        self.members.itemActivated.connect(lambda *_:self.open_member())
        self.plot.picked.connect(self.results.selectRow);self.plot.opened.connect(self.open_winner)
        self.before.currentIndexChanged.connect(self.compare);self.after.currentIndexChanged.connect(self.compare)
        self.compare_table.itemSelectionChanged.connect(self.choose_diff)
        self.tabs.currentChanged.connect(self.tab_changed)
        self.tabs.setCurrentIndex(int(comparison));self.tab_changed()

    def tab_changed(self):
        if self.tabs.currentIndex()==0:self.choose_history()
        else:self.compare()

    def choose_history(self):
        i=self.campaign.currentIndex()
        self.points=list(self.data[i].points.values()) if i>=0 else []
        names={}
        for point in self.points:
            if point.test not in names:
                b=next(t for t in point.job['project']['testbenches'] if t['id']==point.test[0])
                names[point.test]=b['name']
        self.test_keys=list(names);options(self.test,[(names[k],i) for i,k in enumerate(names)])
        self.choose_test()

    def choose_test(self):
        self.selected_points=[p for p in self.points if self.test_keys and p.test==self.test_keys[self.test.currentIndex()]]
        keys=list(measures(self.selected_points[0])) if self.selected_points else []
        self.metric_keys=keys
        options(self.measurement,[(k[0],i) for i,k in enumerate(keys)],next((i for i,k in enumerate(keys) if k[0]==self.initial_metric),0))
        if self.expression:self.measurement.setEditText(self.expression)
        names=sorted({k for p in self.selected_points for k in p.labels if k!='seed'})
        names.sort(key=lambda k:(not k.startswith('variable '),len({p.labels.get(k) for p in self.selected_points})<2))
        self.axes=names
        options(self.axis,[(k,k) for k in names]);self.choose_axis()

    def choose_axis(self):
        x=self.axis.currentText();keys=[k for k in self.axes if k!=x]
        options(self.over,[('All other axes','*')]+[(k,k) for k in keys],self.over.currentData())
        self.choose_slice()

    def choose_slice(self):
        axis=self.axis.currentText();over=self.over.currentData();self.slices={}
        for p in self.selected_points:
            fixed=tuple(sorted((k,v) for k,v in p.labels.items() if over!='*' and k not in (axis,over)))
            self.slices.setdefault(fixed,[]).append(p)
        self.slice_keys=list(self.slices)
        options(self.fixed,[(label_text(dict(k)) if k else 'All',i) for i,k in enumerate(self.slices)])
        self.calculate()

    def calculate(self):
        self.summary=[];self.plot.chart=None;self.plot.rows=[];self.plot.partial=set();self.plot.selected=-1;self.plot.update()
        ix=self.measurement.currentIndex();name=self.measurement.currentText().strip()
        key=self.metric_keys[ix] if 0<=ix<len(self.metric_keys) and self.metric_keys[ix][0]==name else (name,'expression')
        if name and self.slice_keys:
            pts=self.slices[self.slice_keys[self.fixed.currentIndex()]]
            self.summary=reduce_points(pts,key,self.axis.currentText(),self.operation.currentText())
        rows=[];series=[];segment=[]
        for i,r in enumerate(self.summary):
            if r['status'].startswith('Partial'):self.plot.partial.add(i)
            winners=' · '.join(label_text(p.labels) for p in r['winners'])
            rows.append([r['x'],r['value'],r['unit'],winners,r['status']])
            if r['value'] is None:
                if segment:series.append(segment);segment=[]
            else:
                x=r['x'] if isinstance(r['x'],(float,int)) else i
                segment.append((x,r['value']));self.plot.rows.append((i,x,r['value']))
        if segment:series.append(segment)
        if series:
            self.plot.set_chart(Chart(series,self.axis.currentText(),name+' ('+self.summary[self.plot.rows[0][0]]['unit']+')'))
        fill(self.results,rows)
        if rows:self.results.selectRow(0)
        self.choose_result()
        message=''
        if not rows:message='Select a retained test and scalar measurement.'
        elif any(r['status'].startswith('Partial') for r in self.summary):
            message='Partial values use the completed measurements shown below.'
        elif self.campaign.currentIndex()>=0 and not self.data[self.campaign.currentIndex()].planned:
            message='Coverage includes retained runs. A complete planned condition list is unavailable.'
        self.status.setText(message)

    def choose_result(self):
        i=self.results.currentRow();self.plot.selected=i;self.plot.update()
        self.details=self.summary[i]['details'] if 0<=i<len(self.summary) else []
        fill(self.members,[[label_text(p.labels),p.run['name'] if p.run else None,v,state,error] for p,v,state,error in self.details])
        if self.details:
            winners=self.summary[i]['winners']
            ix=next((j for j,d in enumerate(self.details) if any(d[0] is p for p in winners)),0)
            self.members.selectRow(ix)
        self.enable_member()

    def enable_member(self):
        i=self.members.currentRow()
        self.inspect.setEnabled(0<=i<len(self.details) and self.has_wave(self.details[i][0]))

    @staticmethod
    def has_wave(p):
        return bool(p and p.run and (p.run.get('result') or {}).get('x'))

    def open_winner(self,row):
        self.results.selectRow(row)
        if self.summary[row]['winners']:self.open_member()

    def open_member(self):
        i=self.members.currentRow()
        if 0<=i<len(self.details):self.open_point(self.details[i][0],self.measurement.currentText())

    def open_point(self,point,name):
        if not self.has_wave(point):return
        from .analog_run_ui import RunInspector
        self.viewer=RunInspector(self.studio,point.run)
        self.viewer.show()
        definition=next((r[0] for k,r in measures(point).items() if k[0]==name),None)
        if not definition:definition={'name':name,'expression':name}
        self.viewer.call(lambda:self.viewer.focus_requirement(definition))

    def compare(self):
        a,b=self.before.currentIndex(),self.after.currentIndex()
        self.diffs=list(compared_points(self.data[a],self.data[b])) if a>=0 and b>=0 and a!=b else []
        rows=[]
        for d in self.diffs:
            p=d['after'] or d['before'];old,v,st,_=d['old'];new,w,tt,_=d['new']
            bench=next(t for t in p.job['project']['testbenches'] if t['id']==p.test[0])
            ou,nu=old.get('unit',''),new.get('unit','')
            rows.append([d['metric'],bench['name']+' · '+label_text(p.labels),v,w,d['delta'],ou+' → '+nu if ou and nu and ou!=nu else ou or nu,st+' → '+tt,d['change']])
        fill(self.compare_table,rows)
        if rows:self.compare_table.selectRow(0)
        self.choose_diff()
        self.status.setText('' if rows else 'Choose two different histories to compare.')

    def choose_diff(self):
        i=self.compare_table.currentRow()
        d=self.diffs[i] if 0<=i<len(self.diffs) else {}
        self.old_button.setEnabled(self.has_wave(d.get('before')));self.new_button.setEnabled(self.has_wave(d.get('after')))
        changes=snapshot_changes(d.get('before'),d.get('after'))
        if d:
            left,right=d['old'][0],d['new'][0]
            for key in sorted(left.keys()|right.keys()):
                if key!='definition' and left.get(key)!=right.get(key):
                    changes.append(('Measurement / '+key,left.get(key),right.get(key)))
        fill(self.changes,changes)

    def open_side(self,side):
        i=self.compare_table.currentRow()
        if 0<=i<len(self.diffs):self.open_point(self.diffs[i][side],self.diffs[i]['metric'])
