"""PC-only resource packing. Preserve every shot, record ID and payload byte, including 674."""
from hashlib import sha256
from struct import unpack_from,pack_into
from retheme_gd13my_gcf import index_layout
from oasis27_delta import resources


def reorder(data,sha):
    if sha256(data).hexdigest()!=sha or len(data)!=78216449:
        raise ValueError('unknown RBMedia')
    idx,n,head,shots=index_layout(data)
    _,records=resources(data)
    if n!=675 or len(records[674][1])!=768081 or records[674][0]!=77448368:
        raise ValueError('different rear resource')
    out=bytearray(data[:head])
    # The .061 reader seeks to 178, then 177, then 674 for this screen.
    for i in [*range(179),674,*range(179,674)]:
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
