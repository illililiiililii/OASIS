"""Exercise the actual CE PE files on ARM, modeling only documented OS calls."""
from pathlib import Path
import hashlib
import os
import struct
import sys
from time import monotonic

import emulate_ce_probe as p
from inspect_ce_pe import inspect, rom_exports
from unicorn.arm_const import UC_CPU_ARM_926, UC_ARM_REG_PC

p.SHIMS=0x500000
p.THREAD_RETURN=p.SHIMS+0xffc
p.DATA=0x600000
p.STACK=0x700000
p.MAIN_STACK=p.STACK+0x10000
p.UC_CPU_ARM_TI925T=UC_CPU_ARM_926
p.inspect=lambda f,_:inspect(f,rom_exports(Path(os.environ['GD13MY_HOME_EXPORTS'])))
p.rom_exports=lambda:None
ROOT='\\DiskB\\OASIS43\\'


class Gate(p.ProbeMachine):
    def __init__(self,path,fault):
        self.path=path
        self.fault=fault
        self.ticket=path.with_suffix('.log').read_bytes()
        self.offset=0
        self.disk=self.ticket+(b'OLD' if fault=='used' else b'')
        self.flushed=0
        self.opened=set()
        self.q=1000
        self.heap=False
        super().__init__(path)
        self.cpu.mem_map(0x1000000,8<<20)

    def track_stack(self,*args):
        pass

    def w(self,ptr,s):
        self.cpu.mem_write(ptr,(s+'\0').encode('utf-16le'))

    def GetModuleFileNameW(self,mod,ptr,n,*_):
        name=ROOT+self.path.name
        if self.fault=='internal':
            name=name.replace('DiskB','DiskA')
        self.w(ptr,name)
        return len(name)

    def CeGetVolumeInfoW(self,path,level,v,*_):
        assert self.read32(v)==144 and level==0
        self.write32(v+8,32)
        self.write32(v+12,4096)
        self.w(v+16,'DSK2:' if self.utf16(path).startswith('\\DiskB') and self.fault!='alias' else 'DSK1:')
        self.w(v+80,'Part00')
        return 1

    def FindFirstStore(self,s,*_):
        assert self.read32(s)==240
        self.w(s+4,'DSK2:')
        self.write32(s+88,0 if self.fault=='nonusb' else 1024)
        self.write32(s+184,512)
        self.opened.add(88)
        return 88

    def FindNextStore(self,*_):return 0

    def FindCloseStore(self,h,*_):
        self.opened.remove(h)
        return 1

    def CreateFileW(self,path,access,share,security,creation,flags,template):
        name=self.utf16(path)
        assert creation==3
        if self.fault=='missing':return 0xffffffff
        if access==0x80000000:
            assert name=='\\DiskA\\Application\\test.bin'
            self.opened.add(19)
            self.appread=False
            return 19
        assert access==0xc0000000 and name==ROOT+self.path.stem+'.log' and share==0
        self.opened.add(21)
        return 21

    def GetFileSize(self,h,hi,*_):
        self.write32(hi,0)
        return 3 if h==19 else len(self.disk)

    def SetFilePointer(self,h,off,hi,kind,*_):
        assert h==21 and not hi and not kind and off<=len(self.disk)
        self.offset=off
        return off

    def ReadFile(self,h,ptr,n,got,*_):
        if h==19:
            data=b'' if self.appread or self.fault=='truncated' else b'abc'
            self.appread=True
        else:
            assert h==21
            data=self.disk[self.offset:self.offset+n]
            if self.flushed and self.fault=='readback':data=b'?'+data[1:]
            self.offset+=len(data)
        self.cpu.mem_write(ptr,data)
        self.write32(got,len(data))
        return 1

    def WriteFile(self,h,ptr,n,got,*_):
        assert h==21 and h in self.opened and self.offset==len(self.disk)
        size=n-(self.fault=='short')
        self.disk+=bytes(self.cpu.mem_read(ptr,size))
        self.offset+=size
        self.write32(got,size)
        return 1

    def FlushFileBuffers(self,h,*_):
        assert h==21
        self.flushed+=1
        return int(self.fault!='flush')

    def CloseHandle(self,h,*_):
        self.opened.remove(h)
        return 1

    def LocalAlloc(self,flags,n,*_):
        assert not self.heap and n==8<<20 and self.flushed>=2
        self.heap=True
        return 0x1000000

    def LocalFree(self,ptr,*_):
        assert self.heap and ptr==0x1000000
        self.heap=False
        return 0

    def GlobalMemoryStatus(self,v,*_):
        assert self.read32(v)==32
        self.write32(v+8,256<<20)
        self.write32(v+12,(8 if self.fault=='low' else 96)<<20)
        return 0

    def Sleep(self,n,*_):
        self.ticks+=n
        return 0

    def GetFileAttributesW(self,path,*_):
        if self.fault=='stop':
            assert self.utf16(path) in (ROOT+'LONG.RUN',ROOT+'STOP')
            return 32
        return 0xffffffff

    def GetIdleTime(self,*_):return self.ticks//2
    def QueryPerformanceFrequency(self,ptr,*_):
        self.cpu.mem_write(ptr,struct.pack('<Q',1000))
        return 1

    def QueryPerformanceCounter(self,ptr,*_):
        self.q+=10
        self.cpu.mem_write(ptr,struct.pack('<Q',self.q))
        return 1

    def GetThreadTimes(self,h,c,e,k,u,*_):
        assert h==65
        for addr in [c,e,k,u]:
            self.cpu.mem_write(addr,struct.pack('<Q',self.q*5000))
        return 1

    def RegOpenKeyExW(self,k,name,opt,rights,out,*_):
        assert not rights
        self.write32(out,101)
        return 0

    def RegEnumKeyExW(self,*_):return 259
    def RegQueryValueExW(self,*_):return 2
    def RegCloseKey(self,*_):return 0
    def GetVersionExW(self,v,*_):
        self.write32(v+4,6)
        return 1

    def GetSystemInfo(self,*_):return 0
    def GetSystemTime(self,*_):return 0
    def GetLocalTime(self,*_):return 0
    def GetTimeZoneInformation(self,*_):return 0
    def IsProcessorFeaturePresent(self,*_):return 0
    def GetSystemMetrics(self,n,*_):return [800,480][n]
    def LoadLibraryW(self,path,*_):
        assert self.utf16(path)==r'\Windows\toolhelp.dll'
        return 13

    def FreeLibrary(self,*_):return 1
    def GetProcAddressW(self,h,name,*_):
        ptr=p.SHIMS+0x400+len(self.shims)*4
        self.shims[ptr]=self.utf16(name)
        return ptr

    def CreateToolhelp32Snapshot(self,flags,pid,*_):
        assert flags==2 and not pid
        return 42

    def Process32First(self,h,data,*_):
        self.w(data+36,'explorer.exe')
        return 1

    def Process32Next(self,*_):return 0
    def CloseToolhelp32Snapshot(self,*_):return 1
    def GetDesktopWindow(self,*_):return 1
    def GetWindow(self,*_):return 0
    def GetDiskFreeSpaceExW(self,path,*extra):
        for addr in extra[:3]:
            self.cpu.mem_write(addr,struct.pack('<Q',1<<32))
        return 1

    def FindFirstFileW(self,path,data,*_):
        assert self.utf16(path)==r'\DiskA\Application\*'
        self.write32(data+32,3)
        self.w(data+40,'test.bin')
        return 9

    def FindNextFileW(self,*_):return 0
    def FindClose(self,*_):return 1
    def GetLastError(self,*_):return 18

    def run_gate(self,expected):
        t=monotonic()
        try:
            self.cpu.emu_start(self.entry,0,timeout=180_000_000)
        finally:
            print(self.path.stem,self.fault,self.exit_status,len(self.disk),self.flushed,
                  round(monotonic()-t,3),hex(self.cpu.reg_read(UC_ARM_REG_PC)),flush=True)
        if expected==0:
            print(self.disk.decode()[-370:],flush=True)
            assert not self.heap and b'END OK' in self.disk
        assert self.exit_status==expected and not self.opened
        if expected in (80,81,82): assert self.flushed==0 and 'WriteFile' not in self.calls
        if expected==91: assert 'LocalAlloc' not in self.calls
        return self.disk


def verify(folder):
    for exe in sorted(folder.glob('*.exe')):
        for mode,rc in [('internal',80),('nonusb',80),('alias',80),('missing',81),('used',82),
                        ('short',91),('flush',91),('readback',91)]:
            Gate(exe,mode).run_gate(rc)
        if exe.stem!='gate0_probe':
            Gate(exe,'low').run_gate(20)
        if exe.stem=='sw_decode_bench':
            stop=Gate(exe,'stop').run_gate(20)
            assert b'pairs=150' in stop and b'FAIL stop_budget' in stop and b' OPEN ' not in stop
        if exe.stem=='gate0_probe':
            partial=Gate(exe,'truncated').run_gate(1)
            assert b'UNREAD ' in partial and b'END PARTIAL' in partial and b'sha256=' not in partial
        out=Gate(exe,'normal').run_gate(0)
        if exe.stem=='sw_decode_bench':
            assert out.count(b'CRC_OK')==4 and out.count(b'FRAME ')==24
        if exe.stem=='stock_dmb_dsp_probe':
            assert b'opened=0 submitted=0' in out and out.count(b'guards=ok')==2
            assert b'ambiguous=quarantine' in out and b'pfn_missing=blocked' in out
        if exe.stem=='gate0_probe':
            assert b'explorer_seen=1' in out and b'utc=implausible' in out
            assert hashlib.sha256(b'abc').hexdigest().encode() in out


if __name__=='__main__':
    assert __debug__
    verify(Path(sys.argv[1]))
