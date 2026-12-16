"""Re-audit an existing virtual stream run. Does not open a guest or modify its verdict."""
import argparse
from pathlib import Path
import json
from types import SimpleNamespace

from oasis_stream_guest import Source, validate, sha


def verify(folder, reverse):
    info = json.loads((folder/'stream.json').read_bytes())
    uart = (folder/'guest.uart').read_bytes()
    field = (folder/'field-diagnostics.log').read_bytes()
    options = SimpleNamespace(decoder=info['decoder'], gop=info['gop'],
                              count=info['sent'], drop_fence=info['drop_fence'],
                              independent_dsp=info.get('independent_dsp',False),
                              reverse_at=reverse)
    if not 2 <= options.count <= 120 or not 2 <= options.gop <= 300:
        raise ValueError('expected short virtual test')
    options.source = Source(options.count, options.gop)
    if sha(b''.join(options.source.units)) != info['stream_sha256']:
        raise ValueError('unexpected generated input')
    validate(options, info, uart, field)
    if options.drop_fence:
        if not (info['received']==info['irq26']==len(info['transactions'])
                and info['uart_acks']==options.count
                and field.count(b' vid_return_ok_unknown 0 1')==1
                and b' vid_return_ok_unknown 1 0' not in field
                and uart.count(b'i30 DSP buffers quarantined')==1):
            raise ValueError('failed quarantine accounting')
    return dict(original_verdict=info['verified'], acks=info['acks'], retired=info['retired'],
                exact_lcd=sum(r['rgb']==r['reference']['rgb'] for r in info['observations']),
                transition=info.get('interrupted_scanout'), unknown=int(bool(options.drop_fence)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--reverse-at', type=int, default=0)
    args = parser.parse_args()
    print(json.dumps(verify(args.folder,args.reverse_at),indent=2))
