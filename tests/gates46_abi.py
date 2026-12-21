"""Check the actual ARM PE, linker cross references, media layout and logs."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import re
from tempfile import TemporaryDirectory
from zipfile import ZipFile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from gates46_media import SW,ROOT,ARCHIVE,validate
from gates46_results import parse


def abi(folder):
    # API review boundary. No enum-bearing application structures or wchar_t strings
    # passed to newlib. New symbols need review, including symbols discarded by GC.
    allowed=set('''__ctzdi2 __errno __xpg_strerror_r _impure_ptr _sbrk abort acos asin atan atan2
        bsearch ceil clock cos cosh exp exp2 fabs fclose fcntl fdopen floor fmod fprintf fputs
        fread free frexp getenv gettimeofday gmtime_r hypot isatty llrint localtime_r log mallinfo
        malloc memalign memchr memcmp memcpy memmove memset mkstemp mktime open pow realloc
        round scalbn setvbuf sin sinh snprintf sqrt sscanf strchr strcmp strcpy strcspn strftime
        strlen strncmp strrchr strspn strstr strtod strtol strtoll strtoul strtoull sysconf tan
        tanh trunc vsnprintf'''.split())
    rows=(folder/'sw46.map').read_text().split('Cross Reference Table')[1].splitlines()[3:]
    table={}
    for line in rows:
        if not line.strip():continue
        if not line[0].isspace():
            key,path=line.split(None,1)
        else:path=line.strip()
        table.setdefault(key,set()).add(any(x in path for x in ('libc.a(','libm.a(','libnosys.a(','libgcc.a(')))
    boundary={k for k,v in table.items() if len(v)==2 and not k.startswith('__aeabi_')}
    assert allowed==boundary,allowed^boundary
    warnings=[s for s in folder.with_suffix('.log').read_text().splitlines() if 'warning:' in s]
    assert warnings and not any('wchar' in s for s in warnings)
    enum=[s for s in warnings if 'variable-size enums' in s]
    assert all(re.search(r'lib(c|m|nosys|gcc)\.a\(',s) for s in enum)
    assert all('not implemented and will always fail' in s for s in warnings if s not in enum)
    return dict(reviewed_symbols=sorted(boundary),enum_warnings=len(enum),
                nosys_warnings=len(warnings)-len(enum),wchar_warnings=0)


def media():
    def reject(base,mode='short',method='pair'):
        try:validate(base,mode,method)
        except ValueError:return
        raise AssertionError('unexpected media accepted')
    with TemporaryDirectory(dir=ROOT) as tmp:
        base=Path(tmp)
        validate(ARCHIVE)
        with ZipFile(ARCHIVE) as z:
            for name in z.namelist():
                assert name.startswith('OASIS43/') and len(Path(name).parts)==2
                p=base/name
                p.parent.mkdir(exist_ok=True)
                p.write_bytes(z.read(name))
        for mode in ['short','mid','long']:
            for method in ['pair','base','fast']:
                markers=[]
                for option in (mode,method):
                    if option not in ('short','pair'):
                        m=base/'OASIS43'/(option.upper()+'.RUN')
                        m.touch()
                        markers.append(m)
                validate(base,mode,method)
                if markers:reject(base)
                for p in markers:p.unlink()
        for name in ['install.a','install.exe','AvnRecovery.exe','OASIS43/INSTALL.CRC','OASIS43/STOP']:
            p=base/name
            p.touch()
            reject(base)
            p.unlink()
        (base/'OASIS43/FAST.RUN').write_bytes(b'x')
        reject(base,method='fast')


def audit(build):
    assert build.isalnum()
    folder=ROOT/build
    result=json.loads((folder/'abi.json').read_bytes())
    assert result['sha256']==SW==sha256((folder/'sw_decode_bench.exe').read_bytes()).hexdigest()
    result['zip_sha256']=sha256(ARCHIVE.read_bytes()).hexdigest()
    result['files']=validate(ARCHIVE)
    result['abi']=abi(folder)
    from contextlib import redirect_stdout
    from io import StringIO
    from gates45_ramfs import NoRamFiles
    with redirect_stdout(StringIO()):
        for mode in ('temp','ram_alias'):
            NoRamFiles(folder/'sw_decode_bench.exe',mode).run_gate(80)
    result['ramfs_refused']=['temp','ram_alias']
    media()
    result['modeled_arm']={}
    for name,mask in [('PAIR',15),('BASE',5),('FAST',10)]:
        raw=(ROOT/(name+'.arm')).read_bytes()
        r=parse(raw)
        assert r['header']['mask']==mask
        for bad in [raw[:-30],raw.replace(b'CRC_OK',b'BAD',1),raw.replace(b'heap_after=0',b'heap_after=1',1)]:
            try:parse(bad)
            except (AssertionError,StopIteration,KeyError):pass
            else:raise AssertionError('damaged log accepted')
        result['modeled_arm'][name]=[dict(codec=s['codec'],frames=s['summary']['frames'],
                                       heap_delta=s['summary']['heap_after']-s['summary']['heap_before'])
                                       for s in r['sessions']]
    return result


if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    print(json.dumps(audit(*sys.argv[1:]),indent=2))
