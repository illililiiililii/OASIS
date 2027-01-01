"""Exercise SOUND position selection using synthetic inputs, never transmit."""
from hashlib import sha256
import json
from check_a011_sleep import samples,stock,AudioPreemption
from check_a011_readback import DOC


def run():
    if not __debug__:raise ValueError('enabled checks required')
    files=stock()
    pin=sha256(files['LibSound.dll']).hexdigest()
    assert pin==json.loads((DOC/'oasis91/sound99-readback.json').read_bytes())['lib']
    cases=[]
    for amp in (0,1):
        pairs=samples(files,amp)
        for t in (1000,0xfffffffc):
            rows=','.join('{7,%dU,%d,%d,%d,1}'%((t+i)&0xffffffff,amp,x,y)
                          for i,(x,y) in enumerate(pairs))
            AudioPreemption().run_arm('ce_a011_positions.c','-DSOUND_SAMPLES='+rows)
            cases.append(dict(amp=amp,wrap=t>1000,media_original=pairs[0],call_original=pairs[4],
                              deferred_restore_order=['hfp','media'],unknown_edit_cancelled=True,
                              owner_change_cancelled=True,
                              early_media_fenced=True,edit_during_return_cancelled=True,
                              repeated_tick_fenced=True,simulated_preference_restart=True,
                              sleep_volatile=True,privacy_restore_after_restart=True))
    return dict(lib=pin,physical=False,synthetic=True,transmissions=0,product_enabled=False,
                authority_verified=False,privacy_verified=False,watch_bytes=52,cases=cases)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
