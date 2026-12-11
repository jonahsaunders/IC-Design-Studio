"""Opt-in runs of the exact exported gds.yaml in a user-selected GitHub repository."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import quote
from zipfile import ZipFile
from . import tapeout, tapeout_review


def gh(*args):
    try:
        response = subprocess.run(['gh', *args], capture_output=True, text=True, encoding='utf-8',
                                  errors='replace', timeout=90, creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    except FileNotFoundError as exc:
        raise ValueError('Install and authenticate GitHub CLI to run an exported workflow.') from exc
    if response.returncode:
        raise ValueError(response.stderr.strip()[:1500] or 'GitHub CLI failed.')
    return json.loads(response.stdout) if response.stdout.strip() and args[0]=='api' else {}


def dispatch(project, cell_id, package, repo, branch, call=gh):
    if not re.fullmatch(r'[\w.-]+/[\w.-]+',repo) or not re.fullmatch(r'[\w][\w./-]*',branch) or '..' in branch:
        raise ValueError('Enter owner/repository and a branch name.')
    manifest, stamp, _ = tapeout_review.current_source(project, package, cell_id)
    prefix = 'repos/' + repo
    def head():
        return call('api', prefix+'/branches/'+quote(branch, safe=''))['commit']['sha']
    commit = head()
    tree = call('api', prefix+'/git/trees/'+commit+'?recursive=1')
    if tree.get('truncated') or not tree.get('tree'):
        raise ValueError('Cannot verify the complete remote export. Check the branch and repository.')
    remote = {entry['path']:entry['sha'] for entry in tree['tree']
              if entry['type']=='blob' and entry['mode'] in ('100644','100755')}
    with ZipFile(package) as archive:
        for path in [tapeout.MANIFEST, *manifest['sha256']]:
            if path not in (tapeout.MANIFEST,'info.yaml','.github/workflows/gds.yaml') and not path.startswith(('src/','test/','studio/')):
                continue
            data = archive.read(path)
            expected = stamp if path==tapeout.MANIFEST else manifest['sha256'][path]
            # Git's blob identity includes the object type, length and a NUL.
            blob = hashlib.sha1(f'blob {len(data)}\0'.encode('ascii') + data, usedforsecurity=False).hexdigest()
            if tapeout._sha(data)!=expected or remote.get(path)!=blob:
                raise ValueError('The remote export differs at ' + path + '. Push the reviewed export first.')
    if manifest['sha256']['.github/workflows/gds.yaml'] != tapeout._sha(tapeout._WORKFLOW.encode('ascii')):
        raise ValueError('Re-export the current workflow before starting a new run.')
    state = dict(repo=repo, branch=branch, commit=commit, stamp=stamp, run=None)
    state['seen'] = [j['id'] for j in runs(state, call)]
    if head() != commit:
        raise ValueError('The selected branch moved. Recheck the remote export.')
    call('api', '--method','POST',prefix+'/actions/workflows/gds.yaml/dispatches','-f','ref='+branch)
    return state


def runs(state, call):
    url = ('repos/' + state['repo'] + '/actions/workflows/gds.yaml/runs?event=workflow_dispatch&branch=' +
           quote(state['branch'], safe='') + '&head_sha=' + state['commit'] + '&per_page=30')
    return call('api', url)['workflow_runs']


def poll(state, call=gh):
    prefix = 'repos/' + state['repo'] + '/actions/runs/'
    if not state['run']:
        fresh = [r for r in runs(state, call) if r['id'] not in state['seen']
                 and r['head_sha']==state['commit'] and r['head_branch']==state['branch']]
        if len(fresh) > 1:
            raise ValueError('Multiple matching builds started. Select the intended artifact manually.')
        if not fresh:
            return 'Waiting for GitHub to schedule the build', False
        state['run'] = fresh[0]['id']
    path = prefix + str(state['run'])
    run = call('api', path)
    if run['head_sha'] != state['commit']:
        raise ValueError('Workflow ran on a different commit.')
    jobs = call('api', path+'/jobs')['jobs']
    return (' · '.join(j['name']+' '+(j['conclusion'] or j['status']) for j in jobs) or run['status'],
            run['status']=='completed')


def download(state, folder):
    destination = Path(folder)/('studio-uart-' + str(state['run']))
    destination.mkdir(exist_ok=False)
    gh('run','download',str(state['run']),'--repo',state['repo'],'--name','studio-uart-review',
       '--dir',str(destination.resolve()))
    receipt = json.loads((destination/'receipt.json').read_bytes())
    if (str(receipt['run']) != str(state['run']) or receipt['repository'].casefold() != state['repo'].casefold()
            or receipt['commit'] != state['commit'] or receipt['manifest'] != state['stamp']):
        raise ValueError('Downloaded receipt belongs to a different source or run.')
    return destination
