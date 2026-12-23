"""Inspect and enqueue individual operating points from the plan's real expansion."""
from tempfile import TemporaryDirectory
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog,QLabel,QVBoxLayout,QAbstractItemView,QPlainTextEdit
from .analog_widgets import table,fill,actions
from .design_ops import parameters
from .plan_sweeps import bindings
from .model import clone,design_digest
from .test_plans import operating_points,iter_prepare,MAX_INTERACTIVE_CASES,validate_plans


def model_sections(project,corner):
    if corner=='RTL':return ''
    includes=project['pdk'].get('simulation',{}).get('includes',[])
    sections=[i.get('sections',{}).get(corner,i.get('section')) for i in includes]
    if any(sections):return ', '.join(dict.fromkeys(section for section in sections if section))
    if project.get('spice',{}).get('version')==1:
        return 'Embedded library sections' if corner=='nominal' else corner
    return 'Model includes' if includes else 'Device models'


class RunPreview(QDialog):
    def __init__(self,parent,plan):
        super().__init__(parent)
        self.studio=parent.studio
        self.project=clone(self.studio.project)
        self.plan=clone(plan)
        validate_plans({**self.project,'test_plans':[self.plan]})
        self.origin=design_digest(self.project)
        self.setWindowTitle('Run preview · '+plan['name'])
        self.resize(940,600)
        layout=QVBoxLayout(self)
        self.note=QLabel();self.note.setWordWrap(True)
        self.points=table(['Point','Test','Model corner','Model sections','Temperature (°C)','Supply (V)','Design variables','Trial'])
        self.points.setSelectionMode(QAbstractItemView.ExtendedSelection)
        rows=[]
        trials=(plan.get('statistics') or {}).get('count',1)
        base={**self.project.get('parameters',{}),**plan.get('variables',{})}
        for trial in range(1,trials+1):
            for entry,corner,temp,voltage,value in operating_points(plan):
                variables=dict(base)
                variables.update(bindings(plan,value))
                resolved=parameters(variables)
                rows.append([len(rows)+1,entry['name'],corner,model_sections(self.project,corner),temp,voltage,
                             ', '.join(f'{k}={v:g}' for k,v in resolved.items()),trial if trials>1 else None])
        fill(self.points,rows)
        layout.addWidget(self.points);layout.addWidget(self.note)
        self.note.setText(f'{len(rows)} simulation points. Select one or more rows to run.')
        if rows:self.points.selectRow(0)
        actions(layout,[('View netlist',self.netlist),('Run selected',self.run),('Close',self.close)],self.call,'Run selected')

    def call(self,fn):
        try:return fn()
        except Exception as exc:self.note.setText(str(exc))

    def jobs(self,netlist=False):
        if not self.studio.flush_inspector():return []
        if design_digest(self.studio.project)!=self.origin:
            raise ValueError('The design or plan changed. Reopen Run preview.')
        selected={index.row()+1 for index in self.points.selectionModel().selectedRows()}
        if not selected:raise ValueError('Select an operating point.')
        if netlist and len(selected)!=1:raise ValueError('Select one point to view its netlist.')
        if len(selected)>MAX_INTERACTIVE_CASES:raise ValueError('Run up to 200 selected points here, or use a resumable campaign.')
        def capture(settings,engine,project,cell):
            return dict(settings=settings,engine=engine,project=project,cell=cell,executable='')
        return list(iter_prepare(self.project,self.plan,capture if netlist else self.studio.prepare_simulation,selected=selected))

    def netlist(self):
        jobs=self.jobs(True)
        if not jobs:return
        job=jobs[0];p=job['project'];settings=job['settings']
        from .testbenches import get,spice_testbench
        from .native_spice import native
        from .native_analysis import deck
        from .interchange import spice
        with TemporaryDirectory() as directory:
            if settings['type']=='testbench':
                text=spice_testbench(p,get(p,settings['testbench']),directory)
            elif settings['type'] in ('op','dc','ac','tran','noise') and job['engine']=='ngspice':
                text=deck(p,job['cell'],settings,directory)[0] if native(p) else spice(p,job['cell'],settings,hierarchical=False)
            else:raise ValueError('A pre-run SPICE deck is available for electrical ngspice points. Inspect other engines in the saved run.')
        dlg=QDialog(self);dlg.setWindowTitle('SPICE circuit netlist · '+job['case']['test_name']);dlg.resize(780,540)
        editor=QPlainTextEdit();editor.setReadOnly(True);editor.setPlainText(text)
        QVBoxLayout(dlg).addWidget(editor);self.netlist_dialog=dlg;dlg.show()

    def run(self):
        jobs=self.jobs()
        if not jobs:return
        self.studio.run_manager.enqueue_many(jobs,self.studio.jobs_dir,
            [j['case']['test_name']+' · point '+str(j['case']['index']) for j in jobs])
        self.parent().refresh()
        self.parent().runs.setCurrentIndex(self.parent().runs.findData(jobs[0]['case']['group']))
        self.accept()
