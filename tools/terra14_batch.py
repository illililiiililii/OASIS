"""Run eight additional virtual-phone experiments strictly sequentially."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from time import monotonic

root = Path(__file__).resolve().parents[1]
out = Path('D:/GD13MY-Dev-Interim/Workspace/accel10/av13')
runs = [('planar','terra14p2'),('planar','terra14p3'),
        ('packed','terra14u1'),('packed','terra14u2'),('packed','terra14u3'),
        ('h264bsd','terra14h1'),('h264bsd','terra14h2'),('h264bsd','terra14h3')]
assert all(not (out/name).exists() and not (out/(name+'.stdout')).exists() for _,name in runs)
env = os.environ.copy()
env['GD13MY_HOME_CC'] = 'C:/Users/Admin/AppData/Local/i30-phase5-tools/arm-gnu-14.2/bin/arm-none-eabi-gcc.exe'
env['GD13MY_HOME_EXPORTS'] = 'D:/GD13MY-Dev-Interim/Tools/phase1-rom.json'
env['PYTHONPATH'] = str(root/'tools') + os.pathsep + str(root/'src')
env['TEMP'] = env['TMP'] = 'D:/GD13MY-Dev-Interim/Temp'
for mode,name in runs:
    if shutil.disk_usage(out).free < 10*1024**3:
        raise SystemExit('Space reserve; no next run launched')
    start = monotonic()
    print(json.dumps(dict(event='start',mode=mode,name=name)), flush=True)
    with (out/(name+'.stdout')).open('x',encoding='utf-8') as stdout, \
         (out/(name+'.stderr')).open('x',encoding='utf-8') as stderr:
        code = subprocess.call([sys.executable,'-B',str(root/'tools/av13_virtual.py'),mode,name],
                               cwd=root,env=env,stdout=stdout,stderr=stderr)
    print(json.dumps(dict(event='end',mode=mode,name=name,exit_code=code,
                          host_elapsed_s=monotonic()-start)), flush=True)
