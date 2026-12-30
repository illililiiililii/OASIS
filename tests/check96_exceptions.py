"""Offline .061 desktop. Verify every live descriptor read before timing the combined path."""
from contextlib import contextmanager
from functools import partial
import json
import sys
from time import perf_counter_ns,thread_time_ns
from unittest.mock import patch

import oasis92_fault as faults
from oasis92_preference import LocalThread
from oasis92_walk import Walk,PIN as WALK
from entry92_pc import vector_entry,PIN as ENTRY
from check92_current import ROOT,audit,panels,run
from view_gd13my import WindowedRun


def proof(number):
    current=audit(number)
    saved=json.loads((ROOT/('panel'+number)/'exceptions96.json').read_bytes())
    assert saved['source']==current['source'] and saved['walk']==WALK and saved['entry']==ENTRY
    assert saved['mode']=='verify' and saved['interrupts']>0 and saved['checked']==saved['interrupts']
    assert saved['events']>=saved['interrupts'] and saved['vectors']>=saved['events']
    assert not any(r['changed'] for r in panels(audit('2'),current)['changes'])
    return saved


def measure(number,mode,prior=None):
    if (not __debug__ or not number.isascii() or not number.isdecimal() or int(number)<34
            or mode not in ('verify','base','combined') or LocalThread().masks()!=(0xf00,4095)):
        raise ValueError('new isolated PC50 comparison required')
    if mode=='combined':
        assert prior and prior!=number and prior.isascii() and prior.isdecimal()
        proof(prior)
    else:
        assert prior is None
    original=faults.fault_registers
    window=WindowedRun.run_window
    result=dict(mode=mode,prior=prior)
    boards=[]

    @contextmanager
    def registers(board):
        assert not boards and board.phone_port.phone is None
        boards.append(board)
        if mode=='base':
            with original(board) as snapshots:
                yield snapshots
            return
        result.update(walk=WALK,entry=ENTRY)
        with vector_entry(board.cpu) as enter, original(board,observer=partial(Walk,compare=mode=='verify')) as snapshots:
            if mode=='verify':
                result.update(interrupts=0,vectors=0)
                read=snapshots.instruction
                def count_read(cpu):
                    result['interrupts']+=1
                    return read(cpu)
                def count_entry(*args):
                    target=enter(*args)
                    assert target is not None
                    result['vectors']+=1
                    return target
                with patch.object(snapshots,'instruction',count_read),patch.object(board.cpu,'_entry92',count_entry):
                    yield snapshots
                result['checked']=snapshots.checked
                assert snapshots.checked==result['interrupts']>0
            else:
                yield snapshots
        assert '_entry92' not in vars(board.cpu) and board.guest_exceptions.snapshots is None

    def timed(board,*args,**kw):
        assert len(boards)==1 and boards[0] is board
        port=board.phone_port
        assert port.phone is None and not port.controller.connected and not port.request.is_set()
        hooks=board.guest_exceptions
        count=hooks.event_count
        start,cpu=perf_counter_ns(),thread_time_ns()
        outcome=window(board,*args,**kw)
        result.update(thread_s=(thread_time_ns()-cpu)/1e9,wall_s=(perf_counter_ns()-start)/1e9,
                      events=hooks.event_count-count)
        assert port.phone is None and not port.controller.connected and not port.request.is_set()
        assert not hooks.stopped and result['events']>0
        if mode=='verify':
            assert result['vectors']>=result['events']>=result['interrupts']
        return outcome

    with patch.object(faults,'fault_registers',registers),patch.object(WindowedRun,'run_window',timed):
        run(number,'bt-guide')
    current=audit(number)
    result.update(source=current['source'],changes=panels(audit('2'),current)['changes'])
    with (ROOT/('panel'+number)/'exceptions96.json').open('x') as f:
        json.dump(result,f,indent=2,allow_nan=False)
    print('exceptions96',result,flush=True)


if __name__=='__main__':
    measure(*sys.argv[1:])
