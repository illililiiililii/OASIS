"""Correlate R14 PC HOLD evidence. No staging, phone or storage-device access."""
from hashlib import sha256
import json
import sys

from check_a011_readback import DOC, R14, PROFILES, record, REVISIONS
from check_a011_r14 import PIN, DRIVER


def review():
    if not __debug__ or sys.argv[1:]:
        raise ValueError('fixed local R14 evidence only')
    pins = {}

    def load(name):
        path = DOC/'oasis91'/('a011-r14-'+name+'.json')
        raw = path.read_bytes().replace(b'\r\n', b'\n')
        data = json.loads(raw)
        assert data['release'] is False and data.get('version', R14) == R14
        assert data.get('physical', False) is False and data.get('phone', False) is False
        pins[name] = sha256(raw).hexdigest()
        return data

    roles = load('inventory')['roles']
    assert len(roles) == 4 and all(v['files'] == 44 for v in roles.values())
    preflight = load('phone-preflight')
    assert preflight['driver'] == PIN and not preflight['desktop_compatible']
    for p in PROFILES:
        assert record(p, R14)['files'][DRIVER] == PIN
        assert preflight['profiles'][p]['identity_files'] == 0

    first = load('c1-restore')
    second = load('c2-restore')
    assert second['origin'] == first['rows'][-1]['receipt']
    markers, menus, camera, partial, polls = [], [], [], [], []
    maps = set()
    for i, (cycle, names) in enumerate(((first, ('enhanced26', 'undo-camera')),
                                        (second, ('reinstall26', 'repeat-undo-camera'))), 1):
        rows = cycle['rows']
        assert cycle['cycle'] == 'cycle'+str(i) and cycle['profile'] == 'enhanced'
        assert [v['app_count'] for v in rows] == [119,125,125,125,119,119]
        user = load('c%d-user' % i)
        assert user['receipt'] == rows[-1]['receipt'] and user['profile_retained']
        assert user['map_files'] == 914 and user['map_bytes'] == 3346862982
        maps.add(user['map_partition_sha256'])
        assert len(user['history']) == 1+6*i
        for state in user['history'].values():
            assert not state['map_overlay'] and state['both_fats_equal'] and state['files'] == 18
        for j, name in enumerate(names):
            prepared, applied, cold = rows[3*j:3*j+3]
            assert prepared['verified'] == 44
            assert applied['volume_sha256'] == cold['volume_sha256']
            if (i,j) == (1,0):
                # This specific installation preceded the extra controller barrier.
                assert 'terminal_poll' not in cold and cold['completion']['commands'] == 3230
                assert cold['pin'] == 'cad232c27377aa6da7a76516544d7abb5e90b1e2e9f202314e43c7e91ad64dd6'
            else:
                assert cold['terminal_poll']['writes'] == cold['completion']['commands']
                assert cold['terminal_poll']['ticks'] > cold['completion']['confirmed']
            polls.append('terminal_poll' in cold)
            markers.append(applied['completion']['post_marker'])
            menus.append(cold['completion']['later_writes'])
            report = load(name)
            row = report['observation']
            assert row['files'] == cold['app_count'] and row['runs'] == applied['media']['runs']
            assert row['physical'] is False and row['map_ready'] and row['returned']
            assert (row['full']['warning'], row['full']['guide']) == (8005,15218)
            stock, _, event = report['milestones_32768hz']
            if not camera:
                camera.append(stock)
            assert stock == camera[0] and event['lcd_pairs'] == 64
            assert event['full'] - stock['full'] == report['delta_ticks']['full']
            assert event['first8'] == row['first8'] == report['copy']['verdict']
            assert event['black_dma'] == row['black_dma']
            assert row['first']['tick'] == event['image']
            assert row['full']['tick'] == event['full'] == event['warning'] == event['guide']
            assert event['key'] == row['key'] and event['returned']
            assert not report['partial'] and event['image'] == event['full']
            camera.append(event)
            partial.append(report['partial'])
    assert len(maps) == 1 and markers == [21,21,19,23] and menus == [20,26,24,44]
    assert all(v['full'] < camera[0]['full'] and v['first8'] == 'pass' for v in camera[1::2])
    assert all(v['full'] > camera[0]['full'] and v['first8'] != 'pass' for v in camera[2::2])

    repeat = load('repeat-rear-set')
    assert repeat['returns'] == [r['rows'][-1]['receipt'] for r in (first, second)]
    assert [r['events'] for r in repeat['cases']] == camera[::2]
    assert [r['suffix_model']['observed'] for r in repeat['cases']] == [0,89,252]
    assert all(r['suffix_model']['exact_sequence'] for r in repeat['cases'])
    aa = load('aa2233')
    assert aa['cold'] == first['rows'][2]['pin'] and aa['receiver'] == 'temporary laboratory'
    route = aa['route']
    assert route['same_session'] and route['aa_return'] and route['focus'] == [1,2,1]
    for n in (8,64):
        proof = route['camera'][str(n)]
        assert proof['ok'] and proof['numbers'] == list(range(n))
    tuner = load('tuner2238')['report']
    assert tuner['same_session'] and tuner['video_ack'] == aa['exact_565'] == tuner['exact_565'] == 42
    assert tuner['guide'] == aa['guide'] == 12
    assert load('bound-session')['public_driver'] == PIN
    return dict(version=R14, physical=False, release=False, status='PC-HOLD',
                inventory=REVISIONS[R14], input_sha256_lf=pins, normal_cycles=2,
                post_marker=markers, post_menu=menus, terminal_poll=polls, map_partition=maps.pop(),
                ticks_per_second=32768, camera=camera, partial_by_phase=partial, virtual_phone_only=True)


if __name__ == '__main__':
    print(json.dumps(review(), indent=2, allow_nan=False))
