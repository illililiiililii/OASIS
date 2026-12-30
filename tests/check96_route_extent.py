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

def grow(fs,dest,dll,original):
    from check89_layout import describe
    check(dll)
    assert len(original)==258560 and len(dll)==259072
    def chain():
        return list(fs.fs.get_cluster_chain(fs._get_dir_entry(dest).get_cluster()))
    resources=describe(fs)[0]
    before=chain()
    assert len(before)==505
    with fs.openbin(dest,'r+') as stream:
        assert stream.write(dll)==len(dll)
    after=chain()
    assert after[:-1]==before and len(set(after))==506
    assert describe(fs)[0]==resources and fs.readbytes(dest)==dll
