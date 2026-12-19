"""OASIS A005 PC-only update from pinned A004-AV, retaining OEM .061."""
from oasis30_package import package, rebuild, lab
from oasis30_cycle import AV_ROOT, AV_PINS
from oasis32_av import NEW, DRIVER

PIN = '453a45d9f53b56223a7f607bca035927fb5b0f218e107c01c69ee953e808d6c6'
BASE = lab.WORK/'astra33'
BINARY = BASE/'pair-worker/i30usb.dll'
ROOT = BASE/'A005-PC-ONLY-HOLD'


def main():
    if not __debug__ or BINARY.stat().st_size != 230400:
        raise ValueError('Requires asserted device build')
    result, expected = rebuild(AV_ROOT, AV_PINS, DRIVER, NEW[DRIVER], PIN, BINARY)
    package(ROOT, 'GD13MY.KOR.SOP.00.061.A005', result, expected, AV_PINS, {DRIVER: PIN})


if __name__ == '__main__':
    main()
