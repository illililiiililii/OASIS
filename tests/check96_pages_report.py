"""Audit all stages of the private page-list experiment without masking pixels."""
import json
import sys

from check95_tlb_report import verify,panels


def report(index,mode,reference=None):
    child,summary=verify(index,page_mode=int(mode))
    if not int(mode):
        assert not summary['overall']['published']
    if reference is None:
        return dict(mode=int(mode),trial=summary,exact=not any(r['changed'] for r in summary['vs_panel2']))
    assert reference!=index and int(mode)==2
    other,baseline=verify(reference,page_mode=0)
    assert summary['engine']==baseline['engine']
    # The source pin covers results.json, including the timings of each run.
    assert summary['source']==child['source'] and baseline['source']==other['source']
    assert child['events']==other['events']
    comparison=panels(other,child)
    return dict(mode=2,trial=summary,baseline=baseline,**comparison,
                exact=not any(r['changed'] for r in (*comparison['changes'],
                                   *summary['vs_panel2'],*baseline['vs_panel2'])))


if __name__=='__main__':
    print(json.dumps(report(*sys.argv[1:]),indent=2,allow_nan=False))
