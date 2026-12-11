"""Portable, review-only handoffs. No upload, submission or acceptance."""
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from . import tapeout, tapeout_review


def serialize(value):
    return json.dumps(value, indent=2, sort_keys=True, allow_nan=False, ensure_ascii=False).encode('utf8')


def build(project, package, evidence, cell_id, destination, expected):
    """Recheck before packaging. Refuse changed files and existing destinations."""
    folder = Path(evidence).resolve()
    dest = Path(destination).resolve()
    if dest.is_relative_to(folder) or dest.suffix.lower() != '.zip':
        raise ValueError('Choose a new ZIP outside the evidence folder.')
    receipt = (folder / 'receipt.json').read_bytes()
    inventory = json.loads(receipt)
    result = tapeout_review.review(project, package, folder, cell_id)
    if result['status'] != 'reviewed' or result != expected or (folder/'receipt.json').read_bytes() != receipt:
        raise ValueError('Checks changed or failed. Review the current export again.')
    source = Path(package).read_bytes()
    import io
    tapeout.verify_package(io.BytesIO(source))
    with ZipFile(io.BytesIO(source)) as archive:
        if sha256(archive.read(tapeout.MANIFEST)).hexdigest() != result['manifest']:
            raise ValueError('Source changed after review.')
    record = dict(schema=1, kind='studio-engineering-handoff', commit=result['commit'],
                  workflow=result['workflow'], attempt=result['attempt'], shuttle_acceptance='not_run', files={})
    with dest.open('xb') as output:
        try:
            with ZipFile(output, 'w', compression=ZIP_DEFLATED) as archive:
                def put(name, data):
                    record['files'][name] = sha256(data).hexdigest()
                    archive.writestr(name, data)
                put('source.zip', source)
                put('review.json', serialize(result))
                put('evidence/receipt.json', receipt)
                for name, expected_hash in sorted(inventory['files'].items()):
                    path = (folder / name).resolve()
                    if not path.is_relative_to(folder) or '\\' in name or ':' in name:
                        raise ValueError('Invalid evidence path')
                    raw = path.read_bytes()
                    if sha256(raw).hexdigest() != expected_hash:
                        raise ValueError('Changed evidence ' + name)
                    put('evidence/' + name, raw)
                archive.writestr('handoff.json', serialize(record))
        except BaseException:
            output.close()
            dest.unlink(missing_ok=True)
            raise
    return record


def dashboard(report):
    checks = report['checks']
    rows = []
    def add(title, category, value, page):
        present = category in checks
        if category == 'jobs':
            present = checks.get('source', {}).get('jobs') == dict.fromkeys(tapeout_review.JOBS, 'success')
        issues = [x for x in report['blockers'] if x.startswith(category + ' —')]
        rows.append((title, 'Passed' if present else 'Blocked' if issues or category=='jobs' else 'Unavailable',
                     value if present else '\n'.join(issues) or 'See review details', page))
    add('Design and receipt','source', report.get('commit','')[:12], 'Details')
    add('Workflow jobs','jobs','Harden, mapped test and precheck', 'Details')
    add('Process','hardening',checks.get('hardening',{}).get('PDK',''), 'Details')
    for job, title in [('rtl_test_results','RTL'),('gatelevel_test_results','Mapped UART'),
                       ('precheck_reports','Official precheck')]:
        add(title, job, str(len(checks.get(job, []))) + ' tests', 'Checks')
    stream = checks.get('stream',{})
    add('Final GDS','stream',f"{stream.get('cells')} cells · {stream.get('required_labels')} required labels", 'Stream')
    add('Extraction','extraction','Min, nominal and max SPEF','Details')
    timing = checks.get('timing',{})
    for mode in ('setup','hold'):
        add(mode.title(), 'timing', f"{timing.get('timing__'+mode+'__ws',0):+.4f} ns", 'Corners')
    for title, metric in [('DRC','magic__drc_error__count'), ('LVS','design__lvs_error__count'),
                          ('Routing','route__drc_errors'), ('Power grid','design__power_grid_violation__count'),
                          ('Antenna nets','antenna__violating__nets'), ('Slew','design__max_slew_violation__count'),
                          ('Fanout','design__max_fanout_violation__count'), ('Capacitance','design__max_cap_violation__count')]:
        add(title, 'timing', str(int(timing.get(metric,0)))+' violations', 'Details')
    add('Detailed paths and power', 'paths', f"{len(checks.get('paths',{}))} corners", 'Corners')
    rows.append(('Shuttle acceptance','Pending','Separate external decision','Details'))
    return rows
