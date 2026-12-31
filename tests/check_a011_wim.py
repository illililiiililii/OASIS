"""Prove the local single-instance archive path using generated non-vehicle files only."""
from collections import Counter
from hashlib import sha256,file_digest
import json
import os
from pathlib import Path,PureWindowsPath
import subprocess
import sys
from check_a011_reserve import NAMES,DEST,authorized,_regular,_local,write_new,reserve

TOOL={
    '7z.exe':'ce80ff25847ee1e927de031fdf5359ea9bb99cd251ee1a8b2cbb49160286d307',
    '7z.dll':'51ab8a0f4be6ba6cca7f651e1caa4c7a16496460b90570a495c9b5322055ebde',
}
SAMPLE=DEST.parent/'a011-r13-wim-sample3'


def digest(path):
    with path.open('rb') as stream:
        return file_digest(stream,'sha256').hexdigest()


def program():
    folder=Path(os.environ['SystemRoot'])/'System32'
    if folder!=Path(r'C:\Windows\System32'):raise ValueError('unreviewed tool directory')
    for key,pin in TOOL.items():
        if digest(folder/key)!=pin:raise ValueError('tool changed')
    return folder/'7z.exe'


# The three original package roles contain nine empty OEM markers.
# WIM has directory entries for them but no resource stream or link count.
EMPTY_PATHS=frozenset(f'{role}/USB/{car}/ACC.spd.000' for role in NAMES[:3]
                      for car in ('GD','GD13MY','GD14MY'))
EMPTY_HASH=sha256(b'').hexdigest()


def unique_size(files):
    seen={}
    if EMPTY_PATHS.intersection(files) and not EMPTY_PATHS.issubset(files):
        raise ValueError('incomplete .061 placeholders')
    for key,(n,pin) in files.items():
        if key in EMPTY_PATHS:
            if type(n)!=int or n!=0 or pin!=EMPTY_HASH:raise ValueError('different .061 placeholder')
            continue
        if type(n)!=int or n<=0 or pin==EMPTY_HASH or len(pin)!=64 or any(c not in '0123456789abcdef' for c in pin):
            raise ValueError('invalid member identity')
        if seen.setdefault(pin,n)!=n:raise ValueError('inconsistent sizes')
    return sum(seen.values())


def parse_listing(data):
    result={}
    keys=set()
    for block in data.decode('utf8').replace('\r','').strip('\n').split('\n\n'):
        row={}
        for line in block.split('\n'):
            k,sep,v=line.partition(' = ')
            if not sep or k in row:raise ValueError('unexpected archive listing')
            row[k]=v
        value=row['Path']
        name=PureWindowsPath(value)
        if (not value or name.anchor or str(name)!=value or any(
            c in value for c in '*?:"<>|\x00') or any(part in ('.','..') or
                part.endswith(('.',' ')) for part in name.parts) or value.casefold() in keys):
            raise ValueError('ambiguous archive member')
        keys.add(value.casefold())
        if (row['Folder'] not in ('+','-') or row['Alternate Stream']!='-' or row['Alternate Streams']
                or row['Link'] or row['NT Security'] or row['iNode'] or row['Short Name']):
            raise ValueError('not an independent, ordinary member')
        # WIM reports the number of references to a shared payload in Links.
        # A hard link would also have an inode. Verify by independently hashing each path.
        if row['Folder']=='+':
            if row['Links'] or row['Size']:raise ValueError('unexpected directory metadata')
            result[name.as_posix()]=None
        elif row['Size']=='0':
            if (name.as_posix() not in EMPTY_PATHS or row['Links'] or row.get('Packed Size')!='0'
                    or row.get('SHA-1')!='' or row.get('Method')!=''):
                raise ValueError('unexpected missing stream')
            result[name.as_posix()]=(0,0)
        else:
            if int(row['Size'])<=0 or int(row['Links'])<=0:raise ValueError('missing payload')
            result[name.as_posix()]=(int(row['Size']),int(row['Links']))
    return result


def compare(files,dirs,observed):
    unique_size(files)
    counts=Counter(files.values())
    wanted={key:(entry[0],counts[entry] if entry[0] else 0) for key,entry in files.items()}
    if (not wanted or set(dirs).intersection(wanted) or
            observed!=wanted|dict.fromkeys(dirs)):
        raise ValueError('wrong member paths, roles, or lengths')


def stream_hash(reader,expected):
    h=sha256()
    read=0
    while block:=reader.read(1<<20):
        read+=len(block)
        if read>expected[0]:raise ValueError('extra bytes')
        h.update(block)
    if (read,h.hexdigest())!=expected:raise ValueError('member readback differs')


def invoke(exe,root,*args):
    result=subprocess.run([exe,*args],cwd=root,capture_output=True,
                          creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode:raise ValueError((result.returncode,result.stderr[-512:]))
    return result.stdout


def verify(exe,path,files,dirs):
    root=_local(path.parent)
    meta=_regular(path)
    start=digest(path)
    invoke(exe,root,'t','-twim','-bso0','-bsp0',path)
    observed=parse_listing(invoke(exe,root,'l','-twim','-ba','-slt','-sccUTF-8',path))
    compare(files,dirs,observed)
    # Independent SHA-256 for each extracted path, including all copies of shared maps.
    for key,expected in files.items():
        cmd=[exe,'x','-twim','-so','-spd','-sccUTF-8',path,'--',str(PureWindowsPath(key))]
        with subprocess.Popen(cmd,cwd=root,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                              creationflags=subprocess.CREATE_NO_WINDOW) as proc:
            with proc.stdout as reader:stream_hash(reader,expected)
            if proc.wait()!=0:raise ValueError('archive read failure')
    if not os.path.samestat(meta,_regular(path)) or digest(path)!=start:
        raise ValueError('archive changed')
    return dict(files=len(files),directories=len(dirs),logical=sum(n for n,_ in files.values()),
                single_instance=unique_size(files),archive_bytes=meta.st_size,sha256=start)


def run(mode):
    if (not __debug__ or os.name!='nt' or not authorized(SAMPLE.parent) or
            mode not in ('--fixture','--reread')):
        raise ValueError('fixed local synthetic archive only')
    exe=program()
    source=SAMPLE/'sample'
    wim=SAMPLE/'sample.wim'
    payload={}
    directories=set(NAMES)
    for i,role in enumerate(NAMES):
        payload[role+'/note.txt']=('PC HOLD sample '+role).encode()
        if i<3:
            directories.add(role+'/data')
            payload[role+'/data/shared.bin']=bytes(range(256))*4096
            payload[role+'/data/distinct.bin']=bytes([i])*8192
    files={name:(len(data),sha256(data).hexdigest()) for name,data in payload.items()}
    reserve(SAMPLE.parent,32<<20)
    if mode=='--fixture':
        SAMPLE.mkdir()
        _local(SAMPLE)
        source.mkdir()
        for name,data in payload.items():write_new(source,name,data)
        if os.path.lexists(wim):raise ValueError('prior archive exists')
        invoke(exe,source,'a','-twim','-mx=1','-bso0','-bsp0',wim,'.')
    result=verify(exe,wim,files,directories)
    if not result['single_instance']<=result['archive_bytes']<result['logical']//2:
        raise ValueError('expected single-instance storage')
    return dict(physical=False,product=False,release=False,method='WIM Copy, shared payload stored once',
                **result)


if __name__=='__main__':
    if len(sys.argv)!=2:raise ValueError('one mode required')
    print(json.dumps(run(sys.argv[1]),indent=2))
