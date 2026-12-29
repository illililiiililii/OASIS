"""Audit raw pixels and timing for paired, phone-free native IRQ trials."""
import json
import sys

from check94_gate import ROOT,audit,panels,PIN,verify_shadow


ORIGINAL='7ee9e30ea7ff73554f03c7c38ba0d99942d11caaffa42d8b1a6e42311412b6ed'


def compare(numbers):
    if not __debug__:
        raise ValueError('require checks')
    verify_shadow('11')
    cache={}
    def result(n):
        if n not in cache:
            cache[n]=audit(n)
        return cache[n]
    reference=result('2')
    runs=[]
    for n in numbers:
        folder=ROOT/('panel'+n)
        r=result(n)
        raw=json.loads((folder/'current92.json').read_bytes())
        assert raw['edition']=='bt-guide' and raw['button']=='current-av'
        assert raw['second']['source']==r['source']
        assert raw['before']==raw['after']==dict(band=129,frequency_khz=94500)
        proof=panels(reference,r)
        row=proof['second']
        assert row==raw['second']
        row['vs_2']=[dict(step=d['step'],pixels=d['changed'],bounds=d['bounds'])
                     for d in proof['changes'] if d['changed']]
        row['equal_all_7']=not row['vs_2']
        row['total_ms']=round(sum(row['input_to_target_ms']),3)
        row['kind']='original'
        if n=='15':
            row['overlap']='ARM busy test and build'
        if n in ('13','14','16','17'):
            g=json.loads((folder/'gate94.json').read_bytes())
            assert g['source']==r['source'] and g['dll']==(ORIGINAL if n in ('13','14') else PIN)
            assert g['evaluated']==g['negative']+g['crossings'] and 0<g['masked']<g['negative']
            assert g['negative']>g['crossings']>0
            if n in ('13','16'):
                assert g['verified']==g['negative'] and g['shadow'] is True and not g['reference']
                row['kind']='shadow'
                row['qualified']=row['equal_all_7']
            else:
                prior=next(x for x in runs if str(x['number'])==g['reference'])
                assert prior['qualified'] and g['dll']==prior['gate']['dll']
                assert not g['verified'] and g['shadow'] is False
                row['kind']='trial'
            row['gate']=g
        runs.append(row)
    pairs=[]
    for a,b in (('15','14'),('18','17')):
        if a in numbers and b in numbers:
            delta=panels(result(a),result(b))['changes']
            pairs.append(dict(original=int(a),trial=int(b),differences=delta,
                              equal_all_7=not any(p['changed'] for p in delta)))
    return dict(edition='bt-guide',phone=False,unchanged_engine_controls=[7,8],runs=runs,pairs=pairs)


if __name__=='__main__':
    print(json.dumps(compare(sys.argv[1:]),indent=2,allow_nan=False))
