"""Tie stock renderer argument identity to the first incomplete LCD observation."""
from check89_path import AV
from check89_camera import ROOT,DOC,sha256,json
import sys


def audit(label):
    if not __debug__ or label not in ('RefSelect','RefFirst'):
        raise ValueError('controlled enhanced boot only')
    name='compare89sync'+label
    p=ROOT/name
    assert p.resolve()==p
    out=DOC/'oasis89'
    def read(suffix):
        return json.loads((out/(name+suffix+'.json')).read_bytes())
    r=read('')
    d=read('-dispatch')
    paint=(p/'paint89.json').read_bytes()
    f=json.loads(paint)
    assert [v['pc'] for v in f]==['0x530cc','0x78d38','0x790e0','0x530d0']
    assert [v['tick'] for v in f]==sorted(set(v['tick'] for v in f))
    assert all(x['thread']==f[0]['thread'] for x in f)
    assert all(x['dc']==f[0]['dc'] for x in f[:3])
    assert all({k:v for k,v in x.items() if k not in ('pc','tick','stack','dc')}==
               {k:v for k,v in f[0].items() if k not in ('pc','tick','stack','dc')} for x in f)
    b=f[0]
    assert b['owner'] and b['renderer'] and b['dc'] and b['group'] and b['bitmap'] and b['handle']
    assert f[0]['stack']==f[3]['stack']==f[1]['stack']+56==f[2]['stack']+56
    assert b['painted']==0 and b['brush']==b['buffered']==1 and b['rect']==b['item']==[0,0,800,480]
    assert b['size']==[800,480] and b['groups']==[1,0,0] and b['counts']==[1]+[0]*10
    assert b['flags']==3 and b['key']==0xc600ff
    assert not any(b[k] for k in ('offset','index','x','frame','extra','cleanup'))
    times={v['pc']:v['tick']-r['request'] for v in f}
    assert d['program']==AV and all(d['calls'][pc]==times[pc] for pc in ('0x78d38','0x790e0'))
    assert d['calls']['0x79104']<=times['0x530d0']
    raw=(p/'rear86.jsonl').read_bytes()
    assert sha256(raw).hexdigest()==r['hash']
    busy=[dict(seq=m['seq'],edge=m['edge'],keys=m['keys'],tick=m['tick75']-r['request'],
               confirmed=m['number']==m['expected'])
          for m in map(json.loads,raw.splitlines()) if m['event']=='camera75'
          and times['0x790e0']<=m['tick75']-r['request']<d['calls']['0x79104']]
    detail=dict(tag=name,sha=sha256(paint).hexdigest(),first=times,inside_screen_and_cleanup=busy,
                owner_to_renderer=b['renderer']-b['owner'],renderer_to_group=b['group']-b['renderer'],
                state={k:b[k] for k in ('rect','item','brush','buffered','groups','counts','flags','key')})
    path=out/(name+'-paint.json')
    payload=(json.dumps(detail,indent=2)+'\n').encode()
    if path.exists():assert path.read_bytes()==payload
    else:
        with path.open('xb') as output:output.write(payload)
    print(name,times,busy)


if __name__=='__main__':audit(*sys.argv[1:])
