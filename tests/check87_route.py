"""Do not mistake an earlier native release for readiness at the operator's DOWN."""
from hashlib import sha256
from contextlib import redirect_stdout
from io import StringIO
import json
from PIL import Image,ImageChops
from check87_entry import ROOT, HERE
from check87_icon import ICON,LOST,BOUNDS
from check84_guidance import STOP, check
from check85_gate import trace

def digest(folder,n,rect=BOUNDS):
    with Image.open(folder/f'before{n:02}.png') as im:
        assert im.size==(800,480)
        return sha256(im.convert('RGB').crop(rect).tobytes()).hexdigest()

def race():
    folder=ROOT/'ready85repaint87trace'
    text=(HERE/'btn43.log').read_text(encoding='utf-8-sig')
    lines=text.splitlines()
    assert lines[-1].startswith('stop guest_stopped')
    assert digest(folder,15,(24,126,146,168))==STOP
    rows=[line.split() for line in lines]
    def event(name,i,*values):
        return [int(x[2]) for x in rows if x[:2]==[name,str(i)] and x[3:]==list(values)]
    sequence=[]
    for x in rows:
        if x[:2] in (['gate85','14'],['gate85','15']) and x[3] in ('0x119d2c','0x119d60','0xab724'):
            sequence.append((int(x[2]),x[3],x[4]))
    arming=[('0x119d2c','10'),('0x119d60','1')]
    assert [(pc,k) for t,pc,k in sequence]==(arming+[('0xab724','0')])*2
    one,=event('contact84',15,'down')
    up,=event('contact84',15,'up')
    test,=event('gate85',15,'0xab9a8','10')
    reject,=event('gate85',15,'0xab9d0','9')
    taps=[int(x[-1]) for x in rows if x[:2]==['op',"['tap',"]]
    assert len(taps)==16 and text.count("op ['tap', '89', '148']")==1
    assert sequence[2][0]<sequence[4][0]<taps[14]<one<up<test<reject<sequence[5][0]<taps[15]
    assert [int(x[1])<taps[13] for x in rows if x[:1]==['stock80'] and x[-1]=='0x101718']==[True]
    assert [x[2] for x in rows if x[:2]==['point85','15'] and x[5]=='0x89430']==['514']
    down,release=[x for x in rows if x[:1]==['observe'] and x[2:4]==['15','0xab8d8']]
    assert [x[4] for x in (down,release)]==['0x201','0x202']
    assert all(x[5:7]==['False','False'] and x[7]!='0x0' and x[10]=='00070100' for x in (down,release))
    return dict(released=sequence[2][0],rearmed=sequence[4][0],issued=taps[14],
                contact=[one,up],dispatch=test,rejected=reject,next_release=sequence[5][0],
                native_action=0,screen='stop',target_is_entry_or_owner=False)

def passed(key,log):
    folder=ROOT/('ready85'+key+'87a')
    path=HERE/(log+'.log')
    check(folder,path)
    text=path.read_text(encoding='utf-8-sig')
    for edge in (15,17):
        trace(text,edge,False)
    result=[]
    for i in (15,16,17,18,19):
        pin=digest(folder,i)
        if pin not in (ICON,LOST):
            raise ValueError('unknown or partial entry image')
        result.append(pin==ICON)
    return result

def contrast():
    with redirect_stdout(StringIO()) as trace_log:
        old=passed('repaint','route43d')
        new=passed('menupaint','route44a')
    assert old==[True]+[False]*4 and new==[True]*5
    delta=[]
    for i in range(15,20):
        fn=f'before{i:02}.png'
        with Image.open(ROOT/'ready85repaint87a'/fn) as a, Image.open(ROOT/'ready85menupaint87a'/fn) as b:
            delta.append(ImageChops.difference(a.convert('RGB'),b.convert('RGB')).getbbox())
    assert delta==[None]+[BOUNDS]*4
    return dict(blocked=race(),pc43=old,pc44=new,difference=delta,
                completed_input_traces=trace_log.getvalue().splitlines())


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('enable checks')
    print(json.dumps(contrast(),indent=2))
