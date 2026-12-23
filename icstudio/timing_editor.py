"""Graphical timing definitions round-trip through the calculator expression."""
import ast
import json
from .wavecalc import evaluate, parse
from .wave_functions import transition

KINDS={'Propagation delay':'edge_delay','Rise time':'rise_time','Fall time':'fall_time'}


def voltage(name):
    return 'V('+json.dumps(name)+')'


def threshold(value, unit, reference):
    if unit=='V':return format(value,'.12g')
    if unit=='mV':return format(value/1000,'.12g')
    if not reference:raise ValueError('Choose the supply for this percentage.')
    source=('VAR('+json.dumps(reference)+')' if unit=='% of variable' else 'max('+voltage(reference)+')')
    return format(value/100,'.12g')+' * '+source


def expression(kind,nets,levels,edges,occurrences):
    if not nets[0] or kind=='Propagation delay' and not nets[1]:raise ValueError('Choose the required signals.')
    v=voltage(nets[0])
    if kind=='Propagation delay':
        signed=[n if edge=='Rising' else -n for n,edge in zip(occurrences,edges)]
        return f'edge_delay({v}, {levels[0]}, {signed[0]}, {voltage(nets[1])}, {levels[1]}, {signed[1]})'
    return f'{KINDS[kind]}({v}, {levels[0]}, {levels[1]}, {occurrences[0]})'


def net_name(node):
    if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='V' and len(node.args)==1:
        arg=node.args[0]
        if isinstance(arg,ast.Constant) and isinstance(arg.value,str):return arg.value
    raise ValueError('Choose a saved voltage trace.')


def read_level(node):
    if isinstance(node,ast.BinOp) and isinstance(node.op,ast.Mult):
        factor=ast.literal_eval(node.left)
        ref=node.right
        if isinstance(ref,ast.Call) and isinstance(ref.func,ast.Name) and len(ref.args)==1:
            if ref.func.id=='max':return float(factor)*100,'% of rail',net_name(ref.args[0])
            if ref.func.id=='VAR' and isinstance(ref.args[0],ast.Constant) and isinstance(ref.args[0].value,str):
                return float(factor)*100,'% of variable',ref.args[0].value
    return float(ast.literal_eval(node)),'V',''


def decode(expr):
    try:
        root=parse(expr)
        code=root.func.id
        kind=next(title for title,fn in KINDS.items() if fn==code)
        a=root.args
        if len(a)!=(6 if code=='edge_delay' else 4):return None
        nets=[net_name(a[0]),net_name(a[3]) if code=='edge_delay' else net_name(a[0])]
        levels=[read_level(a[1]),read_level(a[4] if code=='edge_delay' else a[2])]
        indices=[ast.literal_eval(a[2] if code=='edge_delay' else a[3]),
                 ast.literal_eval(a[5]) if code=='edge_delay' else 1]
        if any(type(i)!=int or not 1<=abs(i)<=200000 for i in indices) or code!='edge_delay' and indices[0]<1:return None
        return kind,nets,levels,indices
    except (ValueError,TypeError,AttributeError,StopIteration,IndexError,OverflowError):return None


def crossing_markers(expr,source):
    root=parse(expr)
    if not isinstance(root,ast.Call) or root.func.id not in KINDS.values():return []
    fn=root.func.id
    if len(root.args)!=(6 if fn=='edge_delay' else 4):return []
    try:nets=[net_name(root.args[0]),net_name(root.args[3] if fn=='edge_delay' else root.args[0])]
    except ValueError:return []
    args=[evaluate(ast.unparse(node),source) for node in root.args]
    points=transition(fn,args,crossing_points=True)
    return [(next((k for k in source['traces'] if k.casefold()==net.casefold()),net),x,y)
            for net,(x,y) in zip(nets,points)]
