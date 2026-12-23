"""Signal and function selection, scalar readouts and saved-run measurements."""
import json
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox,QDialog,QFormLayout,QHBoxLayout,QLabel,QPushButton,
                               QTableWidgetItem,QVBoxLayout,QInputDialog)
from .analog_widgets import table
from .wavecalc import evaluate,display_unit
from .wave_functions import SIGNATURES

BASE = {fn:fn+'($)' for fn in ('abs','real','imag','phase','db20','unwrap','sqrt','sin','cos','exp','log',
                                'deriv','integ','fft','min','max','mean','rms','pp','final')}
BASE.update(at='at($, 1e-9)',crossing='crossing($, 0.9, 1)',settling='settling($, 1, 0.01)',
            clip='clip($, 0, 1e-9)')


def signal_expressions(source):
    matrices=source.get('rf_network',{}).get('matrices',{})
    for family,entries in matrices.items():
        for key in entries:
            if len(key)==3 and key[1:].isdigit():yield f'{family}({key[1]}, {key[2]})'
    for group,fn in [('traces','trace' if matrices or source.get('imported_from') else 'V'),('currents','I'),('design_variables','VAR')]:
        for name in source.get(group,{}):
            yield fn+'('+json.dumps(name)+')'
    for path,quantities in source.get('device_operating_point',{}).items():
        for key in ('id','current','gm','gds','vgs','vds','vbs','vth','vdsat','headroom'):
            if quantities.get(key) is not None:yield 'OP('+json.dumps(path)+', '+json.dumps(key)+')'


def add_builder(layout,expressions,source,add,studio):
    form=QFormLayout();layout.addLayout(form)
    inputs=QComboBox();inputs.setAccessibleName('Saved signal or expression')
    inputs.addItem('Use expression in selected row',None)
    for expression in signal_expressions(source):inputs.addItem(expression,expression)
    form.addRow('Input',inputs)
    templates={**BASE,**SIGNATURES}
    function=QComboBox();function.setEditable(True);function.setInsertPolicy(QComboBox.NoInsert)
    from .calculator_templates import expand,slots,validate
    custom=dict(studio.project.get('calculator_templates',{}))
    project_id=studio.project['id']
    def custom_label(name):return 'Saved formula · '+name
    function.addItems(['Signal']+sorted(templates)+[custom_label(k) for k in sorted(custom)]);function.completer().setFilterMode(Qt.MatchContains)
    function.setAccessibleName('Find calculator function');form.addRow('Function',function)
    row=QHBoxLayout();layout.addLayout(row)
    usage=QLabel();usage.setWordWrap(True)
    def describe(name):
        key=name.removeprefix('Saved formula · ')
        usage.setText(custom[key] if name.startswith('Saved formula · ') and key in custom else
                      templates.get(name,'$').replace('$','waveform') if name=='Signal' or name in templates else 'Choose a function from the list.')
    function.currentTextChanged.connect(describe);describe(function.currentText())
    button=QPushButton('Insert in selected row');button.setAutoDefault(False);row.addWidget(button);row.addWidget(usage,1)
    def insert():
        name=function.currentText()
        key=name.removeprefix('Saved formula · ')
        saved=name.startswith('Saved formula · ') and key in custom
        if name!='Signal' and name not in templates and not saved:return
        index=expressions.currentRow()
        if index<0:
            if not expressions.rowCount():add()
            index=0
        base=inputs.currentData() or expressions.item(index,1).text().strip()
        if saved:
            values=[base]
            for number in range(2,slots(custom[key])+1):
                expression,ok=QInputDialog.getText(expressions,'Formula input',f'Expression for input {number}')
                if not ok:return
                values.append(expression)
            try:text=expand(custom[key],values)
            except ValueError as exc:usage.setText(str(exc));return
        else:text=base if name=='Signal' else templates[name].replace('$',base)
        expressions.setItem(index,1,QTableWidgetItem(text));expressions.setCurrentCell(index,1)
    button.clicked.connect(insert)
    save=QPushButton('Save reusable formula…');save.setAutoDefault(False);row.addWidget(save)
    def save_formula():
        if studio.project['id']!=project_id:
            usage.setText('Reopen the calculator for this project.');return
        current=dict(studio.project.get('calculator_templates',{}))
        name,ok=QInputDialog.getText(expressions,'Save reusable formula','Formula name')
        if not ok:return
        if name.strip() in current:
            usage.setText('Choose a new formula name.');return
        expr,ok=QInputDialog.getText(expressions,'Formula definition','Expression with inputs $1 through $8',text='max($1)')
        if not ok:return
        name=name.strip();current[name]=expr.strip()
        try:
            validate(current)
            studio.commit(lambda p:p.update(calculator_templates=current),'Save reusable calculator formula')
        except ValueError as exc:
            usage.setText(str(exc));return
        custom[name]=expr.strip();function.addItem(custom_label(name));function.setCurrentText(custom_label(name))
    save.clicked.connect(save_formula)


def compatible_runs(studio,source):
    if not source.get('project_id') or not source.get('cell_id'):return
    for row in studio.run_manager.rows:
        result=row.get('result') or {}
        if row['state']!='Complete' or not result.get('x'):continue
        if result.get('project_id')!=source.get('project_id') or result.get('cell_id')!=source.get('cell_id'):continue
        if result.get('testbench_id')!=source.get('testbench_id'):continue
        if result.get('settings',{}).get('type')==source.get('settings',{}).get('type'):
            yield row,result


def compare_runs(parent,studio,source,definitions):
    from .test_plans import condition_key,condition_name
    dialog=QDialog(parent);dialog.setWindowTitle('Calculator results across saved runs');dialog.resize(900,500)
    widget=table(['Run','Condition','Expression','Value','Units','Status','Design revision','Engine','Run ID'])
    QVBoxLayout(dialog).addWidget(widget)
    for row,result in compatible_runs(studio,source):
        case=row['job'].get('case',{})
        condition=condition_name(condition_key(case['labels'])) if case.get('kind')=='test_plan' else 'Saved conditions'
        for definition in definitions:
            expression=definition['expression']
            try:
                signal=evaluate(expression,result)
                if signal.x is not None:raise ValueError('Choose a scalar measurement for cross-run comparison.')
                value=signal.real_values()[0];unit=display_unit(expression,signal);status='Evaluated'
            except (ValueError,ArithmeticError) as exc:value=None;unit='';status=str(exc)
            i=widget.rowCount();widget.insertRow(i)
            for j,data in enumerate([row['name'],condition,expression,value,unit,status,result.get('revision'),result.get('engine'),row.get('id')]):
                item=QTableWidgetItem()
                if data is not None:item.setData(Qt.DisplayRole,data)
                widget.setItem(i,j,item)
    if not widget.rowCount():raise ValueError('No retained completed runs match this project, analysis and fixture.')
    widget.setSortingEnabled(True);dialog.show();return dialog


def save_fixture_output(studio,source,definition):
    from .wavecalc import UNITS
    from .model import validate
    owner=source.get('testbench_id')
    if not owner or studio.project.get('id')!=source.get('project_id'):
        raise ValueError('Open a result from a saved testbench in the active project.')
    signal=evaluate(definition['expression'],source)
    signal.real_values()
    unit=display_unit(definition['expression'],signal)
    if unit not in UNITS:raise ValueError('This derived unit cannot yet be saved as a fixture output.')
    def update(project):
        bench=next((b for b in project.get('testbenches',[]) if b['id']==owner),None)
        if bench is None:raise ValueError('The originating testbench no longer exists in this project.')
        row=dict(definition,save=True,plot=signal.x is not None,unit=unit)
        bench.setdefault('outputs',[]).append(row)
        validate(project)
    studio.commit(update,'Save calculator output to testbench')
