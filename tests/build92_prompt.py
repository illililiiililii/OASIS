"""Compile the optional operator overlay in a fresh PC workspace. No device I/O."""
from hashlib import sha256
from shutil import disk_usage

import build_sw88


def main(*,carry=False,pressure=False,retry=False):
    work=build_sw88.b.WORK
    if not __debug__ or disk_usage(work).free<11<<30:
        raise ValueError('PC checks required')
    build_sw88.main(_bt90=True,_external91=True,_why92=True,_packed92=True,_prompt92=True,_carry93=carry,_pressure94=pressure,_retry94=retry)
    file=work/'astra90'/('retry94' if retry else 'pressure94' if pressure else 'carry93' if carry else 'prompt92')/'stream23/isolated-field-diagnostic-batch/i30usb.dll'
    assert file.resolve()==file
    data=file.read_bytes()
    for marker in ('O92 guide 0.', 'O92 end 0.', 'O91 external music, PCM guidance.', 'O61 release'):
        assert marker.encode('utf-16le') in data
    print('PC retry' if retry else 'PC pressure' if pressure else 'PC carry' if carry else 'PC prompt',len(data),sha256(data).hexdigest())


if __name__=='__main__':
    import sys
    if sys.argv[1:] not in ([],['carry'],['pressure'],['retry']):
        raise ValueError('use no arguments, carry, pressure or retry')
    main(carry=bool(sys.argv[1:]),pressure=sys.argv[1:] in (['pressure'],['retry']),retry=sys.argv[1:]==['retry'])
