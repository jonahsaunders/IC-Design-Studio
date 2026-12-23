"""Reusable calculator expressions with positional waveform inputs."""
import re
from .wavecalc import parse

SLOT = re.compile(r'\$([1-8])(?!\d)')


def slots(text):
    indices={int(m[1]) for m in SLOT.finditer(text)}
    if not indices or indices!=set(range(1,max(indices)+1)):
        raise ValueError('Use consecutive input slots starting at $1, up to $8.')
    return max(indices)


def expand(text,inputs):
    if not isinstance(text,str) or len(text)>2000 or len(inputs)!=slots(text):
        raise ValueError('Supply one expression for each formula input.')
    for expression in inputs:parse(expression)
    result=SLOT.sub(lambda m:'('+inputs[int(m[1])-1]+')',text)
    parse(result)
    return result


def validate(templates):
    if not isinstance(templates,dict) or len(templates)>100:
        raise ValueError('Save up to 100 calculator formulas per project.')
    for name,text in templates.items():
        if not isinstance(name,str) or not name.strip() or len(name)>80 or not isinstance(text,str):
            raise ValueError('Give each reusable formula a name of 1–80 characters and an expression.')
        expand(text,['1']*slots(text))
