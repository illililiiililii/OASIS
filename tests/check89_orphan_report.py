"""Validate the .061 boot witnesses against each original marker-tail cut."""
from check89_orphan import SOURCE,lab,json,OUT,sha256
import sys


def save(n):
    if not __debug__ or n not in ('3','4'):raise ValueError('unexpected cutoff')
    name='orphan89cold'+n
    root=lab.WORK/'astra62'/name
    logs=lab.WORK/'astra89'
    src=root/'observed.json'
    assert src.resolve()==src and not (logs/(name+'.err')).read_bytes()
    data=json.loads(src.read_bytes())
    assert data['cmd']==3638+int(n) and data['source']==SOURCE
    assert data['usb'] is False and data['physical'] is False
    assert data['step']==3 and data['stop']=='guest_stopped' and data['ticks']>=24500000
    assert set(data['screens'])=={'before-position','before-menu','after-menu'}
    for stem,pin in data['screens'].items():
        image=root/(stem+'.png')
        assert image.resolve()==image and lab.file_hash(image)==pin
    before=data['before']
    assert [t['unowned'] for t in before['tables']]==([969,969] if n=='3' else [959,969])
    assert before['disagree']==(n=='4')
    for side in ('before','after'):
        state=data[side]
        assert state['stock_files']==119 and not state['marker'] and not state['backup']
        assert state['disagree']==(state['hashes'][0]!=state['hashes'][1])
    print(name,data['ready'],data['events'],data['media'])
    print('allocated / no live name',data['after']['tables'],'FAT(s) unchanged',before==data['after'])
    dest=OUT/(name+'.json')
    report=(json.dumps(data,sort_keys=True,indent=2)+'\n').encode()
    if dest.exists():assert dest.read_bytes()==report
    else:
        with dest.open('xb') as stream:stream.write(report)
    return data


if __name__=='__main__':
    if sys.argv[1:]==['pair']:
        a,b=map(save,'34')
        print('same screens',{s:h==b['screens'][s] for s,h in a['screens'].items()})
    else:save(*sys.argv[1:])
