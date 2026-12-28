"""Native .061 both ways from the Type 2 seed. Not a field recovery program."""
from check89_pair import CHANGED, OWNED, ARCHIVES, FOLDERS, HOME, OEM
from check89_minimal import (setup, lab, SEED, observe, baseline, hashes, read, digest, charge,
                             phases, verify_inventory, check_ini, app_files, json, sys)
from av11_cold import reference
from oasis88_package import DOC

WORK=HOME/'base89factoryA'
PINS=(('d99f0796fc6b3339f7cec8150cbf930a6cacaf754ad6675cc2767a19c95b441b',
       'a5a578dbb7363eee01ad4f8f1014fb0ead44574351ea26034ff442abb3211c5f'),
      ('2cb0c6ada35c062eadf93edfcfdebd6c2d6ece2b87a2d836c0b77e96d29e7e3d',
       '66f98f7f2ea82664df7d78948aab017f5d9923468d28f81c233814217475e259'))


def budget_for(enhanced):
    if enhanced=='priority':return [323427,323403]
    if enhanced=='compact':return [323418,323403]
    if type(enhanced) is not bool:raise ValueError('unknown candidate')
    return [323427,323403] if enhanced else [326369,326359]


def selection(enhanced):
    budget_for(enhanced)
    if enhanced:
        from check89_candidate import FOLDERS as folders, ARCHIVES as archives, REPLACED as changed
        from check89_candidate import PINS as pins, WORK as work
        assert len(changed)==12 and CHANGED<changed
        if enhanced=='priority':
            from check89_priority import WORK as first, UP, PIN, WITNESS
            return first,(UP,folders[1]),(WITNESS,pins[1]),(PIN,archives[1]),changed
        if enhanced=='compact':
            from check89_slim import WORK as slim, UP, PIN, WITNESS
            return slim,(UP,folders[1]),(WITNESS,pins[1]),(PIN,archives[1]),changed
        return work,folders,pins,archives,changed
    assert len(CHANGED)==6
    return WORK,FOLDERS,PINS,ARCHIVES,CHANGED


def members(i,enhanced=False):
    _,folders,pins,archives,_=selection(enhanced)
    home=folders[i]
    pin,full=pins[i]
    assert home.resolve()==home and digest(home/'installed.json')==full
    lab.MANIFEST[home]=pin
    lab.verify_stage(home)
    folder=home/'USB/GD13MY'
    check_ini(folder/'install.ini',bool(i))
    metadata={k:(folder/k).read_bytes() for k in ('install.ini','install.crc')}
    metadata['i30_2013.ver']=(folder.parent/'i30_2013.ver').read_bytes()
    verify_inventory(OEM,folder,metadata)
    archive=read(folder,archives[i])
    amounts={n.casefold():(len(data)+511)//512 for n,data in app_files(*archive)}
    return hashes(archive),json.loads((home/'installed.json').read_bytes()),amounts


def check(original,target,patch,rollback,*,enhanced=False):
    changed=selection(enhanced)[-1]
    if enhanced:
        from check89_candidate import TARGET,REORDERED89
        from oasis89_delta import COMPACT
        proof=COMPACT if enhanced=='compact' else REORDERED89
        if target.get(TARGET) not in (proof,bytes.fromhex(proof)):
            raise ValueError('incorrect enhanced AV resources')
    if (len(original)!=119 or len(target)!=125 or
            set(patch)!=changed|OWNED or set(rollback)!=changed or
            original|patch!=target or {k for k,v in original.items() if target[k]!=v}!=changed
            or any(rollback[k]!=original[k] for k in changed)
            or {k:v for k,v in (target|rollback).items() if k not in OWNED}!=original):
        raise ValueError('refuse inconsistent stock, candidate or partial rollback')


def main(enhanced=False,reopen=False):
    work,folders,pins,_,changed=selection(enhanced)
    if not __debug__ or work.resolve()!=work or work.exists()!=reopen or (reopen and enhanced) or lab.disk_usage(HOME).free<=14<<30:
        raise ValueError('require fresh private workspace')
    setup()
    assert lab.file_hash(lab.REPLAY)=='02df2976336c6019bb46613fa91637b9f1224192607d85f1124c4df1e4c8a38c'
    if not enhanced:
        reference('factory89',DOC/'oasis89/menu-factory89.png')
    ref=baseline()['stock_app']
    stock={k:bytes.fromhex(v['sha256']) for k,v in ref.items()}
    journals=[SEED]
    prior,seed=observe(journals,stock)
    patch,target,up=members(0,enhanced)
    undo,original,down=members(1,enhanced)
    check(original,target,patch,undo,enhanced=enhanced)
    if enhanced:
        from check89_cycle import installed89
        exact=installed89()
        if enhanced=='compact':
            from check89_candidate import TARGET
            from oasis89_delta import COMPACT
            exact=exact|{TARGET:bytes.fromhex(COMPACT)}
        assert exact=={k:bytes.fromhex(v) for k,v in target.items()}
    assert stock=={k:bytes.fromhex(v) for k,v in original.items()}
    from oasis89_delta import OFFICIAL
    sizes={n.casefold():(len(b)+511)//512 for n,b in app_files(*read(OEM/'GD13MY',OFFICIAL))}
    assert set(sizes)==set(stock) and set(down)==changed
    # The first seven requests only rewrite the existing one-sector marker.
    # The dedicated pre-publication guard then admits only six exact deletions
    # on BOTH FATs before APP can grow. Both peaks include the manager backup.
    prior_sizes=sizes|up
    assert sum(prior_sizes[k] for k in OWNED)==5687
    left={k:v for k,v in prior_sizes.items() if k not in OWNED}
    budget=[charge(sizes,up),max(charge(prior_sizes,{}),charge(left,down))]
    print('verified',len(stock),len(patch),len(undo),budget,flush=True)
    assert budget==budget_for(enhanced)
    result=dict(seed=seed,pair=pins,charged=budget,physical=False)
    phases(work,journals,prior,stock,{k:bytes.fromhex(v) for k,v in target.items()},result,*folders,reopen=reopen)


if __name__=='__main__':
    if sys.argv[1:] not in ([],['--enhanced'],['--compact'],['--priority'],['--reopen-factory']):raise ValueError('no device, image or path parameters')
    main('priority' if '--priority' in sys.argv else 'compact' if '--compact' in sys.argv else '--enhanced' in sys.argv,'--reopen-factory' in sys.argv)
