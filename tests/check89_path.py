"""Passive .061 rear message/opaque path probes. No change to the LCD gate."""
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_SP,UC_ARM_REG_LR
from observe_ce_dispatch import owner_token
from oasis80_producer import SITES

APP='/application/av/gddmedia.exe'
STOCK='2a65681b0dd27524f08578b2c50fcd9382551736c49d8acdfbbc644a169cc2a7'
BASE='965bab6a208f0d9fab95b851d6ff4deb9686c60399e02c8df01d2abd0911533e'
AV='3401f40158a9af2e9b9091646a721104e477cd5bf20f806a859fdb95e81a8097'
FILL='c12200ebc7d800ea000053e3'
SITES89={
    0x534e0:'10402de90040a0e1020052e3',
    0x5350c:'20b800eb280094e50020a0e3',
    0x53510:'280094e50020a0e30010a0e3',
    0x5351c:'4a4dffeb303094e5081094e5',
    0x26c24:'8a6a01eb284086e5000058e3',
    0x26c28:'284086e5000058e30400000a',
    0x53520:'303094e5081094e52c0094e5',
    0x53554:'fcfeffeb0100a0e31080bde8',
}


def pin(app,profile=None):
    key=app[APP].hex()
    if profile in ('a011r15-enhanced','a011r16-enhanced','a011r17-enhanced'):
        from check_oasis93_side import RADIO_PIN
        if key!=RADIO_PIN:raise ValueError('wrong side-resource AV')
        return FILL
    if profile in ('a011r14-enhanced','a011r14-enhanced-reinstall'):
        from check_a011_r14_warning import DISPATCH_PIN
        if key!=DISPATCH_PIN:raise ValueError('wrong R14 AV')
        return FILL
    if profile in ('a011r10-enhanced','a011r11-enhanced','a011r12-enhanced','a011r13-enhanced'):
        from check_a011_pair import RADIO10
        if key!=RADIO10:raise ValueError('wrong installed A011 radio revision')
        return FILL
    if key not in (STOCK,BASE,AV):
        from check89_paint import DIGEST
        if key not in DIGEST:raise ValueError('unrecognized display binary')
        return FILL
    return FILL if key==AV else SITES[0x78d38]


class Dispatch:
    def __init__(self,guest,app,profile=None):
        self.g=guest
        self.rows=0
        self.child=None
        fill=pin(app,profile)
        self.opaque=fill==FILL
        guest.sites80=guest.sites80|{0x78d38:fill}
        for pc,hexpin in SITES89.items():
            guest.cpu.hook_add(UC_HOOK_CODE,self.enter,bytes.fromhex(hexpin),begin=pc,end=pc)

    def enter(self,cpu,pc,size,pin):
        g=self.g
        if not getattr(g,'reverse64',False) or not g.owner80 or g.complete89:return
        if g.gc89.read(pc,len(pin))!=pin:return
        args=[cpu.reg_read(UC_ARM_REG_R0+i) for i in range(5)]
        tid=owner_token(cpu)
        if tid is None:return
        if pc in (0x26c24,0x26c28):
            if tid!=self.child:return
        elif (args[0] if pc==0x534e0 else args[4])!=g.owner80:
            return
        if pc==0x5351c:self.child=tid
        if pc==0x53520:self.child=None
        if self.rows>=128:raise RuntimeError('camera message storm')
        self.rows+=1
        g.log79('dispatch89',pc=hex(pc),owner=g.owner80,args=args,sp=cpu.reg_read(UC_ARM_REG_SP),
                lr=hex(cpu.reg_read(UC_ARM_REG_LR)),units=g.clock_units)

    def fill(self,cpu):
        # The PC81 fast branch bypasses the old call at 0x78db4.
        # An observed fill is already tied to the current camera renderer.
        if self.opaque:self.g.stack80=cpu.reg_read(UC_ARM_REG_SP)


def dispatch(rows):
    # 534e8..534fc handle values 2/3 separately. Retain earlier notifications,
    # but only r2=4 reaches the window change at 5351c. Refuse ambiguity.
    entries=[e for e in rows if e['pc']=='0x534e0']
    message,=[e for e in entries if e['args'][2]==4]
    assert message is entries[-1] and message['args'][1]==29
    assert all(e['args'][2] in (2,3,4) and e['thread']==message['thread']
               and e['owner']==message['owner'] and e['args'][0]==e['owner'] for e in entries)
    return message,entries


def audit(tag):
    import json
    from hashlib import sha256
    from check89_camera import ROOT,DOC
    if not __debug__ or not tag.startswith('compare89') or not tag.isalnum():
        raise ValueError('observer run tag required')
    folder=ROOT/tag
    assert folder.resolve()==folder
    src=DOC/'oasis89'
    meta=json.loads((folder/'input89.json').read_bytes())
    report=json.loads((src/(tag+'.json')).read_bytes())
    assert meta['physical'] is False and meta['dispatcher'] in (STOCK,BASE,AV)
    assert report['hash']==sha256((folder/'rear86.jsonl').read_bytes()).hexdigest()
    assert report['completion']==json.loads((folder/'completion89.json').read_bytes())
    raw=(folder/'draw89.json').read_bytes()
    result=timeline(tag,meta,report,raw)
    p=src/(tag+'-dispatch.json')
    blob=(json.dumps(result,indent=2)+'\n').encode()
    if p.exists():assert p.read_bytes()==blob
    else:
        with p.open('xb') as f:f.write(blob)
    print(tag,result['api'],result['window'],result['layer'],result['screen'],result['gate'])


def timeline(tag,meta,report,raw):
    """Attribute actual display calls without changing or creating archived evidence."""
    import json
    from hashlib import sha256
    if not __debug__ or meta['physical'] is not False or meta['dispatcher'] not in (STOCK,BASE,AV):
        raise ValueError('verified desktop renderer required')
    request=report['request']
    rows=[e for e in json.loads(raw) if e.get('pc')]
    assert report['draw']==[[e['tick']-request,e['pc'],e['thread']] for e in rows]
    show,entries=dispatch(rows)
    def take(addr):
        if addr==0x534e0:return show
        return next(e for e in rows if e['pc']==hex(addr))
    def t(addr):
        return take(addr)['tick']-request
    def dt(a,b):
        return t(b)-t(a)
    side=meta['dispatcher']==AV
    node=[0x7f05c,0x780e0,0x780e4] if side else [0x78db4,0x7f014,0x78290,0x78294]
    seq=[0x53780,*SITES89,0x5314c,0x53194,0x78d38,*node,0x78db8,0x790e0,0x79104]
    events=[take(addr) for addr in seq]
    assert [rows.index(e) for e in events]==sorted(set(rows.index(e) for e in events))
    owner=events[0]['owner']
    assert owner and {e.get('owner',owner) for e in events}=={owner}
    assert len({e['thread'] for e in events})==1
    assert take(0x534e0)['args'][2]==4
    assert take(0x26c24)['args'][1:4]==[0xffffffff,800,0]
    assert take(0x26c28)['args'][0]==1
    assert take(0x26c24)['sp']==take(0x26c28)['sp']
    assert take(0x5314c)['args']==[owner,2,1]
    assert take(node[-1])['args'][0]==1
    assert take(0x790e0)['renderer']==events[0]['renderer']
    dma=report['bus']['dma']
    result=dict(tag=tag,program=meta['dispatcher'],source=sha256(raw).hexdigest(),
        dma=dma,messages=[[e['args'][1],e['args'][2],e['tick']-request] for e in entries],
        dispatch=t(0x534e0)-dma,window=dt(0x26c24,0x26c28),
        setup=dt(0x534e0,0x5314c),paint=dt(0x5314c,0x790e0),
        api='BitBlt' if side else 'TransparentImage',layer=dt(*node[-2:]),
        screen=dt(0x790e0,0x79104),full=report['full'],gate=report['first8'],
        calls={hex(a):t(a) for a in seq})
    assert result['setup']>=result['window']>=0 and result['paint']>=result['layer']>=0
    assert dma+result['dispatch']+result['setup']+result['paint']+result['screen']==t(0x79104)
    return result


if __name__=='__main__':
    import sys
    audit(*sys.argv[1:])
