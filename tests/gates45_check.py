"""Synthetic log/observer fixtures only. No byte from a phone or real device."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from gates45_check import baseline,compare,PHASE
from gates45_package import config,LAB,DOC


def test():
    data=baseline()
    with TemporaryDirectory(dir=LAB) as tmp:
        path=Path(tmp)
        log=path/'test.log'
        obs=path/'obs.json'
        def reject(func,*args):
            try:func(*args)
            except (AssertionError,ValueError,AttributeError):return
            raise AssertionError('unexpected match')
        for phase,key in PHASE.items():
            ref=data[key]
            app={k:v for k,v in ref.items() if k.startswith('/application/')}
            lines=['OASIS43 gate0_probe NEW','BEGIN gate0_probe tick=1',
                   'VOLUME \\DiskA\\ S A available=67108864 total=134217728',
                   'VOLUME \\DiskA3\\ S B available=16777216 total=33554432']
            for name,v in app.items():
                lines.append('APP \\DiskA\\Application\\'+name[13:].replace('/','\\')+
                             ' size='+str(v['bytes'])+' sha256='+v['sha256'])
            lines+=['APP_SUMMARY files=%d bytes=%d'%(len(app),sum(v['bytes'] for v in app.values())),
                    'END OK tick=3']
            raw='\r\n'.join(lines)+'\r\n'
            def write(text,**kwargs):
                log.write_bytes(text.encode('ascii'))
                record=dict(phase=phase,log_sha256=sha256(log.read_bytes()).hexdigest(),
                            model='GD13MY.KOR.SOP.00.061',boot='cold_without_update_media',
                            marker='absent',update_state='normal',
                            shared_and_model={k:v for k,v in ref.items() if k not in app})
                obs.write_text(json.dumps(record|kwargs))
            write(raw)
            assert compare(phase,log,obs)['installation']=='HOLD'
            for item in [dict(marker='present'),dict(marker='unknown'),dict(update_state='pending'),
                         dict(shared_and_model={}),dict(boot='warm'),dict(log_sha256='0'*64)]:
                write(raw,**item)
                reject(compare,phase,log,obs)
            for changed in [raw.replace('END OK','END PARTIAL'),raw.replace('67108864','32'),
                            raw.replace(lines[4],lines[5]),raw.replace(lines[4]+'\r\n',''),
                            raw.replace('sha256=','sha256=f',1),
                            raw.replace('APP_SUMMARY','UNREAD name\r\nAPP_SUMMARY')]:
                write(changed)
                reject(compare,phase,log,obs)
        ini=DOC/'oasis45/APP-return45.ini'
        config(ini,True)
        for wrong in ['i30-aare-client-key.pem','i30-aare-client.pem','..\\other.dll','i30nav.dll']:
            bad=path/'input.ini'
            bad.write_bytes(ini.read_bytes().replace(b'i30usb.dll',wrong.encode()))
            reject(config,bad,True)
    print('Four baseline comparisons, 48 unsafe states and four forbidden deletion changes checked')


if __name__=='__main__':
    if not __debug__:raise ValueError()
    test()
