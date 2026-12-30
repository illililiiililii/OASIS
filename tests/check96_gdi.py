"""Run the real RGB565 and BGRA painters with a private memory sink."""
from pathlib import Path
import os
from test_ce_audio_preemption import AudioPreemption


if __name__=='__main__':
    src=Path(os.environ['LOCALAPPDATA'])/'i30-gd13my/aare-build/h264bsd/src'
    if not __debug__ or not (src/'h264bsd_decoder.c').is_file():
        raise ValueError('local H264 decoder required')
    AudioPreemption().run_arm('ce_rgb96.c','-I',str(src),str(src/'h264bsd_decoder.c'))
    print('ARM RGB565 accepted, rejected to BGRA, BGRA reused, revoked, released')
