"""Ephemeral SW-only virtual peer. No phone, mounted volume, or reusable driver."""
import json
import ssl

from check89_identity import bench


def inspect(dll,retire):
    assert len(dll)%512==0 and dll.startswith(b'MZ')
    for name in ('MusicUSB','MusicBT','MusicBT.GuideUSB'):
        assert ('OASIS.96.'+name+'\0').encode('utf-16le') in dll
    assert ('O100 guidance output unavailable.'.encode('utf-16le') in dll)==retire
    assert 'O95 room X.'.encode('utf-16le') in dll
    return dict(bytes=len(dll),clusters=len(dll)//512,extra=(len(dll)-258560)//512)


def grow102(fs,dest,dll,original,*,worker=False):
    from check89_layout import describe
    expected={False:dict(bytes=266240,clusters=520,extra=15),
              'Worker':dict(bytes=266752,clusters=521,extra=16),
              'Commit123':dict(bytes=267264,clusters=522,extra=17),
              'Fair144':dict(bytes=268800,clusters=525,extra=20),
              'Lease141':dict(bytes=268288,clusters=524,extra=19),
              'Scan127':dict(bytes=267776,clusters=523,extra=18),
              'Packed':dict(bytes=267264,clusters=522,extra=17)}[worker]
    assert inspect(dll,True)==expected
    assert len(original)==258560 and dest=='/Application/NAVI/i30usb.dll'
    def chain():
        return list(fs.fs.get_cluster_chain(fs._get_dir_entry(dest).get_cluster()))
    media=describe(fs)[0]
    before=chain()
    assert len(before)==505
    with fs.openbin(dest,'r+') as stream:
        assert stream.write(dll)==len(dll)
    after=chain()
    assert after[:-expected['extra']]==before and len(after)==len(set(after))==expected['clusters']
    assert describe(fs)[0]==media and fs.readbytes(dest)==dll
    if worker in ('Lease141','Fair144'):
        assert set(after).isdisjoint(media)
        return after,media


def run():
    if not __debug__:
        raise ValueError('isolated checks required')
    profiles={}
    for flow in ('pair102','retire102'):
        with bench(flow) as (ctx,_,dll):
            assert ctx.verify_mode==ssl.CERT_REQUIRED
            profiles[flow]=inspect(dll,flow=='retire102')
    return dict(physical=False,virtual_ce=False,compiled=True,profiles=profiles)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
