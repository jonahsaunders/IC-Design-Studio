"""Native forms for reusable testbenches; fixtures remain editable schematics."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QFormLayout,QLineEdit,QComboBox,QCheckBox,QLabel,QTabWidget,QWidget,QTableWidget,QTableWidgetItem,QPushButton,QDialogButtonBox,QHeaderView
from .model import clone,validate
from .testbenches import create


def extraction_editor(seed):
    """Keep the saved electrical fixture and its parasitic model together."""
    from .physical_extraction import EXTRACTION_MODES, normalize_extraction
    options=normalize_extraction(seed.get('physical_extraction'))
    page=QWidget();layout=QVBoxLayout(page);form=QFormLayout();layout.addLayout(form)
    mode=QComboBox();mode.setAccessibleName('Physical extraction model')
    for key,title in EXTRACTION_MODES.items():mode.addItem(title,key)
    mode.setCurrentIndex(mode.findData(options['mode']));form.addRow('Parasitic model',mode)
    fields={}
    for key,title,default in [('section_nm','Maximum RC section (nm)',5000),('coupling_distance_nm','Coupling search distance (nm)',5000),('corner','RC calibration corner','')]:
        field=QLineEdit(str(options.get(key,default)));field.setAccessibleName(title);fields[key]=field;form.addRow(title,field)
    fields['corner'].setPlaceholderText('Follow the testbench model corner')
    note=QLabel();note.setWordWrap(True);layout.addWidget(note);layout.addStretch()
    def changed():
        calibrated=mode.currentData()=='calibrated_rc'
        for field in fields.values():field.setVisible(calibrated);form.labelForField(field).setVisible(calibrated)
        descriptions={
            'capacitance':'Use the locked process extraction deck for capacitance. This mode omits distributed wire resistance.',
            'rc':'Use the locked process extraction deck for distributed resistance and capacitance. Unsupported deck or geometry capabilities stop verification; the flow does not fall back to capacitance only.',
            'calibrated_rc':'Use the project’s explicit interconnect calibration on supported routed geometry. A matching calibration, complete device-to-route mapping and supported topology are required. Process DRC and LVS still run. This model does not establish foundry signoff.'}
        note.setText(descriptions[mode.currentData()])
    def value():
        result={'mode':mode.currentData()}
        if result['mode']=='calibrated_rc':
            result.update({key:field.text().strip() for key,field in fields.items() if key!='corner' or field.text().strip()})
        return normalize_extraction(result)
    mode.currentIndexChanged.connect(changed);changed()
    page.mode=mode;page.fields=fields;page.value=value
    return page


def editor(studio,original=None,*,fixture_id=None,preview=False):
    p=studio.project;choices=[c for c in p['cells'] if len([d for d in c['devices'] if d['kind']=='X'])==1]
    if fixture_id:
        choices=[c for c in choices if c['id']==fixture_id]
    if not choices:raise ValueError('Create a bench schematic containing one circuit instance, supplies and loads first.')
    selected=next((c for c in choices if c['id']==(original or {}).get('bench_cell',studio.cid)),choices[0]);seed=clone(original) if original else create(p,selected['id'],'bench'+str(len(p.get('testbenches',[]))+1))
    dlg=QDialog(studio);dlg.setWindowTitle('Edit saved testbench' if original else 'Save testbench');dlg.resize(1020,760);dlg.setWindowModality(Qt.WindowModal);v=QVBoxLayout(dlg);tabs=QTabWidget();dlg.pages=tabs;v.addWidget(tabs);general=QWidget();g=QVBoxLayout(general);form=QFormLayout();g.addLayout(form);dlg.fields={}
    def field(key,label,value):
        w=QLineEdit(str(value));w.setAccessibleName(label);dlg.fields[key]=w;form.addRow(label,w);return w
    field('name','Name',seed['name']);bench=QComboBox();dlg.bench=bench
    for c in choices:bench.addItem(c['name'],c['id'])
    bench.setCurrentIndex(next(i for i,c in enumerate(choices) if c['id']==selected['id']));form.addRow('Fixture schematic',bench)
    note=QLabel('Edit supplies, stimulus and R/C/L loads in this fixture schematic. Its single circuit instance defines the layout being verified.');note.setWordWrap(True);g.addWidget(note)
    a=seed['analysis'];kind=QComboBox();kind.addItems(['tran','op','ac','dc','noise']);kind.setCurrentText(a['type']);dlg.analysis_type=kind;form.addRow('Analysis',kind)
    for key,label,default in [('corner','Model corner','nominal'),('temperature','Temperature (°C)',27),('step','Transient step','2p'),('stop','Transient stop','8n'),('start','Frequency start (Hz)','10'),('end','Frequency end (Hz)','10G'),('points','Frequency points / decade',100),('source','DC source name','VDD'),('dc_start','DC start','0'),('dc_stop','DC stop','1.8'),('dc_step','DC step','.01'),('noise_source','Noise input voltage source','VIN'),('output','Noise output net',seed['probes'][0])]:field(key,label,a.get(key,default))
    dlg.uic=QCheckBox('Start transient from the initial conditions below (UIC)');dlg.uic.setChecked(a.get('uic',False));form.addRow(dlg.uic)
    dlg.dc_startup=QCheckBox('Settle startup before the DC sweep');dlg.dc_startup.setChecked(a.get('dc_startup',False));form.addRow(dlg.dc_startup)
    def mode():
        typ=kind.currentText()
        for key in ('step','stop','start','end','points','source','dc_start','dc_stop','dc_step','noise_source','output'):
            visible=key in {'tran':['step','stop'],'op':[],'ac':['start','end','points'],'dc':['source','dc_start','dc_stop','dc_step'],'noise':['start','end','points','noise_source','output']}[typ];dlg.fields[key].setVisible(visible);form.labelForField(dlg.fields[key]).setVisible(visible)
        dlg.uic.setVisible(typ=='tran')
        dlg.dc_startup.setVisible(typ=='dc')
    kind.currentTextChanged.connect(mode);mode();tabs.addTab(general,'Analysis and fixture')
    dlg.extraction=extraction_editor(seed);tabs.addTab(dlg.extraction,'Physical extraction')
    from .implementation_views_ui import editor as implementation_editor
    dlg.implementation=implementation_editor(p,seed,bench);tabs.addTab(dlg.implementation,'Circuit implementation')
    from .saved_bench_diagnostics_ui import editor as diagnostics_editor
    dlg.diagnostics=diagnostics_editor(seed,kind,dlg.fields);tabs.addTab(dlg.diagnostics,'Diagnostics')
    page=QWidget();nv=QVBoxLayout(page);nv.addWidget(QLabel('Check the nets to save as waveforms. Blank initial voltage leaves the node unspecified.'));nets=QTableWidget(0,2);nets.setHorizontalHeaderLabels(['Observe net','Initial voltage (V)']);nets.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch);nv.addWidget(nets);dlg.nets=nets;tabs.addTab(page,'Probes and startup')
    def fill_nets():
        c=next(c for c in choices if c['id']==bench.currentData());names=sorted({n for d in c['devices'] for n in d['nets'].values()}-{'0'});nets.setRowCount(len(names))
        for row,n in enumerate(names):
            item=QTableWidgetItem(n);item.setFlags(Qt.ItemIsEnabled|Qt.ItemIsUserCheckable);item.setCheckState(Qt.Checked if n in seed['probes'] else Qt.Unchecked);nets.setItem(row,0,item);nets.setItem(row,1,QTableWidgetItem(str(seed.get('initial_conditions',{}).get(n,''))))
    bench.currentIndexChanged.connect(fill_nets);fill_nets()
    page=QWidget();mv=QVBoxLayout(page);note=QLabel('Frequency checks settled rising-edge periods. Delay averages both inverting transitions. tPLH and tPHL select the output edge separately. Trigger and target thresholds accept a voltage or a supply expression such as VDD/2. Edge numbers start at 1. Range checks every sample in the window. Voltage reads the last sample or the At coordinate. Reference net gives a voltage difference. Current reads a fixture voltage source, positive from + to −; AC uses magnitude. Optional limits fail the measurement when exceeded.');note.setWordWrap(True);mv.addWidget(note)
    keys=['name','kind','node','reference','source','input','threshold','start','stop','at','min','max','trigger_threshold','target_threshold','edge_number'];table=QTableWidget(0,len(keys));table.setHorizontalHeaderLabels(['Name','Measure','Output net','Reference net','Voltage source','Input net','Threshold','Start','Stop','At','Minimum','Maximum','Trigger threshold (V)','Target threshold (V)','Trigger edge #']);table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents);mv.addWidget(table);dlg.measurements=table;records=[]
    def add(m=None):
        if m is None and kind.currentText()=='noise':
            dlg.diagnostics.kind.setCurrentIndex(dlg.diagnostics.kind.findData('noise'))
            m={'name':'measure'+str(table.rowCount()+1),'kind':'input_noise'}
        m=clone(m) if m else {'name':'measure'+str(table.rowCount()+1),'kind':'frequency' if kind.currentText()=='tran' else 'voltage','node':seed['probes'][0],'threshold':'.9'};records.append(m);row=table.rowCount();table.insertRow(row)
        for col,key in enumerate(keys):
            if key=='kind':
                from .saved_bench_diagnostics import MEASUREMENTS
                w=QComboBox();w.addItems(['frequency','delay','tPLH','tPHL','range','voltage','current',*MEASUREMENTS]);w.setCurrentText(m[key]);table.setCellWidget(row,col,w)
            else:table.setItem(row,col,QTableWidgetItem(str(m.get(key,''))))
    for m in seed.get('measurements',[]):add(m)
    row=QHBoxLayout();b=QPushButton('Add measurement');b.clicked.connect(lambda:add());row.addWidget(b);b=QPushButton('Remove selected');row.addWidget(b)
    delay_button=QPushButton('Add inverter delays…');row.addWidget(delay_button)
    delay_button.setEnabled(kind.currentText()=='tran')
    kind.currentTextChanged.connect(lambda typ:delay_button.setEnabled(typ=='tran'))
    def add_delays():
        from PySide6.QtWidgets import QInputDialog
        names=[nets.item(i,0).text() for i in range(nets.rowCount()) if nets.item(i,0).checkState()==Qt.Checked]
        if len(names)<2:
            dlg.error.setText('Save an input and an output under Probes and startup first.');return
        source,ok=QInputDialog.getItem(dlg,'Inverter delays','Input net',names,0,False)
        if not ok:return
        node,ok=QInputDialog.getItem(dlg,'Inverter delays','Output net',[n for n in names if n!=source],0,False)
        if not ok:return
        threshold,ok=QInputDialog.getText(dlg,'Inverter delays','Crossing voltage or expression',text='VDD/2')
        if not ok:return
        existing={table.item(i,0).text().casefold() for i in range(table.rowCount())}
        for name in ('tPLH','tPHL'):
            title=name;index=1
            while title.casefold() in existing:index+=1;title=name+'_'+str(index)
            add(dict(name=title,kind=name,input=source,node=node,trigger_threshold=threshold,target_threshold=threshold,edge_number=1))
    delay_button.clicked.connect(add_delays)
    def remove():
        i=table.currentRow()
        if i>=0:table.removeRow(i);records.pop(i)
    b.clicked.connect(remove);row.addStretch();mv.addLayout(row);tabs.addTab(page,'Measurements')
    from .setup_outputs_ui import OutputEditor
    dlg.output_page=OutputEditor(p,selected,seed.get('outputs',[]),kind.currentText,getattr(studio,'dark',False))
    tabs.addTab(dlg.output_page,'Outputs')
    bench.currentIndexChanged.connect(lambda:dlg.output_page.set_cell(next(c for c in choices if c['id']==bench.currentData())))
    error=QLabel();error.setWordWrap(True);error.setProperty('role','error');v.addWidget(error);dlg.error=error;buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel);dlg.buttons=buttons;v.addWidget(buttons)
    def save():
        try:
            error.setText('')
            if not studio.flush_inspector():return
            t=clone(seed);t['name']=dlg.fields['name'].text().strip();c=next(c for c in choices if c['id']==bench.currentData());instance=next(d for d in c['devices'] if d['kind']=='X');t.update(bench_cell=c['id'],dut_cell=instance['cell'],dut_instance=instance['id'])
            typ=kind.currentText();active={'corner','temperature'}|set({'tran':['step','stop'],'op':[],'ac':['start','end','points'],'dc':['source','dc_start','dc_stop','dc_step'],'noise':['start','end','points','noise_source','output']}[typ]);t['analysis']={k:w.text().strip() for k,w in dlg.fields.items() if k in active};t['analysis'].update(type=typ,uic=dlg.uic.isChecked() if typ=='tran' else False)
            if typ in ('ac','noise'):t['analysis']['points']=int(t['analysis']['points'])
            if typ=='dc':t['analysis']['dc_startup']=dlg.dc_startup.isChecked()
            diagnostic=dlg.diagnostics.value()
            if diagnostic:t['analysis']['diagnostic']=diagnostic
            t['physical_extraction']=dlg.extraction.value()
            if dlg.implementation.value():t['implementation_view']=dlg.implementation.value()
            else:t.pop('implementation_view',None)
            t['probes']=[nets.item(i,0).text() for i in range(nets.rowCount()) if nets.item(i,0).checkState()==Qt.Checked];t['initial_conditions']={nets.item(i,0).text():nets.item(i,1).text().strip() for i in range(nets.rowCount()) if nets.item(i,1).text().strip()};t['measurements']=[]
            for row in range(table.rowCount()):
                m=clone(records[row])
                for col,key in enumerate(keys):
                    value=table.cellWidget(row,col).currentText() if key=='kind' else table.item(row,col).text().strip()
                    if value:m[key]=value
                    else:m.pop(key,None)
                t['measurements'].append(m)
            outputs=dlg.output_page.rows()
            if outputs or 'outputs' in seed:t['outputs']=outputs
            if original and next((v for v in studio.project.get('testbenches',[]) if v['id']==original['id']),None)!=seed:
                raise ValueError('This testbench changed. Reopen it before saving.')
            q=clone(studio.project);q['testbenches']=[b for b in q.get('testbenches',[]) if b['id']!=t['id']]+[t]
            if dlg.implementation.pending:q.setdefault('implementation_views',[]).extend(clone(dlg.implementation.pending))
            validate(q)
            def install(p):
                p['testbenches']=q['testbenches']
                if 'implementation_views' in q:p['implementation_views']=q['implementation_views']
            studio._selected_testbench=t['id'];studio.commit(install,'Save testbench');dlg.accept()
            if not fixture_id:studio.open_testbenches()
        except Exception as e:error.setText(str(e))
    if preview:return dlg
    buttons.accepted.connect(save);buttons.rejected.connect(dlg.reject);studio._testbench_dialog=dlg;dlg.show();return dlg
