"""OASIS A007 UTC integration trial. Unenrolled, PC only."""
from hashlib import sha256
from oasis30_cycle import REAR_ROOT, REAR_PINS, REAR_MANIFEST, lab
from oasis30_package import package, rebuild
from oasis32_av import DRIVER
from oasis34_package import REAR

ROOT = lab.WORK/'astra35'
DLL = ROOT/'auth-worker/i30usb.dll'
PIN = '33ca8c560d06e6e31ec2c8891392f0d8e1a52497f4f80bdd992ff82dcc72445c'
DEST = ROOT/'A007-UTC-PC-ONLY-HOLD'


def main():
    if not __debug__:
        raise ValueError('requires assertions')
    assert lab.file_hash(REAR_ROOT/'manifest.json') == REAR_MANIFEST
    assert sha256(DLL.read_bytes()).hexdigest() == PIN
    result, expected = rebuild(REAR_ROOT, REAR_PINS, DRIVER, REAR[DRIVER], PIN, DLL)
    package(DEST, 'GD13MY.KOR.SOP.00.061.A007', result, expected, REAR_PINS, {DRIVER:PIN})


if __name__ == '__main__':
    main()
