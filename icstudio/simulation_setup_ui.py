"""Open one fixture from its device under test or schematic and run its analyses."""
import json
from PySide6.QtCore import Qt
from PySide6.QtGui import QShortcut,QKeySequence
from PySide6.QtWidgets import (QDialog,QWidget,QVBoxLayout,QLabel,QComboBox,QTabWidget,
    QInputDialog,QTableWidgetItem)
from .analog_widgets import table,actions,label
from .model import clone,design_digest,validate
from .simulation_setup import associated,variable_names,bind_value,commit_fixture


class SimulationSetup(QDialog):
    def __init__(self,studio,cid=None):
        super().__init__(studio)
        self.studio=studio;self.project_id=studio.project['id'];self.origin_cell=cid or studio.cid
        self.setWindowTitle('Simulation setup · '+self.bench_cell()['name']);self.resize(920,670)
        root=QVBoxLayout(self);self.fixtures=QComboBox();root.addWidget(label('&Fixture schematic',self.fixtures));root.addWidget(self.fixtures)
        actions(root,[('Create testbench from cell…',self.create_fixture),('Use this schematic as fixture…',self.adopt),
                      ('Open fixture schematic',self.open_schematic)],self.call)
        self.tabs=QTabWidget();root.addWidget(self.tabs)
        page=QWidget();layout=QVBoxLayout(page);self.tabs.addTab(page,'Analyses')
        self.analyses=table(['Enabled','Analysis','Saved test','Model corner','Temperature (°C)']);layout.addWidget(self.analyses)
        actions(layout,[('Add analysis…',self.add_analysis),('Edit analysis…',self.edit_analysis),
                        ('Select outputs on schematic…',self.outputs)],self.call)
        page=QWidget();layout=QVBoxLayout(page);self.tabs.addTab(page,'Design variables')
        self.variables=table(['Project variable','Value'],True);layout.addWidget(self.variables)
        actions(layout,[('Copy from schematic',self.copy_variables),('Add variable',lambda:self.variable_row('','')),
                        ('Bind fixture load to variable…',self.bind_load),('Save variables',self.save_variables)],self.call)
        self.note=QLabel();self.note.setWordWrap(True);root.addWidget(self.note)
        from .setup_results_ui import FixtureResults
        from .analog_widgets import scroll
        self.history=FixtureResults(self,None);self.history.setWindowFlags(Qt.Widget)
        self.result_page=scroll(self.history);self.tabs.addTab(self.result_page,'Results')
        self.tabs.currentChanged.connect(lambda *_:self.history.refresh() if self.tabs.currentWidget() is self.result_page else None)
        actions(root,[('Netlist and Run',self.run),('Create PVT / sweep plan…',self.plan),('Close',self.close)],self.call,'Netlist and Run')
        self.run_key=QShortcut(QKeySequence('F5'),self);self.run_key.setContext(Qt.WidgetWithChildrenShortcut);self.run_key.activated.connect(lambda:self.call(self.run))
        self.fixtures.currentIndexChanged.connect(self.refresh_analyses)
        self.analyses.itemChanged.connect(self.enabled_changed)
        self.analyses.itemActivated.connect(lambda item:self.call(self.edit_analysis) if item.column()!=0 else None)
        self.refresh();self.load_variables()

    def call(self,fn):
        try:
            if self.studio.project['id']!=self.project_id:raise ValueError('The project changed. Reopen simulation setup.')
            return fn()
        except Exception as exc:self.note.setText(str(exc))

    def bench_cell(self):
        return next(c for c in self.studio.project['cells'] if c['id']==self.origin_cell)

    def refresh(self,preferred=None):
        selected=preferred or self.fixtures.currentData()
        benches=associated(self.studio.project,self.origin_cell)
        if selected:benches+= [b for b in self.studio.project.get('testbenches',[]) if b['bench_cell']==selected]
        ids={b['bench_cell'] for b in benches}
        self.fixtures.blockSignals(True);self.fixtures.clear()
        for cell in self.studio.project['cells']:
            if cell['id'] in ids:self.fixtures.addItem(cell['name'],cell['id'])
        self.fixtures.setCurrentIndex(max(0,self.fixtures.findData(selected)));self.fixtures.blockSignals(False)
        self.refresh_analyses()

    def refresh_analyses(self,*_):
        if self.history.fixture!=self.fixtures.currentData():
            self.history.fixture=self.fixtures.currentData();self.history.reset_detail();self.history.refresh()
        self.rows=[b for b in self.studio.project.get('testbenches',[]) if b['bench_cell']==self.fixtures.currentData()]
        self.analyses.blockSignals(True);self.analyses.setRowCount(len(self.rows))
        for i,b in enumerate(self.rows):
            check=QTableWidgetItem();check.setFlags(Qt.ItemIsEnabled|Qt.ItemIsSelectable|Qt.ItemIsUserCheckable)
            check.setCheckState(Qt.Checked if b.get('setup_enabled',True) else Qt.Unchecked);self.analyses.setItem(i,0,check)
            a=b['analysis']
            for j,v in enumerate([a['type'],b['name'],a.get('corner','nominal'),a.get('temperature',27)],1):
                self.analyses.setItem(i,j,QTableWidgetItem(str(v)))
        self.analyses.blockSignals(False)
        if self.rows:self.analyses.selectRow(0)
        self.note.setText('' if self.rows else 'Create a testbench from this cell or adopt its existing fixture schematic.')

    def enabled_changed(self,item):
        if item.column()!=0:return
        key=self.rows[item.row()]['id'];enabled=item.checkState()==Qt.Checked
        def update():
            from .testbenches import get
            self.studio.commit(lambda p:get(p,key).update(setup_enabled=enabled),'Enable simulation analysis')
            self.refresh_analyses()
        self.call(update)

    def fixture(self):
        key=self.fixtures.currentData()
        if not key:raise ValueError('Create or select a fixture first.')
        return next(c for c in self.studio.project['cells'] if c['id']==key)

    def selected(self):
        index=self.analyses.currentRow()
        if not 0<=index<len(self.rows):raise ValueError('Select an analysis first.')
        from .testbenches import get
        return get(self.studio.project,self.rows[index]['id'])

    def verify_origin(self):
        if design_digest(self.studio.project)!=self.origin:raise ValueError('The circuit changed. Reopen the fixture editor.')

    def create_fixture(self):
        from .ai_testbench import circuit_nets,propose
        from .ai_fixture_ui import FixtureEditor
        if not self.studio.flush_inspector():return
        cell=self.bench_cell();self.origin=design_digest(self.studio.project)
        nets=sorted((set(cell['ports']) or circuit_nets(cell))-{'0'})
        conn={p:{'kind':'ground' if p.lower() in ('vss','gnd','vssa','vssd','0') else 'observe'} for p in cell['ports']}
        probes=[n for n in nets if conn.get(n,{}).get('kind')!='ground'][:64]
        name='tb_'+cell['name'][:53];used={c['name'].casefold() for c in self.studio.project['cells']}
        stem=name;index=1
        while name.casefold() in used:index+=1;name=stem+'_'+str(index)
        dlg=FixtureEditor(self,dict(name=name,analysis={'type':'op'},connections=conn,probes=probes,measurements=[]))
        if dlg.exec()!=QDialog.Accepted:return
        self.verify_origin()
        cells,b,_=propose(self.studio.project,cell,json.dumps(dlg.spec))
        if not cell['ports']:b['setup_origin']=cell['id']
        commit_fixture(self.studio,cells,b)
        self.refresh(b['bench_cell'])

    def adopt(self):
        self.edit_record(None,self.origin_cell)

    def open_schematic(self):
        idx=self.studio.cell_combo.findData(self.fixture()['id'])
        self.studio.cell_combo.setCurrentIndex(idx);self.close()

    def edit_record(self,bench,cid,outputs=False):
        from .testbench_ui import editor
        dlg=editor(self.studio,bench,fixture_id=cid)
        if outputs:dlg.pages.setCurrentWidget(dlg.output_page)
        if dlg.exec()==QDialog.Accepted:self.refresh(cid)

    def add_analysis(self):
        self.edit_record(None,self.fixture()['id'])

    def edit_analysis(self):
        self.edit_record(self.selected(),self.fixture()['id'])

    def outputs(self):
        self.edit_record(self.selected(),self.fixture()['id'],True)

    def variable_row(self,name,value):
        i=self.variables.rowCount();self.variables.insertRow(i)
        for j,v in enumerate((name,value)):self.variables.setItem(i,j,QTableWidgetItem(str(v)))

    def load_variables(self):
        self.variable_origin=clone(self.studio.project.get('parameters',{}))
        self.variables.setRowCount(0)
        for k,v in self.variable_origin.items():self.variable_row(k,v)

    def variable_values(self):
        values={}
        for i in range(self.variables.rowCount()):
            key,val=[self.variables.item(i,j).text().strip() for j in (0,1)]
            if not key or not val or key in values:raise ValueError('Enter a unique variable name and value for each row.')
            values[key]=val
        return values

    def copy_variables(self):
        names=variable_names(self.studio.project,self.fixture()['id'])
        existing={self.variables.item(i,0).text() for i in range(self.variables.rowCount())}
        for name in names:
            if name not in existing:self.variable_row(name,self.studio.project.get('parameters',{}).get(name,''))
        self.note.setText('Schematic design variables: '+(', '.join(names) or 'none referenced'))

    def save_variables(self):
        if self.studio.project.get('parameters',{})!=self.variable_origin:raise ValueError('Variables changed in another editor. Reopen this setup.')
        values=self.variable_values()
        if values=={k:str(v) for k,v in self.variable_origin.items()}:return
        def update(p):
            p['parameters']=values;validate(p)
        self.studio.commit(update,'Save simulation design variables');self.load_variables()

    def bind_load(self):
        self.save_variables()
        cell=self.fixture();loads={d['name']:d['id'] for d in cell['devices'] if d['kind'] in ('R','L','C') and not d.get('native_spice')}
        if not loads:raise ValueError('Add a passive load to the fixture schematic first.')
        part,ok=QInputDialog.getItem(self,'Bind fixture load','Fixture device',list(loads),0,False)
        if not ok:return
        name,ok=QInputDialog.getText(self,'Bind fixture load','Design variable',text=part)
        if ok:
            self.studio.commit(lambda p:bind_value(p,cell['id'],loads[part],name.strip()),'Bind fixture load to variable')
            self.load_variables()

    def enabled(self):
        if not self.studio.flush_inspector():return []
        self.save_variables()
        cid=self.fixture()['id']
        rows=[b for b in self.studio.project.get('testbenches',[]) if b['bench_cell']==cid and b.get('setup_enabled',True)]
        if not rows:raise ValueError('Enable at least one analysis.')
        return rows

    def run(self):
        rows=self.enabled()
        if not rows:return
        jobs=[]
        for b in rows:
            job=self.studio.prepare_simulation({'type':'testbench','testbench':b['id']},'ngspice',cid=b['bench_cell'])
            job['settings']['executable']=job.get('executable','');jobs.append(job)
        self.studio.run_manager.enqueue_many(jobs,self.studio.jobs_dir,[b['name'] for b in rows])
        self.note.setText(f'Queued {len(jobs)} analyses. Open Results to inspect their waveforms.')

    def plan(self):
        rows=self.enabled()
        if not rows:return
        wanted={'bench:'+b['id'] for b in rows}
        workspace=self.studio.open_analog_workspace()
        workspace.tabs.setCurrentIndex(1)
        dlg=workspace.edit()
        dlg.name.setText(self.fixture()['name']+' verification')
        for i,entry in enumerate(dlg.entries):dlg.table.item(i,0).setCheckState(Qt.Checked if entry['id'] in wanted else Qt.Unchecked)
        dlg.raise_()

    def results(self):
        self.tabs.setCurrentWidget(self.result_page);self.history.refresh()
