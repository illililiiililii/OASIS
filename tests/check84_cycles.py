"""Alternate ADTS/raw sessions, PCM alignment and restarts on the same ARM DLLs."""
from check84_audio import Library, Path, signal, wrap, sys, monotonic, json


def run(paths, sessions, *, flush=False, observe=False, interval=0):
    import psutil
    from unicorn.arm_const import UC_ARM_REG_PC
    proc=psutil.Process()
    if not __debug__ or len(paths)!=2 or not 2<=sessions<=200:
        raise ValueError('two DLLs and 2..200 sessions')
    if not 0<=interval<=sessions or (flush and interval):
        raise ValueError('choose one STOP policy, within the session count')
    a,b=map(Library,paths)
    if observe:
        from oasis85_memory import sample
        print('TCG buffer', a.cpu.ctl_get_tcg_buffer_size(), b.cpu.ctl_get_tcg_buffer_size(),
              file=sys.stderr, flush=True)
    t=monotonic()
    total=0
    peak=0
    sentinel=b'\xa5'*8
    for k in range(sessions):
        adts=bool(k%2)
        rate=(128000,192000,256000)[k%3]
        for dll in (a,b):
            assert dll.start(b'\x11\x90')==0
        for i,p in enumerate(signal(rate,512+k%19)):
            assert 0<p.size<=1536
            x=wrap(bytes(p)) if adts else bytes(p)
            try:
                standard=a.decode(x,adts)
            except OSError:
                print('baseline host failure',k+1,i,hex(a.cpu.reg_read(UC_ARM_REG_PC)),
                      a.committed,proc.memory_info().private,file=sys.stderr,flush=True)
                raise
            out=b.buf+4096+2*((k+i)%2)
            b.cpu.mem_write(out-8,sentinel)
            b.cpu.mem_write(out+4096,sentinel)
            b.cpu.mem_write(b.buf,x)
            try:
                assert b.call('step',b.buf,len(x),int(adts),out)==4096
            except OSError:
                print('candidate host failure',k+1,i,hex(b.cpu.reg_read(UC_ARM_REG_PC)),
                      b.committed,proc.memory_info().private,file=sys.stderr,flush=True)
                raise
            assert b.cpu.mem_read(out-8,4112)==sentinel+standard+sentinel
            peak=max(peak,b.call('used'))
            total+=1
        assert i==512+k%19
        for dll in (a,b):
            assert dll.stop()==0 and dll.call('used')==0
        cleared = flush or bool(interval and (k+1)%interval==0)
        if cleared:
            # Host-only sensitivity run. No changes to guest allocations.
            for dll in (a,b):
                dll.cpu.ctl_flush_tb()
        detail = {'host': sample()} if observe else {}
        print(json.dumps(dict(**detail,flush=cleared,private=proc.memory_info().private,session=k+1,matched=total,seconds=round(monotonic()-t,2),
                              max_heap=peak,max_commit=b.high)),flush=True)
    for dll in (a,b):
        dll.detach()
        assert not dll.reserved and not dll.committed
    print('detached',flush=True)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--flush',action='store_true')
    parser.add_argument('--interval',type=int,default=0,help='PC TB cleanup every N complete STOP pairs')
    parser.add_argument('--observe',action='store_true')
    parser.add_argument('sessions',type=int)
    parser.add_argument('paths',nargs=2,type=Path)
    run(**vars(parser.parse_args()))
