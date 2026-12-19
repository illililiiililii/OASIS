"""Check the same .061 stream in four offline traces. No physical gate output."""
from pathlib import Path
from argparse import ArgumentParser
import json
from oasis_mmu_boot import SHA


def compare(plain, baseline, reset, sdram):
    if not __debug__:
        raise RuntimeError('enable assertions')
    rows = []
    for name, run, cfg, pa in [('observer',baseline,0,0x60100000),
                              ('reset',reset,0xf0,0x60100000),
                              ('queue',sdram,0xf0,0x85100000)]:
        assert run['verified'] and plain['verified']
        assert run['bridge_sha256'] == plain['bridge_sha256'] == SHA
        assert run['engine_sha256'] == baseline['engine_sha256'] != plain['engine_sha256']
        assert run['frames'] == plain['frames'] == 4
        assert run['stock_commands'] == plain['stock_commands']
        assert [x[0] for x in run['stock_commands']] == [0xa00,0xb00,0xb01,0x802]+[0x803]*5
        assert [r['black'] for r in run['records']] == [True]+[False]*4
        assert len(run['qdma']) == 9
        assert sum((q['licfg_changes'] for q in run['qdma']),[]) == [
            ['0x83f21970',hex(cfg),None],['0x83f21990',hex(cfg),hex(cfg)]]
        obs = []
        for r, ref, q in zip(run['records'],plain['records'],run['qdma'][4:],strict=True):
            for k in ('input_sha256','packed_sha256','consumed','status','output_pa',
                      'first_pc','last_pc','dma_bytes','stores','outside','missing'):
                assert r[k] == ref[k], k
            assert r['output_pa']==0x83700000 and not r['outside'] and not r['missing']
            assert q['command']==0x803 and q['queue_model_pa']==hex(pa)
            assert not q['traffic'] and not r['dma_bytes']
            assert q['licfg_reply']==hex(cfg)
            assert q['opt_licfg'] and all(not int(k.split('/')[0],16)&0x800 for k in q['opt_licfg'])
            assert q['pending']==15 and len(q['last'])==4
            assert all(v['read_set']>v['serial'] and v['normal'] for v in q['last'].values())
            a = q['readback']
            assert a['stores']==r['stores'] and a['mar_at_store']==1
            assert a['global_wbinv']==1 and a['global_polls']==1 and not a['surface_reads']
            assert a['post_poll_queue']==7 and a['queue_mar']==int(pa==0x85100000)
            assert set(a['regions_after_poll'])=={'0x1','0x83',hex(pa>>24)}
            obs.append([a['stores'],a['post_poll_queue'],a['post_poll_mar83']])
        rows.append(dict(profile=name,licfg=hex(cfg),queue=hex(pa),queue_mar=a['queue_mar'],
                         read_regions=a['regions_after_poll'],stores_queue_mar83=obs,
                         last_ipr=q['pending'],post_pc=q['reply_pc']))
    return dict(scope='offline only, no proof of physical completion or reclaim',
                bridge=SHA,base=plain['engine_sha256'],observer=baseline['engine_sha256'],
                hashes=[[r['input_sha256'],r['packed_sha256']] for r in plain['records']],
                runs=rows)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('traces',nargs=4,type=Path,help='original, observed, TI reset, SDRAM queue')
    print(json.dumps(compare(*(json.loads(p.read_bytes()) for p in parser.parse_args().traces)),indent=2))
