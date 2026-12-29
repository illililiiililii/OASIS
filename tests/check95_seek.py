"""Relate private .061 media presses to actual RBMedia loads and FAT reads."""
from hashlib import sha256
import json
import sys
from unittest.mock import patch

import check89_renderer
import check95_av
from check89_gcwatch import Observer
from check89_layout import TARGET,describe,mount,DATA,v
from oasis89_hot import SOURCE89
from view_gd13my import WindowedRun


EARLY='01d6e604e73f93543a7286a36a97f2db03e144c0761a2f60da23e9c70f8b2ba7'


def run(number,mode='base'):
    folder=check95_av.ROOT/('av95-'+number)
    if not __debug__ or not number.isdecimal() or folder.exists() or mode not in ('base','media'):
        raise ValueError('new isolated desktop only')
    base=WindowedRun.__init__
    install=check89_renderer.install
    data=trace=guest=None
    reads=[]
    rb={}
    sectors={}
    command=v.ReadOnlyHsMmc.command
    def prepare(image,parts,overlay,app,*,profile):
        nonlocal data
        assert profile==52 and app[TARGET].hex()==SOURCE89
        expected=SOURCE89
        if mode=='media':
            import check89_layout
            from check95_loads import sequence
            order=sequence()
            with patch.object(check89_layout,'av_order',return_value=order) as setup:
                updated,proof,revised=check89_layout.hot(image,parts,overlay,app,mode='media95')
                setup.assert_called_once_with('media95')
            assert proof['source']==SOURCE89 and proof['result']==EARLY
            assert proof['untouched']==124 and revised==app|{TARGET:bytes.fromhex(EARLY)}
            assert updated.keys()>=overlay.keys()
            overlay.update(updated)
            sectors.update(proof=proof,prefix=order)
            app,expected=revised,EARLY
        with mount(image,parts,overlay,0) as fs:
            name,=[p for p in fs.walk.files() if p.casefold()==TARGET]
            data=fs.readbytes(name)
            assert sha256(data).hexdigest()==expected
            chain=describe(fs)[0]
        start=parts[0]['lba'][0]
        sectors.update(start=start,fat=start+3072,end=start+DATA)
        rb.update({start+DATA-2+c:i for i,c in enumerate(chain)})
        return install(image,parts,overlay,app,profile=profile)

    def init(g,*args,**kwargs):
        nonlocal trace,guest,data
        assert trace is None and data is not None
        base(g,*args,**kwargs)
        trace=Observer(g,data)
        data=None
        guest=g

    def issue(card,op,arg,flags):
        result=command(card,op,arg,flags)
        if guest is not None and card is guest.card and op in (17,18):
            n=len(card.payload)//512
            assert len(reads)<180000 and 0<n<10000
            count=sum(x in rb for x in range(arg,arg+n))
            reads.append([guest.clock_ticks(),arg,n,count,rb.get(arg)])
        return result

    class Panel(check95_av.Media):
        def enter(self,g,now):
            assert g is guest
            super().enter(g,now)
            self.row['issue_tick']=self.tick
            print('reads95',self.row['name'],len(reads),len(trace.rows),len(trace.frames),flush=True)

    with patch.object(check89_renderer,'install',prepare),patch.object(WindowedRun,'__init__',init), \
         patch.object(v.ReadOnlyHsMmc,'command',issue),patch.object(check95_av,'Media',Panel):
        check95_av.run(number,'absent')
    with (folder/'track.json').open('x') as out:
        json.dump(dict(layout=sectors,reads=reads,gcf=trace.report()),out,separators=(',',':'))


if __name__=='__main__':
    run(*sys.argv[1:])
