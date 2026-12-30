"""Independent 800x480 I420 display windows on private ARM memory only."""
import json
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack
import av
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC
from check96_dsp_pitch import (CODE, BASES, WIDTHS, HEIGHTS, STATE, MSG, END, OUTPUT, BYTES,
                               SIZE, compile_probe, uyvy, decoder, planar_bytes, packets)

TOKEN = MSG+768
SOURCE = CODE.replace('return oasis_render_planes96((OasisProducer *)m[0],y,u,v,m[3],m[4],m[5]);',
    """OasisWindow97 window={m[27],m[28],m[29],m[30]};
    return oasis_convert_window97((OasisProducer *)m[0],y,u,v,m[3],m[4],m[5],
                                  (const volatile uint32_t *)m[25],m[26],window);""")


def run(*,segment=False):
    if not __debug__ or SOURCE == CODE:
        raise ValueError('window probe required')
    source=SOURCE.replace('oasis_convert_window97','oasis_render_preemptible99') if segment else SOURCE
    cpu,entry = compile_probe(source,flags=('-std=c99',))
    cpu.mem_map(MSG,4096)
    for base in BASES+(OUTPUT,):
        cpu.mem_map(base-128,0x100000)

    def put(addr,x):
        cpu.mem_write(addr,pack('<I',x))

    def word(addr):
        return unpack('<I',cpu.mem_read(addr,4))[0]

    def invoke(desc,view,token=TOKEN,serial=29,state=STATE):
        cpu.mem_write(MSG,pack('<6I',state,0,0,OUTPUT,BYTES,0x12345678))
        cpu.mem_write(MSG+64,pack('<15I',*desc,token,serial,*view))
        cpu.reg_write(UC_ARM_REG_SP,0x2e000)
        cpu.reg_write(UC_ARM_REG_LR,END)
        cpu.emu_start(entry,END,count=30_000_000)
        assert cpu.reg_read(UC_ARM_REG_PC)==END
        return cpu.reg_read(UC_ARM_REG_R0)

    guard = b'\xad'*128
    blank = b'\x55'*BYTES
    pitches = (896,448,432)
    put(TOKEN,29)
    cpu.mem_write(OUTPUT-128,guard+blank+guard)
    def planes(w,h):
        return [x for b,p,k in zip(BASES,pitches,(1,2,2),strict=True)
                for x in (b,(h//k-1)*p+w//k,p)]
    dims = (832,512,32,32)
    args = planes(*dims[:2])
    invalid = []
    for i,values in enumerate(((0,798,801,898,0xfffffffe),(0,478,511,0xfffffffe),
                               (1,31,34,0xfffffffe),(1,31,34,0xfffffffe))):
        for x in values:
            v=list(dims)
            v[i]=x
            invalid.append((args,v))
    for i in range(3):
        for field,x in ((0,BASES[i]+2),(1,args[3*i+1]-1),(2,0xfffffffc)):
            bad=args.copy()
            bad[3*i+field]=x
            invalid.append((bad,dims))
    invalid.extend([(args,dims,0,0),(args,dims,TOKEN,0),(args,dims,TOKEN,30)])
    for bad in invalid:
        assert not invoke(*bad) and not word(STATE) and not word(MSG+512)
    # Even the unused top borders cannot alias the supervisor or owner.
    for addr in BASES:
        put(addr,29)
        assert not invoke(args,dims,token=addr) and word(addr)==29
        put(addr,0)
        assert not invoke(args,dims,state=addr) and not word(addr) and not word(MSG+512)
    assert cpu.mem_read(OUTPUT-128,BYTES+256)==guard+blank+guard
    callback=word(MSG+48)
    assert 0x10000<=callback<END
    def cache(c,pc,size,_):
        assert pc==callback and word(STATE)==1
        assert c.mem_read(OUTPUT-128,BYTES+256)==guard+target+guard
        calls.append(pc)
    def revoke(c,access,addr,size,value,_):
        assert word(TOKEN)==29
        put(TOKEN,30)
    cpu.hook_add(UC_HOOK_CODE,cache,begin=callback,end=callback)
    ref=decoder()
    frames=[planar_bytes(f) for p in packets(31,30,4) for f in ref.decode(av.Packet(p))]
    assert len(frames)==4
    digest=sha256()
    views=[(832,512,32,32),(802,482,2,2),(804,484,4,4),(806,486,6,6),(832,512,14,18)]
    for i,view in enumerate(views+[views[-1]]):
        w,h,left,top=view
        desc=planes(w,h)
        src=frames[i%4]
        at=0
        original=[]
        for j,(b,p,dx,dy,scale) in enumerate(zip(BASES,pitches,WIDTHS,HEIGHTS,(1,2,2),strict=True)):
            slab=bytearray([0xc1+j])*desc[3*j+1]
            for row in range(dy):
                start=(top//scale+row)*p+left//scale
                slab[start:start+dx]=src[at:at+dx]
                at+=dx
            assert len(slab)==desc[3*j+1]
            original.append(guard+bytes(slab)+guard)
            cpu.mem_write(b-128,original[-1])
        assert at==SIZE
        full=uyvy(src)
        aborted=i==len(views)
        target=full[:25600]+blank[25600:] if aborted else full
        if aborted and segment:
            target=full[:320]+blank[320:1600]+full[1600:1920]+blank[1920:]
        cpu.mem_write(OUTPUT-128,guard+blank+guard)
        cpu.mem_write(MSG+512,bytes(40))
        calls=[]
        if aborted:
            hook=cpu.hook_add(UC_HOOK_MEM_WRITE,revoke,begin=OUTPUT,end=OUTPUT)
        result=invoke(desc,view)
        if aborted:
            cpu.hook_del(hook)
        assert result==int(not aborted) and word(TOKEN)==29+aborted
        assert not word(STATE) and word(MSG+512)==len(calls)==3
        assert cpu.mem_read(OUTPUT-128,BYTES+256)==guard+target+guard
        for j,b in enumerate(BASES):
            assert cpu.mem_read(b-128,len(original[j]))==original[j]
            assert unpack('<3I',cpu.mem_read(MSG+516+12*j,12))==(OUTPUT+256000*j,256000,1)
        if not aborted:
            digest.update(target)
    return dict(physical=False,compiler='ARM GNU reference semantics',views=views,output=digest.hexdigest(),
                compared_bytes=len(views)*BYTES,invalid=len(invalid),border_aliases=6,
                **(dict(cancelled_bytes=640) if segment else dict(cancelled_after_rows=16)),source=sha256((Path(__file__).resolve().parents[1]/
                'src/dsp/oasis_i420_band.h').read_bytes().replace(b'\r\n',b'\n')).hexdigest())


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
