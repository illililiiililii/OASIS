"""Verify real Home taps, ordinary stock release, route flags and matching pixels."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import ast,json,sys
from check89_guidance import eligible,COMMANDS,ROOT,Image
from check89_live import lab
from check89_extent import OUT
from check84_guidance import check
from check85_gate import trace


def direct_comparison(result,rows):
    # Preserve the original exact direct-star comparison even where another
    # display trace or image makes it fail. It must not become a positive.
    return dict(direct_exact=result=='stopped, resumed, restored pixels 16 19 3227',
                pc7_trace=[r for r in rows if r.startswith('quick89 summary')]==[
                    'quick89 summary 2 0 0 0 2 2 0 0 0'])


def dispatch_stamps(rows,n):
    # PC44 does not emit PC7 O70 messages. Require the actual downstream star
    # and its dispatched DOWN + UP instead, once per new physical Home choice.
    ticks=[int(r.rsplit(' ',1)[1]) for r in rows if r.startswith("op ['tap'")]
    lo,hi=ticks[n-1:n+1]
    delivered=[r.split() for r in rows if r.startswith('dispatch74 ') and
               lo<=int(r.split()[1])<hi and r.endswith(' 53 32')]
    assert [r[2] for r in delivered]==['0xab8d8','0xab8dc']*2
    assert [r[-3] for r in delivered]==['0x201']*2+['0x202']*2
    assert all(a[3:]==b[3:] for a,b in zip(delivered[::2],delivered[1::2]))
    stamps=[int(r[1]) for r in delivered]
    assert stamps==sorted(set(stamps))
    open_tick,=[int(r.split()[2]) for r in rows if r.startswith(f'cause89 {n} ')
                and ' 0xa0bd8 0xcc67c ' in r and r.split()[6]=='1']
    assert stamps[-1]<open_tick<hi
    return [*stamps,open_tick]


def report(tag):
    if not __debug__ or not tag.isascii() or not tag.isalnum() or not tag.startswith('ready85menupaint87quick89'):
        raise ValueError('dedicated PC test required')
    folder=ROOT/tag
    log=lab.WORK/'astra89'/(tag+'.out')
    assert folder.resolve()==folder and log.resolve()==log
    data=log.read_text(encoding='utf-8-sig')
    rows=data.splitlines()
    assert 'quick89 timeout' not in data
    taps=[ast.literal_eval(row[3:].rsplit(' ',1)[0]) for row in rows if row.startswith("op ['tap'")]
    assert len(taps)==20
    ready=[int(row.split()[2]) for row in rows if row.startswith('quick89 ready')]
    assert ready==list(COMMANDS)
    pictures=[]
    for seq,xy in COMMANDS.items():
        assert taps[seq]==['tap',*xy.split()]
        edges=[r.split()[-1] for r in rows if r.startswith(f'contact84 {seq+1} ')]
        assert edges==['down','up']
        p=folder/f'before{seq+1:02d}.png'
        with Image.open(p) as im:assert eligible(seq,im)
        pictures.append(dict(step=seq+1,touch=xy,sha256=sha256(p.read_bytes()).hexdigest()))
    notes=StringIO()
    with redirect_stdout(notes):
        check(folder,log)
        for seq in (16,19):trace(data,seq,False)
    first=notes.getvalue().splitlines()[0]
    prior=direct_comparison(first,rows)
    assert first.startswith('stopped, resumed, restored pixels 16 19 ')
    restored=int(first.split()[-1])
    assert restored>=3227
    assert [r for r in rows if r.startswith('quick89 summary')]==['quick89 summary 0 0 0 0 0 0 0 0 0']
    events=[r.split() for r in rows if r.startswith('cause89 ') and ' 0xa0bd8 ' in r]
    assert len({r[5] for r in events})==1
    assert [(int(r[1]),r[4],int(r[6])) for r in events]==[
        (15,'0xcc67c',1),(16,'0x95608',0),(18,'0xcc67c',1),(19,'0x95608',0),
        (20,'0xcc67c',1),(20,'0x941ac',0)]
    for n,pin in [(14,'ca2872f968ab74fa0fb2655c2c9c84c7e84e708e3e10e5a3963cc58540820ae6'),
                  (17,'dd526666751dfff2365f1dd71a9236622ac03395cc364d9adef3ed989a5972ae'),
                  (19,'dd526666751dfff2365f1dd71a9236622ac03395cc364d9adef3ed989a5972ae')]:
        with Image.open(folder/f'before{n}.png') as im:
            assert sha256(im.crop((330,180,768,226)).tobytes()).hexdigest()==pin
    if tag.endswith('quick89a'):
        assert not any(prior.values()) and restored==3238
        from check89_menu import observed
        assert observed('menupaint87','a')['restored']==3227
        for number,label in [(15,'home'),(16,'stop'),(19,'resume'),(20,'map')]:
            assert (OUT/('quick89-'+label+'.png')).read_bytes()==(
                folder/f'before{number}.png').read_bytes()
    return dict(physical=False,tag=tag,log=sha256(log.read_bytes()).hexdigest(),touches=pictures,
                other_profile_checks=prior,dispatch=[dispatch_stamps(rows,n) for n in (15,18)],
                stock_star=2,stopped=16,resumed=19,restored_pixels=restored,trace=notes.getvalue().splitlines())


if __name__=='__main__':
    tag,=sys.argv[1:]
    rec=report(tag)
    dest=OUT/(tag+'.json')
    raw=(json.dumps(rec,indent=2)+'\n').encode()
    if dest.exists():assert dest.read_bytes()==raw
    else:
        with dest.open('xb') as f:f.write(raw)
    print(tag,rec['restored_pixels'])
