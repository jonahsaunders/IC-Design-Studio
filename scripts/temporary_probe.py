"""TEMPORARY: find the packaging stage after which the screenshot test fails."""
import os,subprocess,sys
from pathlib import Path
env={**os.environ,'QT_QPA_PLATFORM':'offscreen'}
spice=Path('icstudio/assets/runtime/ngspice/ngspice.exe').resolve()
if spice.is_file():env['ICSTUDIO_TEST_NGSPICE']=str(spice)
gui=Path('icstudio/gui.py');new=gui.read_text(encoding='utf-8')
old=new.replace("QSettings(QSettings.defaultFormat(),QSettings.UserScope,'ICDesignStudio','Studio')","QSettings('ICDesignStudio','Studio')");assert old!=new
SAVE="import sys,json;from PySide6.QtCore import QSettings;s=QSettings('ICDesignStudio','Studio');print(json.dumps([k for k in s.allKeys() if k.startswith('editor/layers/')]))"
DROP="import sys,json;from PySide6.QtCore import QSettings;s=QSettings('ICDesignStudio','Studio');[s.remove(k) for k in s.allKeys() if k.startswith('editor/layers/') and k not in json.loads(sys.argv[1])]"
def py(*a):return subprocess.run([sys.executable,*a],capture_output=True,text=True,encoding='utf-8',errors='replace',env=env)
before=py('-c',SAVE).stdout.strip() or '[]'
try:
    for name,text in (('new',new),('old',old)):
        gui.write_text(text,encoding='utf-8');r=py('tests/gui_screenshots.py','--out','build/probe-'+name)
        print('PROBE',sys.argv[1],name,r.returncode,(r.stdout+r.stderr).strip()[-1500:].replace('\n',' | '),flush=True)
finally:
    gui.write_text(new,encoding='utf-8');py('-c',DROP,before)
