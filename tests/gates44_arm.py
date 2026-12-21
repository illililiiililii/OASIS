"""Run final PE policy checks and force marker/log errors in ARM memory only."""
import json
import os
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from gates43_arm import Gate, ROOT, inspect, rom_exports
from gates44_media import ROOT as LAB, OLD, validate, PROFILES, sha256
from build_gates43 import BASE, EXTRAS


class Marker(Gate):
    def GetFileAttributesW(self,path,*_):
        name=self.utf16(path)
        assert name in [ROOT+i for i in ('MID.RUN','LONG.RUN','STOP')]
        mode={'both':['MID.RUN','LONG.RUN'],'bad':['MID.RUN'],'stop':['STOP','LONG.RUN'],
              'dir':['MID.RUN'],'mid':['MID.RUN','STOP']}
        if name[len(ROOT):] in mode.get(self.fault,[]):
            return 16 if self.fault=='dir' else 128
        return 0xffffffff

    def CreateFileW(self,path,access,share,security,creation,flags,template):
        if self.utf16(path) in [ROOT+'MID.RUN',ROOT+'LONG.RUN']:
            assert (access,share,creation)==(0x80000000,1,3)
            self.opened.add(23)
            return 23
        return super().CreateFileW(path,access,share,security,creation,flags,template)

    def GetFileSize(self,h,hi,*rest):
        if h==23:
            self.write32(hi,0)
            return int(self.fault=='bad')
        return super().GetFileSize(h,hi,*rest)


def audit():
    exports=rom_exports(Path(os.environ['GD13MY_HOME_EXPORTS']))
    result={}
    for profile in PROFILES:
        z=LAB/('OASIS44-'+profile+'-HOLD.zip')
        files=validate(z,profile)
        result[profile]=dict(archive_sha256=sha256(z.read_bytes()).hexdigest(),files=files)
        if profile=='all':continue
        exe=(LAB/'verified' if profile=='sw' else OLD/'OASIS43')/PROFILES[profile][0]
        assert sha256(exe.read_bytes()).hexdigest()==files['oasis43/'+exe.name]
        names=[item['name'] for item in inspect(exe,exports)['imports']]
        assert names==BASE+EXTRAS[exe.stem].split()
        result[profile].update(bytes=exe.stat().st_size,imports=names)
        for mode,rc in [('internal',80),('nonusb',80),('alias',80),('missing',81),('used',82),
                        ('short',91),('flush',91),('readback',91)]:
            Marker(exe,mode).run_gate(rc)
        if profile=='sw':
            for mode,msg in [('low','FAIL low_ram'),('dir','FAIL mode_type'),('bad','FAIL mode_size'),
                             ('both','FAIL mode '),('stop','gops=150'),('mid','gops=20')]:
                line=Marker(exe,mode).run_gate(20)
                assert msg.encode() in line and b' OPEN ' not in line
                if mode in ('mid','stop'):assert b'FAIL stop_budget' in line
        else:
            assert b'END OK' in Gate(exe,'normal').run_gate(0)
    return result


if __name__=='__main__':
    if not __debug__:raise ValueError()
    (LAB/'media.json').write_text(json.dumps(audit(),indent=2)+'\n')
