"""Measure the private test driver's PE extent before allocating a volatile guest."""
from check89_identity import bench

def check(dll):
    assert len(dll)%512==0
    print('route96 guest driver bytes',len(dll),flush=True)
    # This synthetic guest is USB-only. OASIS_EXTERNAL91 is not compiled here.
    for tag in ('MusicUSB','MusicBT','MusicBT.GuideUSB'):
        present=('OASIS.96.'+tag+'\0').encode('utf-16le') in dll
        assert present==(tag!='MusicBT.GuideUSB'),tag


if __name__=='__main__':
    with bench('route96') as (_,__,dll):
        check(dll)

def grow(fs,dest,dll,original,*,profile=53,route170=False):
    from check89_layout import describe
    check(dll)
    # The original closed PC53 run remains tied to its one extra sector.
    # PC54+ and the new PC49 FM control share the current USB driver.
    assert profile in (49,53,54,55,56,57,60,62,63,64) and len(original)==258560
    if route170:
        from check170_extent import verify
        assert profile in (63,64) and len(dll)==260608
        verify(dll)
        extra=4
    else:
        extra=3 if profile in (49,54,55,56,57,60,62,63) else 1
        assert len(dll)==(260096 if profile in (49,54,55,56,57,60,62,63) else 259072)
    def chain():
        return list(fs.fs.get_cluster_chain(fs._get_dir_entry(dest).get_cluster()))
    resources=describe(fs)[0]
    before=chain()
    assert len(before)==505
    with fs.openbin(dest,'r+') as stream:
        assert stream.write(dll)==len(dll)
    after=chain()
    assert after[:-extra]==before and len(after)==len(set(after))==505+extra
    assert describe(fs)[0]==resources and fs.readbytes(dest)==dll
