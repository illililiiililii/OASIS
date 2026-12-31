"""Stage the R11 or R12 review copy outside PC-Packages. No authorisation or media I/O."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys

from check_a011_delivery import (CHECKSUMS,DOC,R11,R12,ROLES,ROOT,_local,_regular,
                                 inputs,record,review)
from check_a011_pc_restore import reserve
from oasis91_archive import manifest,verify

GUIDE='FIELD-R11.md'
GUIDE12='FIELD-R12.md'
PINS={GUIDE12:'cb9128d8884e0b67f5d1248c2d467e8e7b9c1f78d276796f8f33b3f00690f414',
      'a011-r12-pc-restore.json':'dbe12856a85ade0ae6c89f3fff8f0372d058d042b58d068a679766cd3c506613',
      'a011-r12-restore.json':'79111080ea4694cb5b3574f08cfc3aec5bece5aac3205f97e1965cfedebe9f6a',
      GUIDE:'6c78f98cde055244387e0b51eda7e9644834ca9316de2c77027d2a37569f0115',
      'a011-r11-pc-restore.json':'d095fe6386d7149f26f9e747fe5ecb18a4654047293cf88353c86964b759c5d1'}


def pinned(name):
    path=_local(DOC/'oasis91')/name
    _regular(path)
    data=path.read_bytes().replace(b'\r\n',b'\n')
    if sha256(data).hexdigest()!=PINS[name]:
        raise ValueError('guide or rollback receipt changed')
    return data


def enhanced_space(report):
    """Do not use a conservative planning limit as the free space on the virtual APP."""
    if (report['version']!=R12 or report['physical'] or report['profile']!='enhanced'
            or report['cycle']!=1 or report['app_clusters']!=512000
            or report['conservative_limit']!=393214 or report['floor_clusters']!=65536):
        raise ValueError('wrong virtual volume or profile')
    h=report['history']
    if h['restore-applied']['release']!=dict(files=6,clusters=5723,until=115):
        raise ValueError('incomplete release')
    margins=[]
    result={}
    for action,expected,allowance in [('install',191029,72243),('restore',189581,70795)]:
        if h[action+'-cold']['overlay_sectors'][0]!=0:
            raise ValueError('residual APP writes')
        for step in ('prepared','applied'):
            row=h[action+'-'+step]['space']
            top=row['peak']
            margin=(report['conservative_limit']-report['floor_clusters'])*512-top
            if (top<max(row['initial'],row['final']) or top%512 or margin<0 or
                    margin!=row['margin_above_floor_at_peak'] or
                    row['volume_free_at_peak']!=512*report['app_clusters']-top):
                raise ValueError('inconsistent high water mark')
            margins.append(margin)
        if (row['final_free']!=expected*512 or row['final']+row['final_free']!=512*report['app_clusters']
                or row['final_allowance_clusters']!=allowance or
                row['final']+512*allowance!=512*report['conservative_limit']):
            raise ValueError('incorrect free space or planning allowance')
        result[action]=dict(free_clusters=expected,allowance_clusters=allowance)
    if min(margins)!=2180608:raise ValueError('guide margin changed')
    return dict(profile='enhanced',cycle=1,virtual_only=True,minimum_margin_bytes=min(margins),**result)


def plan(lists,receipt,delivery,version=R11):
    """Conditional planning only. Do not credit a previous whole-file read as a live check."""
    installs=ROLES[:2]
    restores={edition:ROLES[2]+'/'+edition for edition in ('enhanced','base')}
    if set(lists)!=set(installs)|set(restores.values()):
        raise ValueError('incomplete PC role set')
    if (version not in (R11,R12) or receipt!=dict(version=version,physical=False,release=False,installed=False,independent=True,
                     role=ROLES[2],checked={k:lists[v] for k,v in restores.items()})
            or delivery['version']!=version or delivery['physical'] or delivery['release']):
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


def run(action,version=R11):
    if version not in (R11,R12):raise ValueError('unrecognized guide build')
    guide=GUIDE12 if version==R12 else GUIDE
    if (action not in ('prepare','verify') or os.name!='nt' or not __debug__ or
            _local(ROOT)!=Path(__file__).resolve().parents[2]/'Workspace/astra92/PC-Packages'):
        raise ValueError('fixed PC workspace only')
    delivery=review(r12=True) if version==R12 else review(r11=True)
    lists={}
    pending_lists=0
    pairs=[]
    for i,edition in enumerate(('enhanced','base')):
        data=record(edition,version)
        install,restore=ROLES[i],ROLES[2]+'/'+edition
        for role,undo in ((install,False),(restore,True)):
            paths,pin,total,length=inputs(role,edition,version,undo)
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
    estimate=plan(lists,json.loads(pinned(version.lower()+'-pc-restore.json')),delivery,version)
    index=dict(version=version,physical=False,release=False,field_ready=False,pc_ready=False,
               pairs=pairs,expected=lists,pc_kits=delivery['existing_pc_kits']['checked'])
    if version==R12:
        index['first_cycle_space']=enhanced_space(json.loads(pinned('a011-r12-restore.json')))
    files={guide:pinned(guide),'PAIRING.json':(json.dumps(index,indent=2)+'\n').encode()}
    stage=ROOT.parent/(version+'-field-PC-HOLD')
    if action=='prepare':
        stage.mkdir()
        assemble(_local(stage)/ROLES[5],files)
    if [p.name for p in _local(stage).iterdir()]!=[ROLES[5]]:
        raise ValueError('unexpected guide tree')
    report=verify(stage/ROLES[5],files)
    free=shutil.disk_usage(ROOT.parent).free
    estimate.update(free=free,install_lists=pending_lists,
                    if_restore_reverified_before_allocation=free-estimate['install_payload']-pending_lists)
    return dict(version=version,physical=False,release=False,draft=True,guide=report,estimate=estimate)


if __name__=='__main__':
    if sys.argv[2:] not in ([],['--r12']):raise ValueError('one fixed edition only')
    print(json.dumps(run(sys.argv[1],R12 if sys.argv[2:] else R11),indent=2,allow_nan=False))
