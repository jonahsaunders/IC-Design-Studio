"""Stage tested Studio Complete files once. Promote the reviewed draft by identity."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from icstudio import __version__
from icstudio.release_acceptance import blockers
from scripts.release_evidence import (BUFFER_BYTES, GITHUB_ASSET_LIMIT, PART_BYTES,
                                      checksum, preflight_assets, qualified_files)
from scripts.publish_prerelease import (preview_tag, public_tag, publish, promote_draft,
                                        validate_public_assets)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def split_file(path, output, expected, part_size):
    """Split only for delivery. Re-read every part against the executed file."""
    require(0 < part_size < GITHUB_ASSET_LIMIT, 'Invalid part size')
    parts = []
    remaining = path.stat().st_size
    with path.open('rb') as source:
        while remaining:
            require(len(parts) < 999, 'Too many parts')
            part = output / f'{path.name}.part{len(parts)+1:03d}'
            count = min(remaining, part_size)
            remaining -= count
            hasher = hashlib.sha256()
            with part.open('xb') as target:
                while count:
                    block = source.read(min(count, BUFFER_BYTES))
                    require(block, 'Truncated desktop file')
                    count -= len(block)
                    target.write(block)
                    hasher.update(block)
            parts.append(dict(name=part.name, bytes=part.stat().st_size, sha256=hasher.hexdigest()))
        require(not source.read(1), 'Unexpected desktop bytes')
    require(len(parts) >= 2, 'Expected multiple parts')
    whole = hashlib.sha256()
    for entry in parts:
        with (output / entry['name']).open('rb') as stream:
            while block := stream.read(BUFFER_BYTES):
                whole.update(block)
    require(whole.hexdigest() == expected, 'Reassembled desktop differs from executed archive')
    manifest = dict(schema=1, format='split-tar-gz' if path.name.endswith('.tar.gz') else 'split-desktop',
                    archive=dict(name=path.name, bytes=path.stat().st_size, sha256=expected), parts=parts)
    with (output / (path.name + '.parts.json')).open('x', encoding='utf-8') as stream:
        json.dump(manifest, stream, indent=2)
    return manifest


def delivery(directory, output, version, commit, *, limit=GITHUB_ASSET_LIMIT, part_size=PART_BYTES):
    """Validate the whole payload before staging a separate, uploadable set."""
    assets = qualified_files(directory, version)
    validate_public_assets(directory, assets, version, commit)
    sums = f'SHA256SUMS-{version}.txt'
    hashes = {name: digest for digest, name in
              (line.split('  ', 1) for line in (directory / sums).read_text().splitlines())}
    prefix = f'IC-Design-Studio-{version}-'
    desktop = {prefix + name for name in ('Linux-x86_64.tar.gz', 'Windows-x64-Setup.exe',
                                          'Windows-x64-Portable.zip')}
    output.mkdir()
    instructions = ['## Studio Complete downloads', '',
                    'Choose one package for your operating system. All formats contain the same edition.', '']
    for path in assets:
        if path.name == sums:
            continue
        if path.stat().st_size >= limit:
            require(path.name in desktop, 'Unsupported oversized asset: ' + path.name)
            record = split_file(path, output, hashes[path.name], min(part_size, limit - 1))
            instructions.extend([f"**{path.name}** · Download all {len(record['parts'])} numbered parts, "
                                 'the matching manifest and reassemble_evidence.py. With Python 3.11+ run',
                                 '', '~~~sh', f'python reassemble_evidence.py reassemble "{path.name}.parts.json"',
                                 '~~~', '', f"Reconstructed SHA-256 is `{hashes[path.name]}`.", ''])
        else:
            target = output / path.name
            try:
                os.link(path, target)
            except OSError:
                if target.exists():
                    raise
                shutil.copyfile(path, target)
            if path.name in desktop:
                instructions.extend([f'**{path.name}** · {path.stat().st_size / 2**20:.0f} MiB', ''])
    files = preflight_assets(output, limit)
    with (output / sums).open('x', encoding='utf-8', newline='\n') as stream:
        for path in files:
            digest = checksum(path)
            require(path.name not in hashes or digest == hashes[path.name], 'Changed asset: ' + path.name)
            stream.write(f'{digest}  {path.name}\n')
    return preflight_assets(output, limit), '\n'.join(instructions) + '\n'


def gh_json(*args):
    return json.loads(subprocess.check_output(['gh', *args], encoding='utf-8'))


def verify_draft(repo, tag, commit, expected):
    draft = gh_json('release', 'view', tag, '--repo', repo, '--json',
                    'databaseId,isDraft,tagName,targetCommitish')
    require(draft['tagName'] == tag and draft['isDraft'] is True and draft['targetCommitish'] == commit,
            'Draft source identity changed')
    pages = gh_json('api', '--paginate', '--slurp',
                    f"repos/{repo}/releases/{draft['databaseId']}/assets?per_page=100")
    rows = [row for page in pages for row in page]
    require(len(rows) == len(expected) and {row['name'] for row in rows} == set(expected),
            'Draft inventory differs from verified files')
    for row in rows:
        item = expected[row['name']]
        require(row['state'] == 'uploaded' and row['size'] == item['bytes'] and
                row['digest'] == 'sha256:' + item['sha256'], 'Upload mismatch: ' + row['name'])
    return draft['databaseId']


def stage(directory, output, receipt):
    env = os.environ
    branch, commit, repo = env['GITHUB_REF_NAME'], env['GITHUB_SHA'], env['GITHUB_REPOSITORY']
    run_id, attempt = env['GITHUB_RUN_ID'], env['GITHUB_RUN_ATTEMPT']
    require(branch in ('main', 'experimental'), 'Choose main or experimental')
    preview_tag(__version__, branch, commit, run_id, attempt)
    files, intro = delivery(directory, output, __version__, commit)
    inventory = {p.name: dict(bytes=p.stat().st_size, sha256=checksum(p)) for p in files}
    tag = publish(output, __version__, branch, commit, run_id, attempt, repo, intro=intro)
    identity = verify_draft(repo, tag, commit, inventory)
    original = {p.name: checksum(p) for p in directory.iterdir()
                if p.name.endswith(('Windows-x64-Setup.exe', 'Windows-x64-Portable.zip', 'Linux-x86_64.tar.gz'))}
    receipt.write_text(json.dumps(dict(version=__version__, commit=commit, branch=branch, repo=repo,
                                       run_id=run_id, attempt=attempt, tag=tag, release_id=identity,
                                       inventory=inventory, original=original), indent=2), encoding='utf-8')
    print('Verified draft', tag, 'with', len(inventory), 'assets')


def check_sessions(candidate, windows, ubuntu):
    prefix = 'IC-Design-Studio-' + candidate['version'] + '-'
    for platform, filename, source in [('windows', 'Windows-x64-Setup.exe', windows),
                                       ('ubuntu', 'Linux-x86_64.tar.gz', ubuntu)]:
        report = json.loads(source.read_text(encoding='utf-8'))
        reasons = blockers(report, candidate['commit'], candidate['original'][prefix + filename], platform)
        require(report.get('status') == 'passed' and not reasons, platform + ' blocked: ' + ', '.join(reasons))
        if platform == 'windows':
            row = next(item for item in report['observations'] if item['id'] == 'publisher')
            require(str(row.get('notes') or '').strip(), 'Record the Windows publisher or unsigned-preview decision')


def promote(args):
    # The receipt comes directly from the successful main workflow, never a PR attachment.
    repo = args.repository
    require(re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repo) and re.fullmatch(r'[1-9]\d*', args.run),
            'Expected owner/repository and a numeric run ID')
    info = gh_json('api', f'repos/{repo}/actions/runs/{args.run}')
    require(info['head_branch'] == 'main' and info['event'] == 'workflow_dispatch' and
            info['path'] == '.github/workflows/release-preview.yml' and info['conclusion'] == 'success'
            and info['head_sha'] == args.commit, 'Expected a successful main candidate at this commit')
    import tempfile
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run(['gh', 'run', 'download', args.run, '--repo', repo, '--name',
                        'complete-receipt-' + str(info['run_attempt']), '--dir', folder], check=True)
        data = json.loads((Path(folder) / 'candidate.json').read_text(encoding='utf-8'))
    tag = preview_tag(__version__, 'main', args.commit, args.run, str(info['run_attempt']))
    require((data['tag'], data['repo'], data['commit'], data['version'], data['branch']) ==
            (tag, repo, args.commit, __version__, 'main'), 'Wrong release receipt')
    check_sessions(data, args.windows, args.ubuntu)
    require(verify_draft(repo, tag, args.commit, data['inventory']) == data['release_id'], 'Replaced draft')
    promote_draft(tag, public_tag(__version__, 'main'), __version__, args.commit, repo, subprocess.run)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    commands.add_parser('stage')
    release = commands.add_parser('promote')
    for key in ('repository', 'run', 'commit', 'windows', 'ubuntu'):
        release.add_argument('--' + key, required=True, type=Path if key in ('windows', 'ubuntu') else str)
    args = parser.parse_args()
    if args.action == 'stage':
        stage(Path('release'), Path('delivery'), Path('candidate.json'))
    else:
        promote(args)


if __name__ == '__main__':
    main()
