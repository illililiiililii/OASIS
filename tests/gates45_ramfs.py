"""Read-only CE ROM inventory and RAMFS path refusal on all three final ARM PEs."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import sys
import json
from pathlib import Path
import re

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from gates43_arm import Gate
from gates44_media import OLD,ROOT,PROFILES,expected
from inspect_ce import inspect_rom,module_headers
from phase1_rom import expand
from probe_gd13my_tfat_guard import rom_file
from oasis32_view import ROM
from oasis29_explorer import ROM_SHA256


class NoRamFiles(Gate):
    def GetModuleFileNameW(self,mod,ptr,n,*args):
        if self.fault=='temp':
            name='\\Temp\\'+self.path.name
            self.w(ptr,name)
            return len(name)
        return super().GetModuleFileNameW(mod,ptr,n,*args)

    def CeGetVolumeInfoW(self,path,level,v,*args):
        rc=super().CeGetVolumeInfoW(path,level,v,*args)
        if self.utf16(path).startswith('\\DiskB'):
            # Preserve STORE to test the independent RAMFS veto.
            self.write32(v+8,0x20|0x40)
        return rc

    def CreateFileW(self,*args):
        raise AssertionError('unexpected file open')


def check():
    cases=[]
    for key in ['gate0','dry','sw']:
        exe=(ROOT/'verified' if key=='sw' else OLD/'OASIS43')/PROFILES[key][0]
        assert sha256(exe.read_bytes()).hexdigest()==expected(key)['oasis43/'+exe.name]
        with redirect_stdout(StringIO()):
            for fault in ('temp','ram_alias'):
                g=NoRamFiles(exe,fault)
                g.run_gate(80)
                assert not {'CreateFileW','WriteFile','RegSetValueExW','DeviceIoControl'}.intersection(g.calls)
                cases.append([exe.name,fault,g.exit_status])
    raw=ROM.read_bytes()
    assert sha256(raw).hexdigest()==ROM_SHA256
    index,read=inspect_rom(raw,include_reader=True)
    names={row['name'].lower():row for row in index['contents']}
    drivers='explorer.exe usbd.dll usbhid.dll hidparse.dll kbdhid.dll mouhid.dll musbhcd.dll'.split()
    assert set(drivers)<=names.keys()
    hive=rom_file(index,read,'default.hv').lower()
    offsets={n:[hex(r.start()) for r in re.finditer(re.escape(n.encode('utf-16le')),hive)]
             for n in ('mouhid.dll','usbhid.dll','kbdhid.dll')}
    assert all(offsets.values())
    hub=[]
    for span,_,length,addr,_,flags,_ in module_headers(names['musbhcd.dll'],read)[2]:
        if not length:continue
        data=read(addr,length)[0]
        if flags&0x2000:data=expand(data,int.from_bytes(data[:3],'little'))
        for token in ('DEVICE_CONFIG_STATUS_CREATE_NEW_HUB','DEVICE_CONFIG_STATUS_SCHEDULING_GET_HUB_DESCRIPTOR'):
            if token.encode('utf-16le') in data:hub.append(token)
    assert len(hub)==2
    return dict(rom=ROM_SHA256,components=drivers,hive_offsets=offsets,hub_states=hub,denied=cases)


if __name__=='__main__':
    if not __debug__:raise ValueError()
    print(json.dumps(check(),indent=2))
