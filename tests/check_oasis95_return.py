"""Anchor the exact first R17 normal-menu restoration before any repeat."""
import json
from check_oasis95_stage import RUN,receipt
from check_a011_cycle import ORDER,lab


COLD='6cc0e9a57a41348cbb832d226f5cc4f3a841da51a8877485d7ff3dc2608bdae4'


def verified_first(row,pin):
    first=receipt()
    if not __debug__ or pin!=COLD or any(row[k]!=first[k] for k in
        ('version','profile','pins','rollback_pins','physical')) or 'first_return' in row:
        raise ValueError('wrong first R17 restore')
    cold=row['restore-cold']
    if (cold['cold_menu'] is not True or cold['marker'] is not None or cold['settings_count']!=18 or
            cold['overlay_sectors'][:2]!=[0,0] or cold['media']['runs']!=[[14812,152767]] or
            cold['app_count']!=119 or cold['raw']['members']!=119 or cold['raw']['differing'] or
            cold['raw']!=row['restore-applied']['raw'] or cold['media']!=row['restore-applied']['media']):
        raise ValueError('incomplete R17 return')


def require_first():
    path=RUN/'restore-cold.json'
    if path.resolve(strict=True)!=path:raise ValueError('redirected receipt')
    with lab.read_share(path):
        row=json.loads(path.read_bytes())
        verified_first(row,lab.file_hash(path))
        for step in ORDER:
            p=RUN/step/'writes.bin'
            if p.resolve(strict=True)!=p or lab.file_hash(p)!=row[step]['pin']:
                raise ValueError('wrong first-cycle journal')
        return row
