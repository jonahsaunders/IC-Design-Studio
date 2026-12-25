"""TEMPORARY: show tar's random refusal, then run the real workflow steps."""
import json,shutil,subprocess,zipfile,yaml
from pathlib import Path
B=Path('build');N=70000
def make(root,tag,n=N):
    for d in range(n//500):
        p=root/f'case-{d}';p.mkdir(parents=True,exist_ok=True)
        for i in range(500):(p/f'{i}.txt').write_bytes(f'{tag}-{d}-{i}'.encode())
steps={s.get('name'):s for s in yaml.safe_load(Path('.github/workflows/build-desktop.yml').read_text(encoding='utf-8'))['jobs']['windows-release-payload']['steps']}
def run(name):
    p=Path('step.ps1').resolve();p.write_text("$ErrorActionPreference='stop'\n"+steps[name]['run']+"\nif ((Test-Path -LiteralPath variable:\\LASTEXITCODE)) { exit $LASTEXITCODE }\n",encoding='utf-8')
    r=subprocess.run(['pwsh','-command',f". '{p}'"],capture_output=True,text=True,errors='replace');print('STEP',name,r.returncode,(r.stdout+r.stderr)[-900:]);return r.returncode
make(B/'demo-evidence','old')
(B/'demo-evidence/only-in-build.txt').write_text('keep')
down=B/'checkpoint-download';down.mkdir()
src=down/'first.zip'
long='demo-evidence/'+'/'.join(['deep-folder-name-for-path-length']*7)+'/result.raw'
with zipfile.ZipFile(src,'w',zipfile.ZIP_STORED) as z:
    for d in range(N//500):
        for i in range(500):z.writestr(f'demo-evidence/case-{d}/{i}.txt',f'new-{d}-{i}')
    z.writestr('windows-evidence/pw2dn/acceptance.json','{}');z.writestr(long,'long');z.writestr('digital-state/skip.txt','no')
bad=0
for k in range(2):
    c=B/f'copy-{k}.zip';shutil.copyfile(src,c)
    r=subprocess.run(['tar.exe','-xf',str(c),'-C','build','*evidence/*'],capture_output=True,text=True,errors='replace')
    if r.returncode:bad+=1;print('OLD WAY refused',k,r.stderr.strip()[:200],flush=True)
    c.unlink()
print('PROOF old way: refused',bad,'of 2')
make(B/'demo-evidence','old')
assert run('Restore release evidence from the verified local ZIP')==0
wrong=sum((B/f'demo-evidence/case-{d}/{i}.txt').read_bytes()!=f'new-{d}-{i}'.encode() for d in range(N//500) for i in range(500))
deep=Path('\\\\?\\'+str((B/long).resolve()))
print('PROOF new way: wrong files',wrong,'| kept',(B/'demo-evidence/only-in-build.txt').read_text(),'| long path',deep.read_text(),len(str(deep)),'| excluded',not (B/'digital-state').exists(),'| zip removed',not src.exists(),'| temp folder gone',not (B/'first-half').exists(),'| new folder',(B/'windows-evidence/pw2dn/acceptance.json').exists())
# the join step, with real-shaped halves
import sys;sys.path.insert(0,'.')
from scripts import merge_windows_acceptance as m
from tests.test_windows_acceptance_halves import MergeTests
t=MergeTests('test_two_passes_make_one_complete_record_with_all_evidence');t.setUp()
shutil.rmtree(B/'windows-evidence');shutil.copytree(t.folders['first'],B/'windows-evidence')
second=B/'checkpoint-download-second';second.mkdir()
with zipfile.ZipFile(second/'second.zip','w') as z:
    for p in t.folders['second'].rglob('*'):
        if p.is_file():z.write(p,'windows-evidence/'+p.relative_to(t.folders['second']).as_posix())
    z.writestr('other-evidence/x.txt','no')
import os;os.environ['EXPECTED_COMMIT']='c'*40
code=run('Join both Windows acceptance halves')
print('PROOF join step',code,sorted(json.loads((B/'windows-evidence/windows-release.json').read_text()))[:4],len(json.loads((B/'windows-evidence/windows-release.json').read_text())))
t.doCleanups()
