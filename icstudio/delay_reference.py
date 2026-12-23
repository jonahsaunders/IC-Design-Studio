"""Read time-domain voltage reference samples for a saved inverter measurement."""
import csv
import math
from pathlib import Path
from .edge_delay import measure,thresholds
from .model import scalar


def compare_csv(path,project,bench,spec,result):
    from .testbenches import measure as measure_bench
    if Path(path).stat().st_size>32*1024*1024:raise ValueError('Use a reference CSV smaller than 32 MiB.')
    names=[spec['input'].casefold(),spec['node'].casefold()]
    x=[];traces={n:[] for n in names}
    with open(path,encoding='utf-8-sig',newline='') as stream:
        reader=csv.reader(stream)
        header=[name.strip().casefold() for name in next(reader,[])]
        required=['time_s',*names]
        if any(header.count(k)!=1 for k in required):
            raise ValueError('Use one CSV column per field: '+', '.join(required)+'. Voltages are in volts.')
        columns=[header.index(k) for k in required]
        for row in reader:
            if not row:continue
            try:t,a,b=(float(row[i]) for i in columns)
            except (IndexError,ValueError):raise ValueError('Invalid reference values at CSV line '+str(reader.line_num)+'.') from None
            if not all(map(math.isfinite,(t,a,b))) or (x and t<=x[-1]):
                raise ValueError('Reference samples need finite voltages and strictly increasing times.')
            x.append(t);traces[names[0]].append(a);traces[names[1]].append(b)
            if len(x)>200000:raise ValueError('Use at most 200,000 reference samples.')
    if len(x)<2:raise ValueError('At least two reference samples are required.')
    start=scalar(spec.get('start',0));stop=scalar(spec.get('stop',bench['analysis']['stop']))
    if x[0]>start and not math.isclose(x[0],start,abs_tol=1e-18) or x[-1]<stop and not math.isclose(x[-1],stop,rel_tol=1e-9):
        raise ValueError('The reference must cover the saved measurement window.')
    reference={'x':x,'traces':traces,'x_label':'Time (s)','settings':{'type':'tran'}}
    other=measure(reference,spec,thresholds(project,bench,spec),start,stop)
    actual=measure_bench(result,{**bench,'outputs':[],'measurements':[spec]},project)['measurements'][0]
    if 'value' not in actual:raise ValueError(actual.get('error','Missing measured Studio delay.'))
    return reference,other,actual['value']-other['value']
