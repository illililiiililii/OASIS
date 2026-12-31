"""Pass .061 synthetic receive observations to the unconnected source memory."""
from hashlib import sha256
import json
from oasis53_arm import Arm,stock,TMP
from test_ce_audio_preemption import AudioPreemption


def run():
    if not __debug__:raise ValueError('strict local comparison only')
    files=stock()
    rows=[]
    for amp in (0,1):
        a=Arm(files,'LibSound.dll')
        a.handlers['lCommRetailMsg']=lambda *_:0
        a.put(0x104078,TMP+256)
        a.put(0x10407c,TMP+272)
        def read(tag,data):
            a.rx('lSoundHandleReceivedProtocol',tag,data)
            return [a.run('lSoundGet'+key) for key in ('VolumeValue','BTVolume','NaviVolume')]
        assert read(0x59,[12,0,amp<<7,10,10]+[0]*7)==[12,0,0]
        assert a.run('ISoundGetAmpType')==amp
        media,bt,nav=(11,6,13) if not amp else (8,12,5)
        rx=[read(tag,[v]) for tag,v in ((0xd6,media),(0x38,bt),(0x38,bt),(0xd1,nav))]
        assert rx==[[media,0,0],[bt,bt,0],[bt,bt,0],[nav,bt,nav]]
        assert set(a.calls)=={'lCommRetailMsg'}
        AudioPreemption().run_arm('ce_a011_volume.c','-DCHECK_SOUND_SEQUENCE',
                 f'-DSOUND_MEDIA={rx[0][0]}',f'-DSOUND_BT={rx[2][1]}',
                 f'-DSOUND_NAV={rx[3][2]}',f'-DSOUND_SHARED={rx[3][0]}')
        rows.append(dict(amp=amp,observed=rx,remembered=[media,bt]))
    return dict(physical=False,synthetic_source=True,synthetic_user=True,synthetic_rx=True,
                transmissions=0,installed=False,volatile_bytes=24,
                lib=sha256(files['LibSound.dll']).hexdigest(),profiles=rows)


if __name__=='__main__':print(json.dumps(run(),indent=2))
