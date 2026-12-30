"""Account for the guarded settings executable without writing an APP image."""
from hashlib import sha256
import json

from check146_budget import DOC, STAGES, clusters, charge
from oasis88_package import directory, PINS, ARCHIVE_NAMES, app_files, read


def launcher(profile):
    folder = directory(profile)
    pins = PINS[profile]
    raw = [(folder/name).read_bytes() for name in ('manifest.json', 'installed.json')]
    assert tuple(sha256(b).hexdigest() for b in raw) == pins
    files = json.loads(raw[0])['files']
    expected = tuple(files['gd13my/'+n.casefold()]['sha256'] for n in ARCHIVE_NAMES)
    pair = read(folder/'archive', expected)
    key = '/application/navi/i30aa.exe'
    exe, = [data for name, data in app_files(*pair) if name.casefold() == key]
    digest = sha256(exe).hexdigest()
    assert digest == json.loads(raw[1])[key]
    return dict(bytes=len(exe), sha256=digest)


def run():
    if not __debug__:
        raise ValueError('full checks required')
    installed = {edition: launcher(edition) for edition in ('base', 'enhanced')}
    assert installed['base'] == installed['enhanced']
    old = installed['enhanced']['bytes']
    previous = json.loads((DOC/'install146-budget.json').read_bytes())
    assert previous['stage_order'] == list(STAGES)
    base = previous['original_headroom_clusters']
    ui = previous['padded_ui_bytes']
    settings = json.loads((DOC/'settings153-arm.json').read_bytes())
    assert settings['arm'] and not settings['physical'] and settings['simulated_files']
    results = {}
    for kind, spec in settings['builds'].items():
        assert spec['pending_handoff'] and spec['routes'] == 2
        new = spec['bytes']
        # No credit for shrinking a file. Count each staging copy independently.
        growth = max(0, clusters(new)-clusters(old))
        for name in ('timing143-ten', 'timing144-fair'):
            row = previous['scenarios_clusters'][name]
            driver = row['driver_bytes']
            assert charge(base, driver, ui) == row['incremental']

            def balance(*copies):
                return [n-growth for n in charge(base, driver, ui, copies)]
            low = min(balance())
            assert low > 0 and min(balance(512*low)) == 0 and min(balance(512*low+1)) == -1
            assert min(balance(512*low-1, 1)) == -1
            results[kind+'-'+str(driver)] = dict(
                settings_bytes=new, driver_bytes=driver, added_clusters=growth,
                incremental=balance(), with_second_settings=balance(new),
                with_second_driver=balance(driver), max_extra_file_bytes=low*512)
    return dict(physical=False, installed=False, admission=False, verified_previous=installed,
                scope='enhanced model only', stage_order=STAGES, scenarios_clusters=results)


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
