"""PC-only A32 block-unit comparison of the same .061 early DIBs, no guest timers."""
from hashlib import sha256
import json

from check89_live import lab, PINS
from gd13my_block_clock import BlockClock, NO_DEADLINE
from check99_atlas import stock, GFILE, ZLIB, Reader, Linked
from check98_atlas import CRC
from check99_order import DOC, trace, make, PIN, PIN99, build, verify, xor, reorder
from check101_arm import direct


def meter(cpu):
    def unexpected(*args):
        raise AssertionError('unexpected service on isolated clock')
    timer = BlockClock(cpu,unexpected,lab.CLOCK)
    timer.service_at = NO_DEADLINE
    return timer


def measure(files,before,after,base,order,reader_type,data):
    native = Reader(files)
    clock = meter(native.z.u)

    class Measured(reader_type):
        crc_units = 0
        inflate_units = 0

        def service(self,cpu,addr,size,unused):
            prior = clock.units
            super().service(cpu,addr,size,unused)
            if addr==CRC:
                self.crc_units += clock.units-prior
            else:
                self.inflate_units += clock.units-prior

    trial = Measured(native,data,base.start)
    dispatch = meter(trial.cpu)
    outputs = sha256()
    for i in order:
        a,n,*_ = base.pictures[i]
        raw = trial.request(i,a,before[a:a+n])
        assert raw==after[a:a+n] and not native.z.live and not native.taken
        outputs.update(raw)
    assert clock.units==trial.crc_units+trial.inflate_units and 0<dispatch.units
    return dict(images=len(order),output=outputs.hexdigest(),calls=trial.decodes,checks=trial.crc_calls,
                crc=trial.crc_units,inflate=trial.inflate_units,reader=dispatch.units,
                total=clock.units+dispatch.units)


def run():
    if not __debug__ or lab.file_hash(lab.CLOCK)!=PINS[lab.CLOCK]:
        raise ValueError('checked PC block counter required')
    files = stock()
    assert sha256(files['gFile.dll']).hexdigest()==GFILE and sha256(files['zlibce600.dll']).hexdigest()==ZLIB
    control = json.loads((DOC/'rear98-screens.json').read_bytes())
    early,rear = trace('Enhanced',control['old'])
    assert len(early)==72 and (early,rear)==trace('Media',control['media'])
    before,after,base = make()
    assert sha256(base.data).hexdigest()==PIN
    linked = build(base,xor)
    prior = reorder(base,linked,verify(linked,PIN99,base),early)
    assert sha256(prior).hexdigest()==json.loads((DOC/'rear99-order.json').read_bytes())['digest']
    Direct,_,data,_,_ = direct()
    def execute(t,payload):
        return measure(files,before,after,base,early,t,payload)
    a,b = execute(Linked,prior),execute(Direct,data)
    assert execute(Direct,data)==b and execute(Linked,prior)==a
    assert a['output']==b['output'] and a['checks']==b['checks'] and a['crc']==b['crc']
    assert (a['calls'],b['calls'])==(293,264)
    return dict(physical=False,virtual_ce=False,model='A32 translated block units, including callback stubs',
                order=['prior','direct','direct','prior'],prior=a,direct=b,
                difference={k:b[k]-a[k] for k in ('reader','crc','inflate','total')})


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
