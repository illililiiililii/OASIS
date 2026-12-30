"""Second guidance START on the same simulated connection with a failing output."""
import json
from check140_depth import AudioPreemption, DOC, one


def run():
    original = json.loads((DOC/'guidance154-pressure.json').read_bytes())
    assert original['complete'] == 35
    failure, = original['incomplete']
    arm = AudioPreemption()
    retry = one(arm, 10, 48, 'REJECT94', 5, video=True,
                boundary=True, long=True, slice154=True)
    assert retry == original['five_rejections']
    prior = one(arm, 10, 48, 'REJECT94', 99, boundary=True, long=True, slice154=True)
    assert prior == failure
    data = one(arm, 10, 48, 'REJECT94', 99, video='persistent163',
               boundary=True, long=True, slice154=True)
    trace = data.pop('second_fault')
    assert data == failure and data['unspent'] == 94 and not data['full']
    age, busy, left, lost, releases, video, credits, total = trace
    assert age == 272 and busy == 256 and left == 77
    assert lost == releases == 2 and video == 5 and not credits and total == 17
    return dict(physical=False, synthetic=True, decoder='stub', first_prompt=False,
                second_prompt=False, prior_ack=5, second_ack=credits, total_submitted=total,
                rejections=[5, 94-left], unspent=left, losses=lost, releases=releases,
                second_ms=age, second_busy_ms=busy, video_ack=video)


if __name__=='__main__':
    print(json.dumps(run(), indent=2))
