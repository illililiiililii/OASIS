"""R14 PC-only integration. No write to an installer or to a device."""
import json
import sys
from check_a011_pair import (R13,INPUT13,PROFILES,PREFIX,OEM,OFFICIAL,DIR,NEW,AAC,OWNED,TARGET,
                             folder,read,checksum,digest,assemble,hashes,sizes,app_files,selection,
                             sizing13,verify_handoff,a011_receiver,require_sw,DYNAMIC,SYMBOLS)
from check_a011_readback import record,DOC,verify_route,NAV
from check_a011_keep_media import stages
from oasis89_delta import _stream_table,identify
from oasis_a011_receiver import CLIENT,OWNED_ATTACH

R14='A011-R14'
DRIVER=PREFIX+'i30usb.dll'
PIN='aa1bff85eec6058566d00b5bf32afe4a1b04e8bb3e30e1aaf24a40ebdd2941ad'
OWNER='I30.GD13MY.061.AccessoryOwner27'.encode('utf-16le')


def receipt(name,pin):
    raw=(DOC/'oasis91'/('a011-r13-'+name+'.json')).read_bytes().replace(b'\r\n',b'\n')
    if checksum(raw)!=pin:raise ValueError('different ARM evidence')
    data=json.loads(raw)
    if any(data[k] is not False for k in ('physical','installed','release')):
        raise ValueError('trial evidence required')
    return data


def evidence():
    a=receipt('owned-attach','e7c22294cd52c2bfdf53ae5f8096c60d204eb3ef1f088010634120a6fa78f58c')
    b=receipt('owned-session','82f38e81b7d0ef07c47fb953d40d91a45cbe64ad5123bc86374dec4dac299ec1')
    base=sizing13()
    trials=a['versions']
    assert trials['installed']['dll']==INPUT13 and trials['owned']['dll']==PIN
    assert a['source']==OWNED_ATTACH and a['prior_cases']==50
    assert [trials[k]['duplicate_writes'] for k in ('installed','drain','owned')]==[8,12,0]
    assert b['sources']==base['sources']|{CLIENT:OWNED_ATTACH}
    session=b['session']
    assert session['shared_owner_rejected']==[0,4,8,11] and session['handles_after']==0
    assert session['prior']['listener_sequences']==64
    paths=session['prior']['paths']
    assert len(paths)==4 and all(p['video']==p['video_ack']==12 and p['released'] and p['granted'] for p in paths)
    return b['sources'],base['modules']|{'i30usb.dll':PIN}


def receiver():
    sources,expected=evidence()
    modules,report=a011_receiver(handoff=True,r7=True,r8=True,r9=True,swipe=True,retry=True,
                                 display_retry=True,retry_read=True,wave_open=True,version_return=True,
                                 version_event=True,switch_event=True,drain_event=True,owned=True)
    assert report['composition']==sources and report['identity']=='A010 public binding'
    assert not any(report[k] for k in ('release','physical','installed'))
    assert len(report['usb_cases'])==26 and report['controls']==10
    assert {k:checksum(v) for k,v in modules.items()}==expected
    verify_handoff(modules['i30nav.dll'],R13)
    driver=modules['i30usb.dll']
    assert len(driver)==254976 and driver.count(OWNER)==1
    assert all(x.encode('utf-16le') not in driver for x in ('VID1:', 'VID23.PC','Swap58.PC','i30sf48.dll'))
    require_sw(driver,{p.name:p.read_bytes() for p in DYNAMIC if p.name in SYMBOLS})
    shared={PREFIX+k:v for k,v in modules.items()}
    shared[AAC]=(DIR/'i30lc50.dll').read_bytes()
    assert checksum(shared[AAC])==NEW
    return shared,report


def check_driver(profile,pair):
    actual={k.casefold():v for k,v in app_files(*pair)}
    dll=actual[DRIVER]
    if checksum(dll)!=PIN or dll.count(OWNER)!=1:raise ValueError('wrong USB callback owner')
    verify_route(profile,dll,actual[NAV])


def probe(profile,original,shared):
    prior=record(profile,R13)
    path=folder(profile,R13)/'installed.json'
    assert path.resolve(strict=True)==path and digest(path)==prior['pins'][1]
    before=json.loads(path.read_bytes())
    pair,after,row=assemble(profile,original,shared,R13)
    check_driver(profile,pair)
    assert before[DRIVER]==INPUT13 and after==before|{DRIVER:PIN}
    assert row['stages']==prior['stages'] and row['owned_clusters']==prior['owned_clusters']==5724
    assert list(row['rollback_pins'])==prior['rollback_pins'] and row['rollback']==prior['rollback']
    current=dict(archive=identify(pair),archive_bytes=list(map(len,pair)),stages=row['stages'],
                 files_changed_from_r13=[DRIVER],restore=row['rollback'],restored=row['restored_inventory'])
    if profile=='enhanced':
        _,roots,_,archives,changed=selection(True)
        down=read(roots[1]/'USB/GD13MY',archives[1])
        stock=hashes(original)
        keep=changed-{TARGET}
        up=_stream_table(pair,keep|OWNED,{})
        back=_stream_table(down,keep,{})
        check_driver(profile,up)
        assert TARGET not in hashes(up) and TARGET not in hashes(back)
        installed=stock|hashes(up)
        assert installed==after|{TARGET:stock[TARGET]}
        assert {k:v for k,v in (installed|hashes(back)).items() if k not in OWNED}==stock
        projected=stages(sizes(original),sizes(up),sizes(back))
        assert min(projected[k]['margin'] for k in ('install','before_release','conditional_restore'))>0
        current['stock_media_control']=dict(install=identify(up),rollback=identify(back),
            omitted=TARGET,untouched_stock_files=len(stock)-len(keep),stages=projected,
            writes=[len(hashes(up)),len(hashes(back))],design_equivalent=False,accepted=False)
    return current


def main():
    if not __debug__ or sys.argv[1:]:raise ValueError('offline preflight only')
    shared,checks=receiver()
    original=read(OEM/'GD13MY',OFFICIAL)
    rows={p:probe(p,original,shared) for p in PROFILES}
    return dict(version=R14,physical=False,installed=False,release=False,staged=False,
                profiles=rows,source=checks['composition'],modules={k:checksum(v) for k,v in shared.items()},
                controls=checks['controls'],usb_cases=len(checks['usb_cases']))


if __name__=='__main__':print(json.dumps(main(),indent=2,allow_nan=False))
