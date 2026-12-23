"""Render the actual ARM oscillator into a new local audition directory."""

import os
import sys
import wave
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
from subprocess import run
from tempfile import TemporaryDirectory

from unicorn import UC_ARCH_ARM, UC_MODE_ARM, Uc
from unicorn.arm_const import (
    UC_ARM_REG_LR,
    UC_ARM_REG_PC,
    UC_ARM_REG_R0,
    UC_ARM_REG_R1,
    UC_ARM_REG_SP,
)


def render(output, *, score67=False):
    root = Path(__file__).resolve().parents[1]
    cc = (
        Path(os.environ["LOCALAPPDATA"])
        / "i30-phase5-tools/arm-gnu-14.2/bin/arm-none-eabi-gcc.exe"
    )
    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        source, exe, binary = (
            tmp / name for name in ("play.c", "play.elf", "play.bin")
        )
        source.write_text(
            '#include "chime66.h"\nvoid play(unsigned flags,unsigned end){render66((int16_t*)0x40000,flags,end);}\n',
            encoding="ascii",
        )
        run(
            [
                cc,
                "-I",
                root / "src/ce/experiments",
                *(["-DOASIS_SCORE67"] if score67 else []),
                "-march=armv4t",
                "-marm",
                "-Os",
                "-nostartfiles",
                "-Wl,-e,play,-Ttext=0x10000",
                source,
                "-o",
                exe,
            ],
            check=True,
        )
        run(
            [cc.with_name("arm-none-eabi-objcopy.exe"), "-O", "binary", exe, binary],
            check=True,
        )
        entry = unpack_from("<I", exe.read_bytes(), 24)[0]
        output.mkdir(exist_ok=False)
        hashes = set()
        for theme in (0, 1):
            for end in (0, 1):
                cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
                cpu.mem_map(0x10000, 0x80000)
                cpu.mem_write(0x10000, binary.read_bytes())
                cpu.reg_write(UC_ARM_REG_SP, 0x80000)
                cpu.reg_write(UC_ARM_REG_LR, 0x30000)
                cpu.reg_write(UC_ARM_REG_R0, 16 + 8 * theme)
                cpu.reg_write(UC_ARM_REG_R1, end)
                cpu.emu_start(entry, 0x30000, count=24000000 if score67 else 12000000)
                if cpu.reg_read(UC_ARM_REG_PC) != 0x30000:
                    raise ValueError("render did not return")
                pcm = bytes(cpu.mem_read(0x40000, 115200))
                digest = sha256(pcm).hexdigest()
                if digest in hashes or not any(pcm):
                    raise ValueError("duplicate or empty cue")
                hashes.add(digest)
                path = output / (
                    f"theme{1 + theme}-{'goodbye' if end else 'welcome'}.wav"
                )
                with wave.open(str(path), "wb") as stream:
                    stream.setparams((2, 2, 48000, 28800, "NONE", "not compressed"))
                    stream.writeframes(pcm)
                with wave.open(str(path), "rb") as stream:
                    if stream.getnframes() != 28800 or stream.readframes(28800) != pcm:
                        raise ValueError("PCM readback")
                print(path.name, digest)


if __name__ == "__main__":
    render(Path(sys.argv[1]), score67=sys.argv[2:] == ["--score67"])
