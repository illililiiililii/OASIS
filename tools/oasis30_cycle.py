"""OASIS read-only A002 through A007 sources, disposable OEM WinCE journals only."""
import os
import json
import sys
import oasis26_oem as lab

ROOT = lab.WORK/'first-vehicle-sol-061-a002/INSTALL-HOLD'
PINS = ('f3df501a031e93ebde353edd872cd3a61ba92411ab97f9014b9988a6e375000c',
        '89ecd4c527cb4027597e9d2e37a283c887835efc2157c1ba1dac37873278d7bc')
MANIFEST = '2300d32d358ef9d796ac9dfff5f41d68826bca8d9dace6cf7713af247b3f2452'

A003_ROOT = lab.WORK/'astra30/A003-PC-ONLY-HOLD'
A003_PINS = ('49ab566ff9a343473adb1c85b0707b64e4608fe0fd4e3697d41311adcf49ed69',
             '6e639a2e8f5972c6de49fc5f053152d73751eaff004ea0a8d4f1ad71b717b759')
A003_MANIFEST = '6f3c34cb3020dbbd84a8b7a718c75d3aff688a7d1ed1b1dfd9ac813d96a41d3d'

A004_ROOT = lab.WORK/'astra32/A004-PC-ONLY-HOLD'
A004_PINS = ('e373adc186da0495ecb2e03f6a51608c48c7fc142504d0ba1244d21d4a9765c4',
             'c987786835119c1149ca8e0071e8b218d51e0b89a71b84b5e5fedeb2013e0a6a')
A004_MANIFEST = '11f091013fc51454ce59e7e5f859319a141c7c50c94c16234963f253da7cb85f'

WAKE_ROOT=lab.WORK/'astra32/A004-WAKE-PC-ONLY-HOLD'
WAKE_PINS=('568ce05cd782a3888d0b13fc234f2c3d5835f4cdaa6f3fcac0b35b8bf7b206ce',
           'd97ae0670e773ed7ce52566d4cf68b34c46144310a4e35106831d2e8061b7431')
WAKE_MANIFEST='80324e52e9af2bbfbad741edd4bd0eaee3e1ab53f6a1e3326438258caff5b00c'


AV_ROOT=lab.WORK/'astra32/A004-AV-PC-ONLY-HOLD'
AV_PINS=('f0cdf1cac223f8ca266a822c56f96a7aaed6f9cb79cfc1ef90707841f27baab3',
         '88687bc07b7ed8526837b8ceda150635c75e10fbe9841147d197ba7a94bb4a4c')
AV_MANIFEST='a2ef91479a994123e792f22510ac80861b77976b8557d23b1433b18aae41ed8b'


A005_ROOT=lab.WORK/'astra33/A005-PC-ONLY-HOLD'
A005_PINS=('9b98f595b6c10158dfbdb62392495ef50d7cc5c8e824b5beba7a151209dce93a',
           'a21c9a86a07ee7b6cfedbfe5790057653e9cc07282aa19e8f168ef34e839e179')
A005_MANIFEST='6d981f6054f6456f76606d7e4a8edc60823c98664d2e249686f3ab89e6e0f55a'


REAR_ROOT=lab.WORK/'astra34/A006-REAR-PC-ONLY-HOLD'
REAR_PINS=('47f0594f8e6f5515159cf5bb81e2a40895d55e73c9c2af998c7e8125eb05de38',
           '2a51d9e50f0db93dcef84f9932005a50c5432b7b0cea9397011f5d72e02b6a63')
REAR_MANIFEST='4e552f0dde79e47592fe50eb34de98762fada50a8cea455a9ad2272f1450f471'
A006_ROOT=lab.WORK/'astra34/A006-PC-ONLY-HOLD'
A006_PINS=('8fb2ee27fe7f49c0cf4d8e17efe790ea9f166d35e716698793c66b95174810f6',
           'ad1cbc761456c0943eb7c6a14586fa05e3e63e4c9e74f8343ecff2c88132e6e2')
A006_MANIFEST='edc71b996e14e3bc0f247db8b1a9c6cb19b74e007dadefa9ee24ffd45911a224'


UTC_ROOT=lab.WORK/'astra35/A007-UTC-PC-ONLY-HOLD'
UTC_PINS=('adfed7b8e7d595b21315789fa09973ffea90b475e4ba9b4c2c41202a7d063ef8',
          '3efb7abaf8b1d2160436f79524b65a4520bc20a2092612e78671a6380674c8f5')
UTC_MANIFEST='25e44081b3801e31a20001e309a3ad341a7eec2702ceef6f8ae554638f7fe664'


def main():
    candidate = sys.argv[1:] in (['A003'],['A004'],['A004-wake'],['A004-av'],['A005'],['A006'],['A006-rear'],['A007'])
    root_path, payloads, manifest = ROOT, PINS, MANIFEST
    if sys.argv[1:] == ['A007']:
        root_path, payloads, manifest = UTC_ROOT, UTC_PINS, UTC_MANIFEST
    elif sys.argv[1:] == ['A006-rear']:
        root_path, payloads, manifest = REAR_ROOT, REAR_PINS, REAR_MANIFEST
    elif sys.argv[1:] == ['A006']:
        root_path, payloads, manifest = A006_ROOT, A006_PINS, A006_MANIFEST
    elif sys.argv[1:] == ['A005']:
        root_path, payloads, manifest = A005_ROOT, A005_PINS, A005_MANIFEST
    elif sys.argv[1:] == ['A004-av']:
        root_path, payloads, manifest = AV_ROOT, AV_PINS, AV_MANIFEST
    elif sys.argv[1:] == ['A004-wake']:
        root_path, payloads, manifest = WAKE_ROOT, WAKE_PINS, WAKE_MANIFEST
    elif sys.argv[1:] == ['A004']:
        root_path, payloads, manifest = A004_ROOT, A004_PINS, A004_MANIFEST
    elif candidate:
        root_path, payloads, manifest = A003_ROOT, A003_PINS, A003_MANIFEST
    if not __debug__ or (len(sys.argv)!=1 and not candidate) or lab.disk_usage(lab.WORK).free<12*1024**3:
        raise ValueError('fresh offline trial only')
    lab.RUN=lab.WORK/('astra30/cycle-A003' if candidate else 'astra30/cycle')
    if root_path == UTC_ROOT:
        lab.RUN=lab.WORK/'astra35/cycle-A007'
    if root_path == A004_ROOT:
        lab.RUN=lab.WORK/'astra32/cycle-A004'
    if root_path == REAR_ROOT:
        lab.RUN=lab.WORK/'astra34/cycle-A006-rear'
    if root_path == A006_ROOT:
        lab.RUN=lab.WORK/'astra34/cycle-A006'
    if root_path == A005_ROOT:
        lab.RUN=lab.WORK/'astra33/cycle-A005'
    if root_path == AV_ROOT:
        lab.RUN=lab.WORK/'astra32/cycle-A004-av'
    if root_path == WAKE_ROOT:
        lab.RUN=lab.WORK/'astra32/cycle-A004-wake'
    cycle(root_path, payloads, manifest)


def cycle(root_path, payloads, manifest):
    if not __debug__ or lab.disk_usage(lab.WORK).free < 12*1024**3:
        raise ValueError('fresh offline trial only')
    assert lab.RUN.resolve()==lab.RUN
    lab.RUN.mkdir()
    lab.MANIFEST[root_path]=manifest
    assert lab.file_hash(lab.OPS)=='87ec907c7a2a806027b77f9e493d8f1b955c54ce88f63e5bbdb8fd4de0e9a302'
    assert lab.file_hash(lab.CLOCK)=='de47267a41d852c35871f4c6b45e0b4e4789f7e4c1915a2f584126e0540656e5'
    assert lab.file_hash(lab.REPLAY)=='02df2976336c6019bb46613fa91637b9f1224192607d85f1124c4df1e4c8a38c'
    assert lab.file_hash(lab.RESTORE_UI)=='9ea90acc2516045740071487acda4f0ddc8c6a5b469861d81bf96c3c49632ad9'
    os.environ.update(GD13MY_CLOCK_DLL=str(lab.CLOCK),GD13MY_OBSERVE_ROOT_STORE='1',
                      GD13MY_LOCAL_ROM=str(lab.BUILD.parent/'firmware/extracted/GD13MY/BSP/0002dfc7_kernel'))
    journals=[]
    def verify(label,restore=False):
        with lab.bind(root_path,manifest):
            result=lab.inspect(journals,restore,candidate=root_path/'USB/GD13MY',archive_pins=payloads)
        (lab.RUN/(label+'.json')).write_text(json.dumps(result,indent=2))
        print(label,result['members'],result['owned'],flush=True)
    lab.verify_stage(root_path)
    lab.verify_stage(lab.BACK)
    verify('initial')
    for name,root in [('install',root_path),('restore',lab.BACK)]:
        for step in ('prepared','applied','cold'):
            key=name+'-'+step
            lab.phase(key,journals,None if step=='cold' else step,root)
            if step!='prepared':
                verify(key,root==lab.BACK)
        lab.verify_stage(root)


if __name__=='__main__':
    main()
