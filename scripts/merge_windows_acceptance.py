"""Join the two halves of installed Windows acceptance into one complete record.

The halves run on separate machines because one machine needed all of the hosted
six-hour limit. Each half installs, starts and uninstalls the same installer.
This refuses a missing, repeated, failed or mismatched half, so the result always
carries every check that a single run would.
"""
import argparse
import json
from pathlib import Path
import shutil

SHARED = ('status', 'version', 'commit', 'installer', 'installer_sha256', 'installed', 'shortcuts',
          'association', 'dpi', 'simulation', 'uninstalled', 'signing')
CHECKS = {
    'first': ('vga', 'mim', 'optional_esd', 'default_esd', 'pw2dn', 'ihp_cmim', 'device_classes'),
    'second': ('ihp_resistors', 'ihp_guard_corner', 'metal_resistors', 'metal_parallel'),
}
# Every folder or file each half writes beside its record.
EVIDENCE = {
    'first': ('vga', 'physical', 'mim', 'mim-public-drc', 'mim-electrical', 'mim-acceptance.json',
              'optional-esd', 'default-esd', 'pw2dn', 'ihp-cmim', 'device-classes'),
    'second': ('ihp-resistors', 'ihp-guard-corner', 'metal-resistors', 'metal-resistors-electrical',
               'metal-resistors-acceptance.json', 'metal-parallel', 'metal-parallel-electrical',
               'metal-parallel-acceptance.json'),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(folder, part, commit):
    path = folder / ('windows-release-' + part + '.json')
    require(path.is_file() and not path.is_symlink(), 'Missing Windows acceptance half: ' + part)
    record = json.loads(path.read_text(encoding='utf-8-sig'))
    require(isinstance(record, dict) and set(record) == {'part', 'probes', *SHARED, *CHECKS[part]},
            'Windows acceptance half has missing or unexpected checks: ' + part)
    require(record['part'] == part and record['status'] == 'passed' and record['commit'] == commit,
            'Windows acceptance half is not a pass for this candidate: ' + part)
    require(all(record[key] is True for key in ('installed', 'shortcuts', 'association', 'simulation', 'uninstalled')),
            'Windows acceptance half did not complete installation: ' + part)
    probes = record['probes']
    require(isinstance(probes, list) and all(isinstance(probe, dict) for probe in probes)
            and sorted(str(probe.get('scale')) for probe in probes) == ['1', '1.5', '2']
            and all(probe.get('status') == 'passed' for probe in probes) and record['dpi'] == [100, 150, 200],
            'Windows acceptance half did not pass every display scale: ' + part)
    require(all(isinstance(record[key], dict) and record[key] for key in CHECKS[part]),
            'Windows acceptance half has an empty check: ' + part)
    other = 'second' if part == 'first' else 'first'
    for name in EVIDENCE[part]:
        item = folder / name
        require(item.exists() and not item.is_symlink() and (item.is_file() or any(item.iterdir())),
                'Windows acceptance half is missing evidence: ' + name)
    for name in EVIDENCE[other]:
        require(not (folder / name).exists(), 'Windows acceptance half contains the other half: ' + name)
    return record


def merge(first, second, commit):
    first, second = Path(first).resolve(), Path(second).resolve()
    require(not first.is_relative_to(second) and not second.is_relative_to(first),
            'Use separate folders for the two halves')
    a, b = load(first, 'first', commit), load(second, 'second', commit)
    for key in SHARED:
        require(a[key] == b[key], 'Windows acceptance halves differ: ' + key)
    target = first / 'windows-release.json'
    require(not target.exists(), 'A complete Windows record already exists')
    # Keep the second machine's own logs next to its evidence.
    logs = [path for path in sorted(second.iterdir()) if path.is_file() and path.name not in EVIDENCE['second']]
    for path in logs:
        require(not (first / ('second-' + path.name)).exists(), 'Repeated Windows acceptance log: ' + path.name)
    for path in logs:
        shutil.copy2(path, first / ('second-' + path.name))
    for name in EVIDENCE['second']:
        shutil.move(str(second / name), str(first / name))
    record = {key: a[key] for key in SHARED}
    record.update(probes=a['probes'], second_probes=b['probes'],
                  **{key: a[key] for key in CHECKS['first']}, **{key: b[key] for key in CHECKS['second']})
    target.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    return record


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--first', type=Path, required=True)
    parser.add_argument('--second', type=Path, required=True)
    parser.add_argument('--commit', required=True)
    args = parser.parse_args()
    merged = merge(args.first, args.second, args.commit)
    print(json.dumps({'status': merged['status'], 'commit': merged['commit'], 'checks': sum(map(len, CHECKS.values()))}))
