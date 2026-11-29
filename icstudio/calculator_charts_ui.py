"""Specialized waveform charts for the Studio calculator."""
import csv
import math
from pathlib import Path
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPalette
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QFileDialog,
                               QFormLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget)
from .calculator_charts import make_chart
from .model import scalar


class CoordinatePlot(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.chart = None
        self.setMinimumSize(330, 240)
        self.setAccessibleName('Calculator coordinate plot')

    def set_chart(self, chart):
        self.chart = chart
        xs = [x for line in chart.series for x, y in line]
        ys = [y for line in chart.series for x, y in line]
        if chart.grid:
            r = max([math.hypot(x,y) for line in chart.series for x,y in line]+[1. if chart.grid=='smith' else 0.])
            r = 1.03*(r or 1)
            self.limits = (-r, r, -r, r)
        else:
            def bounds(values):
                lo, hi = min(values), max(values)
                pad = (hi-lo)*.04 or max(abs(lo)*.04, 1e-12)
                return lo-pad, hi+pad
            self.limits = (*bounds(xs), *bounds(ys))
        self.setAccessibleDescription(f'{chart.xlabel} against {chart.ylabel}, {len(chart.series)} series and {len(xs)} points.')
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        palette = self.palette()
        p.fillRect(self.rect(), palette.brush(QPalette.Base))
        chart = self.chart
        if chart is None:
            return
        p.setRenderHint(QPainter.Antialiasing)
        area = QRectF(self.rect()).adjusted(62, 24, -22, -43)
        if chart.grid:
            side = min(area.width(), area.height())
            area = QRectF(area.center().x()-side/2, area.center().y()-side/2, side, side)
        lo, hi, bottom, top = self.limits
        def coords(x, y):
            return QPointF(area.left()+(x-lo)/(hi-lo)*area.width(), area.bottom()-(y-bottom)/(top-bottom)*area.height())
        def path(points):
            trace = QPainterPath()
            for i, (x,y) in enumerate(points):
                if i:trace.lineTo(coords(x,y))
                else:trace.moveTo(coords(x,y))
            p.drawPath(trace)
        def circle(radius):
            p.drawEllipse(QRectF(coords(-radius, radius), coords(radius, -radius)))
        grid=palette.color(QPalette.Text);grid.setAlpha(55)
        p.setPen(QPen(grid, 1))
        p.drawRect(area)
        p.save()
        p.setClipRect(area)
        if chart.grid in ('polar','smith'):
            p.drawLine(coords(lo,0), coords(hi,0))
            if chart.grid=='polar':
                for fraction in (.25,.5,.75,1):
                    circle(hi*fraction/1.03)
                for deg in range(30,180,30):
                    dx = hi*math.cos(math.radians(deg));dy = hi*math.sin(math.radians(deg))
                    p.drawLine(coords(-dx,-dy), coords(dx,dy))
            else:
                circle(1)
                for r in (.2,.5,1.,2.,5.):
                    center = r/(r+1); radius = 1/(r+1)
                    p.drawEllipse(QRectF(coords(center-radius,radius),coords(center+radius,-radius)))
                for reactance in (.2,.5,1.,2.,5.):
                    for sign in (-1,1):
                        zs = [complex(0, sign*reactance)]
                        zs.extend(complex(10**(i/24),sign*reactance) for i in range(-96,97))
                        reflection = [(z-1)/(z+1) for z in zs]
                        path([(z.real,z.imag) for z in reflection]+[(1,0)])
        else:
            for i in range(1,5):
                x=lo+(hi-lo)*i/5;y=bottom+(top-bottom)*i/5
                p.drawLine(coords(x,bottom),coords(x,top));p.drawLine(coords(lo,y),coords(hi,y))
        color=palette.color(QPalette.Link)
        if abs(color.lightness()-palette.color(QPalette.Base).lightness())<65:
            color=palette.color(QPalette.Text)
        if len(chart.series)>1:color.setAlpha(195)
        p.setPen(QPen(color, 2 if chart.scatter else 1.4))
        for index,series in enumerate(chart.series):
            if chart.colored:
                hue=(color.hsvHue()+index*137)%360
                p.setPen(QPen(QColor.fromHsv(hue,180,210),1.6))
            if chart.scatter or len(series)==1:
                for x,y in series:p.drawPoint(coords(x,y))
            else:path(series)
        p.restore()
        p.setPen(palette.color(QPalette.Text))
        p.drawText(QRectF(area.left(),area.bottom()+16,area.width(),24),Qt.AlignCenter,chart.xlabel)
        p.save();p.translate(12,area.center().y());p.rotate(-90)
        p.drawText(QRectF(-area.height()/2,-10,area.height(),20),Qt.AlignCenter,chart.ylabel);p.restore()
        for x in (lo,hi):
            point=coords(x,bottom)
            left=max(0,min(point.x()-32,self.width()-66))
            p.drawText(QRectF(left,point.y(),64,18),Qt.AlignCenter,f'{x:.3g}')
        for y in (bottom,top):
            point=coords(lo,y)
            p.drawText(QRectF(point.x()-46,point.y()-9,43,18),Qt.AlignRight|Qt.AlignVCenter,f'{y:.3g}')


class ChartDialog(QDialog):
    def __init__(self, parent, result, expression, signals):
        super().__init__(parent)
        self.setWindowTitle('Calculator charts')
        self.resize(780, 580)
        self.source = result
        root = QVBoxLayout(self);form = QFormLayout();root.addLayout(form)
        self.mode = QComboBox();self.mode.addItems(['XY','Scatter','Polar','Smith','Ideal-clock eye','External-clock eye','Recovered-clock eye'])
        form.addRow('Chart', self.mode)
        self.data = QComboBox();self.data.setEditable(True);self.data.addItems(signals);self.data.setCurrentText(expression)
        self.ref = QComboBox();self.ref.setEditable(True);self.ref.addItems(['x']+signals)
        self.period = QLineEdit('1n')
        self.level = QLineEdit('0.9')
        self.impedance = QLineEdit(str(result.get('settings',{}).get('impedance',50)))
        form.addRow('Y or complex signal',self.data);form.addRow('X or clock signal',self.ref)
        form.addRow('Nominal clock period (s)',self.period);form.addRow('Crossing threshold',self.level)
        form.addRow('Reference resistance for Z (Ω)',self.impedance)
        def choose(mode):
            for field, show in [(self.ref,mode in ('XY','Scatter','External-clock eye')),
                                (self.period,mode in ('Ideal-clock eye','Recovered-clock eye')),(self.level,mode in ('External-clock eye','Recovered-clock eye')),
                                (self.impedance,mode=='Smith')]:
                form.setRowVisible(field,show)
        self.mode.currentTextChanged.connect(choose);choose(self.mode.currentText())
        self.plot=CoordinatePlot();root.addWidget(self.plot,1)
        self.status=QLabel();self.status.setWordWrap(True);root.addWidget(self.status)
        buttons=QDialogButtonBox();root.addWidget(buttons)
        buttons.addButton('Plot',QDialogButtonBox.ActionRole).clicked.connect(self.render)
        self.export_button=buttons.addButton('Export displayed coordinates…',QDialogButtonBox.ActionRole)
        self.export_button.clicked.connect(self.export)
        buttons.addButton(QDialogButtonBox.Close).clicked.connect(self.close)
        self.render()

    def render(self):
        try:
            mode=self.mode.currentText()
            chart=make_chart(self.source,mode,self.data.currentText(),self.ref.currentText(),
                             scalar(self.period.text()) if mode in ('Ideal-clock eye','Recovered-clock eye') else 0.,
                             scalar(self.level.text()) if mode in ('External-clock eye','Recovered-clock eye') else 0.,
                             scalar(self.impedance.text()) if mode=='Smith' else 50.)
            self.plot.set_chart(chart);self.status.setText(self.plot.accessibleDescription())
            self.export_button.setEnabled(True)
        except (ValueError,ArithmeticError) as exc:
            self.plot.chart=None;self.plot.setAccessibleDescription('');self.plot.update()
            self.status.setText(str(exc));self.export_button.setEnabled(False)

    def export(self):
        chart=self.plot.chart
        if chart is None:return
        filename,_=QFileDialog.getSaveFileName(self,'Export chart coordinates','','CSV (*.csv)')
        if filename:
            try:
                with Path(filename).open('w',encoding='utf-8',newline='') as stream:
                    writer=csv.writer(stream);writer.writerow(['series',chart.xlabel,chart.ylabel])
                    for index,series in enumerate(chart.series,1):
                        writer.writerows((index,x,y) for x,y in series)
                self.status.setText('Coordinates exported.')
            except OSError as exc:self.status.setText(str(exc))
