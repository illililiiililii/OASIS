"""OASIS A004. OEM .061 APP only, no lab identity or emulator backend."""
from oasis30_package import rebuild, package, lab, DLL, PROVIDER
from oasis30_cycle import A003_ROOT, A003_PINS

DEST = lab.WORK/'astra32/A004-PC-ONLY-HOLD'
DRIVER = '/application/navi/i30usb.dll'
BEFORE = '06435408bb65fe8900771ba89b9ffcfe66aee6dee2d904b5321fb1bed0c367c6'
AFTER = '2e678310fb304bde146b8f78d67c78b63d2bbcaa3ed6cd2016d642a04bc94271'

if __name__=='__main__':
    result, expected = rebuild(A003_ROOT,A003_PINS,DRIVER,BEFORE,AFTER,DEST.parent/'mix-worker/i30usb.dll')
    assert expected[DLL]==PROVIDER
    package(DEST,'GD13MY.KOR.SOP.00.061.A004',result,expected,A003_PINS,{DRIVER:AFTER})
