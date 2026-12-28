"""Run stock .061 ARM command builders and a C64x+ worker without a WinCE guest."""
from argparse import ArgumentParser
from pathlib import Path
from struct import pack, pack_into
from hashlib import sha256
from time import sleep
import json

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_R0
import pefile
from oasis_async import Independent
from oasis_mmu_boot import QUEUE, replay
from oasis_post import post, receive
from oasis_stock_core import BASE, SIZE, execute, image
from oasis_surface import START, PIXELS, ROTATING, Surface
from oasis_video import drive, dispatcher
from verify_gd13my_vid10 import CLEAN, INIT, DECODE, REQUEST as VID, DEVICE
from verify_gd13my_bridge10 import Bridge

DEST = 0x83700000
TAIL = DEST+PIXELS


def run(args, *, source=None):
    from oasis_stream_guest import Source, reference, decoder, LcdDisplay
    arms = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    # Synthetic ARM heartbeat only. The DSP response and pixels must be stock.
    arms.mem_map(0x10000, 4096)
    arms.mem_write(0x10000, pack('<I', 0xe2800001))  # add r0, r0, #1
    arms.mem_map(BASE, SIZE)
    ram = image(args.bridge)
    pack_into('<I', ram, 0x800, 0xabcd5678)
    arms.mem_write(BASE, bytes(ram))
    arms.mem_map(START, 0x200000)
    arms.mem_map(args.pa, 65536)
    mapped = pefile.PE(data=args.bridge.read_bytes()).get_memory_mapped_image()
    state = replay(mapped, args.pa)
    arms.mem_write(args.pa, bytes.fromhex(state['queue_header_hex']))
    args.surface = proof = Surface()
    args.transactions = []
    from oasis_qdma24 import Audit
    if getattr(args, 'ownership', False):
        from oasis36_ownership import Ownership
        if args.delay_reads:
            raise ValueError('ownership observation requires unchanged timing')
        if getattr(args,'traffic89',False):
            from oasis89_traffic import Traffic
            args.qdma_audit = Traffic()
        else:
            args.qdma_audit = Ownership()
    else:
        args.qdma_audit = Audit(args.delay_reads)
    audit80 = None
    if getattr(args, 'errata80', False):
        from oasis80_iva import Observer
        audit80 = Observer(args.lib)
        args.observe80 = audit80.observe
    src = Source(args.count, args.gop) if source is None else source
    if len(src.units) != args.count or not src.keys[0]:
        raise ValueError("require complete IDR-led input")
    mail = None
    if getattr(args,'mail79',False):
        from oasis79_irq import MailReplay
        mail = MailReplay(arms,args)
    records = []
    heartbeats = []

    def step():
        arms.emu_start(0x10000,0x10004)
        return arms.reg_read(UC_ARM_REG_R0)

    def probe(dst, a, b):
        if a < 2 or job.job.done() or not proof.active or proof.published is not None:
            raise ValueError('not in DMA')
        if arms.mem_read(DEST, PIXELS+64) != before:
            raise ValueError('output published during transfer')
        heartbeats.append((proof.seq, step(), dst, a//2, a*b))

    def transact(data, previous, slot):
        nonlocal before
        queue = arms.mem_read(args.pa,65536)
        value, _ = post(queue, args.pa, data, args.bridge, reuse=0xc68 if args.transactions else None)
        arms.mem_write(args.pa,bytes(queue))
        args.current_tag = cmd = int.from_bytes(data[:2],'little')
        if cmd == 0x803:
            proof.submit(arms, data)
            before = arms.mem_read(DEST, PIXELS+64)
            job.issue(value, step(), probe)
            while True:
                step()
                result = job.poll(mail._guard_queue85 if mail else None)
                if result is not None:
                    break
                sleep(0.001)
            word, issued, elapsed = result
            if step() <= issued or len(heartbeats) != proof.seq:
                raise ValueError('no concurrent ARM progress')
        else:
            word = job.send(value)
            issued = elapsed = None
        if mail:
            mail.read_reply(word,issued,elapsed)
        queue = arms.mem_read(args.pa,65536)
        tag, words, ptr = receive(queue, args.pa, word, args.bridge)
        off = ptr-QUEUE
        if tag != cmd | 0x4000 or not 0 <= off <= 65536-2*words or 2*words < len(previous):
            raise ValueError('bad ARM reply')
        full = bytes(queue[off:off+2*words])
        arms.mem_write(args.pa, bytes(queue))
        if cmd == 0x803:
            if mail:
                item = args.pictures[-1]
                if item['fenced'] or proof.published is not None:
                    raise ValueError('published before W1C')
                mail.clear()
            else:
                item = proof.complete(arms, full)
                proof.acknowledge(arms)
            if not item['fenced']:
                raise ValueError('unverified output')
            item.update(arm_steps=arms.reg_read(UC_ARM_REG_R0)-issued, host_dsp_ns=elapsed)
            records.append(item)
        elif mail:
            mail.clear()
        ok, payload = Bridge(mapped).transaction(data, previous, slot, full, tag, 1, words)
        if not ok or payload != pack('<I',tag)+full[4:len(previous)]:
            raise ValueError('ARM copy error')
        return payload

    owners = []
    def acquire(owner):
        proof.check_idle()
        if job.job or v.active() or v.used():
            raise ValueError('owner still active')
        if owners:
            v.handle = v.run(0x9c68, DEVICE)
            if not v.handle:
                raise ValueError('VID reopen')
        v.c.mem_write(VID, bytes(556))
        owners.append(dict(owner=owner, start=len(args.transactions), handle=v.handle))

    def release(clean=True):
        proof.check_idle()
        if clean:
            slot = v.word(VID+0x74)
            if v.active() != [slot] or v.io(CLEAN, slot)[0] != 1:
                raise ValueError('cleanup failure')
        v.close()
        if v.used() or v.active() or proof.published or proof.pending or job.job:
            raise ValueError('driver retained resources')
        owners[-1].update(end=len(args.transactions), retired=proof.retired)

    def submit_input(au):
        if any(arms.mem_read(TAIL, 64)):
            raise ValueError('stale owner')
        seq = len(records)+1
        arms.mem_write(START, au)
        arms.mem_write(TAIL+32*((seq-1)&1), pack('<8I',ROTATING,seq,START,len(au),0,0,0,0))

    def retire():
        if proof.published != proof.token:
            raise ValueError('unexpected token')
        arms.mem_write(proof.token, bytes(32))
        proof.check_return(arms)

    def inputs():
        for au in [src.units[0], *src.units]:
            index = len(records)+1
            submit_input(au)
            yield len(au)
            if len(records) != index:
                raise ValueError('missing decode')
            retire()

    before = None
    job = Independent(args, arms, execute, BASE, SIZE)
    if mail:
        mail.session = job
    try:
        if getattr(args, 'watch84', None) is not None:
            from weakref import ref
            args.watch84.update(arm=ref(arms), surface=ref(proof), worker=ref(job),
                                shadow=ref(job.mem), audit=ref(args.qdma_audit),
                                source=ref(src), executor=ref(job.executor))
        v = dispatcher(args, transact)
        acquire('AA')
        report = drive(args, transact, inputs(), video=v)
        release()
        if args.dmb:
            from verify_ce_vid1_dmb import checked, DMB_HASH, requests
            acquire('DMB')
            dmb = pefile.PE(data=checked(args.dmb, DMB_HASH)).get_memory_mapped_image()
            au = src.units[args.gop] if args.gop < args.count else src.units[0]
            probes = owners[-1]['outputs'] = []
            def dispatch(c, command, ptr, count, index):
                v.c.mem_write(VID, bytes(c.mem_read(ptr, count)))
                if command == DECODE:
                    submit_input(au)
                    original = [v.word(VID+0x78+i*4) for i in range(3)]
                    if original != [0x75720000, 0x15050000, 0x29020000]:
                        raise ValueError('unexpected DMB CSC')
                    if args.neutral_control:
                        # Detached request copy only. Restore before returning
                        # to the unmodified .061 DMB request builder.
                        v.set(VID+0x78,0,0,0)
                ok, rc = v.io(command)
                if ok != 1 or (command != CLEAN and (rc or v.word(VID+4))):
                    raise ValueError(('DMB failure',command,ok,rc))
                if command == DECODE:
                    raw = bytes(arms.mem_read(DEST, PIXELS))
                    probes.append(dict(prefix=raw[:4].hex(), constant=raw == raw[:4]*(PIXELS//4),
                                       csc=[hex(v.word(VID+0x78+i*4)) for i in range(3)]))
                    if v.word(VID+0x38) != len(au):
                        raise ValueError('DMB consumption')
                    retire()
                    if args.neutral_control:
                        v.set(VID+0x78,*original)
                c.mem_write(ptr, bytes(v.c.mem_read(VID, count)))
                return rc
            requests(dmb, 800, 480, len(au), dispatch, START, DEST, repeat=2)
            dmb_records = records[args.count+1:args.count+3]
            if len(dmb_records) != 2 or any(r['input_sha256'] != sha256(au).hexdigest()
                                            for r in dmb_records):
                raise ValueError('missing DMB submission')
            for rec, probe_info in zip(dmb_records, probes, strict=True):
                probe_info['matches_unadjusted'] = rec['packed_sha256'] == records[
                    args.gop+1 if args.gop < args.count else 1]['packed_sha256']
            if args.neutral_control and not (dmb_records[0]['black'] and probes[1]['matches_unadjusted']):
                raise ValueError('neutral control mismatch')
            release(False)
            acquire('AA')
            again = drive(args, transact, inputs(), video=v)
            release()
            if (report['responses'] != again['responses'] or len(records) != 2*args.count+4
                    or [x['packed_sha256'] for x in records[:args.count+1]] !=
                    [x['packed_sha256'] for x in records[args.count+3:]]):
                raise ValueError('AA restart mismatch')
    finally:
        job.close()
    proof.check_idle()
    if (proof.retired != len(records) or not records[0]['black'] or
            len(report['responses']) != args.count+1 or
            any(r['io'] != (1,0) or r['status'] or r['submitted'] != r['consumed']
                for r in report['responses'])):
        raise ValueError('driver contract failed')
    codec, display = decoder(), LcdDisplay()
    for n, (rec, au) in enumerate(zip(records[1:args.count+1], src.units, strict=True)):
        if (rec['packed_sha256'] != reference(codec,display,au)['uyvy']
                or rec['input_sha256'] != src.hashes[n]):
            raise ValueError(('independent pixel comparison', n))
    if getattr(args,'reset84',False) and (not mail or mail.rejections84!=6*proof.retired):
        raise ValueError('incomplete reset boundary series')
    if getattr(args,'reset84',False) and mail.remaps85!=3*proof.retired:
        raise ValueError('incomplete TLB rejection series')
    logs = args.qdma_audit.logs
    if [row['command'] for row in logs] != [t[0] for t in args.transactions]:
        raise ValueError('mailbox audit mismatch')
    if mail and (mail.acknowledged!=len(logs) or len(args.pictures)!=proof.retired):
        raise ValueError('mailbox lifetime mismatch')
    return dict(delay_reads=args.delay_reads, qdma=logs, verified=True,
                **({'iva80': audit80.result()} if audit80 else {}),
                **({'mail79':dict(read=mail.received,w1c=mail.acknowledged,remaps85=mail.remaps85)} if mail else {}),
                neutral_control=args.neutral_control, scope='ARM slot handoff and AA pixels only' if args.dmb else 'AA pixels',
                bridge_sha256=sha256(args.bridge.read_bytes()).hexdigest(),
                engine_sha256=sha256(args.lib.read_bytes()).hexdigest(),
                frames=args.count, retired=proof.retired,
                owners=owners, arm_progress=heartbeats, stock_commands=args.transactions, records=records)


if __name__ == '__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('--bridge', type=Path, required=True)
    p.add_argument('--lib', type=Path, required=True)
    p.add_argument('--dmb', type=Path)
    p.add_argument('--neutral-control', action='store_true',
                   help='compare a detached DMB request with AA color settings')
    p.add_argument('--errata80',action='store_true',help='passive IVA queue and IRQ access census')
    p.add_argument('--reset84',action='store_true',help='reject MMU and mailbox resets at three live boundaries')
    p.add_argument('--mail79',action='store_true',help='verify replay MMIO reads and W1C on ARM')
    p.add_argument('--traffic89',action='store_true',help='measure PC descriptor bytes and endpoints')
    p.add_argument('--ownership', action='store_true')
    p.add_argument('--licfg-reset', action='store_true')
    p.add_argument('--sdram-queue', action='store_true',
                   help='synthetic mapped queue in the OS RAM range (offline only)')
    p.add_argument('--delay-reads', type=int, default=0, choices=range(17))
    p.add_argument('--count', type=int, default=6)
    p.add_argument('--memory85',action='store_true',help='sample private committed regions after teardown')
    p.add_argument('--heap85',action='store_true',help='sample default Windows heap after worker release')
    p.add_argument('--heaps86',action='store_true',help='also sum heaps of this isolated PC replay')
    p.add_argument('--ranges86',action='store_true',help='record large private reserve/commit groups on the PC')
    p.add_argument('--threads87',action='store_true',help='attribute other host threads and sample post-release idle')
    p.add_argument('--endpoints87',action='store_true',help='account for true-completion configuration of every transfer')
    p.add_argument('--trim85',type=int,default=0,help='diagnostic only: minimize PC CRT heap every N retired sessions')
    p.add_argument('--lifetimes84', action='store_true',
                   help='check private Python object lifetimes after complete replay teardown')
    p.add_argument('--repeat74', type=int, default=1,
                   help='repeat in this PC process and sample resources after teardown')
    p.add_argument('--gop', type=int, default=3)
    p.set_defaults(pa=0x60100000, model=True, explore=True, follow=True, low=True,
                   video_guest=True, width=800, height=480)
    args = p.parse_args()
    if (args.licfg_reset or args.sdram_queue or args.traffic89) and not args.ownership:
        p.error('model comparisons require --ownership')
    if args.reset84 and not args.mail79:
        p.error('--reset84 requires --mail79')
    if args.sdram_queue:
        args.pa = 0x85100000
    if args.neutral_control and not args.dmb:
        p.error('neutral control requires --dmb')
    if not __debug__ or not 2 <= args.gop <= args.count <= 120:
        p.error('use assertions and 2 <= gop <= count <= 120')
    if args.heap85 and not args.memory85:
        p.error('--heap85 requires --memory85')
    if args.heaps86 and not args.heap85:
        p.error('--heaps86 needs --heap85')
    if args.ranges86 and not args.heaps86:
        p.error('--ranges86 needs --heaps86')
    if args.threads87 and not args.ranges86:
        p.error('--threads87 needs --ranges86')
    if args.endpoints87 and (not args.ownership or args.repeat74<2):
        p.error('--endpoints87 requires repeated ownership audit')
    if args.trim85 and (not args.memory85 or not 2<=args.trim85<=args.repeat74):
        p.error('--trim85 N requires --memory85 and 2..repeat74')
    if args.memory85 and not args.lifetimes84:
        p.error('--memory85 requires --lifetimes84')
    if args.lifetimes84 and args.repeat74 == 1:
        p.error('lifetime audit requires multiple cycles')
    if args.repeat74 == 1:
        print(json.dumps(run(args),indent=2))
    else:
        if not 2 <= args.repeat74 <= 100:
            p.error('repeat74 must be 1..100')
        import gc
        import psutil
        import threading
        from time import monotonic

        if args.trim85:
            import ctypes
            trim = ctypes.CDLL('ucrtbase.dll')._heapmin
            trim.argtypes = []
            trim.restype = ctypes.c_int
        proc = psutil.Process()
        if args.threads87:
            from oasis87_threads import Probe
            probe=Probe(proc)
        start = monotonic()
        expected = None
        for cycle in range(args.repeat74):
            if args.lifetimes84:
                args.watch84 = {}
            result = run(type(args)(**vars(args)))
            signature = [row['packed_sha256'] for row in result['records']]
            if not (result['verified'] and result['retired'] == len(signature)
                    and (expected is None or signature == expected)):
                raise ValueError('ownership or repeated output drift')
            expected = signature
            observations = {}
            if args.endpoints87:
                from oasis87_endpoints import evidence
                observations['endpoints87']=evidence(result)
            if args.ownership:
                # Count actual observed 0->1 epochs separately from repeated polls.
                rows = [ch for q in result['qdma'] for ch in q['channels']]
                observations.update({key: sum(r.get(key,0) for r in rows) for key in
                                     ('transfers','already_pending','distinct_reads',
                                      'clear_without_distinct_read')})
            if args.mail79:
                observations.update(result['mail79'])
                if args.reset84:
                    observations.update(blocked_resets=6*result['retired'])
            del result
            gc.collect()
            if args.lifetimes84:
                live = [name for name, handle in args.watch84.items() if handle() is not None]
                if len(args.watch84) != 7 or live:
                    raise ValueError(('retained replay objects', cycle+1, live))
                observations.update(released84=len(args.watch84))
            if args.memory85:
                from oasis85_memory import sample
                observations.update(memory85=sample(ranges=args.ranges86))
            if args.heap85:
                from oasis85_memory import process_heap
                observations['heap85'] = process_heap()
            if args.heaps86:
                from oasis85_memory import heaps86
                observations['heaps86'] = heaps86()
            if args.trim85 and (cycle+1)%args.trim85==0:
                # No live session objects. Do not trim working sets or guest RAM.
                before = proc.memory_info().private
                if trim()!=0:
                    raise RuntimeError('host CRT minimization failed')
                observations['trim85'] = dict(before=before,after=proc.memory_info().private,
                                              post=sample())
            if args.threads87:
                observations['threads87']=probe.snapshot()
                if cycle+1==args.repeat74:
                    observations['idle87']=probe.tail()
            mem = proc.memory_info()
            print(json.dumps(dict(cycle=cycle+1, retired=len(signature), **observations,
                                  elapsed=round(monotonic()-start, 3), rss=mem.rss,
                                  private=getattr(mem, 'private', None),
                                  threads=proc.num_threads(), python_threads=threading.active_count(),
                                  handles=proc.num_handles() if hasattr(proc,'num_handles') else proc.num_fds())),
                  flush=True)
