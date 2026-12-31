"""Test the post-IPC pump against frozen, unchanged 250ms deadline controls."""
from hashlib import sha256
import json
import sys
from unittest.mock import patch
import check_a011_deadline as trial


def after_touch(build):
    def wrap(*args,**kwargs):
        root=trial.ce.ROOT
        file=root/trial.UNIT
        if (root==trial.ROOT or not root.name.startswith('receiver188-') or
                file.resolve(strict=True)!=file or file.stat().st_nlink!=1 or
                file.samefile(trial.ROOT/trial.UNIT)):
            raise ValueError('fresh private receiver required')
        raw=file.read_bytes()
        old=b'    return offer_stock_focus(video) && poll_touch(video);'
        assert raw.count(old)==1
        file.write_bytes(raw.replace(old,b'''    if (!offer_stock_focus(video)) return 0;
#include "experiments/prompt_after_touch.inc"'''))
        return build(*args,**kwargs)
    return wrap


if __name__=='__main__':
    if not __debug__ or sys.argv[1:]:raise ValueError('use saved controls only')
    ref=trial.base.reference('r6-audio-deadline')
    packets=tuple(trial.audio.emu.stress_frames(30,180,motion=True))
    digest=sha256()
    for data,_ in packets:
        digest.update(len(data).to_bytes(4,'little'))
        digest.update(data)
    assert digest.hexdigest()==ref['input_hash']
    with patch.object(trial,'reserve',after_touch):
        after=trial.run(True,packets)
    baseline=ref['before']['cases']
    for a,b in zip(baseline,after['cases'],strict=True):
        for key in ('after','refusals','picture_order','video_ack','blit_count','touch_count',
                    'acknowledgements','resources_released','last_blit_gap_ms'):
            assert a[key]==b[key],key
        if b['original_complete']:
            assert b['sha256']==baseline[0]['sha256'] and b['accepted_bytes']==12288
        if a['original_complete']:assert b['original_complete']
    print(json.dumps(dict(physical=False,installed=False,clock=ref['clock'],output=ref['output'],
                          input_hash=ref['input_hash'],**after),indent=2,allow_nan=False))
