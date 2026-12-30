"""Second virtual A010 cycle from the exact first enhanced normal-menu return.
One phase per invocation. Never overwrite or create a device or installation kit.
"""
import json
from hashlib import sha256
from pathlib import Path
import sys

from check87_cycle import SEED, observe, PREF, setup, lab
from check87_audit import check_step
from check88_cycle import review, directory, app_files, load, guard, PARTNERS, HOME
from check89_layout import runs, describe, mount, read_files, read_sectors, v
from check89_cycle import source
from check96_acquisition import DOC
from gates46_return import ROOT as EXISTING
from gates46_resume import stock

RUN=HOME/'enhanced98repeat1'
ORDER=tuple(f'{side}-{step}' for side in ('install','restore') for step in ('prepared','applied','cold'))
PRIOR='f12d190d0ceb70cb85741ee7c822f7fdf29445f1ed4bccb956feee3b40dc56bc'


def media(journals,expected):
    with (lab.hold(lab.STOCK,lab.MEDIA,journals) as free,
          lab.MEDIA.open('rb') as usb,lab.STOCK.open('rb') as disk):
        image=v.AppPartitionOverlay(usb,disk)
        parts,delta=read_sectors(image,journals)
        with mount(image,parts,delta,0) as fs:
            assert read_files(fs)==expected
            layout=runs(describe(fs)[0])
    return dict(free=free,runs=[list(x) for x in layout],extents=len(layout))


def begin():
    if not __debug__ or RUN.resolve()!=RUN or lab.disk_usage(HOME).free<=14<<30:
        raise ValueError('require local checked private workspace')
    proof=DOC.parent/'oasis89/normal-enhanced.json'
    raw=proof.read_bytes()
    assert sha256(raw.replace(b'\r\n',b'\n')).hexdigest()==PRIOR or sha256(raw).hexdigest()==PRIOR
    first=json.loads(raw)
    assert first['kind']=='enhanced' and first['prefs']==PREF
    assert EXISTING.is_dir() and EXISTING.resolve()==EXISTING
    setup()
    assert lab.file_hash(lab.REPLAY)=='02df2976336c6019bb46613fa91637b9f1224192607d85f1124c4df1e4c8a38c'
    journals,receipt=source('enhanced')
    assert 'synthetic_marker' not in receipt and len(journals)==7 and journals[0]==SEED
    assert [h for _,h in journals]==first['pins']
    original=stock()
    assert len(original)==119 and review(PARTNERS['enhanced'])==original
    installed=review('enhanced')
    assert len(installed)==125
    prior,_=observe([SEED],original)
    returned=check_step(journals[-1][0].parent,journals,original,prior,'cold')
    assert all(first['restore-cold'][k]==val for k,val in returned.items())
    layout=media(journals,original)
    assert layout['extents']==27
    peak=guard(dict(app_files(*load(lab.OEM/'GD13MY'))),'enhanced')
    return journals,original,installed,prior,dict(physical=False,original=layout,
        install_peak_estimate=peak,first_return=first['pins'][-1],preference=PREF)


def validate(action,journals,original,installed,prior):
    i=ORDER.index(action)
    tag=action.split('-')[1]
    expected=installed if i in (1,2,3) else original
    assert len(journals)==8+i
    got=check_step(RUN/action,journals,expected,prior,tag)
    assert got['settings_count']==18 and got['changed_from_user_snapshot']==['/drfish/ergpsres.log']
    if tag!='prepared':
        got['media']=media(journals,expected)
    return got


def run(action):
    if action not in ('preflight',*ORDER) or not __debug__:
        raise ValueError('fixed PC menu phases only')
    if action!='preflight':
        if (RUN/action).exists() or (RUN/(action+'.json')).exists():
            raise ValueError('phase already started, preserve all evidence')
        if RUN.exists()!=(action!=ORDER[0]):
            raise ValueError('require exact preceding phase')
    js,original,installed,prior,report=begin()
    if action=='preflight':
        return report
    # Read back every predecessor. Pin its journal, inputs and observed results.
    for previous in ORDER[:ORDER.index(action)]:
        folder=RUN/previous
        receipt=RUN/(previous+'.json')
        journal=folder/'writes.bin'
        assert all(p.resolve(strict=True)==p for p in (folder,receipt,journal))
        js.append((journal,lab.file_hash(journal)))
        report[previous]=validate(previous,js,original,installed,prior)
        assert json.loads(receipt.read_bytes())==report
    if action==ORDER[0]:
        RUN.mkdir()
    lab.RUN=RUN
    side,step=action.split('-')
    restore=side=='restore'
    root=directory(PARTNERS['enhanced'] if restore else 'enhanced')
    assert RUN.resolve()==RUN and lab.disk_usage(HOME).free>14<<30
    lab.phase(action,js,None if step=='cold' else step,root,restore=restore)
    report[action]=validate(action,js,original,installed,prior)
    with (RUN/(action+'.json')).open('x',encoding='utf8',newline='\n') as f:
        json.dump(report,f,indent=2)
        f.write('\n')
    return report


if __name__=='__main__':
    phase,=sys.argv[1:]
    print(json.dumps(run(phase),indent=2))
