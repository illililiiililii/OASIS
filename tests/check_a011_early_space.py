"""Check observed PC allocation against both branches of the A011 restore budget."""
import json
import sys
from check_a011_readback import record, R12, R13
from check_a011_restore_prefix import inspect, R12_PIN
from check_a011_lineage import audit_start,verify_origin,check_install_pin
from check_a011_restore_receipt import HOME, ORDER, LIMIT, FLOOR, lab, read_receipt, space

COLD = {R12:'fabdf121534c92b1c6ba6e8e7f88f74b7e1f3205e8e42b9db53651106586e842',
        R13:'d23bc73e2f173f6df54f71786ac81ed4fc230586c98d8936eb1c245e677a35dc'}


def compare(version, prefix, proof, allocated, peak):
    stages = record('enhanced',version)['stages']
    ceiling = LIMIT-2-FLOOR
    need = {R12:5723,R13:5724}[version]
    for row in stages.values():
        if row['peak']+row['margin']!=ceiling:
            raise ValueError('wrong conservative limit')
    margin = stages['no_release']['margin']
    if (margin>=0 or margin+need!=stages['conditional_restore']['margin']
            or prefix['version']!=version or prefix['until']!=proof['until']
            or prefix['returned']!=need or allocated!=prefix['before']
            or prefix['after']!=allocated-need or allocated>stages['before_release']['peak']
            or prefix['directory_clusters']<=0):
        raise ValueError('missing early return or wrong inventory')
    if type(peak)!=int or not allocated<=peak<=stages['conditional_restore']['peak']:
        raise ValueError('restore allocation outside predicted bounds')
    return dict(unit_bytes=512,conservative_limit=ceiling,no_release_margin=margin,
                first_complete_return=prefix['until'],before=allocated,after=prefix['after'],
                returned=need,predicted_margin=margin+need,observed_peak=peak,
                observed_margin=ceiling-peak)


def run(version,cycle='cycle1',repeat=None):
    if not __debug__ or version not in COLD:
        raise ValueError('only pinned PC install chains')
    folder,_,origin,_ = audit_start('enhanced',version,cycle)
    if folder.resolve(strict=True)!=folder:
        raise ValueError('unrecognized PC chain')
    cold,pin = read_receipt(folder,'install-cold','enhanced',version)
    verify_origin(cold,origin)
    check_install_pin(cycle,pin,COLD[version],repeat)
    assert cold['install-cold']['cold_menu'] is True
    assert cold['install-cold']['raw']==cold['install-applied']['raw']
    assert cold['install-cold']['app_count']==125 and not cold['install-cold']['overlay_sectors'][0]
    previous = cold
    last = cold['install-cold']['raw']['owned']*512
    for step in ORDER[3:5]:
        row,digest = read_receipt(folder,step,'enhanced',version)
        assert {k:v for k,v in row.items() if k!=step}==previous
        phase = row[step]
        cap = folder/step/'capacity.json'
        assert cap.resolve(strict=True)==cap
        budget = space(json.loads(cap.read_bytes())['0'],phase['budget']['0'],last)
        last = budget['final']
        journal = folder/step/'writes.bin'
        assert journal.resolve(strict=True)==journal
        with lab.read_share(journal):
            assert lab.file_hash(journal)==phase['pin']
        if step=='restore-prepared':
            assert phase['marker']=='01' and phase['app_count']==125
            assert last==budget['initial']+512
        previous = row
    assert step=='restore-applied' and (version!=R12 or digest==R12_PIN)
    assert phase['app_count']==119 and phase['raw']['differing']==0 and phase['marker'] is None
    assert last==phase['raw']['owned']*512 and phase['release']['trace']==phase['tail']['trace']
    prefix,counts = inspect(version,digest,cycle)
    assert len(counts)==120
    result = compare(version,prefix,phase['release'],budget['initial']//512,budget['peak']//512)
    return dict(version=version,physical=False,release=False,cold_install=pin,
                **({'cycle':2,'first_return':origin} if origin else {}),
                applied=digest,space=result,events=phase['release']['events'],
                cold_return_checked=False)


if __name__=='__main__':
    if len(sys.argv) not in (2,4):raise ValueError('revision required')
    print(json.dumps(run(*sys.argv[1:]),indent=2,allow_nan=False))
