"""Restore interactive history using small run headers and validated, on-demand data."""
import json
import math
from pathlib import Path

from .model import digest, file_digest, io_path


def header(job):
    project = job['project']
    case = job.get('case', {})
    # Added only when present, so headers of earlier runs still match exactly.
    extra = {'recheck': job['recheck']['baseline']} if 'recheck' in job else {}
    return dict(**extra, project_id=project['id'], revision=project['revision'],
                engine=job['engine'], analysis=job['settings']['type'], cell=job['cell'],
                tuning=job.get('tuning', {}).get('baseline'), plan=job.get('case', {}).get('plan_id'),
                group=case.get('group'), case={k:case[k] for k in
                    ('kind', 'plan_id', 'entry_id', 'index', 'base_design_hash', 'labels', 'test_name', 'group')
                    if k in case})


def validate_analog(job, result):
    settings = job.get('settings')
    if not isinstance(settings, dict) or 'type' not in settings:
        raise ValueError('The saved job has no analysis settings.')
    kind = settings['type']
    if kind == 'testbench':
        bench = next((b for b in job['project'].get('testbenches', [])
                      if b['id'] == settings['testbench']), None)
        if not bench or result.get('testbench_id') != bench['id']:
            raise ValueError('Saved result belongs to a different testbench.')
        settings = bench['analysis']
    elif kind not in ('tran', 'ac', 'dc', 'op', 'noise'):
        return
    if result.get('settings') != settings or result.get('revision') != job['project']['revision']:
        raise ValueError('Saved analysis settings or revision differ from the captured job.')
    if result.get('pdk_hash') != digest(job['project']['pdk']):
        raise ValueError('Saved analog process differs from the captured job.')
    engine = job.get('environment', {}).get('executable_sha256')
    if engine and result.get('engine_hash') != engine:
        raise ValueError('Saved simulator identity differs from the captured job.')
    if job.get('case') and result.get('case') != job['case']:
        raise ValueError('Result belongs to a different operating condition.')
    x = result.get('x')
    if not isinstance(x, list) or not x or not result.get('traces'):
        raise ValueError('Missing analog waveform or axis.')

    def check(name, values):
        if (not isinstance(values, list) or len(values) != len(x)
                or any(type(v) not in (float, int) or not math.isfinite(v) for v in values)):
            raise ValueError(f'Invalid waveform {name}. Expected {len(x)} finite samples.')

    check('axis', x)
    for bank in ('traces', 'phase', 'currents', 'current_phase'):
        series = result.get(bank, {})
        if not isinstance(series, dict):
            raise ValueError('Invalid saved waveform group ' + bank)
        for name, values in series.items():
            # The teaching solver reserves empty phase and branch arrays during noise analysis.
            if (job.get('engine') == 'builtin' and bank in ('phase', 'currents')
                    and settings['type'] == 'noise' and values == []):
                continue
            check(name, values)
    if job.get('engine') == 'builtin' and kind == 'tran':
        from .model import scalar
        from .simulation import transient_times
        stop, step = scalar(settings['stop']), scalar(settings['step'])
        if not 0 < step <= stop or stop / step > 20000 or x != transient_times(stop, step):
            raise ValueError('Transient samples do not match the captured teaching solver grid.')


class SavedRun(dict):
    """Load heavy inputs and waveform arrays only when a consumer requests them."""

    def __getitem__(self, key):
        if key not in self and key in ('job', 'result', 'log'):
            folder = self['path']
            if key == 'log':
                log = io_path(folder / 'output.log')
                self[key] = log.read_text(encoding='utf-8', errors='replace') if log.is_file() else ''
            elif key == 'job':
                path = io_path(folder / 'input.json')
                expected = self.get('input_sha256')
                if expected and file_digest(path) != expected:
                    raise ValueError('The saved simulation input changed.')
                job = json.loads(path.read_text(encoding='utf-8'))
                actual = header(job)
                if 'case' not in self['summary']:
                    actual.pop('case')  # Headers written before the plan index.
                if actual != self['summary']:
                    raise ValueError('Saved job does not match its history entry.')
                self[key] = job
            elif self['state'] == 'Complete':
                from .job_store import read_result
                try:
                    result = read_result(folder / 'result.json', self['summary']['project_id'])
                    self['job']  # Validate the header before exposing its waveform.
                    self[key] = result
                except (ValueError, KeyError, OSError, TypeError, AttributeError) as exc:
                    self.update(state='Failed', progress=0, log='Cannot restore run. ' + str(exc))
                    raise KeyError(key) from exc
        return super().__getitem__(key)

    def get(self, key, default=None):
        try:
            return self[key]
        except (ValueError, KeyError, OSError, TypeError, AttributeError) as exc:
            if key == 'job':
                self.update(state='Failed', progress=0, log='Cannot restore input. ' + str(exc))
            return default


def case_index(row):
    """Scan history using headers. Validate full job contents on selection."""
    summary = row.get('summary')
    if summary is not None and 'case' in summary:
        return summary['case']
    return (row.get('job') or {}).get('case', {})


def restore(root, project_id):
    rows, errors = [], []
    for path in (Path(root) / project_id).glob('*/input.json'):
        folder = path.parent
        try:
            status = json.loads(io_path(folder / 'status.json').read_text(encoding='utf-8'))
            state = status['status'].title()
            if state in ('Running', 'Queued', 'Stopping'):
                state = 'Interrupted'
            metadata = io_path(folder / 'run.json')
            meta = json.loads(metadata.read_text(encoding='utf-8')) if metadata.is_file() else {}
            summary = meta.get('summary') or header(json.loads(io_path(path).read_text(encoding='utf-8')))
            if summary['project_id'] != project_id:
                continue
            if not {'revision', 'engine', 'analysis', 'cell'} <= summary.keys():
                raise ValueError('Invalid history header.')
            if (not isinstance(summary.get('case', {}), dict) or
                    not all(isinstance(summary[k], str) for k in ('engine', 'analysis', 'cell')) or
                    not isinstance(meta.get('name', ''), str) or
                    type(status.get('elapsed', 0)) not in (int, float)):
                raise ValueError('Malformed history metadata.')
            rows.append(SavedRun(id=folder.name, name=meta.get('name', summary['analysis'].upper()),
                                 path=folder, state=state, progress=100 if state == 'Complete' else 0,
                                 elapsed=status.get('elapsed', 0), buffer='', process=None, started=None,
                                 summary=summary, input_sha256=status.get('input_sha256'),
                                 order=int(meta['order']) if 'order' in meta else path.stat().st_mtime_ns))
        except (OSError, ValueError, KeyError, AttributeError, TypeError) as exc:
            errors.append(f'{folder.name} · {exc}')
    rows.sort(key=lambda r: (r['order'], r['id']))
    return rows, errors
