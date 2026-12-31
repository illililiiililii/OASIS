"""Bind only the improved rollback to R13. PC HOLD copies have no release operation."""
from hashlib import sha256
import json
import os
import sys

import check_a011_pc_restore as pc
import check_a011_reserve as backup
from check_a011_archive import compare_sets
from check_a011_delivery import inputs, review, R13, HOME, ROOT, ROLES, CHECKSUMS, record, _local, _regular

ROLES13 = backup.NAMES[:3]
ONLY_RESTORE = ROLES13[2:]
BOTH_INSTALLS = ROLES13[:2]
GUIDE = 'FIELD-R13.md'
GUIDE_SHA = 'a74874511f76b4c6f2298845cfda20472218249e561c7afdc67896f7c69bcc4d'
BUILD = 'bc7e0eac570133f5f74be53aaeaae12621861a34'


def plan():
    reviewed = review(r13=True)
    assert reviewed['version']==R13 and not reviewed['physical'] and not reviewed['release']
    result = {}
    for i,(edition,restore) in enumerate((('enhanced',False),('base',False),
                                           ('enhanced',True),('base',True))):
        role = ROLES[2]+'/'+edition if restore else ROLES[i]
        meta = record(edition,R13)
        assert meta['rollback_files']==(12 if edition=='enhanced' else 6)
        src = _local(HOME/(meta['rollback'] if restore else R13+'-'+edition+'-PC-HOLD'))
        paths,pin,total,_ = inputs(role,edition,R13,restore)
        source = src/'manifest.json'
        _regular(source)
        raw = source.read_bytes()
        assert sha256(raw).hexdigest()==meta['rollback_pins' if restore else 'pins'][0]
        files = json.loads(raw)['files']
        assert len(files)==44 and sum(r['bytes'] for r in files.values())==total
        listing = _local(ROOT.parent/(R13+'-inventory-PC-HOLD')/role)/CHECKSUMS
        _regular(listing)
        content = listing.read_bytes()
        assert sha256(content).hexdigest()==pin
        result[role] = (_local(src/'USB'),files,content,paths)
    compare_sets([item[1] for item in result.values()])
    chosen = [ROLES[0],ROLES[1],ROLES[2]+'/enhanced']
    assert result[chosen[2]][0]==HOME/'A010-select12pc-PC-HOLD/USB'
    return {name:result[role] for name,role in zip(ROLES13,chosen,strict=True)}


def reread(dest,specs):
    # The other six folders have different manifests. Never accept an extra role.
    root = _local(dest)
    if {p.name for p in root.iterdir()}!=set(backup.NAMES)|{backup.LABEL}:
        raise ValueError('role mismatch')
    return {name:pc.verify_role(_local(root/name),spec) for name,spec in specs.items()}


def publish(dest,specs):
    if tuple(specs) not in (ONLY_RESTORE,BOTH_INSTALLS):
        raise ValueError('unknown staging group')
    root = _local(dest)
    stage = root.parent/(root.name+'-R13-'+next(iter(specs))[:2]+'.preparing')
    if os.path.lexists(stage) or any(list(_local(root/n).iterdir()) for n in specs):
        raise ValueError('preserve prior copies')
    before = pc.build(stage,specs)
    for name in specs:
        folder = _local(root/name)
        if list(folder.iterdir()):raise ValueError('destination changed')
        # Exclusive rename of each prepared object on the same Windows volume.
        child = _local(stage/name)
        _local(child/'USB').rename(folder/'USB')
        _regular(child/CHECKSUMS)
        (child/CHECKSUMS).rename(folder/CHECKSUMS)
        child.rmdir()
    _local(stage).rmdir()
    if reread(root,specs)!=before:raise ValueError('readback mismatch')


def run(mode):
    if (not __debug__ or os.name!='nt' or not backup.authorized(backup.DEST.parent)
            or mode not in ('plan','stage-restore','verify-restore','stage-pair','verify')):
        raise ValueError('fixed local PC hold only')
    assert backup.run('verify')['stock_files']==119
    root = backup.DEST
    guide = _local(root/backup.NAMES[6])
    _regular(guide/GUIDE)
    raw = (guide/GUIDE).read_bytes()
    assert sha256(raw).hexdigest()==GUIDE_SHA
    checked = backup.verify(guide,{GUIDE:raw})
    specs = plan()
    result = dict(version=R13,build_record=BUILD,physical=False,release=False,
                  installation_approved=False,complete=False,guide=checked,
                  payload_bytes={name:sum(x['bytes'] for x in spec[1].values())
                                 for name,spec in specs.items()})
    if mode=='plan':return result
    undo = {name:specs[name] for name in ONLY_RESTORE}
    if mode=='stage-restore':publish(root,undo)
    if mode=='stage-pair':
        reread(root,undo)
        publish(root,{name:specs[name] for name in BOTH_INSTALLS})
    result['checked'] = reread(root,undo if mode.endswith('-restore') else specs)
    pc.reserve(root,0)
    return result


if __name__=='__main__':
    if len(sys.argv)!=2:raise ValueError('explicit PC mode required')
    print(json.dumps(run(sys.argv[1]),indent=2,allow_nan=False))
