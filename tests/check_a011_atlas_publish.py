"""R13 retained media. Isolated A32 ownership checks, synthetic GDI handles, no CE installation."""
from hashlib import sha256
import json
from pathlib import Path
from struct import pack

from check180_notice import candidate,occupied,SIZE,pair,opaque,Atlas,build,spans,xor,BASE,repack,PACK
from check99_atlas import verify,stock,Reader,GFILE,ZLIB,DIB,resources,PROTECTED
from check98_atlas import MSG,END,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_R0,UC_ARM_REG_PC
from check_a011_wait import DOC


def run():
    if not __debug__:raise ValueError('checked model only')
    Fused,control,_,_=candidate()
    before,art=pair()
    after=opaque(art)
    base=Atlas(build(before,after,spans(before,after),xor),BASE)
    data=repack(control,after)
    assert len(data)==2048727 and sha256(data).hexdigest()==PACK
    assert len(verify(data,PACK,base))==2618
    files=stock()
    assert sha256(files['gFile.dll']).hexdigest()==GFILE
    assert sha256(files['zlibce600.dll']).hexdigest()==ZLIB
    reader=Reader(files)
    _,records=resources(before)
    raw=Fused.probe
    for old,new in [(f'AV99_BYTES={SIZE}',f'AV99_BYTES={len(data)}'),
                    ('int probe(void)','#include "atlas_publish.h"\nint probe(void)'),
                    ('return av99_picture(','''AtlasPending *job=(AtlasPending*)0x40400;
    if(m[14]) return atlas_take_locked(job,m[15],m[16],m[17],m[18],m[19]);
    return atlas_prepare(job,m[17],m[20],''')]:
        assert raw.count(old)==1
        raw=raw.replace(old,new)

    class Pending(Fused):
        probe=raw

    parts=occupied(raw)
    trial=Pending(reader,data,base.start)
    cpu=trial.cpu
    def send(mode,ident,current=86,stock=0x1234,permitted=1,priority=0,handle=0x2345):
        cpu.mem_write(MSG+56,pack('<7I',mode,current,ident,stock,permitted,priority,handle))
    def take(ident,**options):
        send(1,ident,**options)
        cpu.reg_write(UC_ARM_REG_SP,0x2eff0)
        cpu.reg_write(UC_ARM_REG_LR,END)
        cpu.emu_start(trial.pc,END,count=10000)
        assert cpu.reg_read(UC_ARM_REG_PC)==END
        return cpu.reg_read(UC_ARM_REG_R0)

    for ident in sorted(PROTECTED):
        send(0,ident)
        assert trial.request(ident,0,b'abcd') is None and not trial.calls and take(ident)==0
    rejected=[]
    for ident in (497,min(base.pictures)):
        a,n,*_=base.pictures[ident]
        assert reader.run(before,ident,records[ident],fault='gdi')[:3]==[0,None,0]
        assert reader.run(before,ident,records[ident])[:3]==[0,None,1]
        source=bytes(reader.u.mem_read(DIB,n))
        assert source==before[a:a+n] and source!=after[a:a+n]
        for name,other,options in [('valid',ident,{}),('generation',ident,dict(current=87)),
                                   ('identity',674,{}),('replace',ident,dict(stock=0x1345)),
                                   ('reverse',ident,dict(priority=1)),('denied',ident,dict(permitted=0)),
                                   ('invalid',ident,dict(permitted=2))]:
            send(0,ident)
            assert trial.request(ident,a,source)==after[a:a+n] and trial.calls
            assert take(other,**options)==(0x2345 if name=='valid' else 0)
            assert take(ident)==0 and reader.u.mem_read(DIB,n)==source
            if name!='valid':rejected.append([ident,name])
        for name,options,fault in [('no-stock',dict(stock=0),None),('no-stage',dict(handle=0),None),
                                  ('alias',dict(handle=0x1234),None),('cancel',{},('cancel',1)),
                                  ('corrupt',{},('crc_error',1))]:
            send(0,ident,**options)
            assert trial.request(ident,a,source,fault=fault) is None
            assert trial.calls==int(bool(fault)) and take(ident)==0
            assert reader.u.mem_read(DIB,n)==source
            rejected.append([ident,name])
        assert not reader.live and not reader.z.live and not reader.taken
    keep=json.loads((DOC/'a011-r13-keep-media.json').read_bytes())
    charge=(len(data)+511)//512+(sum(parts.values())+511)//512
    margin={k:v['margin']-charge for k,v in keep['before_overlay'].items()}
    header=Path(__file__).resolve().parents[1]/'src/ce/experiments/atlas_publish.h'
    return dict(physical=False,virtual_ce=False,release=False,model='caller lock assumed, synthetic GDI',
                header=sha256(header.read_text(encoding='utf8').encode()).hexdigest(),
                pack=PACK,protected=sorted(PROTECTED),success=2,rejected=rejected,replay=0,
                parts=parts,clusters=charge,conditional=margin)


if __name__=='__main__':print(json.dumps(run(),indent=2))
