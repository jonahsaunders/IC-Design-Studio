"""Reproducible synthetic editor workloads. No timing threshold or qualification credit."""
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from icstudio.engineering_design import ProjectSearch
from icstudio.sample_axis import SampleAxis, residual


def measure(n=200000, devices=20000):
    xs = list(range(n))
    start = perf_counter()
    axis = SampleAxis(xs)
    build = perf_counter()-start
    cursor = []
    for i in range(2000):
        value = (i*337)%n
        start = perf_counter()
        index = axis.nearest(value+.3)
        cursor.append(perf_counter()-start)
        if index!=value:
            raise ValueError('Incorrect sample.')
    start = perf_counter()
    result = residual(xs,xs,set())
    diff = perf_counter()-start
    if result != (0,0,0,n):
        raise ValueError('Nonzero residual.')
    cell = dict(id='a',name='array',shapes=[],ports=[],devices=[
        dict(id=str(i),kind='R',name='R'+str(i),nets={'p':'out'+str(i),'n':'0'})
        for i in range(devices)])
    start = perf_counter()
    finder = ProjectSearch(dict(cells=[cell]))
    index_time = perf_counter()-start
    times = []
    query = 'R'+str(devices-1)
    for i in range(1,len(query)+1):
        start = perf_counter()
        items,count = finder.find(query[:i])
        times.append(perf_counter()-start)
    if count!=1 or items[0][1]!=('a','Device',str(devices-1)):
        raise ValueError('Incorrect device.')
    return dict(samples=n, devices=devices, axis_build_ms=build*1000, cursor_median_us=median(cursor)*1e6,
                cursor_p95_us=sorted(cursor)[1899]*1e6, residual_ms=diff*1000, index_ms=index_time*1000,
                search_max_ms=max(times)*1000, scope='Synthetic data operations only. Excludes Qt painting and solver time.')


if __name__=='__main__':
    print(json.dumps(measure(),indent=2))
