"""Offline RC5-only ARM probes. No running WinCE, guest system calls or device."""
from hashlib import sha256
from struct import pack, unpack_from
from pathlib import Path
import sys
import pefile
from unicorn import Uc, UC_MODE_ARM, UC_ARCH_ARM
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_R0
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
import test_gd13my_home_arm as lab
from av10_keep import PINS, REF, load, app_files
from home14_observe import SITES, attach, decode


def require(condition, name):
    if not condition:
        raise ValueError(name)


def publisher(pe):
    cls = lab.AvBridgeArmTests
    cls.pe = pe
    names = {v: k for k, v in lab.rom_exports(Path(lab.EXPORTS)).items()}
    cls.imports = {names[imp.ordinal]: imp.address for imp in pe.DIRECTORY_ENTRY_IMPORT[-1].imports}
    av = cls()
    av.setUp()
    rows = []
    attach(av.cpu, rows.append, lab.word)
    av.source = 0
    av.sample(9450, [0]*6)
    require(rows[-2:] == [dict(event="publish", band=0, source=0), dict(event="queued", ok=True)],
            "unknown did not deliver zero")
    require(any(r.get("device_id") == 0 for r in rows), "device")
    av.source = 0x81
    av.sample(0, [0]*6)
    require(rows[-1] == dict(event="valid", ok=False), "invalid FM")
    av.routes["PostMessageW"] = lambda: 0
    av.sample(9450, [0]*6)
    require(rows[-1] == dict(event="queued", ok=False), "failed post")
    av.routes["PostMessageW"] = av.post
    av.sample(9450, [0]*6)
    require(rows[-2:] == [dict(event="publish", band=129, source=0), dict(event="queued", ok=True)],
            "retry")
    av.source = 0xad
    av.sample(0, [0]*6)
    require(rows[-2] == dict(event="publish", band=0, source=5), "BT")
    av.cpu.mem_write(lab.STACK+8, pack("<I", lab.PANEL+1))
    av.sample(0, [0]*6)
    require(rows[-1] == dict(event="matched", matched=False), "owner mismatch")
    av.cpu.mem_write(lab.STACK+8, pack("<I", 0))
    av.sample(0, [0]*6)
    require(rows[-1] == dict(event="owner", ok=False), "owner lost")
    print("publisher", rows)


def mapping(pe):
    cls = lab.HomeArmTests
    cls.pe = pe
    nav = cls()
    nav.setUp()
    rows = []
    attach(nav.cpu, rows.append, lab.word)
    nav.test_open_home_waits_for_late_stock_av_without_reopening()
    require(rows == [dict(event="map_handle", ok=False), dict(event="map_handle", ok=True),
                     dict(event="existing", ok=True), dict(event="view", ok=True),
                     dict(event="listener", ok=True), dict(event="requested", ok=True)], "late mapping")
    print("mapping", rows)


def consumer(pe):
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(0x10000, pe.OPTIONAL_HEADER.SizeOfImage)
    for s in pe.sections:
        cpu.mem_write(0x10000+s.VirtualAddress, s.get_data())
    state = lab.word(cpu, 0xc69830)
    cpu.mem_write(state + 8, pack("<I", lab.PANEL))
    rows = []
    attach(cpu, rows.append, lab.word)
    for controls, sample, band, source in ((0, 0, 0, 0), (0, 0x810000, 0, 0),
                                           (0, 0x810000 | 9450, 129, 0), (0x500, 0, 0, 5)):
        cpu.reg_write(UC_ARM_REG_SP, lab.STACK + 0x1000)
        for i, value in enumerate((lab.PANEL, 0x8051, sample, controls)):
            cpu.reg_write(UC_ARM_REG_R0 + i, value)
        cpu.emu_start(0xc6889c, 0xc68928, count=100)
        require(rows[-1] == dict(event="accepted", band=band, source=source), "consumer")
    print("consumer", rows)


if __name__ == "__main__":
    pair = load(REF)
    require(tuple(sha256(x).hexdigest() for x in pair) == PINS, "archive")
    files = dict(app_files(*pair))
    av = pefile.PE(data=files[lab.AV_EXE])
    nav = pefile.PE(data=files[lab.NAVI_EXE])
    for pc, (name, a, b) in SITES.items():
        pe = av if pc < 0x100000 else nav
        actual = unpack_from("<II", pe.get_data(pc - 0x10000, 8))
        require(actual == (a, b), (name, actual))
        require(decode(None, pc, lambda _, at: a if at == pc else b ^ 1) is None, "wrong image")
    getter = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    getter.mem_map(0x10000, 0x100000)
    getter.mem_write(0xaf690, pack("<II", *SITES[0xaf690][1:]))
    getter.reg_write(UC_ARM_REG_R0+3, 0x211c8)
    getter.mem_write(0x211c8, pack("<IIII", 0xe59f3004, 0xe5930008, 0xe1a0f00e, 0x2812c))
    for source in (0xffffffff, 0x81):
        getter.mem_write(0x28134, pack("<I", source))
        require(decode(getter, 0xaf690, lab.word) == dict(
            event="getter", device_id=source, target=0x211c8), "getter")
    getter.mem_write(0x211d4, pack("<I", 0x28130))
    require(decode(getter, 0xaf690, lab.word) is None, "wrong object")
    publisher(av)
    mapping(nav)
    consumer(nav)
