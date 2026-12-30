"""Paired idle IN control. No PC or handset scheduling changes."""
import json
import sys

from check104_external import TAG
from check100_trace import ROOT
from check105_compare import compare


def run(profile,n):
    name={'serial':False,'worker':'Worker','packed':'Packed'}[profile]
    held=compare(n,name,waiting=True)
    standard=compare('1',name)
    def count(prefix,suffix):
        path=ROOT/(TAG+prefix+(name or '')+suffix)/'test.serial.log'
        return path.read_bytes().count(b'ReadDMA failed')
    assert held['signal']['video_au_digest']==standard['signal']['video_au_digest']
    assert held['signal']['channels']==standard['signal']['channels']
    return dict(profile=profile,physical=False,matching_frames=held['matching_frames'],
                empty_read=standard['worker'],pending_read=held['worker'],
                empty_log=count('','1'),pending_log=count('Wait',n),
                requests=held['idle_requests'],pending_at_exit=held['pending_at_exit'],
                signal=held['signal'])


if __name__=='__main__':
    print(json.dumps(run(*sys.argv[1:]),indent=2))
