"""Batch-evaluate Studio expressions on saved simulation result files."""
import argparse
import json
import sys
from pathlib import Path
from .model import atomic_write
from .wavecalc import evaluate, display_unit


def main(argv=None):
    parser=argparse.ArgumentParser(prog='ICDesignStudio --cli calculate')
    parser.add_argument('result',nargs='+',help='Studio result JSON, waveform CSV, or VCD')
    parser.add_argument('--expression',action='append',required=True,help='Repeat for multiple outputs')
    parser.add_argument('--output',help='Write a JSON report; defaults to standard output')
    parser.add_argument('--vcd-signal',help='Qualified logic signal for a VCD input')
    args=parser.parse_args(argv)
    report=[];failed=False
    try:
        for path in args.result:
            from .calculator_files import read_csv,digital_signal
            if Path(path).suffix.lower()=='.csv':source=read_csv(path)
            elif Path(path).suffix.lower()=='.vcd':
                from .digital_waveform import read_vcd
                source=digital_signal(read_vcd(path),args.vcd_signal)
            else:source=json.loads(Path(path).read_text(encoding='utf-8-sig'))
            if not isinstance(source,dict):raise ValueError('Expected a saved Studio result object.')
            rows=[]
            for expr in args.expression:
                try:
                    sig=evaluate(expr,source)
                    values=[{'real':v.real,'imag':v.imag} if isinstance(v,complex) else v for v in sig.values]
                    rows.append(dict(expression=expr,domain=sig.domain,unit=display_unit(expr,sig),
                                     coordinates=sig.x,values=values))
                except (ValueError,ArithmeticError) as exc:
                    failed=True;rows.append(dict(expression=expr,error=str(exc)))
            report.append(dict(source=path,project=source.get('project_id'),cell=source.get('cell_id'),
                               testbench=source.get('testbench_id'),case=source.get('case'),outputs=rows))
        text=json.dumps(report,indent=2,allow_nan=False)+'\n'
        if args.output:atomic_write(args.output,text)
        else:print(text,end='')
        return 2 if failed else 0
    except (ValueError,TypeError,OSError,KeyError) as exc:
        print(str(exc),file=sys.stderr);return 1
