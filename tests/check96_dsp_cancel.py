"""Isolated producer preemption. The supervisor changes a DSP-local test word only."""
from hashlib import sha256
from pathlib import Path
from struct import pack,unpack
import json
import av
from unicorn import UC_HOOK_CODE,UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_PC
from check96_dsp import (STATE,MSG,END,OUTPUT,BYTES,SIZE,compile_probe,
                         uyvy,decoder,planar_bytes,packets)
from check96_dsp_pitch import CODE,BASES,WIDTHS,HEIGHTS

SOURCE=CODE.replace('oasis_render_planes96','oasis_render_current96').replace(
    'm[4],m[5]);','m[4],m[5],(const volatile uint32_t *)m[25],m[26]);')
TOKEN=MSG+768
SERIAL=17
PITCHES=(896,448,416)


def run(*,preemptible=False,segment=False):
    if segment and not preemptible:raise ValueError("urgent generation check required")
    if not __debug__:
        raise ValueError('producer checks required')
    source=SOURCE
    if preemptible:
        source=SOURCE.replace('oasis_render_current96','oasis_render_preemptible99').replace(
            'm[26]);','m[26],(OasisWindow97){800,480,0,0});')
        assert source!=SOURCE
    cpu,entry=compile_probe(source,flags=('-std=c99',))
    cpu.mem_map(MSG,4096)
    for b in BASES+(OUTPUT,):
        cpu.mem_map(b-128,0x100000)
    def put(addr,value):
        cpu.mem_write(addr,pack('<I',value))
    def word(addr):
        return unpack('<I',cpu.mem_read(addr,4))[0]
    def invoke(token=TOKEN,serial=SERIAL):
        cpu.mem_write(MSG+100,pack('<II',token,serial))
        cpu.reg_write(UC_ARM_REG_SP,0x2e000)
        cpu.reg_write(UC_ARM_REG_LR,END)
        cpu.emu_start(entry,END,count=30_000_000)
        assert cpu.reg_read(UC_ARM_REG_PC)==END
        return cpu.reg_read(UC_ARM_REG_R0)

    ref=decoder()
    raw=next(planar_bytes(f) for p in packets(31,30,4) for f in ref.decode(av.Packet(p)))
    assert len(raw)==SIZE
    expected=uyvy(raw)
    guard=b'\xad'*128
    blank=b'\x55'*BYTES
    originals=[]
    desc=[]
    offset=0
    for i,(b,w,h,pitch) in enumerate(zip(BASES,WIDTHS,HEIGHTS,PITCHES,strict=True)):
        plane=bytearray([0xd1+i])*((h-1)*pitch+w)
        for j in range(h):
            plane[j*pitch:j*pitch+w]=raw[offset:offset+w]
            offset+=w
        originals.append(guard+bytes(plane)+guard)
        cpu.mem_write(b-128,originals[-1])
        desc.extend((b,len(plane),pitch))
    assert offset==SIZE
    cpu.mem_write(MSG,pack('<6I',STATE,0,0,OUTPUT,BYTES,0x12345678))
    cpu.mem_write(MSG+64,pack('<9I',*desc))
    cpu.mem_write(OUTPUT-128,guard+blank+guard)
    put(TOKEN,SERIAL)
    invalid=[(k,SERIAL) for k in (0,TOKEN+1,*BASES,STATE,STATE+4,OUTPUT,OUTPUT+BYTES-4,0xfffffffc)]
    invalid.extend([(TOKEN,0),(TOKEN,SERIAL+1)])
    if preemptible:
        invalid.append((0,0))
    for k,n in invalid:
        assert not invoke(k,n) and not word(STATE) and not word(MSG+512)
    # A matching number must not make an overlapping supervisor word valid.
    aliases=(*BASES,STATE+4,OUTPUT,OUTPUT+BYTES-4)
    for p in aliases:
        original=word(p)
        put(p,SERIAL)
        assert not invoke(p) and not word(STATE) and not word(MSG+512)
        assert word(p)==SERIAL
        put(p,original)
    assert cpu.mem_read(OUTPUT-128,BYTES+256)==guard+blank+guard
    callback=word(MSG+48)
    busy=word(MSG+44)
    assert 0x10000<=callback<END and 0x10000<=busy<END

    def cancel(c,access,address,size,value,user):
        assert word(STATE)==OUTPUT and word(TOKEN)==SERIAL
        put(TOKEN,SERIAL+1)

    def check(c,pc,size,user):
        assert word(STATE)==1 and pc==callback
        assert c.mem_read(OUTPUT-128,BYTES+256)==guard+frame+guard
        calls.append(pc)
        if len(calls)==cancel_at:
            put(TOKEN,SERIAL+1)
        if len(calls)==fault:
            put(busy,1)

    cpu.hook_add(UC_HOOK_CODE,check,begin=callback,end=callback)
    cases=[]
    cases_to_run=([(y,0,0) for y in (0,15,16,159,160,319,320,463,464,479)]
                  +[(None,k,0) for k in (1,2,3)]+[(None,0,0),(17,0,2)])
    if preemptible:
        # The final cache fault deliberately poisons the producer permanently.
        cases_to_run[-1:-1]=[(y,0,0) for y in (1,2,3,158,161,318,321,478)]
    tests=[(row,cancel_at,fault,0) for row,cancel_at,fault in cases_to_run]
    if segment:
        tests[-1:-1]=[(row,0,0,x) for row in (0,1,159,160,319,320,478,479)
                      for x in (152,160,312,320,472,480,632,640,792)]
    for row,cancel_at,fault,column in tests:
        calls=[]
        put(TOKEN,SERIAL)
        cpu.mem_write(MSG+512,bytes(40))
        cpu.mem_write(OUTPUT-128,guard+blank+guard)
        interval=2 if preemptible else 16
        rows=480 if row is None else interval*(row//interval+1)
        frame=expected[:rows*1600]+blank[rows*1600:]
        if row is not None:
            if segment:
                width=(column//160+1)*320
                start=(rows-2)*1600
                partial=bytearray(expected[:start]+blank[start:])
                for pos in (start,start+1600):
                    partial[pos:pos+width]=expected[pos:pos+width]
                frame=bytes(partial)
            addr=OUTPUT+1600*row+column*2
            hook=cpu.hook_add(UC_HOOK_MEM_WRITE,cancel,begin=addr,end=addr)
        result=invoke()
        if row is not None:
            cpu.hook_del(hook)
        publish=row is None and not cancel_at and not fault
        assert result==int(publish) and word(TOKEN)==SERIAL+(not publish), (row,cancel_at,fault,result)
        assert word(STATE)==int(bool(fault)) and len(calls)==word(MSG+512)==(fault or 3)
        assert cpu.mem_read(OUTPUT-128,BYTES+256)==guard+frame+guard
        for i,(base,buf) in enumerate(zip(BASES,originals,strict=True)):
            assert cpu.mem_read(base-128,len(buf))==buf
            if i<len(calls):
                assert unpack('<3I',cpu.mem_read(MSG+516+12*i,12))==(OUTPUT+256000*i,256000,1)
        if fault:
            put(busy,0)
            put(TOKEN,SERIAL)
            assert not invoke() and word(STATE)==1 and word(MSG+512)==fault
        cases.append(dict(during_row=row,during_cache=cancel_at,cache_error=fault,
                          rows_written=rows,cache_calls=len(calls),render_success=result))
        if segment:
            cases[-1].update(column=column,completed_bytes=BYTES if row is None else start+2*width)
            del cases[-1]['rows_written']
    src=Path(__file__).resolve().parents[1]/'src/dsp/oasis_i420_band.h'
    return dict(physical=False,source=sha256(src.read_bytes().replace(b'\r\n',b'\n')).hexdigest(),
                invalid=len(invalid),matching_aliases=len(aliases),frame=sha256(expected).hexdigest(),cases=cases)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
