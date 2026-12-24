"""TEMPORARY: replay the packaging steps that precede the screenshot test."""
import re,subprocess,sys
from pathlib import Path
import yaml
steps=[s for j in yaml.safe_load(Path('.github/workflows/build-desktop.yml').read_text(encoding='utf-8'))['jobs'].values() for s in j.get('steps',[])]
names=[s.get('name') for s in steps];a=names.index('Test core')+1;b=names.index('Test clean schematic and layout screenshots')
import os
gui=Path('icstudio/gui.py');new=gui.read_text(encoding='utf-8')
old=new.replace("QSettings(QSettings.defaultFormat(),QSettings.UserScope,'ICDesignStudio','Studio')","QSettings('ICDesignStudio','Studio')");assert old!=new
clear="from PySide6.QtCore import QSettings;QSettings('ICDesignStudio','Studio').clear()"
def play(title,text):
    gui.write_text(text,encoding='utf-8');subprocess.run([sys.executable,'-c',clear])
    for s in steps[a:b]:
        if 'Linux' in str(s.get('if','')) or 'run' not in s:continue
        for line in s['run'].splitlines():
            if line.startswith('python tests/') and '$' not in line:
                r=subprocess.run(line.replace('python',sys.executable,1),shell=True,env={**os.environ,**{k:str(v) for k,v in s.get('env',{}).items() if '$' not in str(v)}},capture_output=True,text=True,errors='replace',timeout=400)
                print(title,r.returncode,line[:90],flush=True)
    r=subprocess.run([sys.executable,'tests/gui_screenshots.py','--out','build/replay-'+title],capture_output=True,text=True,errors='replace')
    print('REPLAY',title,r.returncode,(r.stdout+r.stderr)[-1500:],flush=True);return r.returncode
o=play('old',old);n=play('new',new);print('REPLAY RESULT old',o,'new',n);sys.exit(n)
