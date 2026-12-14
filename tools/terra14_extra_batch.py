"""Run GDI, DSP and trace controls serially after other guests have exited."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from time import monotonic
import psutil

root = Path(__file__).resolve().parents[1]
out = Path('D:/GD13MY-Dev-Interim/Workspace/accel10/av13')
control = '54c5dfc4eb6b2fb3e06d452dec84dd47f520b2a0190bd98abef796292d8ebbe6'
trace = '8485359c869c600d5e6365af854496f60945ec9a88a7e0691d73dedf3eacea13'
nav = 'bbee8173ddccb2fd0e8605d35ca0f01d466c2e74b522decbcc68656bb847a28e'
dsp = '3c1a2cc1f977f5855ad429efb3e586f72b822fd0cabbc61ab8be288f7c3b836b'
dspnav = '7883c8be3f4468e6d174f7b99fac5cbdba7dd69f1f71ca1bb489f4384c09120d'
runs = []
for mode, i in [('control',1),('trace',1),('trace',2),('control',2),('control',3),('trace',3)]:
    name = 'terra14'+mode+str(i)
    runs.append((name, ['terra14_trace_run.py',mode,name,'--usb-sha256',trace if mode=='trace' else control,'--nav-sha256',nav]))
name='terra14lcd1'
runs.append((name,['terra14_trace_run.py','trace',name,'--usb-sha256',trace,
                   '--nav-sha256',nav,'--lcd-samples']))
for i in range(1,4):
    name='terra14gdi'+str(i)
    runs.append((name,['terra14_gdi_run.py',name]))
for i in range(1,4):
    name='terra14dsp'+str(i)
    runs.append((name,['terra14_dsp_run.py',name,'--usb-sha256',dsp,'--nav-sha256',dspnav]))
name='terra14gdiprof1'
runs.append((name,['terra14_gdi_sample.py',name]))
if sys.argv[1:] == ['--dsp-only']:
    runs=[]
    for i in range(1,4):
        name='terra14dspfix'+str(i)
        runs.append((name,['terra14_dsp_run.py',name,'--usb-sha256',dsp,'--nav-sha256',dspnav]))
    name='terra14gdiprof1'
    runs.append((name,['terra14_gdi_sample.py',name]))
elif sys.argv[1:]:
    raise SystemExit('Expected no arguments or --dsp-only')
assert all(not (out/name).exists() and not (out/(name+'.stdout')).exists() for name,_ in runs)
env = os.environ.copy()
env['GD13MY_HOME_CC'] = 'C:/Users/Admin/AppData/Local/i30-phase5-tools/arm-gnu-14.2/bin/arm-none-eabi-gcc.exe'
env['GD13MY_HOME_EXPORTS'] = 'D:/GD13MY-Dev-Interim/Tools/phase1-rom.json'
env['PYTHONPATH'] = str(root/'tools') + os.pathsep + str(root/'src')
env['TEMP'] = env['TMP'] = 'D:/GD13MY-Dev-Interim/Temp'
for name,cmd in runs:
    if shutil.disk_usage(out).free < 10*1024**3:
        raise SystemExit('Space reserve; no next run launched')
    guest_names=('av13_virtual.py','terra14_trace_run.py','terra14_gdi_run.py','terra14_gdi_sample.py',
                 'terra14_dsp_run.py','view_gd13my.py','observe-phases',
                 'observe-physical-audio','emulate_gd13my.py','verify_gd13my_virtual_phone.py')
    for process in psutil.process_iter(('pid','name','cmdline')):
        try:
            if (process.info['pid'] != os.getpid() and
                (process.info['name'] or '').lower() in ('python.exe','pythonw.exe') and
                any(n in ' '.join(process.info['cmdline'] or []).lower() for n in guest_names)):
                raise SystemExit('Another guest may be active; no next run launched')
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    start=monotonic()
    print(json.dumps(dict(event='start',name=name)),flush=True)
    with (out/(name+'.stdout')).open('x',encoding='utf-8') as stdout, \
         (out/(name+'.stderr')).open('x',encoding='utf-8') as stderr:
        code=subprocess.call([sys.executable,'-B',str(root/'tools'/cmd[0]),*cmd[1:]],
                             cwd=root,env=env,stdout=stdout,stderr=stderr)
    print(json.dumps(dict(event='end',name=name,exit_code=code,host_elapsed_s=monotonic()-start)),flush=True)
