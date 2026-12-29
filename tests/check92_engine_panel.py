"""Run the unchanged COW PC50 path once with a reviewed local ARM library."""
import json
import sys

from check92_engine import check


def run(name,number):
    if not __debug__ or name not in ('reference1','single1') or not number.isdecimal() or int(number)<4:
        raise ValueError('local ARM comparison only')
    path=check(name)
    from unicorn.unicorn_py3.unicorn import uclib
    from unicorn import uc_arch_supported, UC_ARCH_ARM, UC_ARCH_X86
    from oasis92_preference import LocalThread
    from check92_panel import check as trial
    from check92_panel_report import ROOT, audit
    from check92_engine import PINS
    assert path.samefile(uclib._name)
    assert uc_arch_supported(UC_ARCH_ARM) and not uc_arch_supported(UC_ARCH_X86)
    thread=LocalThread()
    assert thread.masks()==(0xf00,4095) and not thread.read() and not thread.read(True)
    trial(number)
    assert thread.masks()==(0xf00,4095) and not thread.read() and not thread.read(True)
    result=audit(number)
    with (ROOT/('panel'+number)/'engine92.json').open('x') as f:
        json.dump(dict(source=result['source'],engine=name,dll_sha256=PINS[name]),f,indent=2)


def report(first,second):
    from check92_panel_report import ROOT,audit
    from check92_thunk_report import panels
    from check92_engine import PINS
    base,trial=audit(first),audit(second)
    proof=[]
    for data in (base,trial):
        number=data['panel']
        if number==2:
            proof.append(dict(engine='installed',source=data['source']))
            continue
        assert number>=4
        record=json.loads((ROOT/('panel'+str(number))/'engine92.json').read_bytes())
        assert record['engine'] in PINS and record['source']==data['source']
        assert record['dll_sha256']==PINS[record['engine']]
        proof.append(record)
    assert proof[0]['engine']!=proof[1]['engine']
    result=panels(base,trial)
    return dict(engines=proof,**result)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('checks required')
    if sys.argv[1:2]==['report']:
        print(json.dumps(report(*sys.argv[2:]),indent=2,allow_nan=False))
    else:
        run(*sys.argv[1:])
