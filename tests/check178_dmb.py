"""RF-off PC63 AA to FM, DMB and back. Keep the old reference and test a new opaque GCF."""
from hashlib import sha256
import json
import sys

from check137_dmb import Tuner,TAG,ROOT,controls,FRESH,main,inspect,frame,corner_pixels
from check89_layout import read_sectors,mount,v,describe,Partition,DATA,TARGET,read_files
from check89_live import config,PREF
from oasis92_notice import PINS,SOURCE89,MEDIA95,opaque,layout,KEYS

# Computed before boot from the reviewed FM/DMB scan and the new 48 RGB565 edge pixels.
BODY='051f36020f51563a7730af89ab33600d76fee0d61c74c999e0fc65a0ffe51191'


class Notice(Tuner):
    dmb_frames=(BODY,)


def apply(image,parts,sectors,pin):
    if not __debug__ or not isinstance(image,v.AppPartitionOverlay) or pin not in PINS:
        raise ValueError('volatile enhanced APP required')
    with mount(image,parts,sectors,0) as fs:
        prior=read_files(fs)
        assert prior[TARGET].hex()==pin
        before=describe(fs)
        name,=[p for p in fs.walk.files() if p.casefold()==TARGET]
        raw=fs.readbytes(name)
    result=opaque(raw)
    a,b=layout(raw)
    assert raw[:a]==result[:a] and raw[b:]==result[b:]
    changes={i for i in range(a,b,2) if raw[i:i+2]!=result[i:i+2]}
    assert changes=={a+2*((231-y)*674+x-64) for x,y in corner_pixels()}
    blocks={i//512 for i in changes}
    assert len(blocks)==12
    view=Partition(image,parts[0]['lba'],sectors)
    updated=sectors.copy()
    for i in blocks:
        k=parts[0]['lba'][0]+DATA+before[0][i]-2
        assert view.sector(k)==raw[i*512:i*512+512]
        updated[k]=result[i*512:i*512+512]
    with mount(image,parts,updated,0) as fs:
        assert describe(fs)==before and read_files(fs)==prior|{TARGET:bytes.fromhex(PINS[pin])}
    return updated,prior|{TARGET:bytes.fromhex(PINS[pin])}


def install(image,sectors):
    parts,_=read_sectors(image,[])
    updated,_=apply(image,parts,sectors,SOURCE89)
    assert sha256(config(image,parts,updated)).hexdigest()==PREF
    sectors.update(updated)
    image.seek(0)
    return dict(physical=False,sha256=PINS[SOURCE89],pixels=48,sectors=12)


def check(n):
    from PIL import ImageChops
    from gd13my_display import RGB565
    report=inspect(n)
    folder=ROOT/(TAG+n)
    session=json.loads((folder/'closed89.json').read_bytes())
    from check_a011_controls import TUNERS
    if n in TUNERS:
        from check_a011_controls import receipts,summary
        assert session['renderer']==summary(receipts(TUNERS[n]))
        if TUNERS[n]=='A011-R15':
            from check_oasis93_side import MEDIA
            from oasis92_inventory import side93
            assert session['renderer']['media']==side93()[TARGET]['sha256']
            assert session['renderer']['av_side']==MEDIA
        else:
            assert session['renderer']['media']==PINS[MEDIA95]
    else:
        assert session['renderer']['notice178']==dict(physical=False,sha256=PINS[SOURCE89],pixels=48,sectors=12)
    assert not report['body_pass'] and report['records'][2]['body']==BODY
    ref=report['layers']
    assert not ref['video_planes'] and not set(ref['graphics']).intersection(KEYS+(ref['key'],))
    assert [list(RGB565[k]) for k in ref['graphics']]==ref['pixels']
    im=frame(folder,'dmb')
    previous=frame(ROOT/(TAG+'2'),'dmb')
    diff=ImageChops.difference(im,previous).crop((0,80,800,480))
    assert {i for i,p in enumerate(diff.get_flattened_data()) if p!=(0,0,0)}=={
             (y-80)*800+x for x,y in corner_pixels()}
    return dict(reference='137-2',trial=n,legacy_body_match=False,opaque_body=BODY,
                changed_pixels=48,underlay_visible=0,events=report['events'],
                records=report['records'],same_session=report['same_session'],video_ack=report['video_ack'],
                guide=report['guide'],rf_signal=False,phone=False)


if __name__=='__main__':
    from check178_dmb import Notice as Guest
    n,=sys.argv[1:]
    folder=ROOT/(TAG+n)
    if not __debug__ or not n.startswith('178') or not n.isascii() or not n.isdecimal() or folder.exists():
        raise ValueError('new RF-off volatile test only')
    controls()
    assert sha256(FRESH[0].read_bytes()).hexdigest()==FRESH[1]
    main(TAG+n,'retire','stages',guest=Guest,home=True,renderer=63)
    result=check(n)
    with (folder/'notice178.json').open('x') as f:
        json.dump(result,f,indent=2)
    print('verified178',n,flush=True)
