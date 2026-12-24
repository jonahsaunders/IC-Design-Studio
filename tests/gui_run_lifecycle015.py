"""Run scheduler failure, cancellation, repeat and result focus acceptance."""
import os,sys,time,json,traceback,argparse
from pathlib import Path
startup=time.perf_counter()
from tempfile import TemporaryDirectory
from unittest.mock import patch
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args();out=Path(args.output).resolve();out.mkdir(parents=True,exist_ok=True)
os.environ['XDG_DATA_HOME']=str(out/'data');os.environ['XDG_CONFIG_HOME']=str(out/'config')
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from icstudio.gui import Studio
from icstudio.model import example,digest,clone
from isolated_settings import isolate_settings
isolate_settings()
app=QApplication([]);w=Studio(False);w.show();errors=[];w.error=errors.append
app.processEvents()
timings={'source_startup_ms':round((time.perf_counter()-startup)*1000,2)}
def record_error(kind, value, tb):
    message = ''.join(traceback.format_exception(kind, value, tb))
    errors.append(message)
    print(message, file=sys.stderr, flush=True)
sys.excepthook=record_error
history = TemporaryDirectory(dir=out)
w.jobs_dir = Path(history.name)
checks=[]
def wait():
    deadline=time.monotonic()+25
    while w.run_manager.busy and time.monotonic()<deadline:QTest.qWait(20)
    assert not w.run_manager.busy and not w.process,w.console.toPlainText()
    assert not errors,errors
w.set_project(example('rc'));w.parallel_jobs.setValue(1)
# An actual failed process start transitions once, releases the slot and enables rerun.
with patch('icstudio.run_manager.sys',SimpleNamespace(executable=str(out/'missing-worker'),frozen=True)):
    failed=w.start_job(w.project['analysis']);QTest.qWait(80)
wait();assert failed['state']=='Failed' and w.run_button.isEnabled() and not w.jobs
assert json.loads((failed['path']/'status.json').read_text())['status']=='failed';checks.append('FailedToStart terminates once, persists failure and releases its queue slot')
# A real worker error does not prevent the next queued job from completing.
bad=w.start_job({'type':'unknown'});good=w.start_job(w.project['analysis']);assert good['state']=='Queued';wait()
assert bad['state']=='Failed' and good['state']=='Complete';assert len(w.jobs)==1;checks.append('Worker failure advances the queue and never publishes invalid results')
# Both sequential queued results publish; explicit browsing keeps the chosen waveform.
w.simulation_runs.selectRow(w.run_manager.rows.index(good));w.open_selected_run();selected=w.result
first=w.start_job(w.project['analysis']);second=w.start_job({**w.project['analysis'],'type':'ac'});wait()
assert first['state']==second['state']=='Complete';assert w.result is selected;checks.append('Queued runs complete in sequence; explicit result selection survives later completions')
# All-running cancellation also cancels queued work and prevents shutdown from starting it.
w.parallel_jobs.setValue(2)
rows=[w.start_job({**w.project['analysis'],'step':'5n'}) for _ in range(4)]
w.run_manager.cancel(rows);wait();assert all(r['state']=='Cancelled' for r in rows);checks.append('Stop all cancels every queued and active job without launching replacement workers')
# Reopen retains failure/cancellation history and marks orphaned runs as interrupted.
path=rows[-1]['path'];(path/'status.json').write_text(json.dumps({'status':'running'}));p=clone(w.project);w.set_project(p)
assert any(r['state']=='Interrupted' for r in w.run_manager.rows);checks.append('Incomplete runs are visibly interrupted after reopening and cannot replay as complete')
# Exercise the actual desktop on a large history without simulating 2,000 times.
from icstudio import job_store, run_archive, simulation
large = example('rc')
job = dict(project=large, settings=large['analysis'], cell=large['top'], engine='builtin')
result = simulation.run(large, large['top'], large['analysis'])
source = w.jobs_dir / large['id'] / 'run0000'
source.mkdir(parents=True)
for name, value in [('input', job), ('result', result)]:
    (source/(name+'.json')).write_text(json.dumps(value), encoding='utf-8')
job_store.state(source, 'complete')
# Real independent files also work on filesystems without hard links.
fixture = {file.name:file.read_bytes() for file in source.glob('*.json')}
for i in range(2000):
    folder = source.parent / f'run{i:04d}'
    if i:
        folder.mkdir()
        for name, data in fixture.items():
            (folder/name).write_bytes(data)
    (folder/'run.json').write_text(json.dumps(dict(order=i, name=f'RC {i}', summary=run_archive.header(job))))
read_saved = job_store.read_result
def counted_read(*args, **kwargs):
    # Capture a regression at the first unexpected read, including Qt callbacks.
    if reader.call_count == 4:
        traceback.print_stack(limit=24)
    return read_saved(*args, **kwargs)

with patch.object(job_store,'read_result',side_effect=counted_read) as reader:
    started=time.perf_counter()
    w.set_project(large)
    app.processEvents()
    timings['reopen_2000_ms']=round((time.perf_counter()-started)*1000,2)
    print('Reopened', w.simulation_runs.rowCount(), 'history rows and loaded', reader.call_count, 'waveforms', flush=True)
    assert len(w.run_manager.rows)==w.simulation_runs.rowCount()==2000
    assert reader.call_count==2, reader.call_count
    initial = w.simulation_runs.item(0,0)
    w.run_manager.rows[-1]['state']='Failed'
    w.sync_runs()
    assert w.simulation_runs.item(0,0) is initial
    assert reader.call_count == 2, ('table refresh', reader.call_count)
    started=time.perf_counter()
    w.simulation_runs.selectRow(0)
    assert reader.call_count <= 3, ('selection', reader.call_count)
    w.open_selected_run()
    app.processEvents()
    timings['inspect_oldest_ms']=round((time.perf_counter()-started)*1000,2)
    assert reader.call_count==3 and w.result is w.run_manager.rows[0]['result'], (
        reader.call_count, [r['id'] for r in w.selected_simulation_runs()], w.run_manager.rows[0]['state'])
# Keep offscreen paints distinct from GPU frame times or input latency.
def measure_p95(operation):
    samples=[]
    for i in range(25):
        started=time.perf_counter()
        operation(i)
        app.processEvents()
        samples.append((time.perf_counter()-started)*1000)
    return round(sorted(samples)[23],2)
timings['waveform_grab_p95_ms']=measure_p95(lambda i:w.plot.grab())
w.set_project(example('rc'))
resistor=next(d for d in w.cell['devices'] if d['kind']=='R')
w.select([resistor['id']],'schematic')
def edit(i):
    def change(p):
        device=next(d for c in p['cells'] for d in c['devices'] if d['id']==resistor['id'])
        device['params']['value']=str(1001+i)
    w.commit(change,'Measure RC edit')
timings['rc_commit_p95_ms']=measure_p95(edit)
assert next(d for d in w.cell['devices'] if d['id']==resistor['id'])['params']['value']=='1025'
print('Desktop timings including 25 edits and paints',timings)
checks.append('Reopen 2,000 history rows, defer 1,998 waveforms, inspect an older result and retain unchanged table items')
w.saved_hash=digest(w.project);w.close();app.processEvents();assert not errors,errors
history.cleanup()
(out/'report.json').write_text(json.dumps({'status':'passed','checks':checks,'timings':timings},indent=2));print('PASS',len(checks),'scheduler lifecycle checks')
