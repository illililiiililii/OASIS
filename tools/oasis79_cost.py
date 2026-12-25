"""Offline instruction attribution for pinned scalar LC. No playback or user audio."""
from bisect import bisect_right
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from elftools.elf.elffile import ELFFile
from oasis50_fixed import Fixed
from unicorn import UC_HOOK_BLOCK


def profile(path, units):
    if not __debug__ or sha256(path.read_bytes()).hexdigest() != (
            '6626762dac19495cb9bdba94247ad0e4bc51b92ae3e736a03756651d63df9110'):
        raise ValueError('expected offline AAC seed')
    with path.open('rb') as f:
        syms = sorted((s['st_value'],s['st_size'],s.name)
                      for s in ELFFile(f).get_section_by_name('.symtab').iter_symbols()
                      if s['st_info']['type']=='STT_FUNC' and s['st_size'])
    starts = [x[0] for x in syms]
    engine = Fixed(path)
    assert engine.start(b'\x11\x90') == 0
    trace = Counter()
    def block(cpu, pc, size, arg):
        if size%4 or pc%4:
            raise ValueError('not ARM words')
        trace[pc, size] += 1
    h = engine.cpu.hook_add(UC_HOOK_BLOCK, block)
    cost = Counter()
    for au in units:
        engine.cpu.mem_write(engine.buf, au)
        trace.clear()
        assert engine.call('step',engine.buf,len(au),1,engine.buf+4096)==4096
        for (pc,size),n in trace.items():
            i = bisect_right(starts,pc)-1
            addr, count, name = syms[i]
            cost[name if i>=0 and pc+size<=addr+count else '?'] += (size//4)*n
    engine.cpu.hook_del(h)
    assert engine.stop()==0
    return dict(units=len(units), words=sum(cost.values()), unassigned=cost['?'],
                top=dict(cost.most_common(15)))


if __name__=='__main__':
    import sys
    from itertools import islice
    from oasis50_compare import packets, wrap
    print(json.dumps(profile(Path(sys.argv[1]),
                             [wrap(bytes(p)) for p in islice(packets(),4)]),indent=2))
