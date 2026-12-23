"""Preview waveform columns and reuse named import mappings across exports."""
import json
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox,QDialog,QFormLayout,QHBoxLayout,QHeaderView,QLabel,
    QLineEdit,QSplitter,QTableWidgetItem,QVBoxLayout,QWidget)
from .import_mapping import AXES,ROLES,SCALES,inferred,inspect_csv,read
from .review_controls import content,finish,heading,notice,result_table
from .wavecalc import unit_name

SETTINGS_KEY='calculator/csvMappingsV1'


def select(values,text=None):
    box=QComboBox();box.addItems(list(values))
    if text is not None:box.setCurrentText(text)
    return box


class ImportPreview(QDialog):
    def __init__(self,parent,path,settings):
        super().__init__(parent)
        self.path=Path(path);self.settings=settings;self.source=None;self.loading=True
        self.fields=inspect_csv(path);self.defaults=inferred(self.fields)
        try:self.profiles=json.loads(settings.value(SETTINGS_KEY,'{}'))
        except (TypeError,ValueError):self.profiles={}
        if not isinstance(self.profiles,dict):self.profiles={}
        root=content(self,'Import waveform data',(830,640),sheet=True)
        root.addWidget(heading(self.path.name))
        row=QHBoxLayout();root.addLayout(row)
        self.profile=select(['From column headings',*sorted(self.profiles)]);self.profile.setAccessibleName('Saved mapping')
        label=QLabel('Saved mapping');label.setBuddy(self.profile);row.addWidget(label);row.addWidget(self.profile,1)
        self.axis=select(self.fields);self.kind=select(AXES);self.unit=QComboBox()
        row=QHBoxLayout();root.addLayout(row)
        for title,w in [('Coordinate',self.axis),('Quantity',self.kind),('Unit',self.unit)]:
            label=QLabel(title);label.setBuddy(w);w.setAccessibleName('Coordinate '+title);row.addWidget(label);row.addWidget(w,1)
        split=QSplitter(Qt.Vertical);root.addWidget(split,1)
        page=QWidget();v=QVBoxLayout(page);v.setContentsMargins(0,0,0,0);v.addWidget(heading('Signal mapping'))
        self.columns=result_table(['CSV column','Representation','Signal name','Unit']);v.addWidget(self.columns);split.addWidget(page)
        self.columns.horizontalHeader().setSectionResizeMode(2,QHeaderView.Stretch)
        page=QWidget();v=QVBoxLayout(page);v.setContentsMargins(0,0,0,0);v.addWidget(heading('Sample preview'))
        self.samples=result_table(['Coordinate']);v.addWidget(self.samples);split.addWidget(page)
        split.setSizes([260,150])
        self.save_name=QLineEdit();self.save_name.setPlaceholderText('Optional name for reuse')
        f=QFormLayout();root.addLayout(f);f.addRow('Save mapping as',self.save_name)
        self.message=notice();root.addWidget(self.message)
        self.import_button=finish(self,root,'Import',self.use)
        self.columns.setRowCount(len(self.fields));self.editors={}
        for i,field in enumerate(self.fields):
            self.columns.setItem(i,0,QTableWidgetItem(field))
            role=select(ROLES);name=QLineEdit();unit=select(SCALES)
            for j,(title,w) in enumerate([('representation',role),('signal name',name),('unit',unit)],1):
                w.setAccessibleName(field+' '+title);self.columns.setCellWidget(i,j,w)
            self.editors[field]=(role,name,unit)
            role.currentIndexChanged.connect(self.refresh);name.editingFinished.connect(self.refresh);unit.currentIndexChanged.connect(self.refresh)
        self.profile.currentIndexChanged.connect(self.apply_profile)
        self.axis.currentIndexChanged.connect(self.refresh);self.kind.currentTextChanged.connect(self.change_units)
        self.unit.currentIndexChanged.connect(self.refresh);self.apply_profile()

    def change_units(self):
        self.unit.blockSignals(True);self.unit.clear();self.unit.addItems(list(AXES[self.kind.currentText()]));self.unit.blockSignals(False)
        self.refresh()

    def apply_profile(self):
        self.loading=True
        name=self.profile.currentText()
        cfg=self.defaults if self.profile.currentIndex()==0 else self.profiles[name]
        required={col['column'] for col in cfg['columns'] if col['role']!='Ignore'}|{cfg['axis']}
        self.missing=sorted(required-set(self.fields))
        self.axis.setCurrentText(cfg['axis']);self.kind.setCurrentText(cfg['kind']);self.change_units();self.unit.setCurrentText(cfg['unit'])
        lookup={col['column']:col for col in cfg['columns']}
        for key,(role,signal,unit) in self.editors.items():
            col=lookup.get(key,dict(role='Ignore',signal=key,unit='V'))
            role.setCurrentText(col['role']);signal.setText(col['signal'])
            if unit.findText(col['unit'])<0:unit.addItem(col['unit'])
            unit.setCurrentText(col['unit'])
        self.save_name.clear();self.loading=False;self.refresh()

    def mapping(self):
        return dict(axis=self.axis.currentText(),kind=self.kind.currentText(),unit=self.unit.currentText(),
                    columns=[dict(column=k,role=r.currentText(),signal=n.text().strip(),unit=u.currentText())
                             for k,(r,n,u) in self.editors.items() if k!=self.axis.currentText()])

    def refresh(self):
        if self.loading:return
        axis=self.axis.currentText()
        for i,(field,(role,signal,unit)) in enumerate(self.editors.items()):
            self.columns.setRowHidden(i,field==axis)
            signal.setEnabled(role.currentText()!='Ignore')
            phase={'Phase (°)':'deg','Phase (rad)':'rad'}.get(role.currentText())
            unit.blockSignals(True)
            if phase:
                if not unit.property('phaseUnit'):unit.setProperty('signalUnit',unit.currentText())
                unit.setCurrentText(phase)
            elif unit.property('phaseUnit'):
                unit.setCurrentText(unit.property('signalUnit') or 'V')
            unit.setProperty('phaseUnit',bool(phase));unit.blockSignals(False)
            unit.setEnabled(role.currentText()!='Ignore' and not phase)
        try:
            if self.missing:raise ValueError('This mapping needs columns absent from this file: '+', '.join(self.missing)+'. Choose another mapping.')
            cfg=self.mapping()
            sample=read(self.path,cfg,preview=6)
            names=list(sample['traces'])
            headings=[sample['x_label']]
            cols=[sample['x']]
            for n in names:
                symbol=unit_name(sample['trace_units'][n])
                headings.append(n+' ('+symbol+')' if symbol and symbol!='1' else n);cols.append(sample['traces'][n])
                if n in sample['phase']:headings.append(n+' phase (°)');cols.append(sample['phase'][n])
            self.samples.setColumnCount(len(cols));self.samples.setHorizontalHeaderLabels(headings);self.samples.setRowCount(len(cols[0]))
            for i,values in enumerate(zip(*cols)):
                for j,value in enumerate(values):self.samples.setItem(i,j,QTableWidgetItem(f'{value:.7g}'))
            missing=sample['magnitude_only']
            self.message.setText('Magnitude only · '+', '.join(missing)+'. Phase and group delay require a phase column or a real/imaginary pair.' if missing else '')
            self.import_button.setEnabled(True)
        except (ValueError,OSError) as exc:
            self.samples.setRowCount(0);self.message.setText(str(exc));self.import_button.setEnabled(False)

    def use(self):
        self.refresh()
        if not self.import_button.isEnabled():return
        try:
            cfg=self.mapping();source=read(self.path,cfg);name=self.save_name.text().strip()
            if name:
                latest=json.loads(self.settings.value(SETTINGS_KEY,'{}'))
                if name in latest and latest[name]!=cfg:raise ValueError('Choose a new name to preserve the existing mapping.')
                latest[name]=cfg;self.settings.setValue(SETTINGS_KEY,json.dumps(latest))
                self.settings.sync()
                if self.settings.status()!=self.settings.Status.NoError:
                    raise ValueError('Could not save this mapping. Clear its name to import without saving it.')
            self.source=source;self.accept()
        except (OSError,ValueError) as exc:self.message.setText(str(exc))
