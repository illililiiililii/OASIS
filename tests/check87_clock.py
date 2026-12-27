"""Pin ROM exports, actual .061 ARM import thunks and clock-setting observations."""
from contextlib import ExitStack
from datetime import datetime,timezone
from hashlib import sha256
import json
import struct

import pefile
from phase1_rom import inspect_rom,module_details
from oasis86_stock import ROM,PINS
from check87_cycle import lab,SEED,AppPartitionOverlay,read_sectors,mount,baseline

SITES={
    '/application/navi/drfish.exe':(0x7aec,24,'SetLocalTime'),
    '/application/av/libclock.dll':(0x13b4,28,'SetTimeZoneInformation'),
    '/application/navi/gddnavi.exe':(0x79318,28,'SetTimeZoneInformation'),
}


def calls():
    app=baseline()['stock_app']
    assert lab.file_hash(ROM)==PINS[ROM]
    rom,read=inspect_rom(ROM.read_bytes(),include_reader=True)
    mod=module_details(next(r for r in rom['contents'] if r['name']=='coredll.dll'),read)
    symbols={r['ordinal']:r['name'] for r in mod['exports']}
    data={}
    with ExitStack() as stack:
        stack.enter_context(lab.hold(lab.STOCK,lab.MEDIA,[SEED]))
        image=AppPartitionOverlay(stack.enter_context(lab.MEDIA.open('rb')),
                                  stack.enter_context(lab.STOCK.open('rb')))
        parts,sectors=read_sectors(image,[SEED])
        with mount(image,parts,sectors,0) as fs:
            paths={p.lower():p for p in fs.walk.files()}
            for path,(ret,ordinal,name) in SITES.items():
                blob=fs.readbytes(paths[path])
                assert sha256(blob).hexdigest()==app[path]['sha256']
                pe=pefile.PE(data=blob,fast_load=True)
                pe.parse_data_directories([1])
                word=pe.get_dword_at_rva(ret-4)
                assert word>>24==0xeb
                stub=ret+4+(((word&0xffffff)^0x800000)-0x800000)*4
                a,b,c,slot=struct.unpack('<4I',pe.get_data(stub,16))
                assert (a,b,c)==(0xe59fc004,0xe59cc000,0xe12fff1c)
                refs=[i.ordinal for d in pe.DIRECTORY_ENTRY_IMPORT for i in d.imports
                      if i.address==slot and d.dll.lower()==b'coredll.dll']
                assert refs==[ordinal] and symbols[ordinal]==name
                x=dict(call=hex(ret-4),thunk=hex(stub),ordinal=ordinal,symbol=name)
                if 'libclock' in path:
                    base=pe.OPTIONAL_HEADER.ImageBase
                    table=pe.get_dword_at_rva(0x13c8)-base
                    pair=struct.unpack('<ii',pe.get_data(table+8,8))
                    assert table==0x4070 and pair==(1,540)
                    x.update(table=hex(table),selector=pair[0],minutes=pair[1])
                if 'gddnavi' in path:
                    assert pe.get_dword_at_rva(0x792fc)==0xe3e03086
                    assert pe.get_dword_at_rva(0x79300)==0xe1a03103
                    x['minutes']=(~0x86)<<2
                data[path]=x
    return data


def events(tag):
    root=lab.WORK/'astra62'/('stock86v87'+tag)
    trace=(root/'system.jsonl').read_bytes()
    rows=list(map(json.loads,trace.splitlines()))
    if tag=='local':
        assert rows[0][1]=='local_fixture'
        rows=rows[1:]
    assert rows[0][1]=='watch' and len(rows[0][2])==8
    assert rows[-1][1]=='rtc' and rows[-1][2][0]>0
    assert (root/('shell.png' if tag in ('fixed','local') else 'clock87.png')).is_file()
    actions=[]
    zones=[]
    returns=[]
    paths=[]
    for tick,kind,v in rows:
        if kind in ('transitions','tzpath'):
            paths.append([tick,kind,v])
        elif kind=='zone':
            base,selector,mode,minutes=v
            assert (base,selector,mode,minutes)==(0,1,8192,540)
            zones.append([tick,v])
        elif kind=='returned':
            returns.append([tick,*v])
        elif kind=='setter':
            dll,name,site,params,stamp=v
            if name=='SetLocalTime':
                y,m,_,d,h,i,s,ms=params
                local=datetime(y,m,d,h,i,s,1000*ms)
                ref=datetime.fromisoformat(stamp).replace(tzinfo=None)
                assert abs((local-ref).total_seconds())<=1
                params='RTC calendar fields within 1s'
            actions.append([tick,site,name,params])
    assert actions[1][1:3]==['0x17aec','SetLocalTime']
    assert actions[2][1:]==['0x413813b4','SetTimeZoneInformation',[540]]
    if tag in ('fixed','local','dates'):
        assert actions[-1][1:]==['0x89318','SetTimeZoneInformation',[-540]]
        assert returns[-1][1:]==['SetTimeZoneInformation','0x89318',int(tag!='dates')]
        assert paths[-1][1:]==['tzpath','0x214c0' if tag=='dates' else '0x214d4']
        assert sum(k=='date_control' for _,k,_ in rows)==int(tag!='dates')
    return dict(calls=actions,objects=zones,results=returns,branches=paths,sha256=sha256(trace).hexdigest(),
                final_tick=rows[-1][0])


def gate(tag):
    from check86_guest import reopen
    from oasis87_media import clock,clock_evidence
    root=lab.WORK/'astra62'/('stock86v87'+tag)
    name,raw,info=reopen(root)
    assert name=='gate0_probe.log' and b'APP_SUMMARY files=119 bytes=165045242' in raw and b'END OK' in raw
    stamps,span,elapsed,consistent=clock_evidence(raw)
    assert consistent and all(x['korean_offset']==(tag!='eps') for x in stamps)
    info.update(samples=stamps,timer_ms=span,utc_ms=elapsed,physical=False)
    if tag=='local':
        start=json.loads((root/'system.jsonl').read_bytes().splitlines()[0])
        epoch,origin,hz,offset=start[2]
        assert origin==0 and hz==32768 and offset==32400
        # Independent guest ticks, not a real clock or evidence for TLS.
        reference=datetime.fromtimestamp(epoch+stamps[0]['tick']/1000,timezone.utc)
        info.update(model_utc=reference.isoformat(),
                    difference_s=(clock(raw)[0]-reference.replace(tzinfo=None)).total_seconds())
    return info


if __name__=='__main__':
    if not __debug__:
        raise ValueError('assertions required')
    print(json.dumps(dict(imports=calls(),
                          profiles={t:events(t) for t in ('time','zone','clockexit','dates','fixed','local')},
                          virtual_usb={t:gate(t) for t in ('eps','fixed','local')}),indent=2))
