"""Execute the PC-only synchronous overlay send block with scripted WinCE replies."""
from pathlib import Path
import os
import subprocess
import tempfile

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR, UC_ARM_REG_SP

source = (Path(__file__).resolve().parents[1]/'src/ce/ce_aa_projection.c').read_text()
begin = source.index('    int result = SendMessageW(window, I30_DDRAW_COPY_MESSAGE')
end = source.index('    I30_STAGE_END(dd_send_tick', begin)
program = r"""
#define I30_VID1_STREAM23
#define I30_DDRAW_UYVY_TAG 1
#define SendMessageW(...) (++calls == success ? 1 : refused)
#define i30_projection_surface() (elapsed_ms < lose)
#define IsWindowVisible(w) (elapsed_ms < hide)
#define FindWindowW(...) (elapsed_ms < replace)
#define OutputDebugStringW(...) ((void)0)
#define Sleep(ms) (elapsed_ms += (ms))
static int drive(int success, int refused, int lose, int hide, int replace, int tag, int active)
{
    int elapsed_ms = 0, calls = 0, window = 1;
    struct {int ddraw_attempted;} actual = {active}, *video = &actual;
""" + source[begin:end] + r"""
    return calls * 10000 + elapsed_ms * 10 + result;
}
#define TEST(expected, ...) if (drive(__VA_ARGS__) != (expected)) return __LINE__
__attribute__((section(".text.entry"))) int run(void)
{
    TEST(10001, 1,0,999,999,999,1,0);
    TEST(31281, 3,0,999,999,999,1,0);
    TEST(52561, 5,0,999,999,999,1,0);
    TEST(52560, 6,0,999,999,999,1,0);
    TEST(9999,  3,-1,999,999,999,1,0);
    TEST(10000, 3,0,999,999,999,0,0);
    TEST(10000, 3,0,999,999,999,1,1);
    TEST(-1, 3,0,80,999,999,1,0);
    TEST(-1, 3,0,999,128,999,1,0);
    TEST(-1, 3,0,999,999,64,1,0);
    return 0;
}
"""
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root/'retry.c').write_text(program)
    (root/'test.ld').write_text('SECTIONS { . = 0x10000; .text : { *(.text.entry) *(.text*) } }')
    subprocess.run([os.environ['GD13MY_HOME_CC'], '-march=armv4t', '-marm', '-O0', '-nostdlib',
                    '-Ttest.ld', 'retry.c', '-o', 'retry.elf'], cwd=root, check=True)
    objcopy = Path(os.environ['GD13MY_HOME_CC']).with_name('arm-none-eabi-objcopy.exe')
    subprocess.run([objcopy, '-O', 'binary', 'retry.elf', 'retry.bin'], cwd=root, check=True)
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(0x10000, 0x20000)
    cpu.mem_write(0x10000, (root/'retry.bin').read_bytes())
    cpu.reg_write(UC_ARM_REG_SP, 0x30000)
    cpu.reg_write(UC_ARM_REG_LR, 0x20000)
    cpu.emu_start(0x10000, 0x20000)
    if cpu.reg_read(UC_ARM_REG_R0):
        raise RuntimeError('failed generated C line '+str(cpu.reg_read(UC_ARM_REG_R0)))
    print('10 scripted ARM overlay retry checks passed')
