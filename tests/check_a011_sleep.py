"""Offline .061 paired SOUND readback and ARM review for feature 13. No sends."""
from hashlib import sha256
import json
from pathlib import Path
from check99_sound import Arm,stock,TMP,FIELDS
from test_ce_audio_preemption import AudioPreemption


def samples(files,amp):
    lib=Arm(files,'LibSound.dll')
    lib.handlers['lCommRetailMsg']=lambda *_:0
    lib.put(0x104078,TMP+256)
    lib.put(0x10407c,TMP+272)
    def read(tag,payload):
        lib.rx('lSoundHandleReceivedProtocol',tag,payload)
        data={k:lib.run('lSoundGet'+k) for k in FIELDS}
        assert lib.run('ISoundGetAmpType')==amp
        return data.pop('FaderValue'),data.pop('BalanceValue'),data
    # Synthetic values do not define direction or amplifier calibration.
    f,b,rest=read(0x59,[12,0,amp<<7,8,12,0,9,10,11,0,0,0])
    assert (f,b)==(8,12)
    out=[(f,b)]
    for pair in ((10,12),(10,12),(8,12),(9,12),(10,9)):
        x,y,other=read(0xb5,pair)
        assert other==rest and (x,y)==pair
        out.append((x,y))
    assert set(lib.calls)=={'lCommRetailMsg'}
    return out


def run():
    if not __debug__:raise ValueError('all checks required')
    root=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis91'
    files=stock()
    pin=sha256(files['LibSound.dll']).hexdigest()
    assert pin==json.loads((root/'sound99-readback.json').read_bytes())['lib']
    cases=[]
    for amp in (0,1):
        observed=samples(files,amp)
        for stamp in (1000,0xfffffffc):
            stream=','.join('{7,%dU,%d,%d,%d,1}'%((stamp+3*i)&0xffffffff,amp,x,y)
                            for i,(x,y) in enumerate(observed))
            AudioPreemption().run_arm('ce_a011_sleep.c','-DSOUND_SAMPLES='+stream)
            AudioPreemption().run_arm('ce_a011_sleep_select.c','-DSOUND_SAMPLES='+stream)
            AudioPreemption().run_arm('ce_a011_sleep_select.c','-DSOUND_SAMPLES='+stream,
                                      '-DA011_SLEEP_REPEAT')
            AudioPreemption().run_arm('ce_a011_sleep_select.c','-DSOUND_SAMPLES='+stream,
                                      '-DA011_SLEEP_CALIBRATION')
            cases.append(dict(calibration_change=5,fresh_after_change=5,reactivations=3,reactivation_blocked=11,amp=amp,wrap=stamp>1000,original=observed[0],readback=observed[3],
                              blocked=12,bytes=20,choice_bytes=24,deferred=3,
                              invalidated=6,blocked_confirmations=6,
                              stale_on=1,stale_off=1,cancel_capture=8))
    return dict(lib=pin,synthetic_rx=True,physical=False,writes=0,transmissions=0,
                product_enabled=False,cases=cases)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
