"""Read-only cross-check for a closed R17 second-install stage. No physical grants."""
import json
import sys

from check_a011_lineage import prefix, read_receipt, verify_origin
from check_a011_user_data import audit_volumes
from check_oasis95_return import COLD, ORDER, lab, require_first
from check_oasis95_stage import RUN, VERSION


def checked_stage(stage, row, first):
    if (not __debug__ or stage not in ORDER[:3] or row['settings_count'] != 18 or
            row['overlay_sectors'][1] or row['app_count'] != first[stage]['app_count'] or
            row['marker'] != first[stage]['marker']):
        raise ValueError('wrong repeated installation step')
    if stage == 'install-prepared':
        return
    raw = row['raw']
    if ((raw['stage'], raw['members'], raw['owned'], raw['differing']) !=
            ('apply', 126, 319749, 18) or row['media']['runs'] != [[14812, 152767]]):
        raise ValueError('unexpected repeat volume or media placement')
    if stage == 'install-applied':
        info = row['completion']
        if (info['commands'] != row['tail']['deleted'] + info['post_marker'] or
                info['post_marker'] != len(row['tail']['steps']) or
                info['freed_per_fat'] != [row['tail']['backup_clusters']]*2):
            raise ValueError('incomplete marker cleanup')
    elif row['cold_menu'] is not True or row['overlay_sectors'][0]:
        raise ValueError('second cold boot not verified')


def audit(last):
    if not __debug__ or last not in ORDER[:3]:
        raise ValueError('R17 second install only')
    dest = RUN.with_name(VERSION+'-enhanced-cycle2')
    first = require_first()
    journals, proof = prefix(dest, 'enhanced', VERSION)
    assert proof['receipt'] == COLD
    sequence = [('seed', None)] + [('cycle1/'+k, first[k]) for k in ORDER]
    previous = None
    stages = {}
    for step in ORDER[:ORDER.index(last)+1]:
        current, pin = read_receipt(dest, step, 'enhanced', VERSION)
        verify_origin(current, proof)
        if previous is not None:
            assert previous == {k:v for k,v in current.items() if k != step}
        assert pin != lab.file_hash(RUN/(step+'.json'))
        row = current[step]
        checked_stage(step, row, first)
        journals.append((dest/step/'writes.bin', row['pin']))
        sequence.append((step, row))
        summary = dict(receipt=pin, journal=row['pin'], count=row['app_count'],
                       marker=row['marker'], screen=lab.file_hash(dest/step/'oem.png'))
        if 'budget' in row:
            summary['app_budget'] = row['budget']['0']
        if 'completion' in row:
            summary.update(completion=row['completion'], media=row['media'])
        if step == 'install-cold':
            for k in ('raw', 'media'):
                assert row[k] == current['install-applied'][k]
        stages[step] = summary
        previous = current
    result = audit_volumes(dest, journals, sequence, VERSION, 'install', pin, 'cycle2',
                           proof, pin if last == 'install-cold' else None)
    assert lab.file_hash(dest/(last+'.json')) == pin
    return dict(retained=result, stages=stages, last_verified=last, physical=False,
                release=False, second_restore=False, power_off_permission=False)


if __name__ == '__main__':
    step, = sys.argv[1:]
    print(json.dumps(audit(step), indent=2))
