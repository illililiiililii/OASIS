"""Prove stock resource identity and execute .061 GDdmedia in private ARM RAM."""
import json
import sys
from array import array
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack_from
from PIL import Image
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP

from av10_keep import load, OEM, OFFICIAL
from gd13my_display import RGB565
from oasis53_arm import Arm, TMP, REG
from oasis58_av import AV, STOCK, app_files, index_layout, bitmap_layout, AV_CAMERA_RESOURCES
from oasis79_media import PINS
from oasis79_order import order, read
from check79_camera import compare_idle


def check(value,reason):
    if not value:
        raise ValueError(reason)


def stock_data():
    pair=load(OEM/'GD13MY')
    check(tuple(sha256(part).hexdigest() for part in pair)==OFFICIAL,'unverified OEM archive')
    files={n.split('/')[-1]:data for n,data in app_files(*pair)
           if n==AV or n.endswith('/GDdmedia.exe')}
    data=files.pop(AV.split('/')[-1])
    check(sha256(data).hexdigest()==STOCK,'unverified AV resource')
    return files,data


def resource(data):
    ix,n,base,_=index_layout(data)
    assets=[]
    for i in sorted(AV_CAMERA_RESOURCES):
        node=ix+20*i
        start,end,w,h,stride=bitmap_layout(data,base+unpack_from('<I',data,node+16)[0])
        check((w,h,stride)==(800,480,800) and i<n,'unexpected camera shape')
        pixels=array('H',data[start:end])
        if sys.byteorder!='little':
            pixels.byteswap()
        if pixels.count(0xf818)==360777:
            assets.append((i,data[node:node+16],pixels))
    check(len(assets)==1 and assets[0][0]==674,'ambiguous candidate')
    _,guid,pixels=assets[0]
    # .061 bitmaps are bottom up. Compare *every* non-key pixel, not just
    # the key count. Never emit any source art or guest framebuffer bytes.
    mask=[((479-i//800)*2400+(i%800)*3,RGB565[v])
          for i,v in enumerate(pixels) if v!=0xf818]
    check(len(mask)==23223,'foreground size')
    return guid,mask


def manager(files,guid,ready,reuse,child_ok,overlay,present=1):
    a=Arm(files,'GDdmedia.exe')
    obj,child,app=TMP,TMP+0x1000,TMP+0x2000
    for pc,expected in PINS.items():
        check(bytes(a.u.mem_read(pc,12)).hex()==expected,'wrong manager build')
    a.put(obj+4,123)
    a.put(obj+8,456)
    a.put(obj+0x28,child if reuse else 0)
    a.put(obj+0x2c,TMP+0x3000)
    a.put(obj+0x30,present)
    a.put(a.get(0x536c0),app)
    a.put(app+0xa8,overlay)
    steps=[]
    def observe(u,pc,size,ctx):
        sp=u.reg_read(UC_ARM_REG_SP)
        regs=[u.reg_read(r) for r in REG]
        result=0
        if pc==0x11cd4:
            if regs[0]==obj:
                steps.append('screen')
                result=ready
            else:
                check(regs[0]==child,'unknown object')
                steps.append('child')
                result=child_ok
        elif pc==0x7e348:
            if pack('<II',*regs[2:])+bytes(u.mem_read(sp,8))==guid:
                check(regs[:2]==[0xa4c58,123],'resource owner')
                steps.append('bind674')
        elif pc==0x81d3c:
            check(regs[0]==0x4c,'unexpected allocation')
            result=child
        elif pc==0x81d5c:
            check(regs[0]==child,'unexpected free')
            steps.append('child_release')
        elif pc==0x79310:
            check(regs==[TMP+0x3000,0,456,0] and a.get(sp+4)==0xa4c58,'paint arguments')
            steps.append('draw674')
        elif pc==0x531d8:
            steps.append('extra')
        elif pc==0x78cb0:
            steps.append('present')
        elif pc==0x81904:
            steps.append('ordinal270')
            result=99
        elif pc==0x81834:
            check(regs[:2]==[456,99],'context mismatch')
            steps.append('ordinal263')
        u.reg_write(REG[0],result)
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    for pc in (0x11cd4,0x7e348,0x81d3c,0x12ab0,0x816b4,0x817c4,0x81654,
               0x79310,0x531d8,0x78cb0,0x81904,0x81834,0x81794,0x12184,0x81d5c):
        a.u.hook_add(UC_HOOK_CODE,observe,begin=pc,end=pc)
    result=a.run(0x536d0,obj)
    check(result==ready,'unexpected screen status')
    expected=['screen']
    if ready:
        expected+=['bind674']+([] if reuse else ['child'])
        if not reuse and not child_ok:
            expected.append('child_release')
            check(a.get(obj+0x28)==0,'child still referenced')
        expected.append('draw674')
        if overlay:
            expected.append('extra')
        if present:
            expected+=['ordinal270','present','ordinal263']
        else:
            check(steps==expected and a.get(obj+0x30)==0,'unexpected initial paint')
            check(a.get(0x98d08)==0x536d0 and a.get(0x98d30)==0x530c0,'virtual methods')
            # Exercise the subsequent method directly, without assuming the
            # physical LCD scanned out or that the window received WM_PAINT.
            check(a.run(0x530c0,obj,99)==0 and a.get(obj+0x30)==1,'paint gate')
            expected.append('present')
    check(steps==expected,('order',steps))
    return steps


def verify(folder,mask,guid):
    gfx,ddi,rows=read(folder)
    result=order(gfx,ddi,rows)
    if folder.name=='paint79a':
        check(result['composition']['first_eight']=='unverified LCD','partial field accepted')
        edges=[r for r in rows if r.get('seq')==6]
        ticks=[r['tick'] for r in gfx if r['kind']=='source']
        check(len(edges)==2 and len(ticks)==4 and
              ticks[2]<edges[0]['ticks']<edges[1]['ticks']<ticks[3] and
              0<edges[0]['keys']<edges[1]['keys']<360777 and
              all(r['number'] is None for r in edges),'unverified copy interval')
    if folder.name=='media79a':
        check(result['composition'].get('incomplete') and
              result['composition']['first_eight']=='truncated observation' and
              result['stores']==203 and result['irq']==203,'truncated trial cannot pass')
    visible=next(r for r in rows if r.get('number') is not None)
    check(visible['keys']==360777,'wrong visible key count')
    if folder.name.startswith('media79'):
        events=[r for r in gfx if r['kind']=='media']
        def event(pc):
            found=[r for r in events if r['pc']==hex(pc)]
            check(len(found)==1,('ambiguous call',hex(pc)))
            return found[0]
        main=event(0x536d0)
        bind=event(0x1ae58)
        paint=event(0x5369c)
        update=event(0x53794)
        check(main['lr']=='0x14648' and main['args'][0]==event(0x5377c)['args'][0]
              and bind['args'][0]==paint['args'][5]==0xa4c58
              and pack('<4I',*bind['args'][2:])==guid
              and paint['args'][0]==update['args'][0]
              and paint['args'][2]==update['args'][1]
              and update['args'][3]==0,'wrong manager dispatch')
        times=[event(pc)['tick'] for pc in (0x536d0,0x5370c,0x1ae58,0x5377c,0x5369c,0x53794,0x53798)]
        check(times==sorted(times) and result['zero'][-1]['tick']<times[0]
              and times[-1]<result['first']<result['copy']['first'],'manager order')
        if folder.name=='media79b':
            start=event(0x530c0)
            render=event(0x78cb0)
            done=event(0x530d0)
            check(start['args'][0]==main['args'][0] and
                  render['args'][:2]==[paint['args'][0],start['args'][1]] and
                  render['lr']=='0x530d0' and not any(
                    e['pc'] in ('0x79c24','0x79c34','0x79c40') for e in events),
                  'wrong first paint owner')
            check(event(0x14648)['tick']<result['first']<start['tick']<=render['tick']<
                  result['copy']['first']<result['copy']['last']<visible['ticks']<
                  done['tick'],'unexpected first paint timing')
            check(result['composition']['first_eight']=='unverified LCD' and
                  result['composition']['first_seq']==10 and
                  result['composition']['observed_edges']==22 and
                  result['composition']['unverified_edges']==4,'lost partial display')
    compare_idle(folder,('before15','before21','before22','lcd'))
    with Image.open(folder/'before16.png') as frame:
        check(frame.size==(800,480),'wrong size')
        pic=frame.convert('RGB').tobytes()
    check(all(pic[i:i+3]==rgb for i,rgb in mask),'rear foreground mismatch')
    print(folder.name,len(mask),result['copy'],result['composition']['first_eight'])


if __name__=='__main__':
    files,raw=stock_data()
    guid,mask=resource(raw)
    for case in ((0,0,0,0),(1,1,1,0),(1,0,1,1),(1,0,0,0),(1,0,1,0,0)):
        print(case,manager(files,guid,*case))
    for arg in sys.argv[1:]:
        verify(Path(arg),mask,guid)
