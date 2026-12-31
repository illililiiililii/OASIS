"""Stage the R11 review copy outside PC-Packages. No authorisation or media I/O."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys

from check_a011_delivery import (CHECKSUMS,DOC,R11,ROLES,ROOT,_local,_regular,
                                 inputs,record,review)
from check_a011_pc_restore import reserve
from oasis91_archive import manifest,verify

GUIDE='FIELD-R11.md'
PINS={GUIDE:'6c78f98cde055244387e0b51eda7e9644834ca9316de2c77027d2a37569f0115',
      'a011-r11-pc-restore.json':'d095fe6386d7149f26f9e747fe5ecb18a4654047293cf88353c86964b759c5d1'}


def pinned(name):
    path=_local(DOC/'oasis91')/name
    _regular(path)
    data=path.read_bytes().replace(b'\r\n',b'\n')
    if sha256(data).hexdigest()!=PINS[name]:
        raise ValueError('guide or rollback receipt changed')
    return data


def plan(lists,receipt,delivery):
    """Conditional planning only. Do not credit a previous whole-file read as a live check."""
    installs=ROLES[:2]
    restores={edition:ROLES[2]+'/'+edition for edition in ('enhanced','base')}
    if set(lists)!=set(installs)|set(restores.values()):
        raise ValueError('incomplete PC role set')
    if (receipt!=dict(version=R11,physical=False,release=False,installed=False,independent=True,
                     role=ROLES[2],checked={k:lists[v] for k,v in restores.items()})
            or delivery['version']!=R11 or delivery['physical'] or delivery['release']):
        raise ValueError('unmatched rollback evidence')
    status=delivery['existing_pc_kits']
    if (status['present_unchecked']!=[ROLES[2]] or status['absent']!=[*installs,ROLES[5]]
            or set(status['checked'])!=set(ROLES[3:5])):
        raise ValueError('unexpected assembly stage')
    pending=sum(lists[key]['bytes'] for key in installs)
    saved=sum(lists[key]['bytes'] for key in restores.values())
    if pending+saved!=delivery['independent_payload_bytes']:
        raise ValueError('inconsistent allocation plan')
    return dict(install_payload=pending,restore_payload_historical=saved,
                fresh_restore_reread_required=True)


def assemble(folder,files):
    parent=_local(folder.parent)
    reserve(parent,1<<20)
    folder.mkdir()
    _local(folder)
    for name,data in {**files,CHECKSUMS:manifest(files)}.items():
        if Path(name).name!=name or ':' in name or '\\' in name or '/' in name or not data:
            raise ValueError('invalid guide entry')
        with (folder/name).open('xb') as dst:
            if dst.write(data)!=len(data):
                raise ValueError('short guide write')
            dst.flush()
            os.fsync(dst.fileno())
    return verify(folder,files)


def run(action):
    if (action not in ('prepare','verify') or os.name!='nt' or not __debug__ or
            _local(ROOT)!=Path(__file__).resolve().parents[2]/'Workspace/astra92/PC-Packages'):
        raise ValueError('fixed PC workspace only')
    delivery=review(r11=True)
    lists={}
    pending_lists=0
    pairs=[]
    for i,edition in enumerate(('enhanced','base')):
        data=record(edition,R11)
        install,restore=ROLES[i],ROLES[2]+'/'+edition
        for role,undo in ((install,False),(restore,True)):
            paths,pin,total,length=inputs(role,edition,R11,undo)
            lists[role]=dict(files=len(paths),bytes=total,list_sha256=pin)
            if not undo:
                pending_lists+=length
        count=(12,6)[i]
        if (data['profile']!=edition or data['rollback_files']!=count or
                data['retained']+count!=data['stock'] or data['stock']!=119 or
                data['installed_files']!=125 or data['restored_inventory']!=119 or
                data['owned_clusters']!=5723 or data['restore_release_proven'] or
                data['stages']['no_release']['margin']!=(-1448,-1442)[i]):
            raise ValueError('guide inconsistent with pinned APP profile')
        pairs.append(dict(edition=edition,install=install,restore=restore,replace=count,
                          retain=data['retained'],pc_only=edition=='base'))
    estimate=plan(lists,json.loads(pinned('a011-r11-pc-restore.json')),delivery)
    index=dict(version=R11,physical=False,release=False,field_ready=False,pc_ready=False,
               pairs=pairs,expected=lists,pc_kits=delivery['existing_pc_kits']['checked'])
    files={GUIDE:pinned(GUIDE),'PAIRING.json':(json.dumps(index,indent=2)+'\n').encode()}
    stage=ROOT.parent/(R11+'-field-PC-HOLD')
    if action=='prepare':
        stage.mkdir()
        assemble(_local(stage)/ROLES[5],files)
    if [p.name for p in _local(stage).iterdir()]!=[ROLES[5]]:
        raise ValueError('unexpected guide tree')
    report=verify(stage/ROLES[5],files)
    free=shutil.disk_usage(ROOT.parent).free
    estimate.update(free=free,install_lists=pending_lists,
                    if_restore_reverified_before_allocation=free-estimate['install_payload']-pending_lists)
    return dict(version=R11,physical=False,release=False,draft=True,guide=report,estimate=estimate)


if __name__=='__main__':
    action,=sys.argv[1:]
    print(json.dumps(run(action),indent=2,allow_nan=False))
