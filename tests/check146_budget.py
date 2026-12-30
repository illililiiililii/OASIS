"""DiskA what-if with checked .061 evidence, no installer or physical writes."""
import json
from hashlib import sha256

from check130_atlas import candidate,occupied,margin,SIZE,PIN,DOC
from check89_renderer import FRESH
from oasis29_interlock import LIMIT,FLOOR,END

STAGES=('install-prepared','install-applied','restore-prepared','restore-applied')


def clusters(size):
    if not __debug__ or type(size)!=int or size<=0:
        raise ValueError('positive whole bytes required')
    return (size+511)//512


def charge(base,driver,ui,temporary=()):
    # Leave every recorded old peak intact. A second file always rounds up
    # independently. No savings for truncation, removal or moved extents.
    extra=clusters(driver)-505+clusters(ui)-clusters(6205440)
    if driver<258560 or ui<6205440 or len(base)!=4:
        raise ValueError('no deletion credit')
    return [n-extra-sum(map(clusters,temporary)) for n in base]


def run():
    if not __debug__:raise ValueError('checked profile only')
    Fused,data,_,header=candidate()
    atlas=json.loads((DOC/'rear130-atlas.json').read_bytes())
    assert sha256(data).hexdigest()==PIN==atlas['matched']['pack'] and len(data)==SIZE
    text=sum(occupied(Fused.probe).values())
    assert text==atlas['text_bytes'][1] and sha256(header.encode()).hexdigest()==atlas['source']
    base=margin(SIZE,text,0)
    assert base==atlas['headroom']
    journal=json.loads((DOC.parent/'oasis89/normal-enhanced.json').read_bytes())
    peaks=[journal[s]['budget']['0']['peak'] for s in STAGES]
    assert all(p%512==0 for p in peaks)
    assert [LIMIT-2-FLOOR-clusters(p)-clusters(SIZE)-clusters(text) for p in peaks]==base
    path,pin,extra=FRESH
    ui=path.read_bytes()
    assert sha256(ui).hexdigest()==pin and len(ui)==6205440+512*extra
    layout=json.loads((DOC/'wave141-layout.json').read_bytes())
    results={}
    for name in ('timing141-gap','timing143-ten','timing144-fair'):
        proof=json.loads((DOC/(name+'.json')).read_bytes())['layout']
        assert proof['media']==layout['media'] and proof['media_clusters']==152767
        assert proof['preserved']==505 and proof['usb'][0]==layout['usb'][0]
        dll=proof['dll_bytes']
        assert dll==512*sum(n for _,n in proof['usb'])
        assert dll==(268800 if name=='timing144-fair' else 268288)
        def model(*tmp):
            return charge(base,dll,len(ui),tmp)
        free=min(model())*512
        assert free>0 and min(model(free))==0 and min(model(free+1))==-1
        assert min(model(free-1,1))==-1
        results[name]=dict(driver_bytes=dll,growth_clusters=extra+clusters(dll)-505,
            incremental=model(),with_second_driver=model(dll),with_second_atlas=model(SIZE),
            with_second_ui=model(len(ui)),max_single_extra_file_bytes=free)
    for val in (0,-1,False,1.5,None,'512'):
        try:clusters(val)
        except ValueError:pass
        else:raise AssertionError(val)
    return dict(physical=False,installed=False,admission=False,stage_order=STAGES,
                fat_data_clusters=END-2,conservative_limit=LIMIT-2,floor=FLOOR,
                peak_bytes=peaks,atlas_bytes=SIZE,probe_bytes=text,padded_ui_bytes=len(ui),
                original_headroom_clusters=base,scenarios_clusters=results)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
