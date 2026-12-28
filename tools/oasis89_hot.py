"""PC-only resource packing. Preserve every shot, record ID and payload byte, including 674."""
from hashlib import sha256
from struct import unpack_from,pack_into
from retheme_gd13my_gcf import index_layout
from oasis27_delta import resources


SOURCE89='360c3cbc5609e8b636ca50d1f01c2cf4cf6b25b303877ba3c60988ab71859818'
REORDERED89='1537d78a3d333733ef58f2355644b43472d76108b37e9ddd0ad4e2a67cf7c4ab'


PAIR89=('4c3e68cfe4d2b64fea91bc28b0449c76e51aadcd5a21507084a4962bfae1d507',
        'be26b0a7a96cab11adb2d14cdc8a7cff43fb7d086ef2cced3048ee0cbe5e0085')


def reorder(data,sha,*,prefix=()):
    if sha256(data).hexdigest()!=sha or len(data)!=78216449:
        raise ValueError('unknown RBMedia')
    idx,n,head,shots=index_layout(data)
    _,records=resources(data)
    if n!=675 or len(records[674][1])!=768081 or records[674][0]!=77448368:
        raise ValueError('different rear resource')
    out=bytearray(data[:head])
    # The .061 reader seeks to 178, then 177, then 674 for this screen.
    if prefix:
        if (sha!=SOURCE89 or tuple(prefix[:3])!=(178,177,674) or len(set(prefix))!=len(prefix)
                or not set(prefix)<=set(range(n))):
            raise ValueError('invalid .061 camera-first index order')
        prefix_set=set(prefix)
        order=[*prefix,*(j for j in range(n) if j not in prefix_set)]
    else:
        order=[*range(179),674,*range(179,674)]
    for i in order:
        off,item=records[i]
        if item[:3]!=b'RC\x01' or len(item)!=7+unpack_from('<I',item,3)[0]:
            raise ValueError('record size mismatch',i,off)
        pack_into('<I',out,idx+20*i+16,len(out)-head)
        out.extend(item)
    if len(out)!=len(data) or index_layout(out)!=(idx,n,head,shots):
        raise ValueError('GCF header, shot or length change')
    for i,(_,item) in enumerate(records):
        entry=idx+20*i
        offset=head+unpack_from('<I',out,entry+16)[0]
        if out[entry:entry+16]!=data[entry:entry+16] or out[offset:offset+len(item)]!=item:
            raise ValueError('changed resource',i)
    return bytes(out)


if __name__=='__main__':
    from oasis88_package import create
    create('enhanced',rear89=True)
