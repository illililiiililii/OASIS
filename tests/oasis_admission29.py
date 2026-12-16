"""OASIS admission tests with real PC files. No guest is permitted to launch."""
from unittest.mock import patch
import json
import oasis26_oem as lab
from oasis29_provenance import RUN, LAB, PREPARED, PINS, read_doc, DOC, CASES


def test():
    rows=[json.loads(line) for line in (DOC.parent/'oasis29/pc26.jsonl').read_bytes().splitlines()]
    assert len(rows)==6
    chain=[]
    with patch.object(lab,'_run_phase') as guest:
        for r in rows:
            step=r['phase'].split('-')[1]
            guest.return_value=RUN/r['phase']/'writes.bin'
            lab.phase('dry',chain,None if step=='cold' else step,lab.ROOT)
            assert chain[-1]==(guest.return_value,r['journal'])
            assert guest.call_args.kwargs['ordered']==(step=='applied')

        def refused(reason,paths):
            guest.reset_mock()
            before=paths.copy()
            try:
                lab.phase('dry',paths,'applied',lab.ROOT)
            except ValueError as exc:
                assert paths==before and not guest.called
                print('Rejected before guest',reason,exc)
                return
            raise AssertionError('Invalid input reached guest')

        seeds=[(RUN/k/'writes.bin',v) for k,v in PINS]
        refused('hash',[(PREPARED[0],'0'*64)])
        refused('header',seeds[:2])
        cut=(LAB/'cut-3555.bin',read_doc('post3555')['cut_hash'])
        refused('orphan',[PREPARED,cut])
        refused('recut',seeds+[(RUN/CASES[1][0]/'cut-8.bin',read_doc('recut')['cut'])])
        chain=[PREPARED]
        guest.return_value=cut[0]
        try:
            lab.phase('dry',chain,'applied',lab.ROOT)
        except ValueError as exc:
            assert guest.call_count==1 and chain==[PREPARED]
            print('Rejected after guest',exc)
        else:
            raise AssertionError('Bad output appended')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    test()
