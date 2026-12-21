"""Build SW46 in a fresh local directory. Keep the A009 toolchain artifacts immutable."""
import json
import os
import subprocess as sp
import sys
from build_gates43 import WORK, build

HOME=WORK/'astra46'
CC=os.environ['GD13MY_HOME_CC']
ELF=CC.replace('gcc.exe','readelf.exe')


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2 or not sys.argv[1].isalnum():raise ValueError('fresh ID')
    folder=HOME/sys.argv[1]
    folder.mkdir()
    result=build('sw_decode_bench',folder,bench44=True,bench46=True)
    attrs=sp.check_output([ELF,'-A',folder/'sw46.elf']).decode()
    assert 'Tag_ABI_enum_size: int' in attrs and 'Tag_ABI_PCS_wchar_t: 4' in attrs
    (folder/'abi.json').write_text(json.dumps(result,indent=2)+'\n')
