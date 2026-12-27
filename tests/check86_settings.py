"""Audit actual settings evidence without exporting the settings or any storage image."""
import re
from PIL import Image, ImageChops
from check86_preferences import (ROOT, CONFIG, MENUS, SEEDS, STEPS, sources, lab, v, sha256, json,
                                 read_sectors, mount, read_files, config, ExitStack)
from oasis76_lifetime import require

HERE=lab.WORK/'astra86'
TRIALS={'A009':'pref86b','return118':'pref86r','return119':'pref86s'}


def pixels(tag,name):
    with Image.open(ROOT/tag/(name+'.png')) as im:
        require(im.size==(800,480) and im.mode=='RGB','unexpected LCD format')
        return im.copy()


def prove(stock,changed,reverted):
    require(len(stock)==len(changed)==8118 and reverted==stock,'setting not restored')
    diff=[i for i,(x,y) in enumerate(zip(stock,changed,strict=True)) if x!=y]
    require(diff==[1631,8117],'unexpected settings difference')
    require([stock[i] for i in diff]==[10,116] and [changed[i] for i in diff]==[18,124],
            'not the observed Type 1 / Type 2 transition')
    return dict(offsets=diff,bytes=len(stock),type1=sha256(stock).hexdigest(),type2=sha256(changed).hexdigest())

def inspect():
    require(__debug__,'assertions required')
    out={}
    with ExitStack() as stack:
        stack.enter_context(lab.hold(lab.STOCK,lab.MEDIA,()))
        image=v.AppPartitionOverlay(stack.enter_context(lab.MEDIA.open('rb')),stack.enter_context(lab.STOCK.open('rb')))
        parts,_=read_sectors(image,[])
        lo,hi=parts[2]['lba']
        records=[]
        for t,pin in SEEDS.items():
            path=ROOT/t/'cow.bin'
            stack.enter_context(lab.read_share(path))
            _,saved=read_sectors(image,[(path,pin)])
            require(len(saved)==3067 and all(lo<=k<=hi for k in saved),'expected DiskA3 only')
            records.append(config(image,parts,saved))
        out['preference']=prove(*records)
        stages={}
        base={}
        for key,js in sources().items():
            sectors=base.copy()
            stages[key]={}
            for stage,(f,pin) in zip(STEPS,js,strict=True):
                stack.enter_context(lab.read_share(f))
                _,data=read_sectors(image,[(f,pin)])
                layer={k:b for k,b in data.items() if lo<=k<=hi}
                sectors.update(layer)
                require(config(image,parts,sectors)==records[0],'different setting in historical record')
                with mount(image,parts,sectors,2) as fs:
                    setting=read_files(fs)
                require(CONFIG in setting and (stage!='applied' or not layer),'unexpected apply-time write')
                stages[key][stage]=dict(files=len(setting),diskA3_sectors=len(layer),type1=True)
            if key=='A009':
                base=sectors
        out['historical']=stages
    return out

def results():
    obj=inspect()
    one=pixels('stock86after','settings1')
    two=pixels('stock86after','settings2')
    require(one.tobytes()==pixels('stock86layer','restored1').tobytes() and
            two.tobytes()==pixels('stock86layer','restored2').tobytes(),'mismatched stock setting')
    require(ImageChops.difference(one,two).crop((150,198,318,248)).getbbox(),'no visible selection change')
    obj['stock_diff']=ImageChops.difference(one,two).getbbox()
    obj['read_only_trials']={}
    for mode,tag in TRIALS.items():
        measure=json.loads((ROOT/tag/'measure.json').read_bytes())
        lcd=measure['screenshots']
        require(set(lcd)=={'menu','preference','consent','returned','map'},'missing frame')
        require(measure['app']==mode and measure['installer'] is False and measure['physical'] is False and
                measure['original']==obj['preference']['type2'] and measure['unchanged'] is True and
                measure['steps']==4,'not a read-only compatibility trial')
        require(all(lab.file_hash(ROOT/tag/(k+'.png'))==h for k,h in lcd.items()),'frame hash changed')
        require(MENUS['A009' if mode=='A009' else 'stock'][1]==lcd['menu'],'wrong menu')
        prior=pixels(tag,'map')
        actual=pixels(tag,'preference')
        returned=pixels(tag,'returned')
        diff=ImageChops.difference(prior,returned).getbbox()
        if diff:
            left,top,right,bottom=(192,16,280,54) if mode=='A009' else (4,64,97,105)
            require(left<=diff[0] and top<=diff[1] and diff[2]<=right and diff[3]<=bottom,
                    'map did not return outside clock')
        region=(506,248,788,404)
        # Compare full RGB triplets at every point changed by stock Type 1 -> Type 2.
        buf=[im.crop(region).tobytes() for im in (one,two,actual)]
        route=[i for i in range(0,len(buf[0]),3) if buf[0][i:i+3]!=buf[1][i:i+3]]
        require(len(route)==2447 and all(buf[1][i:i+3]==buf[2][i:i+3] for i in route),
                'different route preview')
        if mode=='A009':
            active=(57,113,156)
            require([actual.getpixel((x,245))==active for x in (191,275,354,440)]==[False,True,False,False],
                    'A009 selection')
        else:
            require(actual.tobytes()==two.tobytes(),'not the entire stock settings screen')
        log=(HERE/(tag+'.log')).read_bytes()
        ops=re.findall(rb'^operator (\d+) (.+)$',log,re.M)
        ready=re.findall(rb'^stage (\d+) \(True,',log,re.M)
        require(len(ops)==5 and len(ready)==1 and int(ready[0])<int(ops[1][0]),'activation boundary')
        measure.update(ready_tick=int(ready[0]),map_difference=diff,route_pixels=len(route),
                       input_ticks=[int(x) for x,y in ops])
        obj['read_only_trials'][mode]=measure
    obj['install_with_custom_setting']=False
    return obj


if __name__=='__main__':
    print(json.dumps(results(),indent=2))
