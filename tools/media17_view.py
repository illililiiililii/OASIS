"""OASIS virtual media mute model. No physical transport."""
from pathlib import Path
import sys,runpy
import gd13my_mmio


def attach(model,emit):
    original=model.audio_request
    def request(self,command,args):
        if command==0xa2 and bytes(args)==b'\xff':
            self.set_media_muted(not self.media_muted)
            emit(self.media_muted)
            return
        return original(self,command,args)
    model.audio_request=request


if __name__=='__main__':
    if '--usb-port' in sys.argv or '--app-volume' not in sys.argv:
        raise ValueError('private image only')
    path=Path(sys.argv[sys.argv.index('--app-volume')+1]).resolve()
    if path!=Path(__file__).resolve().parents[2]/'Workspace/oasis17/media-lab.img':
        raise ValueError('unexpected volume')
    out=Path(sys.argv[sys.argv.index('--output-dir')+1])/'mute17.txt'
    def emit(muted):
        with out.open('a',encoding='ascii') as log:
            print('virtual mute',int(muted),file=log)
    attach(gd13my_mmio.MicomCdp,emit)
    sys.argv.pop(0)
    runpy.run_path(sys.argv[0],run_name='__main__')
