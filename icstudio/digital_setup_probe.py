"""First-install acceptance uses real engines and retains every result."""
import json
from pathlib import Path

from . import digital_flow, digital_runtime, job_store
from .digital_qualification import counter, faulty_mapping, require_clean_route, require_timing_coverage
from .model import atomic_write


def qualify(runtime, directory, progress=lambda message: None, check_completed=None):
    root = Path(directory); root.mkdir(parents=True)
    platforms=digital_runtime.platforms(runtime)
    project=counter(next(iter(platforms.values())))
    records=[];qualified=[];coverage={}
    def run(name, stage, p=project, upstream=None, simulator='icarus', expected=None):
        progress('Installation check: '+name)
        job = digital_flow.prepare(p,stage,simulator,runtime=runtime,upstream=upstream)
        folder = root/name; folder.mkdir(parents=True)
        atomic_write(digital_runtime.state_root()/'active-check.json',json.dumps({'directory':str(folder)}))
        atomic_write(folder/'input.json',json.dumps(job))
        job_store.state(folder, 'running')
        try:
            result = digital_flow.run(job,folder,lambda fraction,message:progress(name+': '+message))
            atomic_write(folder/'result.json',json.dumps(result))
            job_store.read_result(folder/'result.json', p['id'], require_complete=False)
        except Exception:
            job_store.state(folder, 'failed')
            raise
        job_store.state(folder, 'complete')
        data = result['digital_result']
        if ((expected is not None and data.get('verdict') not in expected)
                or expected is None and data.get('verdict') in ('FAIL','ERROR','UNKNOWN','INCOMPLETE')):
            raise ValueError(name+' did not pass. See '+str(folder))
        records.append({'name':name,'summary':data['summary'],'verdict':data.get('verdict')})
        if check_completed: check_completed(len(records))
        return folder, result
    try:
        run('icarus','simulate')
        from .digital_examples import uart_project
        uart=uart_project(); uart['digital']['timeout']=300
        run('verilator-coverage','regression',uart,expected=('PASS',))
        for name,platform in platforms.items():
            p=counter(platform);prefix=name+'/'
            mapped,_=run(prefix+'mapped','mapped',p)
            run(prefix+'equivalence','equivalence',p,upstream=mapped,expected=('PASS',))
            fault=faulty_mapping(mapped,root/(prefix+'faulty-mapped'))
            run(prefix+'fault-detected','equivalence',p,upstream=fault,expected=('FAIL',))
            run(prefix+'timing','timing',p,upstream=mapped,expected=('PASS','FAIL'))
            floorplan,_=run(prefix+'floorplan','floorplan',p,upstream=mapped)
            finish,result=run(prefix+'gds','finish',p,upstream=floorplan)
            if not result['digital_result']['physical']['resumed']:raise ValueError('The managed physical checkpoint did not resume.')
            if not {'gds','spef'}.issubset(result['digital_result']['artifacts']):raise ValueError('The physical installation check produced no GDS/SPEF.')
            require_clean_route(finish)
            _,timed=run(prefix+'extracted-timing','timing',p,upstream=finish,expected=('PASS',))
            coverage[name]=require_timing_coverage(timed,platform)
            run(prefix+'physical-equivalence','equivalence',p,upstream=finish,expected=('PASS',))
            qualified.append(name)
        report={'status':'PASS','runtime':runtime,'platforms':qualified,'platform_corners':coverage,'checks':records,
                'scope':'Installation counters at every declared library/interconnect pair; platforms without named RC corners use one captured extraction condition. Not foundry or full-chip signoff.'}
        atomic_write(root/'report.json',json.dumps(report,indent=2))
        return report
    except Exception as exc:
        atomic_write(root/'report.json',json.dumps({'status':'FAIL','runtime':runtime,'platforms':qualified,'checks':records,'error':str(exc)},indent=2))
        raise
