"""Check every compacted record using the original CE reader, including repeated offsets."""
import json
from hashlib import sha256
from struct import unpack_from
from oasis_gcf27_arm import verify
from oasis27_delta import resources,index_layout
from oasis88_package import directory,read,FOLLOW_DEST,FOLLOW_PINS,app_files,load,identical_records
from oasis63_ui import other_scene

NAV='/application/navi/nfdnavigui_lit.gcf'
BT='/application/bt/dhabiggui_lit.gcf'


def entries(src,result):
    index,count,head,shots=index_layout(src)
    _,records=resources(src)
    assert result==identical_records(src)
    assert (index,count,head,shots)==index_layout(result)
    indexed=[]
    for j,(_,entry) in enumerate(records):
        off=head+unpack_from('<I',result,index+20*j+16)[0]
        assert result[off:off+len(entry)]==entry
        indexed.append((off,entry))
    return head,indexed


def run():
    if not __debug__: raise RuntimeError('assertions required')
    old={p.casefold():b for p,b in app_files(*read(FOLLOW_DEST/'USB/GD13MY',FOLLOW_PINS))}
    summary={}
    for profile in ('base','enhanced'):
        app={p.casefold():b for p,b in app_files(*load(directory(profile)/'USB/GD13MY'))}
        original=old[NAV] if profile=='base' else bytes(other_scene(old[NAV])[0])
        data=app[NAV]
        indexed=entries(original,data)
        info=verify(lambda i,n,*_: data[i:i+n],data,set(),{},None,indexed88=indexed,
                    nav88=app['/application/navi/gddnavi.exe'])
        assert info['read_failure']==2 and info['resource']==2222 and info['shot']==119
        if profile=='enhanced':
            _,bt=entries(old[BT],app[BT])
            info['bt_index_only']=len(bt)
        info.update(gcf=sha256(data).hexdigest(),bytes=len(data))
        summary[profile]=info
    return summary


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
