"""Read-only cross-check for a closed R17 second-cycle stage. No physical grants."""
import json
import sys

from check_a011_lineage import prefix, read_receipt, verify_origin
from check_a011_user_data import audit_volumes
from check_oasis95_return import COLD, ORDER, lab, require_first
from check_oasis95_stage import RUN, VERSION
from oasis_a011_release import require_side93


SECOND_INSTALL = '2ab37fbee86a10f97a825d4e5f1cc438c4e5890a4213ca6782edf92956ece11c'


def checked_stage(stage, row, first):
    if (not __debug__ or stage not in ORDER or row['settings_count'] != 18 or
            row['overlay_sectors'][1] or row['app_count'] != first[stage]['app_count'] or
            row['marker'] != first[stage]['marker']):
        raise ValueError('wrong repeated installation step')
    if stage.endswith('-prepared'):
        return
    raw = row['raw']
    expected = (('rollback', 119, 322419, 0) if stage.startswith('restore-')
                else ('apply', 126, 319749, 18))
    if ((raw['stage'], raw['members'], raw['owned'], raw['differing']) !=
            expected or row['media']['runs'] != [[14812, 152767]]):
        raise ValueError('unexpected repeat volume or media placement')
    if stage == 'restore-applied':
        release = row['release']
        require_side93(release['events'])
        last = max(max(e['fat1'], e['fat2']) for e in release['events'].values())
        if (release['until'] != last or last >= row['tail']['deleted'] or
                release['trace'] != row['tail']['trace']):
            raise ValueError('inconsistent second release')
    if stage.endswith('-applied'):
        info = row['completion']
        if (info['commands'] != row['tail']['deleted'] + info['post_marker'] or
                info['post_marker'] != len(row['tail']['steps']) or
                info['freed_per_fat'] != [row['tail']['backup_clusters']]*2):
            raise ValueError('incomplete marker cleanup')
    elif row['cold_menu'] is not True or row['overlay_sectors'][0]:
        raise ValueError('second cold boot not verified')


def audit(last):
    if not __debug__ or last not in ORDER:
        raise ValueError('R17 second cycle only')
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
            assert pin == SECOND_INSTALL
        if step == 'restore-applied':
            assert lab.file_hash(dest/step/'oem.mmc') == row['release']['trace']
            summary['released_clusters'] = sum(v['clusters'] for v in row['release']['events'].values())
            summary['released_files'] = len(row['release']['events'])
        if step.endswith('-cold'):
            for k in ('raw', 'media'):
                assert row[k] == current[step.replace('-cold', '-applied')][k]
        stages[step] = summary
        previous = current
    result = audit_volumes(dest, journals, sequence, VERSION, last.split('-')[0], pin, 'cycle2',
                           proof, SECOND_INSTALL if 'install-cold' in stages else None)
    report = dict(retained=result, stages=stages, last_verified=last, physical=False,
                  release=False, second_restore=(last == 'restore-cold'), power_off_permission=False)
    if last == 'restore-cold':
        from check_oasis93_retention import transaction
        from check_oasis93_completion import inspect_trace
        from check_oasis95_stage import UP, receipt
        installed = UP/'installed.json'
        assert lab.file_hash(installed) == receipt()['pins'][1]
        app = json.loads(installed.read_bytes())
        assert lab.file_hash(installed) == receipt()['pins'][1]
        assert len(journals) == 13 and journals[-2][1] == current['restore-applied']['pin']
        folder = dest/'restore-applied'
        report['transaction'] = transaction(folder, journals[:-2], current['restore-applied'], app)
        report['window'] = inspect_trace(current, 'restore', journals[:-1], folder/'oem.mmc')
    assert lab.file_hash(dest/(last+'.json')) == pin
    return report


if __name__ == '__main__':
    step, = sys.argv[1:]
    print(json.dumps(audit(step), indent=2))
