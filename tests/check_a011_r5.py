"""R5 comparisons. Keep the R4 exact timing baseline separately executable."""
from hashlib import sha256
import json

from check_a011_pair import R5,PROJECTION_PIN
from check_a011_source import ROOT,UNIT
from check_a011_handoff import candidate,reference,suite,verify_routes
from check_a011_partial import checked,run


def verify(*args):
    baseline=json.loads(json.dumps(suite(*args)))
    previous=reference('bt-return')['r2']
    assert baseline['paths']==previous['paths']
    assert baseline['regression205']==previous['regression205']
    no_error,blocked=baseline['pressure']
    assert no_error==previous['pressure'][0]
    prior=previous['pressure'][1]
    for key in ('denied','rejected_acks','worker_closed','resources_released','video','video_acks','guide_acks'):
        assert blocked[key]==prior[key]
    assert blocked['denied']==99 and 0<len(blocked['losses'])<=len(prior['losses'])
    assert blocked['accepted'][1]<=prior['accepted'][1] and blocked['accepted'][2]<=prior['accepted'][2]
    route=verify_routes(baseline,*args)
    old=reference('r4-handoff')['session']
    assert route|{'pressure':old['pressure']}==old
    partial=checked(run,*args)
    assert json.loads(json.dumps(partial))==reference('r5-pressure')['cases']
    return dict(route=route,ownership=True,bt_paths=len(baseline['paths']),partial_cases=len(partial))


if __name__=='__main__':
    if not __debug__ or sha256((ROOT/UNIT).read_bytes().replace(b'\r\n',b'\n')).hexdigest()!=PROJECTION_PIN[R5]:
        raise ValueError('unreviewed input')
    print(json.dumps(candidate(verify),indent=2,allow_nan=False))
