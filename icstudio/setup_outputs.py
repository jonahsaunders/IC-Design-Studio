"""Named schematic outputs shared by the saved fixture, netlister and results."""
import ast
from .model import scalar
from .wavecalc import UNITS, evaluate, parse, unit_name


def signals(expression):
    for node in ast.walk(parse(expression)):
        if isinstance(node, ast.Call) and node.func.id in ('V','I','trace'):
            if len(node.args) != 1 or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                raise ValueError('Select a signal or use a quoted signal name.')
            yield node.func.id, node.args[0].value


def validate(rows, bench, nets, voltage_sources):
    if not isinstance(rows,list) or len(rows)>100:
        raise ValueError('Use up to 100 named outputs per analysis.')
    names = {m['name'].casefold() for m in bench.get('measurements',[])}
    for row in rows:
        name = row.get('name','').strip()
        if not name or len(name)>120 or name.casefold() in names:
            raise ValueError('Give each output and measurement a distinct name.')
        names.add(name.casefold())
        if type(row.get('save')) is not bool or type(row.get('plot')) is not bool:
            raise ValueError('Choose Save and Plot for each output.')
        if not row['save'] and (row['plot'] or any(k in row for k in ('min','max'))):
            raise ValueError('Enable Save for plotted outputs and limits.')
        if row.get('unit','') not in UNITS:
            raise ValueError('Choose a supported output unit.')
        if 'min' in row and 'max' in row and scalar(row['min'])>scalar(row['max']):
            raise ValueError('The lower limit exceeds the upper limit.')
        for key in ('min','max'):
            if key in row:scalar(row[key])
        for kind, signal in signals(row['expression']):
            available = voltage_sources if kind=='I' else nets
            if kind!='trace' and signal.casefold() not in {n.casefold() for n in available}:
                raise ValueError('Unknown fixture signal: '+signal)


def evaluate_output(row,result):
    measured = dict(name=row['name'], kind='output', unit=row.get('unit',''), status='failed')
    try:
        signal = evaluate(row['expression'], result)
        if signal.unit != UNITS[measured['unit']]:
            raise ValueError('Expression unit is '+(unit_name(signal.unit) or '1')+'.')
        values = signal.real_values()
        low,high = min(values),max(values)
        measured.update(value=values[-1], minimum=low, maximum=high)
        if ('min' in row and low<scalar(row['min'])) or ('max' in row and high>scalar(row['max'])):
            raise ValueError('Output exceeds its saved limits.')
        measured['status']='passed'
    except (ArithmeticError,ValueError) as exc:
        measured['error']=str(exc)
    return measured
