"""Use the A011 menu-installed or restored APP, never a loose candidate overlay."""
from array import array
from hashlib import sha256
import json
import sys

from check89_sync import A011_MATCH,A011_REPEAT_REAR,R14_REPEAT_REAR,R14_REINSTALL,R15_REPEAT_REAR
from check_a011_pair import folder,read,app_files,TARGET,MEDIA95,NOTICES,R2,R3,R4,R5,R6,R7,R8,R9,R10,R11,R12,R13,R14
from check_a011_cycle import (HOME,VERSION,ORDER,SEED,check,record,validate,observe,lab,
                              commands,selection)


def revision(name):
    if not __debug__ or name not in {v[0] for v in A011_MATCH.values()}:
        raise ValueError('checked A011 receipt required')
    return {'a011':VERSION,'a011r2':R2,'a011r3':R3,'a011r4':R4,'a011r5':R5,'a011r6':R6,'a011r7':R7,'a011r8':R8,'a011r9':R9,'a011r10':R10,'a011r11':R11,'a011r12':R12,'a011r13':R13,'a011r14':R14,'a011r15':'A011-R15','a011r16':'A011-R16','a011r17':'A011-R17'}[name.split('-',1)[0]]


def verify_radio(version,actual):
    """Validate the installed radio and the exact ARM observation sites."""
    from check89_live import Origin89
    from check89_path import SITES89,FILL,APP
    from check_a011_pair import RADIO10
    import pefile
    from check_a011_r14_warning import DISPATCH_PIN
    pin=DISPATCH_PIN if version==R14 else RADIO10
    assert version in (R10,R11,R12,R13,R14) and actual[APP].hex()==pin
    meta=record('enhanced',version)
    src=folder('enhanced',version)
    assert src.resolve(strict=True)==src
    pair=read(src/'USB/GD13MY',tuple(meta['archive']))
    data,=[v for k,v in app_files(*pair) if k.casefold()==APP]
    assert sha256(data).hexdigest()==meta['files'][APP]==pin
    with pefile.PE(data=data,fast_load=True) as pe:
        base=pe.OPTIONAL_HEADER.ImageBase
        assert base==0x10000
        for pc,signature in (Origin89.sites80|SITES89|{0x78d38:FILL}).items():
            assert pe.get_data(pc-base,len(signature)//2).hex()==signature


def enhanced_media(version=VERSION):
    meta=record('enhanced',version)
    up=folder('enhanced',version)
    assert up.resolve(strict=True)==up
    pair=read(up/'USB/GD13MY',tuple(meta['archive']))
    data,=[v for k,v in app_files(*pair) if k.casefold()==TARGET]
    assert sha256(data).hexdigest()==meta['files'][TARGET]==NOTICES[MEDIA95]
    return data


def changed_return(first,cold):
    from check_a011_lineage import R13_RETURN
    if (not __debug__ or first['receipt']!=R13_RETURN or
            cold['app_count']!=119 or cold['raw']['differing'] or
            cold['marker'] is not None or not cold['cold_menu'] or
            cold['overlay_sectors'][:2]!=[0,0]):
        raise ValueError('verified restored R13 APP and map required')
    if cold['media']['runs']==first['media']['runs']:
        raise ValueError('same RBMedia chain, no new placement hypothesis')


def repeat_ready():
    """Refuse a duplicate layout or incomplete cycle before making the trial folder."""
    from check_a011_lineage import read_receipt,verify_origin,audit_start,SECOND_RETURN,require_cold
    from check_a011_tail_plan import require_preparation
    dest,_,proof,_=audit_start('enhanced',R13,'cycle2')
    row,pin=read_receipt(dest,'restore-cold','enhanced',R13)
    if pin!=SECOND_RETURN:raise ValueError('unverified second return')
    verify_origin(row,proof)
    require_cold(dest,row)
    require_preparation(dest,row)
    changed_return(proof,row['restore-cold'])


def repeat14_origin(first,cold,receipt):
    from check_a011_lineage import R13_RETURN
    if (not __debug__ or len(receipt)!=64 or any(c not in '0123456789abcdef' for c in receipt)
            or receipt==R13_RETURN or first['receipt']!=receipt or cold['app_count']!=119
            or cold['raw']['members']!=119 or cold['raw']['differing']!=0 or cold['marker'] is not None
            or cold['cold_menu'] is not True or cold['overlay_sectors'][:2]!=[0,0]
            or cold['media']['runs']==first['media']['runs']):
        raise ValueError('require a distinct, fully restored R14 chain')


def repeat14_ready():
    """Bind both archived six-step checks before creating the PC trial directory."""
    from check_a011_r14_receipts import verify
    from check_a011_wait import DOC
    from check_a011_lineage import read_receipt
    first=None
    for i in (1,2):
        audit=verify('cycle'+str(i),'restore')
        doc=DOC/f'a011-r14-c{i}-restore.json'
        assert doc.resolve(strict=True)==doc and json.loads(doc.read_bytes())==audit
        assert audit['origin']==first
        first=audit['rows'][-1]['receipt']
    row,pin=read_receipt(HOME/f'{R14}-enhanced-cycle2','restore-cold','enhanced',R14)
    assert pin==first
    repeat14_origin(row['first_return'],row['restore-cold'],audit['origin'])


REINSTALL='8537d7f479c0d77a4714a88395cdaed90655f2cb28072c7378c35a9b66525a20'


def reinstall_ready():
    from check_a011_lineage import R14_RETURN
    from check_a011_r14_receipts import verify
    from check_a011_wait import DOC
    saved=verify('cycle2','install')
    assert saved==json.loads((DOC/'a011-r14-c2-install.json').read_bytes())
    prior=json.loads((DOC/'a011-r14-c1-install.json').read_bytes())
    assert saved['origin']==R14_RETURN and saved['rows'][-1]['receipt']==REINSTALL
    assert saved['rows'][1]['media']['runs']!=prior['rows'][1]['media']['runs']


def installed(name):
    version=revision(name)
    profile=name.split('-')[1]
    restored=name.endswith('-undo')
    end='restore-cold' if restored else 'install-cold'
    reinstall=name==A011_MATCH[R14_REINSTALL][0]
    repeat14=reinstall or name==A011_MATCH[R14_REPEAT_REAR][0]
    repeat15=name==A011_MATCH[R15_REPEAT_REAR][0]
    repeat=repeat15 or repeat14 or name==A011_MATCH[A011_REPEAT_REAR][0]
    cycle='cycle2' if repeat else 'cycle1'
    dest=HOME/f'{version}-{profile}-{cycle}'
    receipt=dest/(end+'.json')
    if not receipt.is_file() or receipt.resolve(strict=True)!=receipt:
        raise ValueError('normal menu cold phase is not verified')
    if version in ('A011-R15','A011-R16','A011-R17'):
        if version=='A011-R17':
            from check_oasis95_stage import readback,RUN
        elif version=='A011-R16':
            from check_oasis94_stage import readback,RUN
        else:
            from check_oasis93_stage import readback,RUN
        from check_oasis93_side import RADIO,RADIO_PIN,SIDE,MEDIA
        pair=readback()
        item=pair[2]
        assert profile=='enhanced'
        assert (dest==RUN and not repeat) or (repeat15 and dest==HOME/'A011-R15-enhanced-cycle2' and restored)
        assert pair[1][RADIO]==RADIO_PIN and pair[1][SIDE]==MEDIA
        assert pair[0][TARGET]==pair[1][TARGET] and SIDE not in pair[0]
        inventories=pair[:2]
    else:
        item=record(profile,version)
        inventories=check(profile,version)
    stock,target=({k:bytes.fromhex(d) for k,d in files.items()} for files in inventories)
    actual=stock if restored else target
    if profile=='enhanced' and not restored and version not in ('A011-R15','A011-R16','A011-R17'):
        if version in (R10,R11,R12,R13,R14):verify_radio(version,actual)
        assert actual[TARGET]==sha256(enhanced_media(version)).digest()
    else:
        assert actual[TARGET]==stock[TARGET]
    replay=dest/'consent.json'
    assert replay.resolve(strict=True)==replay
    assert json.loads(replay.read_bytes())==commands(*selection(profile=='enhanced')[1])
    journals=[SEED]
    prior,seed=observe(journals,stock)
    assert seed['settings']==18 and seed['marker'] is None
    report=dict(version=version,profile=profile,physical=False,seed=seed,
                pins=item['pins'],rollback_pins=item['rollback_pins'])
    if repeat:
        from check_a011_cycle import first_return
        from check_a011_lineage import R13_RETURN
        assert version==('A011-R15' if repeat15 else R14 if repeat14 else R13) and profile=='enhanced' and restored!=reinstall
        report['first_return']=first_return(HOME/f'{version}-{profile}-cycle1',
            json.loads(replay.read_bytes()),journals,report.copy(),stock,target,prior)
        if repeat15:
            from check_oasis93_completion import COLD
            assert report['first_return']['receipt']==COLD
        elif repeat14:
            from check_a011_wait import DOC
            receipt14=json.loads((DOC/'a011-r14-c1-restore.json').read_bytes())['rows'][-1]['receipt']
            assert report['first_return']['receipt']==receipt14
        else:assert report['first_return']['receipt']==R13_RETURN
    for phase in ORDER[:ORDER.index(end)+1]:
        path=dest/phase/'writes.bin'
        saved=dest/(phase+'.json')
        assert all(p.resolve(strict=True)==p for p in (path,saved))
        journals.append((path,lab.file_hash(path)))
        report[phase]=validate(dest,phase,journals,stock,target,prior)
        assert json.loads(saved.read_bytes())==report
    cold=report[end]
    applied=report[end.replace('cold','applied')]
    assert cold['cold_menu'] and cold['marker'] is None and cold['overlay_sectors'][0]==0
    assert cold['app_count']==len(actual) and cold['raw']==applied['raw']
    assert cold['media']['runs']==applied['media']['runs']
    if repeat:
        assert len(journals)==(10 if reinstall else 13)
        if reinstall:
            from check_a011_lineage import R14_RETURN
            assert receipt14==R14_RETURN and lab.file_hash(receipt)==REINSTALL
            assert cold['raw']['differing']==18 and len(actual)==125
        elif repeat15:
            assert len(actual)==cold['raw']['members']==119 and not cold['raw']['differing']
            assert cold['media']['runs']==report['first_return']['media']['runs']==[[14812,152767]]
        elif repeat14:
            from check_a011_wait import DOC
            saved=json.loads((DOC/'a011-r14-c2-restore.json').read_bytes())
            assert saved['origin']==receipt14 and lab.file_hash(receipt)==saved['rows'][-1]['receipt']
            repeat14_origin(report['first_return'],cold,receipt14)
        else:changed_return(report['first_return'],cold)
    return journals,actual


def control(key,row,doc):
    """Pin the actual dispatcher to the matching installed variant, stock only for rollback."""
    name=A011_MATCH[key][0]
    assert row['profile']==name
    enhanced=name.endswith('-enhanced') or key==R14_REINSTALL
    tag=('Stock' if name.endswith('-undo') else 'A010Enhanced' if enhanced else 'A010Base')
    ref='Matched96'+tag+'26'
    base=json.loads((doc/('rear96'+ref+'.json')).read_bytes())
    assert base['key']==ref and base['physical'] is False
    if enhanced and revision(name) in ('A011-R15','A011-R16','A011-R17'):
        from check_oasis93_side import RADIO_PIN
        from check_a011_pair import RADIO9
        assert row['dispatcher']==RADIO_PIN and base['dispatcher']==RADIO9
    elif enhanced and revision(name) in (R10,R11,R12,R13,R14):
        from check_a011_pair import RADIO9,RADIO10
        from check_a011_r14_warning import DISPATCH_PIN
        assert row['dispatcher']==(DISPATCH_PIN if revision(name)==R14 else RADIO10)
        assert base['dispatcher']==RADIO9
    else:
        assert base['dispatcher']==row['dispatcher']
    assert [v[:2] for v in base['inputs']]==[v[:2] for v in row['inputs']]
    return base


def milestones(row):
    """Re-read both protected bands independently, retaining the strict verdict."""
    from check96_acquisition import ROOT
    from check89_camera import explain
    key=row['key']
    root=ROOT/('rear96'+key)/('compare89sync'+key)
    assert root.resolve(strict=True)==root and row['physical'] is False
    assert sha256((root/'input89.json').read_bytes()).hexdigest()==row['context']
    proof=explain(root)
    assert proof['hash']==row['trace'] and proof['first8']==row['first8']
    assert proof['request']==row['inputs'][2][2] and proof['returned']==row['returned']
    # DDI continues until release. LCD captures stop at a bounded prefix.
    # explain has already validated each captured field against that prefix.
    assert proof['pairs']==row['pairs']
    ddi=(root/'ddi76.jsonl').read_bytes().splitlines()
    transfers=proof['bus']['store_irq_pairs']
    assert len(ddi)==12+2*transfers and transfers>=row['pairs']
    assert json.loads(ddi[8])['tick']==proof['request']+proof['bus']['dma']
    def first(field,total):
        return next((p['tick'] for p in proof['changes'] if p[field]==total),None)
    def stamp(field):
        point=proof[field]
        if point is None:return None
        assert all(row['first' if field=='first_image' else 'full'][k]==v for k,v in point.items())
        return point['tick']
    return dict(key=key,ddi_pairs=transfers,lcd_pairs=row['pairs'],dma=proof['bus']['dma'],image=stamp('first_image'),
                warning=first('warning',8005),guide=first('guide',15218),full=stamp('full'),
                black_dma=row['black_dma'],first8=proof['first8'],returned=proof['returned'],
                release_after_clear=proof['bus']['release_after_clear'])


def score(key,row):
    from check96_acquisition import DOC,ROOT
    from check96_copy_window import stock85,window
    from check89_camera import complete
    folder=ROOT/('rear96'+key)/('compare89sync'+key)
    prior=json.loads((DOC/'rear96Matched96Stock26.json').read_bytes())
    assert row['key']==key and row['physical'] is False
    assert prior['key']=='Matched96Stock26' and prior['physical'] is False
    variant=control(key,row,DOC)
    assert [v[:2] for v in row['inputs']]==[v[:2] for v in prior['inputs']]
    raw=(folder/'rear86.jsonl').read_bytes()
    assert sha256(raw).hexdigest()==row['trace']
    events=list(map(json.loads,raw.splitlines()))
    partial=[(e['seq'],e['edge']) for e in events
             if e['event']=='camera75' and 0<e['keys']<360777]
    ready=row['map_ready'] and prior['map_ready']
    delta={}
    for k in ('first','full'):
        a,b=prior[k],row[k]
        delta[k]=b['tick']-a['tick'] if ready and a and b and a['during'] and b['during'] else None
    variant_delta={}
    for k in ('first','full'):
        a,b=variant[k],row[k]
        variant_delta[k]=(b['tick']-a['tick'] if row['map_ready'] and variant['map_ready']
                          and a and b and a['during'] and b['during'] else None)
    detail=None
    if row['full']:
        assert complete(row['full']) and row['full']['warning']+row['full']['guide']==23223
        assert row['record674']['sha256']==prior['record674']['sha256']
        pixels=stock85()
        positions=[i for i,v in enumerate(array('H',pixels)) if v==0xf818]
        assert len(positions)==360777
        detail=window(folder,row,pixels,positions,events,events[0]['ticks'])
    report=dict(observation=row,copy=detail,partial=partial,delta_ticks=delta,
                dispatcher_control=variant['key'],variant_delta_ticks=variant_delta,
                same_map=row['screens']['map']==prior['screens']['map'],release=False)
    if revision(row['profile']) in (R10,R11,R12,R13,R14,'A011-R15','A011-R16','A011-R17'):
        report['milestones_32768hz']=[milestones(v) for v in (prior,variant,row)]
    return report


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2 or sys.argv[1] not in A011_MATCH:
        raise ValueError('one recorded A011 camera trial only')
    from check96_matched import audit
    key=sys.argv[1]
    print(json.dumps(score(key,audit(key)),indent=2,allow_nan=False))
