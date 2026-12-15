"""OASIS isolated bounded STOP trial with low-volume touch timing markers."""
import shutil
import sys
from tempfile import TemporaryDirectory
from pathlib import Path
import build_ff10 as b

ROOT=Path(__file__).resolve().parents[1]
OUT=b.WORK/'oasis-phone17'

if __name__=='__main__':
    if sys.argv[1:] not in ([], ['grace19c']):
        raise ValueError('expected grace19c or no arguments')
    if sys.argv[1:]:
        OUT=b.WORK/'oasis-phone19c'
    with TemporaryDirectory(dir=b.WORK) as tmp:
        root=Path(tmp)
        src=root/'src/ce'
        shutil.copytree(ROOT/'src/ce',src)
        (root/'tests').mkdir()
        shutil.copy(ROOT/'tests/ff10_ce.inc',root/'tests')
        b.patch(src/'ce_aa_projection.c',[
            ('uint32_t return15_tick;', 'uint32_t return15_tick, trace17;'),
            ('video->pointer_down = action != I30_TOUCH_UP;', r'''video->pointer_down = action != I30_TOUCH_UP;
    if (action == I30_TOUCH_UP) {
        video->trace17 = 6;
        OutputDebugStringW(L"OASIS17 UP sent\r\n");
    } else if (action == I30_TOUCH_DOWN)
        OutputDebugStringW(L"OASIS17 DOWN sent\r\n");'''),
            ('uint32_t session = video->session;',r'''uint32_t session = video->session;
    if (video->trace17)
        OutputDebugStringW(L"OASIS17 packet\r\n");'''),
            ('    return acknowledged;',r'''    if (acknowledged && video->trace17) {
        --video->trace17;
        OutputDebugStringW(L"OASIS17 ACK sent\r\n");
    }
    return acknowledged;'''),
            ('    I30_STAGE_BEGIN(dd_copy_tick, video->diag);',r'''    if (video->trace17)
        OutputDebugStringW(L"OASIS17 DD copy\r\n");
    I30_STAGE_BEGIN(dd_copy_tick, video->diag);'''),
            ('    video->ddraw_attempted = result == 1;',r'''    if (video->trace17 && result == 1)
        OutputDebugStringW(L"OASIS17 DD accepted\r\n");
    video->ddraw_attempted = result == 1;''')])
        if sys.argv[1:]:
            for name in ('ce_aa_native_display.cpp','ce_aa_projection.c'):
                unit=src/name
                unit.write_bytes(b'#define OASIS_GRACE19 1\n'+unit.read_bytes())
            h=src/'pack17.h'
            h.write_bytes(b'#define OASIS_WORD17 1\n'+(ROOT/'tests/pack17.h').read_bytes())
            b.patch(src/'ce_aa_native_display.cpp',[
                ('#include "ce_aa_ddraw.h"', '#include "ce_aa_ddraw.h"\n#include "pack17.h"'),
                ('I30DdrawPack pack = nullptr;', 'I30DdrawPack pack = oasis_pack17;'),
                ('    state->touch_head = state->touch_count = 0;',r"""    if (state->touch_pressed || state->touch_count)
        OutputDebugStringW(L"OASIS19 reset\r\n");
    state->touch_head = state->touch_count = 0;"""),
                ('            handle_touch(window, state, message, detail);',r"""            if (message != wm_mousemove)
                OutputDebugStringW(message == wm_lbuttondown ? L"OASIS19 window down\r\n" : L"OASIS19 window up\r\n");
            handle_touch(window, state, message, detail);""")])
            unit=src/'ce_aa_native_display.cpp'
            data=unit.read_text()
            idx=data.index('    handle_touch(window, state, message, detail);', data.index('extern "C" int I30RouteProjectionTouch'))
            unit.write_text(data[:idx]+r"""    if (message != wm_mousemove)
        OutputDebugStringW(message == wm_lbuttondown ? L"OASIS19 route down\r\n" : L"OASIS19 route up\r\n");
"""+data[idx:])
        diag=src/'ce_aa_field_diag.c'
        s=diag.read_text()
        begin=s.index('static const CE_WCHAR log_path')
        helpers=s[s.index('static char *append_text'):s.index('static void write_records')]
        tail=s[s.index('static char *append_event'):]
        diag.write_text(s[:begin]+(ROOT/'tests/uart17.inc').read_text()+'\n'+helpers+tail)
        b.OUT=OUT
        b.build.ROOT=root
        b.compile_test('return16')
