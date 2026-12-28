"""Cold-boot the real .061 restore prefix after manager backup unlink, RAM only.

Stop points are the preceding complete virtual controller operations, not an
omitted write followed by later writes. Do not repair or replace either FAT.
"""
from check89_cut_boot import (Desktop,fm_powerup,ROM,PINS,v,SimpleQueue,Event,ExitStack,
    lab,OUT,MANAGER,BACKUP,factory89,ROOT,entry,records,read_sectors,mount,stock,read_files,
    evidence,deque,sha256,json,sys,os)
from audit_gd13my_oem_app import reachable_clusters
from gates46_resume import Partition
from struct import unpack_from

SOURCE='9b60f71ddba8f0d3a9087217dc627b3ca130d95b429f617a3cd95320f75a0dcc'
OFFSET=3072*512
FAT=4608*512
LIMIT=512002


def stats(image,parts,delta,prior):
    vol=Partition(image,parts[0]['lba'],delta,False)
    # Bound chain traversal before mounting the working copy. Both allocator
    # views must independently describe all live paths without cycles.
    raw=bytearray(524288*512)
    for n in range(524288):
        raw[n*512:n*512+512]=vol.sector(vol.first+n)
    assert unpack_from('<HBHB',raw,11)==(512,1,3072,2)
    assert unpack_from('<I',raw,36)[0]==4608
    mirror=[bytes(raw[o:o+FAT]) for o in (OFFSET,OFFSET+FAT)]
    counts=[]
    for table in mirror:
        # Only a private analysis buffer, never the overlay read by CE.
        raw[OFFSET:OFFSET+FAT]=table
        live=reachable_clusters(raw,LIMIT-2)
        orphan=[i for i in range(2,LIMIT) if not live[i] and unpack_from('<I',table,4*i)[0]&0xfffffff]
        assert set(orphan)<=set(prior)
        counts.append(dict(unowned=len(orphan),live=sum(live)))
    del raw
    with mount(image,parts,delta,0) as fs:
        actual=read_files(fs)
        assert actual==stock() and not any(k in actual for k in (BACKUP,'/install.a'))
    return dict(tables=counts,disagree=mirror[0]!=mirror[1],stock_files=len(actual),
                backup=False,marker=False,hashes=[sha256(t).hexdigest() for t in mirror])


def prefix(stack,offset):
    if not __debug__ or offset not in (3,4):raise ValueError('fixed prefix required')
    src=OUT/'normal-factory89.json'
    assert src.resolve()==src and sha256(src.read_bytes().replace(b'\r\n',b'\n')).hexdigest()==SOURCE
    tail=json.loads(src.read_bytes())['tail']
    assert tail['deleted']==3638 and len(tail['steps'])==21
    js,_=factory89('restore-applied')
    trace=js[-1][0].parent/'oem.mmc'
    stack.enter_context(lab.hold(lab.STOCK,lab.MEDIA,js))
    stack.enter_context(lab.read_share(trace))
    assert trace.resolve()==trace and lab.file_hash(trace)==tail['trace'] and js[-1][1]==tail['journal']
    image=v.AppPartitionOverlay(stack.enter_context(lab.MEDIA.open('rb')),
                                stack.enter_context(lab.STOCK.open('rb')))
    parts,data=read_sectors(image,js[:-1])
    start,last=parts[0]['lba']
    assert last-start+1==524288
    with mount(image,parts,data,0) as fs:
        digest,prior,_=entry(fs,MANAGER)
        assert digest==tail['backup_sha256'] and len(prior)==969
    end=tail['deleted']+offset
    with trace.open('rb') as stream:
        for n,lba,raw in records(stream):
            assert start<=lba<=lba+len(raw)//512-1<=last
            for i in range(0,len(raw),512):
                data[lba+i//512]=raw[i:i+512]
            if n==end:break
    assert n==end and lba-start==tail['steps'][offset-1]['sector']
    before=stats(image,parts,data,prior)
    assert before['disagree']==(offset==4)
    assert [r['unowned'] for r in before['tables']]==([969,969] if offset==3 else [959,969])
    image.seek(0)
    first=lab.DISK_START_LBA
    card=v.ReadOnlyHsMmc(image,first_lba=first,writable_lbas=(first,first+lab.MEDIA.stat().st_size//512))
    card.initial_sectors.update(data)
    card.read_requests=deque(maxlen=65536)
    fat0={start+3072+c//128 for c in prior}
    tracking=dict(backup={start+ROOT+c-2 for c in prior},fat0=fat0,
                  fat1={k+4608 for k in fat0},directory={start+334707},root={start+ROOT})
    return image,parts,card,tracking,prior,before


def run(mode):
    if (not __debug__ or mode not in ('pre3','pre4','cold3','cold4')
        or lab.disk_usage(lab.WORK).free<=10<<30):raise ValueError('isolated PC profile required')
    assert all(lab.file_hash(p)==PINS[p] for p in (ROM,lab.CLOCK))
    os.environ['GD13MY_CLOCK_DLL']=str(lab.CLOCK)
    v.kernel.VIRTUAL_CPU_UNITS_PER_SECOND=4500000
    v.verify_stock(v.NAVIGATION,lab.NAV.read_bytes())
    offset=int(mode[-1])
    with ExitStack() as stack:
        image,parts,card,tracking,prior,before=prefix(stack,offset)
        print(mode,before,flush=True)
        if mode.startswith('pre'):return
        out=lab.WORK/'astra62'/('orphan89'+mode)
        assert out==out.resolve()
        out.mkdir()
        g=Desktop(ROM.read_bytes(),card,v.IgnoreViewerMessages(),SimpleQueue(),Event(),Event(),out/'test',
                  controls=SimpleQueue(),musb=None,auto_calibrate=False,display_mode=3,live_png=True,
                  virtual_bluetooth=True,virtual_camera=True,virtual_radio=True,virtual_dmb=True,
                  dmb_connected=False,assist_navi_start=False,assist_touch_calibration=False)
        g.stock_renderer=v.GuestGL(g,lab.NAV)
        g.wait_for_navigation=True
        fm_powerup(g.micom)
        try:
            stop=g.run_window(1100)['stop']
            u=bytes(g.uart.output).lower()
            events={s.decode():u.count(s) for s in (b'complete register process -- path_av',
                b'path_navi',b'app_agree_navi2cubis',b'onhardkey',b'can create explorer',
                b'ucomh_new.up',b'install.a',b'fault:',b'systemshutdown')}
            result=dict(source=SOURCE,physical=False,usb=False,cmd=3638+offset,before=before,
                   ticks=g.clock_ticks(),stop=stop,step=g.step,ready=g.navigation_ready,
                   events=events,media=evidence(card,tracking,parts[0]['lba']),
                   after=stats(image,parts,card.initial_sectors|card.overlay,prior),
                   screens={s:sha256((out/(s+'.png')).read_bytes()).hexdigest() for s in
                         ('before-position','before-menu','after-menu') if (out/(s+'.png')).exists()})
            dest=out/'observed.json'
            with dest.open('x') as f:json.dump(result,f,indent=2)
            print(stop,g.step,g.navigation_ready,result['media'],flush=True)
            assert stop=='guest_stopped' and g.step==3 and not g.index and not g.viewing
        finally:g.stock_renderer.close()


if __name__=='__main__':run(*sys.argv[1:])
