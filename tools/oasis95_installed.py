"""Live PC verification only. Load the menu-installed R17 without a PC decoder or overlay."""
from hashlib import sha256
import json


def select(edition,requested):
    # Explicit opt-in through the unchanged local launcher's desktop entry.
    if not requested:
        return edition
    if requested!='A011-R17' or edition!='r14-installed':
        raise ValueError('unexpected installed edition request')
    return 'r17-installed'


def validate(journals,app,record):
    from check_a011_r14 import PIN,DRIVER,NAV
    from check_oasis95_stage import PANEL,receipt,VERSION,RUN
    from check87_cycle import SEED
    current=receipt()
    phases=['install-prepared','install-applied','install-cold']
    if (not __debug__ or record['version']!=VERSION or record['physical'] is not False or
            record['profile']!='enhanced' or record['pins']!=current['pins'] or
            record['rollback_pins']!=current['rollback_pins'] or
            journals!=[SEED]+[(RUN/s/'writes.bin',record[s]['pin']) for s in phases]):
        raise ValueError('R17 normal menu history required')
    cold=record['install-cold']
    if (cold['cold_menu'] is not True or cold['marker'] is not None
            or cold['overlay_sectors'][:2]!=[0,0] or cold['settings_count']!=18
            or cold['app_count']!=126 or cold['raw']!=record['install-applied']['raw']
            or cold['media']['runs']!=[[14812,152767]]):
        raise ValueError('R17 cold restart required')
    if (len(app)!=126 or app.get(DRIVER)!=bytes.fromhex(PIN) or app.get(NAV)!=bytes.fromhex(PANEL)
            or any('i30-aare-' in k.casefold() for k in app)):
        raise ValueError('R17 receiver or navigation differs')
    data=json.dumps({k:v.hex() for k,v in app.items()},sort_keys=True,indent=2).encode()
    if sha256(data).hexdigest()!=current['pins'][1]:
        raise ValueError('R17 APP inventory differs')


def checked_app():
    from check_oasis95_stage import RUN
    from check89_live import chain
    from oasis92_verify import digest
    p=RUN/'install-cold.json'
    before=digest(p)
    journals,app=chain('a011r17-enhanced')
    validate(journals,app,json.loads(p.read_bytes()))
    if digest(p)!=before or any(digest(f)!=pin for f,pin in journals):
        raise ValueError('R17 journal changed')
    return journals,app
