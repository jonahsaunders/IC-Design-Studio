"""Shared plan execution and selection for the editor and the matrix."""
from .model import clone, design_digest
from .test_plans import prepare, requirements, recorded_requirement, case_count, MAX_INTERACTIVE_CASES


def queue(studio, plan, *, extracted=False):
    if not studio.flush_inspector():
        return []
    window = getattr(studio, 'analog_workspace', None)
    if window and window.project_id == studio.project['id']:
        window.require_saved_setup()
    if extracted:
        plan = clone(plan)
        if not all(e['settings']['type'] == 'testbench' for e in plan['entries']):
            raise ValueError('Select a plan containing only saved analog testbenches.')
        plan['compare_layout'] = True
    if case_count(plan) > MAX_INTERACTIVE_CASES:
        raise ValueError('Use a resumable campaign for more than 200 cases.')
    jobs = prepare(studio.project, plan, studio.prepare_simulation)
    names = [j['case']['test_name'] + ' · ' + str(j['case']['labels']) for j in jobs]
    return studio.run_manager.enqueue_many(jobs, studio.jobs_dir, names)


def current_row(studio):
    selected = studio.result
    if not selected:
        return None
    # Identity lookup must not cause every historical file to load.
    return next((r for r in reversed(studio.run_manager.rows)
                 if 'result' in r and r['result'] is selected), None)


def readings(row, project):
    from .run_insights import margin
    if not row:
        return 'Select a completed simulation', []
    job = row['job']
    saved = job['project']
    key = job.get('case', {}).get('base_design_hash') or design_digest(saved)
    status = 'Current' if key == design_digest(project) else 'STALE'
    data = []
    for spec in requirements(job):
        result = recorded_requirement(spec, row['result']) or {}
        data.append((spec, result.get('value'), margin(result, spec),
                     result.get('status', 'Unavailable')))
    data.sort(key=lambda entry: (str(entry[3]).lower() in ('passed', 'pass'),
                                 entry[2] if entry[2] is not None else float('inf')))
    return f"{status} · r{saved['revision']} · {row['name']}", data


def context(project, cell, selected):
    names = [d['name'] for d in cell['devices'] if d['id'] in selected]
    if names:
        return 'Selected · ' + ', '.join(names[:5])
    # Explicitly a drawing extent, not the active silicon area or a DRC result.
    if cell.get('shapes') and not cell.get('layout_instances'):
        points = [pt for shape in cell['shapes'] for pt in shape.get('points', [])]
        if points:
            xs, ys = zip(*points)
            area = (max(xs)-min(xs)) * (max(ys)-min(ys)) * 1e-6
            return f"{cell['name']} · drawing bounds {area:.5g} µm²"
    return cell['name'] + ' · ' + project['pdk']['name']
