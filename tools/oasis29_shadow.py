"""OASIS feasibility only. Immutable input bytes, no path/device write API.

An independent, authenticated checkpoint is a prerequisite. All recovery
targets here are private scratch bytes. No inference of MMC persistence.
"""
from hashlib import sha256
from struct import Struct

SECTOR=512
SIZE=524288*SECTOR
KEY=Struct('<I')


def digest(data):
    return sha256(data).digest()


def seal(original, footprint):
    if type(original) is not bytes or len(original)!=SIZE:
        raise ValueError('Expected immutable DiskA')
    out=bytearray()
    for i in sorted(set(footprint)):
        if not 3072<=i<SIZE//SECTOR:
            raise ValueError('Unexpected sector')
        out+=KEY.pack(i)
        out+=original[i*SECTOR:(i+1)*SECTOR]
    if not out:
        raise ValueError('Empty checkpoint')
    return bytes(out)


def simulate(current, backup, *, source_sha, backup_sha, original_sha, stop_after=None):
    if type(current) is not bytes or len(current)!=SIZE or digest(current)!=source_sha:
        raise ValueError('Unexpected fault snapshot')
    step=KEY.size+SECTOR
    if (type(backup) is not bytes or not backup or len(backup)%step or
            digest(backup)!=backup_sha):
        raise ValueError('Missing or changed checkpoint')
    count=len(backup)//step
    if stop_after is not None and not 0<=stop_after<count:
        raise ValueError('Invalid interruption')
    # Validate the entire proposed result even before a simulated cut.
    previous=3071
    h=sha256()
    pos=0
    for offset in range(0,len(backup),step):
        i,=KEY.unpack_from(backup,offset)
        if not previous<i<SIZE//SECTOR:
            raise ValueError('Unexpected checkpoint address')
        h.update(memoryview(current)[pos:i*SECTOR])
        h.update(backup[offset+KEY.size:offset+step])
        pos=(i+1)*SECTOR
        previous=i
    h.update(memoryview(current)[pos:])
    if h.digest()!=original_sha:
        raise ValueError('Recovery plan would not match original')
    scratch=bytearray(current)
    for j,offset in enumerate(range(0,len(backup),step)):
        if j==stop_after:
            return False,bytes(scratch)
        i,=KEY.unpack_from(backup,offset)
        scratch[i*SECTOR:(i+1)*SECTOR]=backup[offset+KEY.size:offset+step]
    if digest(scratch)!=original_sha:
        raise ValueError('Final verification failed')
    return True,bytes(scratch)


def plan(original, current, *, original_sha, source_sha):
    """Use a trusted full snapshot. Do not use write order, allocation or damaged FAT."""
    if (type(original) is not bytes or type(current) is not bytes or
            len(current)!=SIZE or len(original)!=SIZE or digest(original)!=original_sha or digest(current)!=source_sha):
        raise ValueError('Untrusted snapshot')
    if original[:3072*SECTOR]!=current[:3072*SECTOR]:
        raise ValueError('Changed reserved area')
    if original==current:
        return b''
    return seal(original, (i//SECTOR for i in range(3072*SECTOR,SIZE,SECTOR)
                           if current[i:i+SECTOR]!=original[i:i+SECTOR]))
