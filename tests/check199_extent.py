"""New ARM layouts with the same bounded clock and original FAT chain."""
from functools import partial
from check199_trace import observed
from check194_extent import checked_chain,checked_image,checked_receiver

LAYOUT={'Fixed':(250880,206336,7680),'Packet':(251392,206848,7168)}


LAYOUT.update({'Trace'+k:v for k,v in LAYOUT.items()})
LAYOUT['TraceRejoinPacket']=(251904,207360,6656)


def isolated199(profile):
    if not __debug__ or profile not in LAYOUT:
        raise ValueError('private voice profiles required')
    size,code,_=LAYOUT[profile]
    build=partial(observed,packet=profile.endswith('Packet'),trace=profile.startswith('Trace'),
                  rejoin=profile=='TraceRejoinPacket')
    return checked_receiver(build,lambda raw:checked_image(raw,size,code))


def retain199(fs,dest,dll,original,profile):
    size,code,padding=LAYOUT[profile]
    checked_image(dll,size,code)
    data,proof=checked_chain(fs,dest,dll,original,padding)
    return data,dict(**proof,profile=profile)
