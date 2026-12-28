"""Keep the emulated clock, poll frequency, masks, input stream and DMA observer unchanged."""
from check89_guest import Guest,main
from check89_extent import ROOT,OUT,json,sha256
from oasis89_poll import reader
from oasis89_sources import attach
from time import process_time_ns,perf_counter_ns
import sys


class Timed(Guest):
    def __init__(self,*args,**kw):
        super().__init__(*args,**kw)
        self.banks=[]
        self.phases={}
        if self.fast:
            self.banks=attach(self.irq_controller)
            assert {24,56}<=set(self.banks) and len(self.banks)>=3
            self.poll_irq=reader(self)

    def poll_devices(self,cpu):
        super().poll_devices(cpu)
        peer=self.phone_port
        if peer.discovery:
            n=peer.acks
            if n not in self.phases:
                self.phases[n]=[self.clock_ticks(),self.clock_units,process_time_ns(),perf_counter_ns(),sum(self.irq_counts.values())]


def run(tag,mode):
    if not __debug__ or mode not in ('stock','packed'):raise ValueError('closed comparison')
    Timed.fast=mode=='packed'
    class Selected(Timed):
        def run_window(self,*args,**kw):
            result=super().run_window(*args,**kw)
            phase=dict(mode=mode,banks=self.banks,phases=self.phases)
            path=ROOT/tag/'timed89.json'
            with path.open('x') as out:json.dump(phase,out)
            return result
    main(tag,'plane','gain',guest=Selected)


def summary(tag):
    base=ROOT/tag
    source=(base/'timed89.json').read_bytes()
    info=json.loads(source)
    chain=json.loads((OUT/(tag+'-chain.json')).read_bytes())
    bus=json.loads((OUT/(tag+'-bus.json')).read_bytes())
    assert sha256((base/'closed89.json').read_bytes()).hexdigest()==chain['digest']==bus['flow']['trace']
    fields=['ticks','units','cpu_ns','host_ns','irq']
    p=info['phases']
    assert list(map(int,p))==list(range(43))
    def interval(i,j):
        d={k:y-x for k,x,y in zip(fields,p[str(i)],p[str(j)],strict=True)}
        assert all(n>0 for n in d.values())
        d['wall_rate']=round(d['ticks']/32768*1e9/d['host_ns'],5)
        d['units_per_cpu_s']=round(d['units']*1e9/d['cpu_ns'])
        return d
    return dict(tag=tag,kind=info['mode'],banks=info['banks'],trace=chain['digest'],
                counter_sha=sha256(source).hexdigest(),video=bus['flow']['stream'],
                music=bus['flow']['music']['ticks'],display=bus['flow']['video']['ticks'],
                whole=interval(0,42),first=interval(0,21),second=interval(21,42))


def isolated(n=120000):
    import tempfile
    from test_oasis89_sources import fixture
    from statistics import median
    with tempfile.TemporaryFile() as f:
        f.write(bytes(512))
        f.flush()
        controllers=[fixture(f,lambda:0) for _ in range(2)]
        for ctl in controllers:
            for i in range(3):ctl.write(0x84+i*32,4,0)
        attach(controllers[1])
        def sample(k):
            ready=controllers[k].pending
            assert len(controllers[k].sources)==4 and ready()==[] and len(controllers[k]._irq_checks)==4
            t=perf_counter_ns()
            for _ in range(n):ready()
            return round((perf_counter_ns()-t)/n,1)
        data=[[],[]]
        for i in (0,1,1,0)*3:data[i].append(sample(i))
    return dict(n=n,wall_ns=data,median=list(map(median,data)))


def compare(stock,fast):
    a,b=summary(stock),summary(fast)
    assert __debug__ and a['kind']=='stock' and b['kind']=='packed' and a['video']==b['video']
    result=dict(control=a,variant=b,isolated=isolated())
    with (OUT/'banks89.json').open('x',encoding='utf8',newline='\n') as out:
        json.dump(result,out,indent=2)
        out.write('\n')
    print(result['isolated'])


if __name__=='__main__':
    action,tag=sys.argv[1:]
    if not tag.startswith('mtls89p') or not tag.isalnum():raise ValueError('tag')
    if action=='summary':print(summary(tag))
    else:run(tag,action)
