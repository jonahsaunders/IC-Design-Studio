"""Translate public standard IHP MOS primitives to their simulation X view.

Only the instance prefix changes. Retain terminal order, model and every
numerical parameter, including rfmode=0. RF extraction is a separate contract.

The pinned IHP symbols write X in simulation netlists and M in LVS netlists.
Convert both sides of the comparison, or Netgen treats the same transistor as
two different device classes.
"""
from decimal import Decimal, InvalidOperation
import re

MODELS={'sg13_lv_nmos','sg13_lv_pmos','sg13_hv_nmos','sg13_hv_pmos'}


def subcircuits(text):
    lines=re.sub(r'\n[ \t]*\+[ \t]*',' ',text).splitlines();changes=[];names=set()
    for index,line in enumerate(lines):
        tokens=line.split()
        if not tokens or tokens[0].startswith(('*','.')):continue
        if tokens[0][0].upper()=='M' and len(tokens)>5 and tokens[5].lower() in MODELS:
            params={}
            for token in tokens[6:]:
                if token.count('=')!=1:raise ValueError('Ambiguous IHP MOS extraction parameter.')
                key,value=token.lower().split('=')
                if key in params:raise ValueError('Duplicate IHP MOS extraction parameter.')
                params[key]=value
            if not {'w','l','rfmode'}<=params.keys() or params.keys()-{'w','l','as','ad','ps','pd','m','rfmode'}:
                raise ValueError('Unreviewed IHP MOS extraction interface.')
            try:standard=Decimal(params['rfmode'])==0
            except InvalidOperation:standard=False
            if not standard:raise ValueError('IHP RF MOS extraction requires its separate geometry/model contract.')
            replacement='X'+tokens[0][1:]
            lines[index]=re.sub(r'^(\s*)'+re.escape(tokens[0]),lambda m:m[1]+replacement,line,count=1)
            changes.append(dict(instance=tokens[0],replacement=replacement,model=tokens[5],terminal_count=4,
                                change='Standard MOS M-to-X prefix only; terminals and parameters unchanged.'))
        name=lines[index].split()[0].casefold()
        if name in names:raise ValueError('Duplicate instance after IHP MOS interface conversion.')
        names.add(name)
    return '\n'.join(lines)+'\n',changes


def reference_geometry(text,technology):
    """Give an M-form schematic reference the same X view as the extraction."""
    if technology.get('package_lock',{}).get('id')!='ihp-sg13g2':return text,[]
    from .ihp_tap_lvs import _names
    lines=re.sub(r'\n[ \t]*\+[ \t]*',' ',text).splitlines();changes=[]
    for index,line in enumerate(lines):
        tokens=line.split()
        if len(tokens)<6 or tokens[0][0].upper()!='M' or tokens[5].lower() not in MODELS:continue
        for token in tokens[6:]:
            key,_,value=token.lower().partition('=')
            if key=='rfmode':
                try:standard=Decimal(value)==0
                except InvalidOperation:standard=False
                if not standard:raise ValueError('IHP RF MOS comparison requires its separate geometry/model contract.')
        # Names are scoped to one subcircuit. A distinct prefix cannot collide
        # with an existing X instance such as X1 beside M1.
        name='XICSTUDIO_MOS_'+tokens[0]
        lines[index]=' '.join([name,*tokens[1:]])
        changes.append(dict(instance=tokens[0],replacement=name,model=tokens[5],original=line,comparison=lines[index],
            reason='Pinned public MOS LVS format. Terminals and parameters unchanged.'))
    if not changes:return text,[]
    _names(lines);return '\n'.join(lines)+'\n',changes
