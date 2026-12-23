"""PC proof for exactly one cancelled video job across STOP, never an LCD or ACK."""

from oasis64_stages import ROW


def stopped_picture(run):
    trace = run.args.stages64
    pics = run.options.pictures
    proof = run.options.surface
    if (
        trace.dropped
        or not run.observed
        or run.mode58 != "dsp"
        or len(pics) != run.observed + 1
        or proof.retired != len(pics)
        or proof.active
        or proof.pending
        or proof.published is not None
    ):
        return None
    p = pics[-1]
    if (
        not p["fenced"]
        or p["status"]
        or p["missing"]
        or p["outside"]
        or p["size"] != p["consumed"]
        or p["seq"] != len(pics) - run.stream_base
    ):
        return None
    phase = 0
    last_send = None
    starts = 0
    debt = 0
    for _, tick, kind, channel, code, size, *_ in ROW.iter_unpack(
        memoryview(trace.data)[: trace.used]
    ):
        if channel != 3:
            continue
        if kind == 1 and code == 0x8001:
            starts += 1
            phase, debt, last_send = 1, 0, None
        elif kind == 1 and code in (0, 1):
            if phase != 1:
                return None
            debt += 1
            data_tick, data_code = tick, code
        elif kind == 2 and code == 0x8004:
            if phase != 1 or debt == 0:
                return None
            debt -= 1
            last_send = tick
        elif kind == 1 and code == 0x8002:
            phase = 2 if phase == 1 and debt == 1 else 0
        elif kind == 102:
            if phase == 2 and code == 1 and size == data_code == 0:
                phase, stop_tick = 3, tick
            else:
                phase = 0
        elif kind == 1 and code == 9:
            phase = 0
    # At STOP the cancelled job has no ACK of its own. Reuse the same
    # send-vs-poll distinction as ack_boundary, with no extra send.
    boundary = run.previous_ack_tick
    if (last_send is not None and run.sent72 == run.acks
            and last_send == run.current_send72 and run.observed > run.stream_base):
        retired = pics[run.observed - 1].get("released")
        if retired is not None and retired <= last_send <= boundary:
            boundary = last_send
    if (
        starts == run.starts
        and phase == 3
        and data_tick <= stop_tick <= run.clock_ticks()
        and max(data_tick, boundary)
        <= p["submit"]
        <= p["reply"]
        <= p.get("irq_ack", -1)
        <= p.get("released", -1)
        <= run.clock_ticks()
    ):
        return p
    return None


def ack_boundary(run):
    """An ACK is owned by its successful send, never by a later UART poll."""
    observed = run.previous_ack_tick
    if (
        not observed
        or run.args.stages64.dropped
        or not run.observed
        or run.acks + 1 != run.sent72
        or run.mode58 != "dsp"
    ):
        return observed
    last = run.options.pictures[run.observed - 1]
    retired = last.get("released")
    if (
        retired is None
        or not retired <= run.previous_send72 <= observed
        or run.previous_send72 > run.current_send72
    ):
        return observed
    return run.previous_send72


def account_stop(run, *, final=False):
    """Account the same proven cancellation on restart or authenticated exit."""
    if (run.reason or not run.authenticated or
            len(run.options.pictures) <= run.observed):
        return
    if final and (not run.released or run.unresolved57 or
                  run.sent72 != run.acks or run.received != run.acknowledged):
        return
    p = stopped_picture(run)
    if p is not None:
        run.record(
            "stop-retired72",
            seq=p["seq"],
            epoch=run.starts,
            submit=p["submit"],
            reply=p["reply"],
            irq=p["irq_ack"],
            released_at=p["released"],
            final=final,
        )
        run.observed += 1


def attach(run):
    trace = run.args.stages64
    add = trace.add
    run.sent72 = run.current_send72 = run.previous_send72 = 0

    def observe(kind, channel, code, size):
        # Check before the new START enters the ledger or submits anything.
        if (kind, channel, code) == (1, 3, 0x8001):
            account_stop(run)
        add(kind, channel, code, size)
        if (kind, channel, code) == (2, 3, 0x8004) and not trace.dropped:
            run.sent72 += 1
            run.previous_send72, run.current_send72 = (
                run.current_send72,
                ROW.unpack_from(trace.data, trace.used - ROW.size)[1],
            )

    trace.add = observe
