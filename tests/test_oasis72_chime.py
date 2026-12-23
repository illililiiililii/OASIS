"""Actual read66/store66 compiled for ARM. Only registry and ownership are mocked."""

import os
import subprocess
import unittest
from pathlib import Path
from struct import unpack_from
from tempfile import TemporaryDirectory

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_PC, UC_ARM_REG_SP

STUB = r"""
#include <stdint.h>
typedef unsigned U,H;
typedef unsigned short W;
static struct { uint8_t tones; } settings55;
static volatile U persisted, regtype, bytes, block, writes;
#define REG_DWORD 4
#define HOME_USER_REGISTRY 0
#define startup_key 0
#define C66_MASK 63
#define RegOpenKeyExW(a,b,c,d,k) (*(k)=1,0)
#define RegCreateKeyExW(a,b,c,d,e,f,g,k,i) (*(k)=1,0)
#define RegCloseKey(k) 0
#define RegQueryValueExW(a,b,c,t,v,n) (*(t)=regtype,*(n)=bytes,*(v)=persisted,block==3?2:0)
#define RegSetValueExW(a,b,c,d,v,n) (writes++,persisted=*(v)+(block==4),0)
static int owns55(void){return block!=1;}
static int save_guard62(void){return block!=2;}
"""
CHECK = r"""
unsigned check(void){
    regtype=4;bytes=4;block=3;
    if(read66(0)!=0)return 1;
    block=0;
    for(U i=0;i<64;++i){
        if(!store66(i))return 2;
        settings55.tones=0;
        int restored=read66(-1);
        if(restored!=(int)i)return 3;
        settings55.tones=restored;
    }
    block=1;if(store66(0))return 4;
    block=2;if(store66(0))return 5;
    block=0;persisted=64;if(read66(0)!=-1)return 6;
    persisted=4;if(store66(1))return 7;
    bytes=2;if(read66(0)!=-1)return 8;
    bytes=4;regtype=1;if(read66(0)!=-1)return 9;
    regtype=4;persisted=63;if(store66(64)||writes!=64)return 10;
    block=4;if(store66(1)||settings55.tones!=63)return 11;
    return 0;
}
"""


class Chime72(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("GD13MY_HOME_CC"), "ARM compiler")
    def test_reopen(self):
        source = (
            Path(__file__).resolve().parents[1] / "src/ce/experiments/tones66.h"
        ).read_text(encoding="utf8")
        functions = source[
            source.index("static const W key66") : source.index(
                "typedef struct { WAVEHDR"
            )
        ]
        self.run_arm(STUB + functions + CHECK)

    def run_arm(self, program):
        cc = Path(os.environ["GD13MY_HOME_CC"])
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "unit.c").write_text(program, encoding="utf8")
            subprocess.run(
                [
                    cc,
                    "-fshort-wchar",
                    "-marm",
                    "-march=armv4t",
                    "-Os",
                    "-nostdlib",
                    "-Wl,-e,check,-Ttext=0x10000",
                    "unit.c",
                    "-o",
                    "unit.elf",
                ],
                cwd=root,
                check=True,
            )
            subprocess.run(
                [
                    cc.with_name("arm-none-eabi-objcopy.exe"),
                    "-O",
                    "binary",
                    "unit.elf",
                    "unit.bin",
                ],
                cwd=root,
                check=True,
            )
            cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
            cpu.mem_map(0x10000, 0x30000)
            cpu.mem_write(0x10000, (root / "unit.bin").read_bytes())
            cpu.mem_map(0x4dd000, 0x1000)
            cpu.mem_map(0x7ba000, 0x1000)
            cpu.reg_write(UC_ARM_REG_SP, 0x3F000)
            cpu.reg_write(UC_ARM_REG_LR, 0x3FFF0)
            cpu.emu_start(
                unpack_from("<I", (root / "unit.elf").read_bytes(), 24)[0],
                0x3FFF0,
                count=100000,
            )
            self.assertEqual(cpu.reg_read(UC_ARM_REG_PC), 0x3FFF0)
            self.assertEqual(cpu.reg_read(UC_ARM_REG_R0), 0)

    @unittest.skipUnless(os.environ.get("GD13MY_HOME_CC"), "ARM compiler")
    def test_map_clock_ownership(self):
        source = (
            Path(__file__).resolve().parents[1] / "src/ce/gd13my_home.c"
        ).read_text(encoding="utf8")
        begin = source.index("typedef struct { unsigned app, window, slot, minute; } ClockBinding72;")
        functions = source[begin:source.index("#endif", begin)]
        self.run_arm(r"""
typedef unsigned CE_HANDLE;
static struct { unsigned active, settings_open, clock_settings; } home_state;
static volatile unsigned minute, shot, win, camera, allowed, calls, wrong;
#define stock_home_active_shot() shot
#define stock_home_current_window() win
#define stock_camera_active() camera
#define display_allowed(x) allowed
static unsigned minute63(void) { return minute; }
#define OutputDebugStringW(x) ((void)0)
#define APP (*(void *volatile *)0x4dd88c)
#define PEER (*(void *volatile *)0x7baa64)
""" + functions + r"""
ClockBinding72 binding72;
void update_map_time72(void *app, unsigned slot, unsigned screen) {
    calls++;
    if(app!=APP || slot!=27 || screen!=12)wrong++;
    tick72();
}
unsigned check(void) {
    APP=PEER=(void *)0x11110000;
    minute=1439; win=42; shot=12; allowed=1;
    learn72(APP,~0U,12); tick72();
    if(binding72.window)return 1;
    learn72(APP,27,12); tick72();
    minute=1440; tick72();
    minute=0; camera=1; tick72(); camera=0;
    home_state.active=1; tick72(); home_state.active=0;
    home_state.settings_open=1; tick72(); home_state.settings_open=0;
    home_state.clock_settings=1; tick72(); home_state.clock_settings=0;
    allowed=0; tick72(); allowed=1;
    shot=11; tick72(); shot=12;
    win=43; tick72(); win=42;
    PEER=0; tick72(); PEER=APP;
    if(calls)return 2;
    tick72(); tick72();
    if(calls!=1)return 3;
    APP=PEER=(void *)0x22220000; minute=1; tick72();
    if(calls!=1)return 4;
    learn72(APP,27,12); minute=2; tick72();
    return wrong || calls!=2 ? 5 : 0;
}
""")
