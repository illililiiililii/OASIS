"""Enhanced PC overlay. Core AA never imports optional artwork by default."""
from hashlib import sha256
from oasis32_view import Partition, PyFatBytesIOFS
from oasis47_phone import home_images
import oasis58_av


def install_preview(image, bounds, sectors, home='home59', *, paired83=False, paired84=False,
                    media85=False, join85=False, post86=False, expose87=False, menupaint87=False):
    if menupaint87 and not expose87:
        raise ValueError('menupaint87 requires expose87')
    if expose87 and not post86:
        raise ValueError('expose87 requires post86')
    if post86 and not join85:
        raise ValueError('post86 requires join85')
    if join85 and not media85:
        raise ValueError('join85 requires media85')
    if media85 and not paired84:
        raise ValueError('media85 requires paired84')
    if home not in ('home59','home60','home61','home62','home63'):
        raise ValueError('unknown enhanced UI')
    if paired84 and (paired83 or home!='home63'):
        raise ValueError('paired84 needs its own enhanced PC navigation')
    if paired83 and home!='home63':
        raise ValueError('paired83 needs enhanced PC navigation')
    version=(44 if menupaint87 else 42 if expose87 else 39 if post86 else 38 if join85 else 35 if media85 else
             31 if paired84 else 30 if paired83 else False)
    app,pins=home_images('claim56','--'+home,True,True,map65=version)
    volume=Partition(image,bounds,sectors,True)
    with PyFatBytesIOFS(volume) as fs:
        for name in app:
            if sha256(fs.readbytes(name)).hexdigest()!=pins[name][0]:
                raise ValueError('unexpected .061 application')
        if home=='home63': import oasis63_ui as artwork
        elif home=='home62': import oasis62_av as artwork
        else: artwork=oasis58_av
        layout=artwork.overlay(fs,volume)
        for name,data in app.items():
            fs.remove(name)
            fs.writebytes(name,data)
    return layout,app,home


def verify_preview(fs, preview):
    layout,app,home=preview
    if home=='home63': import oasis63_ui as artwork
    elif home=='home62': import oasis62_av as artwork
    else: artwork=oasis58_av
    artwork.verify(fs,layout)
    for name,data in app.items():
        if fs.readbytes(name)!=data:
            raise ValueError('enhanced application readback mismatch')
    print(home,'readback',len(app),sum(map(len,app.values())),flush=True)


def body(frame, digest):
    # The upper 80 lines include the variable clock and the volume indicator.
    return bool(frame and len(frame)>=1152000 and sha256(bytes(frame[-960000:])).hexdigest()==digest)


def fm(frame):
    return body(frame,'92807f3cee3ee981a513d1ecde4433f19fe94b2c17d00850346954125b10a2f5')


def dmb(frame):
    # Both references were captured independently in the offline .061 UI:
    # first paint (directA before06), then repaint after rear (before08).
    # Compare every RGB byte below the clock, including the 48 corner pixels.
    if not frame or len(frame)<1152000:
        return False
    return sha256(bytes(frame[-960000:])).hexdigest() in (
        'fb3efb5490029b9fb69e36035927ee280339d782f536a5f694031d468b3f31ed',
        'ef44fb6c30bd681db21b92b8f46b5dbee5bda6c8d5755092d6539d8da51312c7')
