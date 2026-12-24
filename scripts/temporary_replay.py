"""TEMPORARY: find what makes the screenshot test fail in Windows packaging."""
import os,re,subprocess,sys
from pathlib import Path
gui=Path('icstudio/gui.py');new=gui.read_text(encoding='utf-8')
old=new.replace("QSettings(QSettings.defaultFormat(),QSettings.UserScope,'ICDesignStudio','Studio')","QSettings('ICDesignStudio','Studio')");assert old!=new
def py(*a,**k):return subprocess.run([sys.executable,*a],capture_output=True,text=True,encoding='utf-8',errors='replace',**k)
def shot(title):
    r=py('tests/gui_screenshots.py','--out','build/order-'+title);print('ORDER',title,r.returncode,(r.stdout+r.stderr).strip()[-900:].replace('\n',' | '),flush=True)
def dump(title):
    r=py('-c',"from PySide6.QtCore import QSettings;s=QSettings('ICDesignStudio','Studio');[print('KEY',k,repr(s.value(k))[:330]) for k in s.allKeys() if 'state' not in k and 'geometry' not in k and 'workspaces' not in k]");print('ORDER registry',title);print(r.stdout+r.stderr,flush=True)
py('-c',"from PySide6.QtCore import QSettings;QSettings('ICDesignStudio','Studio').clear()")
gui.write_text(old,encoding='utf-8')
if sys.argv[1]=='quick':
    shot('old-clean')
else:
    with open('build/core.log','w',encoding='utf-8') as log:
        r=subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-v'],stdout=log,stderr=subprocess.STDOUT)
    print('ORDER core suite',r.returncode,flush=True);print(Path('build/core.log').read_text(encoding='utf-8',errors='replace')[-1500:])
    dump('after core');shot('old-after-core')
    gui.write_text(new,encoding='utf-8');shot('new-after-core')
