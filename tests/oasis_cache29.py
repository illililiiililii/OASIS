"""Bounded .061 direct-import audit. No claims about transitive kernel behavior."""
from pathlib import Path
import json
import pefile
from oasis_vid24_static import checked, EXPORTS, VID

BRIDGE = '4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae'
SYMBOLS = 'e8cb936e83fbe24ef921fd6079d35b50f0ad69b2b485a75b4a4a3e6aebc80336'


def run():
    root = Path('D:/GD13MY-Dev-Interim')
    rom = Path('D:/gd13my-h264-neon/build/ti-codec-static/rom')
    ce = json.loads(checked(root/'Tools/phase1-rom.json', EXPORTS))
    ddk = json.loads(checked(root/'Workspace/stock-accel/symbols.json', SYMBOLS))
    names = {'coredll.dll': {r['ordinal']:r['name'] for r in ce['modules']['coredll.dll']['exports']},
             'ceddk.dll': {int(k):v[1] for k,v in ddk['modules']['NK/module/ceddk.dll']['exports'].items()}}
    cache = {'CacheRangeFlush','CacheSync','FlushInstructionCache'}
    if not cache.issubset(names['coredll.dll'].values()):
        raise ValueError('incomplete export table')
    for file, digest, count in [('videodev.dll',VID,39),('dsp_bridge.dll',BRIDGE,45)]:
        pe = pefile.PE(data=checked(rom/file,digest))
        rows = [(m.dll.decode().lower(), i.ordinal) for m in pe.DIRECTORY_ENTRY_IMPORT for i in m.imports]
        imports = [names[m][ordinal] for m,ordinal in rows]
        if len(rows)!=count or not all(imports) or cache.intersection(imports):
            raise ValueError(file)
        ddk_calls = {names[m][n] for m,n in rows if m=='ceddk.dll'}
        expected = {'MmMapIoSpace','MmUnmapIoSpace','StallExecution'} if file=='dsp_bridge.dll' else set()
        if ddk_calls!=expected:
            raise ValueError(ddk_calls)
        print(file, count, 'direct imports; no named cache API;', sorted(ddk_calls))


if __name__ == '__main__':
    run()
