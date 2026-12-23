"""Replay the six filled reference blocks without modifying the acceptance matrix."""
import argparse
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from icstudio import digital_flow, digital_qualification as checks, digital_runtime, job_store
from icstudio.model import atomic_write, digest, file_digest, save_project
from scripts.check_gf180_fill import inspect
from scripts.qualify_digital_workloads import workload


# This is the separate Linux CI build retained on the source revision.
# It is never interchangeable with the installation acceptance payload.
HOSTED = '7ee41be35a3899dad22049e0524f8784cf49ccb10814a1de23c9acd74dd2a8ac'
INSTALLED_FILES = '90d30c7e15f20fbcbe83579a59d38b41f08a42a0c3123cdf2a4a5d12c9a9a501'


def require(value, message):
    if not value:
        raise ValueError(message)


def write(path, data):
    atomic_write(path, json.dumps(data, indent=2, allow_nan=False) + '\n')


def run_case(runtime, reference, root, record):
    variant, name = reference['case'].split('-')
    platform = digital_runtime.platform(runtime, 'gf180' if variant == 'c' else 'gf180d')
    project = checks.counter(platform) if name == 'counter' else workload(name, platform)
    config = project['digital']
    config['timeout'] = 3600
    config['physical']['gf180_fill'] = True
    root.mkdir(parents=True)
    save_project(project, root / 'source.icproj')
    record.update(source=file_digest(root / 'source.icproj'), platform=platform['fingerprint'],
                  rtl_and_constraints=digest(config['files']), settings=config['physical'], stages=[])

    def run(stage, upstream=None, label=None, expected=None):
        folder = root / (label or stage)
        folder.mkdir()
        job = digital_flow.prepare(project, stage, runtime=runtime, toolchain='included', upstream=upstream)
        write(folder / 'input.json', job)
        job_store.state(folder, 'running')
        print(reference['case'], folder.name, flush=True)
        try:
            write(folder / 'result.json', digital_flow.run(job, folder))
            job_store.state(folder, 'complete')
            result = job_store.read_result(folder / 'result.json', project['id'])
        except Exception:
            job_store.state(folder, 'failed')
            raise
        data = result['digital_result']
        record['stages'].append(dict(stage=folder.name, verdict=data.get('verdict'),
                                     sha256=file_digest(folder / 'result.json')))
        if expected:
            require(data.get('verdict') == expected, folder.name + ' expected ' + expected)
        return folder, result

    mapped, _ = run('mapped')
    finished, result = run('finish', mapped)
    record['route'] = checks.require_clean_route(finished)
    physical = result['digital_result']['physical']
    require(physical.get('gf180_connectivity', {}).get('passed') is True, 'Missing native connectivity.')
    fill = json.loads((finished / 'fill.json').read_text())
    require(fill['squares'] == reference['fill_squares'], 'Unexpected fill count.')
    record.update(fill_squares=fill['squares'], stream=fill['gds']['sha256'], spef=fill['spef']['sha256'])
    geometry = inspect(finished / fill['gds']['path'], config['physical']['die_area'],
                       top_name=config['top'], variant=variant.upper())
    write(root / 'density.json', geometry)
    require(geometry['failed_checks'] == 0, 'Density supplement failed.')
    _, timed = run('timing', finished, expected='PASS')
    record['corners'] = checks.require_timing_coverage(timed, platform)
    run('equivalence', finished, 'equivalent', 'PASS')
    fault = checks.faulty_mapping(mapped, root / 'fault', 'busy' if name == 'uart' else None)
    _, rejected = run('equivalence', fault, 'fault-rejected', 'FAIL')
    require(rejected['digital_result']['equivalence']['counterexamples'], 'Missing negative control.')
    record['status'] = 'passed'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--hosted-diagnostic', action='store_true',
                        help='Use the independent run 37997720288 payload. Cannot certify installation acceptance.')
    args = parser.parse_args()
    folder = args.output.resolve()
    folder.mkdir(parents=True, exist_ok=False)
    reference = ROOT / 'docs/validation/gf180-density-2026-10-09.json'
    historical = json.loads(reference.read_text())
    report = dict(schema=1, status='running', qualified=False, commit=os.environ.get('GITHUB_SHA'),
                  source=digital_runtime.backend_identity(), original=file_digest(reference),
                  scope='Integrated block regression. Independent deck, macro and OS acceptance remain separate.',
                  cases=[])
    def save():
        write(folder / 'replay.json', report)
    save()
    try:
        manifest = digital_runtime.manifest()
        expected = HOSTED if args.hosted_diagnostic else historical['runtime_sha256']
        report.update(mode='hosted-diagnostic' if args.hosted_diagnostic else 'installed-reference',
                      required_archive=expected, historical_archive=historical['runtime_sha256'],
                      installed_acceptance='not_run')
        require(manifest and manifest['sha256'] == expected,
                'Need locked runtime ' + expected + '. Found ' + str((manifest or {}).get('sha256')))
        report['files_sha256'] = manifest['files_sha256']
        report['same_file_inventory'] = manifest['files_sha256'] == INSTALLED_FILES
        print(report['mode'], 'file inventory', report['files_sha256'], flush=True)
        if not args.hosted_diagnostic:
            require(report['same_file_inventory'], 'Installed file inventory differs from the original lock.')
        require(not (digital_runtime.payload_root() / 'backend').exists(),
                'Use a standalone payload and the checked-out Studio implementation.')
        report['runtime'] = manifest['sha256']
        require(len(historical['references']) == 6, 'Expected six reference designs.')
        runtime = digital_runtime.setup(lambda line: print(line, flush=True))['runtime']
        for ref in historical['references']:
            case = dict(name=ref['case'], status='running')
            report['cases'].append(case)
            save()
            try:
                run_case(runtime, ref, folder / case['name'], case)
            except Exception as exc:
                case.update(status='failed', error=str(exc))
                print(case['name'], str(exc)[-1000:], flush=True)
            save()
        require(report['source'] == digital_runtime.backend_identity(), 'Backend changed during replay.')
        require(all(c['status'] == 'passed' for c in report['cases']), 'One or more replay cases failed.')
        report['status'] = 'passed'
    except Exception as exc:
        report.update(status='failed', error=str(exc))
        raise
    finally:
        save()


if __name__ == '__main__':
    main()
