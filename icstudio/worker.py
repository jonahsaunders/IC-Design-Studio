import json,sys,traceback
from pathlib import Path
from .model import load_project,atomic_write

def main(input_path,output_path):
    try:
        job=json.loads(Path(input_path).read_text(encoding='utf-8'))
        if job.get('preparation_error'):raise ValueError(job['preparation_error'])
        from .run_environment import verify
        verify(job)
        from .model import validate
        p=validate(job['project'])
        def progress(fraction,message): print(json.dumps({'progress':fraction,'message':message}),flush=True)
        kind=job['settings'].get('type')
        if job['settings'].get('managed_osdi'):
            from .physical_backend import dispatch
            result=dispatch(job,Path(output_path).parent,progress)
        elif kind=='mixed_signal':
            from .mixed_signal import run
            result=run(job,Path(output_path).parent,progress)
        elif kind=='rf_network':
            from .rf_network import run
            result=run(job,Path(output_path).parent,progress)
        elif kind=='matched_pair':
            from .matched_pair import run
            result=run(job,Path(output_path).parent,progress)
        elif kind=='loop_probe':
            from .loop_probe import run
            result=run(job,Path(output_path).parent,progress)
        elif kind=='periodic_steady_state':
            from .periodic_steady_state import run
            result=run(job,Path(output_path).parent,progress)
        elif kind=='external_simulator':
            from .external_simulation import run
            result=run(job,Path(output_path).parent,progress)
        elif kind=='digital':
            from .digital_flow import run
            result=run(job,Path(output_path).parent,progress)
        elif kind in ('layout_route','layout_compare'):
            from .layout_jobs import run
            result=run(p,job['cell'],job['settings'],Path(output_path).parent,progress)
        elif kind=='klayout_lvs':
            from .klayout_lvs import run
            result=run(p,job['cell'],job['settings'],Path(output_path).parent,progress)
        elif kind=='klayout_drc':
            from .klayout_verification import run
            result=run(p,job['cell'],job['settings'],Path(output_path).parent,progress)
        elif kind=='program':
            from .native_spice import run
            result=run(p,job['cell'],job['settings'],job['executable'],Path(output_path).parent,progress)
        elif kind=='xschem':
            from .xschem_runtime import run
            result=run(p,job['cell'],job['settings'],job['executable'],Path(output_path).parent,progress)
        elif kind=='rc_compare':
            from .distributed_rc import compare_job
            result=compare_job(p,job,Path(output_path).parent,progress)
        elif kind=='silicon':
            if job['settings'].get('physical_runtime'):
                from .physical_backend import dispatch
                result=dispatch(job,Path(output_path).parent,progress)
            else:
                from .silicon_flow import job as silicon_job
                result=silicon_job(p,job['cell'],job['settings'],Path(output_path).parent,progress)
        elif kind=='testbench':
            from .testbenches import get,simulate,compare_implementation
            runner=compare_implementation if job['settings'].get('compare_implementation') else simulate
            result=runner(p,get(p,job['settings']['testbench']),job['settings']['executable'],Path(output_path).parent,progress=progress)
        elif kind=='characterization':
            from .characterization import run
            result=run(p,job['settings']['testbench'],job['settings']['study'],job['executable'],Path(output_path).parent/'characterization',progress,tools=job['settings'].get('tools'))
        elif kind=='student_bandgap_lab':
            from .student_bandgap_lab import run_job
            result=run_job(p,job,Path(output_path).parent/'bandgap',progress)
        elif kind=='student_layout_stream':
            from .student_layout_signoff import stream_run
            progress(.2,'Exporting and independently reading the GDS stream')
            result=stream_run(p,job,Path(output_path).parent)
        elif kind=='student_signal_lab':
            from .student_signal_labs import run_job
            result=run_job(p,job,Path(output_path).parent,progress)
        elif kind=='student_bench_lab':
            from .student_testbench import run
            result=run(job,Path(output_path).parent,progress)
        elif kind=='student_cell_layout_lab':
            from .student_standard_cells import run
            result=run(p,job,Path(output_path).parent,progress)
        elif kind=='study':
            from .studies import run_study
            result=run_study(p,job['cell'],job['settings']['analysis'],job['settings']['study'],job.get('engine','builtin'),job.get('executable',''),Path(output_path).parent,progress)
        elif kind=='deck':
            from .engines import run_deck
            result=run_deck(p,job['cell'],job['settings'],job['executable'],Path(output_path).parent,progress)
        elif kind in ('connectivity','drc','parasitics'):
            from .workflow_jobs import check_job
            result=check_job(p,job['cell'],kind,progress)
        elif kind=='post_layout':
            from .workflow_jobs import post_layout_job
            result=post_layout_job(p,job,Path(output_path).parent,progress)
        elif job.get('engine','builtin')=='builtin':
            from .simulation import run
            result=run(p,job['cell'],job['settings'],progress)
        else:
            from .engines import run_ngspice
            result=run_ngspice(p,job['cell'],job['settings'],job['executable'],Path(output_path).parent,progress)
        if job.get('engine','builtin')=='builtin' and job['settings'].get('diagnostic',{}).get('kind')=='bias':
            from .analog_diagnostics import bias_report
            result['diagnostics']=bias_report(result)
        from .specifications import attach
        if kind in ('matched_pair','loop_probe'):
            if job.get('case'):result['case']=job['case']
        elif kind not in ('rf_network', 'periodic_steady_state', 'external_simulator'):
            attach(job,result)
        atomic_write(output_path,json.dumps(result,allow_nan=False)); print(json.dumps({'complete':True}),flush=True);return 0
    except Exception as e:
        print(json.dumps({'error':str(e)}),flush=True);traceback.print_exc(file=sys.stderr);return 1
