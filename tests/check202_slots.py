"""Attribute every rc 33 in a private ARM copy without changing the lease or retry policy."""
import subprocess
from check188_worker import ROOT


def markers(source):
    lead='MMRESULT i30_playback_write(I30Playback *out, const BYTE *pcm, DWORD size)'
    assert source.count(lead)==1
    start,body=source.split(lead)
    check='if (result != MMSYSERR_NOERROR)\n        return result;'
    boundary='    result = waveOutWrite(handle, header, sizeof(*header));'
    assert body.count(boundary)==1
    before,after=body.split(boundary)
    assert before.count(check)==2
    for kind in (202,203):
        before=before.replace(check,(
            'if (result != MMSYSERR_NOERROR) {\n'
            f'        o50({kind},4,index,result);\n'
            '        return result;\n    }'),1)
    return (start+'extern void o50(unsigned,unsigned,unsigned,unsigned);\n'+lead+before+boundary+
            '\n    o50(204,4,index,result);'+after)


def instrument(path):
    path=path.with_name('ce_wave.c')
    assert path.resolve()==path and path.parents[2]!=ROOT and path.parents[2].name.startswith('receiver188-')
    original=subprocess.check_output(['git','cat-file','blob','637a8d85:src/ce/ce_wave.c'],cwd=ROOT)
    src=original.decode().replace('\r\n','\n')
    assert path.read_text(encoding='utf8')==src
    path.write_text(markers(src),encoding='utf8',newline='\n')


def layout(dll,creds,ctx):
    from check194_extent import compare_site,AudioMonitor,pefile
    raw=dll.read_bytes()
    with pefile.PE(data=raw) as pe:
        print('layout',len(raw),[s.SizeOfRawData for s in pe.sections],pe.OPTIONAL_HEADER.SizeOfImage,flush=True)
        print('clock',hex(compare_site(pe,worker194=True)[0]),flush=True)
    m=AudioMonitor(raw)
    print('monitor',hex(m.lr),hex(m.marker),flush=True)


if __name__=='__main__':
    from check199_trace import observed
    observed(layout,packet=True,trace=True,rejoin=True,slots=True)
