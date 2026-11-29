"""Fixture-centered access to native saved analyses and design variables."""
import ast
from .model import clone,validate,NAME


def associated(project,cid):
    benches=project.get('testbenches',[])
    # Entering through a testbench always resumes that particular fixture.
    direct=[b for b in benches if b['bench_cell']==cid]
    return direct or [b for b in benches if b['dut_cell']==cid or b.get('setup_origin')==cid]


def variable_names(project,fixture):
    by={c['id']:c for c in project['cells']}
    found=set()
    def scan(value,local):
        if isinstance(value,dict):
            for item in value.values():scan(item,local)
        elif isinstance(value,list):
            for item in value:scan(item,local)
        elif isinstance(value,str) and value.startswith('{') and value.endswith('}'):
            try:nodes=ast.walk(ast.parse(value[1:-1],mode='eval'))
            except SyntaxError:return
            found.update(node.id for node in nodes if isinstance(node,ast.Name) and node.id not in local)
    seen=set()
    def visit(cid):
        if cid in seen:return
        seen.add(cid)
        cell=by[cid];local=set(cell.get('parameters',{}))
        scan(cell.get('parameters',{}),local)
        for part in cell['devices']:
            for key in ('value','params','source','parameters','model_params','native_spice'):
                scan(part.get(key),local)
            if part['kind']=='X':visit(part['cell'])
    visit(fixture)
    return sorted(found)


def bind_value(project,fixture,device_id,name):
    if not NAME.fullmatch(name) or not name.isidentifier():
        raise ValueError('Enter a variable name usable in an expression, such as CL.')
    cell=next(c for c in project['cells'] if c['id']==fixture)
    if name in cell.get('parameters',{}):raise ValueError('A fixture-local parameter already uses that name.')
    part=next(d for d in cell['devices'] if d['id']==device_id)
    if part['kind'] not in ('R','C','L') or part.get('native_spice'):
        raise ValueError('Select an editable fixture resistor, capacitor or inductor.')
    if name not in project.get('parameters',{}):
        from .design_ops import parameters,value
        scope=parameters(cell.get('parameters',{}),parameters(project.get('parameters',{})))
        project.setdefault('parameters',{})[name]=str(value(part['value'],scope))
    part['value']='{'+name+'}'
    validate(project)


def commit_fixture(studio,cells,bench):
    def apply(project):
        project['cells'].extend(clone(cells))
        project.setdefault('testbenches',[]).append(clone(bench))
        validate(project)
    studio.commit(apply,'Create simulation fixture')
