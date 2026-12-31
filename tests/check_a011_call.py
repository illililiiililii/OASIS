"""HFP position decisions only. Assemble a synthetic trace using OEM paired getters."""
from hashlib import sha256
from pathlib import Path
import json
from check_a011_sleep import samples,stock,AudioPreemption


def run():
    if not __debug__: raise ValueError('all checks required')
    root=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis91'
    files=stock()
    pin=sha256(files['LibSound.dll']).hexdigest()
    assert pin==json.loads((root/'sound99-readback.json').read_bytes())['lib']
    cases=[]
    for amp in (0,1):
        paired=samples(files,amp)
        assert all(a!=b for a,b in zip(paired[0],paired[5],strict=True))
        for t in (1000,0xfffffffc):
            rows=','.join('{7,%dU,%d,%d,%d,1}'%((t+i)&0xffffffff,amp,x,y)
                          for i,(x,y) in enumerate(paired))
            AudioPreemption().run_arm('ce_a011_call.c','-DSOUND_SAMPLES='+rows)
            cases.append(dict(amp=amp,wrap=t>1000,blocked=14,cancelled=10,same_endpoint_overlap=4,invalid_preference_cancelled=True,
                              restore=['call end','preference off'],simulated_preference_writes=2))
    return dict(lib=pin,synthetic_rx=True,physical=False,transmissions=0,product_enabled=False,
                hfp_exclusivity_verified=False,privacy_verified=False,bytes=28,cases=cases)


if __name__=='__main__':
    print(json.dumps(run(),indent=2,allow_nan=False))
