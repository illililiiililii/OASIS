"""Build a local APP trial with a navigation-owned WinCE home panel."""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import pack, pack_into, unpack_from
import subprocess
from tempfile import TemporaryDirectory

from elftools.elf.elffile import ELFFile
import pefile

from build_ce_minimal import align
from inspect_ce_pe import rom_exports
from probe_gd13my_native_layout import SEALED
from retheme_gd13my_gcf import (
    ARCHIVE_NAMES, AV, NAV, NAVI_EXE, app_files, repack, validate_output_scope,
)

AV_EXE = '/Application/Av/GDdmedia.exe'
SRC = Path(__file__).resolve().parents[1] / 'src/ce'
API = (
    'GetModuleHandleW', 'GetForegroundWindow', 'RegisterClassW', 'CreateWindowExW',
    'DefWindowProcW', 'DestroyWindow', 'InvalidateRect', 'BeginPaint', 'EndPaint',
    'OutputDebugStringW', 'CreateEventW', 'GetLastError',
    'WaitForSingleObject', 'CloseHandle', 'FindWindowW', 'GetClientRect',
    'ClientToScreen', 'SetWindowPos', 'CreateSolidBrush', 'CreateFontIndirectW',
    'SelectObject', 'DeleteObject', 'FillRect', 'DrawTextW', 'SetBkMode', 'SetTextColor',
    'DispatchMessageW', 'GetParent', 'GetWindowThreadProcessId', 'GetTickCount',
    'CreateFileMappingW', 'MapViewOfFile', 'UnmapViewOfFile',
    'InterlockedExchange', 'InterlockedCompareExchange',
    'CreateRectRgn', 'CombineRgn', 'SetWindowRgn', 'GetTextExtentExPointW', 'PostMessageW',
    'RegOpenKeyExW', 'RegCreateKeyExW', 'RegQueryValueExW', 'RegSetValueExW', 'RegCloseKey',
    'CreateFileW', 'ReadFile', 'WriteFile', 'FlushFileBuffers', 'DeleteFileW', 'MoveFileW', 'StretchDIBits',
)


def branch(src, dest):
    delta = dest - src - 8
    if delta % 4 or not -(1 << 25) <= delta < 1 << 25:
        raise ValueError('ARM branch is out of range')
    return 0xea000000 | ((delta // 4) & 0xffffff)


def build_text(compiler, address, api_slots, sources, symbols, entries, assets=None, *, native_clock=False, media_lab=False, bt_lab=False):
    imports = []
    # Only the isolated PC56 observer needs room for extra reason strings.
    # The branch preserves LR, the common tail retains ARM/Thumb interworking.
    trace = 'trace100' in symbols
    if trace:
        imports.extend(('.Ldispatch100:', 'ldr ip, [ip]', 'bx ip'))
    for name, slot in api_slots.items():
        imports.extend((f'.global {name}', f'{name}:', f'ldr ip, ={slot}'))
        imports.extend(('b .Ldispatch100', '.ltorg') if trace else
                       ('ldr ip, [ip]', 'bx ip', '.ltorg'))
    with TemporaryDirectory(prefix='gd13my-home-') as temp:
        work = Path(temp)
        asm = work / 'imports.S'
        if assets:
            imports.append('.section .rodata')
            for symbol, pixels in assets.items():
                asset = work / (symbol + '.bin')
                asset.write_bytes(pixels)
                imports.extend(('.balign 4', f'.global {symbol}', f'{symbol}:',
                                f'.incbin "{asset.as_posix()}"'))
        asm.write_text('.syntax unified\n.arm\n.text\n' + '\n'.join(imports), encoding='ascii')
        linker = work / 'home.ld'
        linker.write_text('ENTRY(_start)\nSECTIONS { . = ' + hex(address) +
                          '; .text : { *(.entry) *(.text*) *(.rodata*) } }', encoding='ascii')
        image = work / 'home.elf'

        command = [str(compiler), '-marm', '-march=armv4t', '-Os', '-Wall', '-Wextra',
                   '-Werror', '-ffreestanding', '-fshort-wchar', '-fno-unwind-tables',
                   '-fno-asynchronous-unwind-tables', '-nostdlib', '-static',
                   *(str(SRC / file) for file in sources), str(asm), '-lgcc',
                   '-Wl,-T,' + str(linker), '-o', str(image)]
        command += [f'-Wl,--defsym={name}={value:#x}' for name, value in symbols.items()]
        if assets and 'coast54' in assets:
            command.append('-DOASIS_HOME54')
        if 'bt85' in symbols: command.append('-DOASIS_BT85')
        if 'bt61' in symbols:
            command.append('-DOASIS_BT61')
        if 'backup75' in symbols: command.append('-DOASIS_BACKUP75')
        if 'dispatch14' in symbols: command.append('-DOASIS_PC_DISPATCH14')
        if 'stock_warning14' in symbols: command.append('-DOASIS_PC_REAR14')
        if 'rear_fill81' in symbols: command.append('-DOASIS_REAR81')
        if 'rear_resume80' in symbols: command.append('-DOASIS_PAINT80')
        if 'intent83' in symbols: command.append('-DOASIS_INTENT83')
        if 'recheck83' in symbols: command.append('-DOASIS_RECHECK83')
        if 'guard84' in symbols: command.append('-DOASIS_GUARD84')
        if 'media85' in symbols: command.append('-DOASIS_MEDIA85')
        if 'radio91' in symbols: command.append('-DOASIS_RADIO91')
        if 'open92' in symbols: command.append('-DOASIS_OPEN92')
        if 'open79' in symbols: command.append('-DOASIS_OPEN79')
        if 'last85' in symbols: command.append('-DOASIS_LAST85')
        if 'post86' in symbols: command.append('-DOASIS_POST86')
        if 'station87' in symbols: command.append('-DOASIS_STATION87')
        if 'rejoin87' in symbols: command.append('-DOASIS_REJOIN87')
        if 'expose87' in symbols: command.append('-DOASIS_EXPOSE87')
        if 'repaint87' in symbols: command.append('-DOASIS_REPAINT87')
        if 'folder88' in symbols: command.append('-DOASIS_FOLDER88')
        if 'menupaint87' in symbols: command.append('-DOASIS_MENUPAINT87')
        if 'renderer89' in symbols: command.append('-DOASIS_RENDER89')
        if 'sibling89' in symbols: command.append('-DOASIS_SIBLING89')
        if 'session89' in symbols: command.append('-DOASIS_SESSION89')
        if 'soundcard89' in symbols: command.append('-DOASIS_SOUNDCARD89')
        if 'player89' in symbols: command.append('-DOASIS_PLAYER89')
        if 'status92' in symbols: command.append('-DOASIS_STATUS92')
        if 'route96' in symbols: command.append('-DOASIS_ROUTE96_VIEW')
        if 'card96' in symbols: command.append('-DOASIS_CARD96')
        # PC55 and its diagnostic variant. Limit duplication of small functions to retain the existing
        # eight-sector growth bound of the checked PC54 navigation image.
        if trace: command.append('-DOASIS_TRACE100')
        if 'panel103' in symbols: command.append('-DOASIS_PANEL103')
        if 'lab94' in symbols: command.append('-DOASIS_LAB94')
        if 'archive94' in symbols: command.append('-DOASIS_ARCHIVE94')
        if 'persist94' in symbols: command.append('-DOASIS_PERSIST94')
        if 'footer174' in symbols: command.append('-DOASIS_FOOTER174')
        if 'witness108' in symbols: command.append('-DOASIS_WITNESS108')
        if 'reentry110' in symbols: command.append('-DOASIS_REENTRY110')
        if 'retire112' in symbols: command.append('-DOASIS_RETIRE112')
        if 'fresh113' in symbols: command.append('-DOASIS_FRESH113')
        if 'controls111' in symbols: command.append('-DOASIS_CONTROLS111')
        if 'next99' in symbols: command.extend(('-DOASIS_NEXT99', '-fno-inline-small-functions'))
        if 'sample89' in symbols: command.append('-DOASIS_SAMPLE89')
        if 'links85' in symbols: command.append('-DOASIS_LINKS85')
        if 'route84' in symbols: command.append('-DOASIS_ROUTE84')
        if 'switch82' in symbols: command.append('-DOASIS_SWITCH82')
        if 'launch81' in symbols: command.append('-DOASIS_LAUNCH81')
        if 'media81' in symbols: command.append('-DOASIS_MEDIA81')
        if 'refresh80' in symbols: command.append('-DOASIS_REFRESH80')
        if 'snapshot80' in symbols: command.append('-DOASIS_SNAPSHOT80')
        if 'bound79' in symbols: command.append('-DOASIS_BOUND79')
        if 'touch78' in symbols: command.append('-DOASIS_TOUCH78')
        if 'route78' in symbols: command.append('-DOASIS_ROUTE78')
        if 'fixture78' in symbols: command.append('-DOASIS_FIXTURE78')
        if 'media77' in symbols: command.append('-DOASIS_MEDIA77')
        if 'review76' in symbols: command.append('-DOASIS_REVIEW76')
        if 'map65' in symbols:
            command.append('-DOASIS_MAP65')
            if symbols['map65'] in (2,3,4,5,6,7,8,9,10,11,12): command.append('-DOASIS_RETURN65')
            if symbols['map65'] in (3,4,5,6,7,8,9,10,11,12): command.append('-DOASIS_CHIME66')
            if symbols['map65'] in (4,5,7,9,10,11): command.append('-DOASIS_SCORE67')
            if symbols['map65'] in (5,6,7,8,9,10,11,12): command.append('-DOASIS_QUICK68')
            if symbols['map65'] in (9,10): command.append('-DOASIS_TIME71')
            if symbols['map65']==10: command.append('-DOASIS_TIME72')
            if symbols['map65'] in (11,12): command.append('-DOASIS_MAPCLOCK72')
            if symbols['map65']==7: command.append('-DOASIS_ROUTE70')
            if symbols['map65'] in (6,8,12): command.append('-DOASIS_PAIR70')
        if 'map64' in symbols:
            command.append('-DOASIS_MAP64')
        if 'settings63' in symbols:
            command.append('-DOASIS_SETTINGS63')
        if 'stock_menu_resume62' in symbols:
            command.append('-DOASIS_HOME62')
        if 'home61' in symbols:
            command.append('-DOASIS_HOME61')
        if 'home60' in symbols:
            command.append('-DOASIS_HOME60')
        if 'home59' in symbols:
            command.append('-DOASIS_HOME59')
        if 'home58' in symbols:
            command.append('-DOASIS_HOME58')
        if 'home56' in symbols:
            command.append('-DOASIS_HOME56')
        if 'native55' in symbols:
            command.append('-DOASIS_NATIVE55')
        if 'settings55' in symbols:
            command.append('-DOASIS_HOME55')
        if native_clock:
            command.append('-DI30_NATIVE_CLOCK')
        if bt_lab:
            command.append('-DOASIS_BT_LAB')
        if media_lab:
            command.append("-DOASIS_MEDIA_LAB")
        subprocess.run(command, check=True, timeout=60)
        with image.open('rb') as stream:
            elf = ELFFile(stream)
            if 'media77' in symbols and any(s['sh_size'] and s['sh_flags'] & 3 == 3
                                            for s in elf.iter_sections()):
                raise ValueError('Home only copies text; mutable state must use the reserved data block')
            symtab = elf.get_section_by_name('.symtab')
            sites = {name: symtab.get_symbol_by_name(name)[0]['st_value']
                     for name in entries}
            return elf.get_section_by_name('.text').data(), sites


def append_code(stock, compiler, exports, apis, sources, stock_symbols, state_name, hooks, section_names,
                state_bytes=128, code_span=0x4000, assets=None, native_clock=False, media_lab=False, bt_lab=False, native55=False, home56=False, home58=False, home59=False, home60=False, home61=False, home62=False):
    # These sealed EXEs load at their stock preferred base. The CE loader fills only the new IAT.
    pe = pefile.PE(data=stock)
    hdr = pe.OPTIONAL_HEADER
    base = hdr.ImageBase
    offset = pe.sections[-1].get_file_offset() + 40
    if (base != 0x10000 or offset + 80 > pe.sections[0].PointerToRawData or
            any(stock[offset:offset+80])):
        raise ValueError('Unexpected sealed application PE')
    code_rva = hdr.SizeOfImage
    data_rva = code_rva + code_span
    desc = b''.join(item.struct.__pack__() for item in pe.DIRECTORY_ENTRY_IMPORT)
    directory_size = len(desc) + 40
    lookup = data_rva + directory_size
    iat = lookup + (len(apis) + 1) * 4
    state = base + iat + (len(apis) + 1) * 4
    ordinal_table = b''.join(pack('<I', 0x80000000 | exports[s]) for s in apis) + bytes(4)
    desc += pack('<5I', lookup, 0, 0, pe.DIRECTORY_ENTRY_IMPORT[0].struct.Name, iat) + bytes(20)
    imports = desc + ordinal_table * 2 + bytes(state_bytes)
    slots = {name: base + iat + 4*i for i, name in enumerate(apis)}
    symbols = {**stock_symbols, state_name: state}
    if native_clock:
        symbols.update(clock_command_entries=state+192, clock_command_map=state+192+0x360)
    if 'FindFirstStore' in slots:
        assert native_clock and state_bytes>=192+0x368+64
        symbols.update(settings55=state+192+0x368)
        if native55: symbols.update(native55=1)
        if home61: symbols.update(home61=1)
        if home60: symbols.update(home60=1)
        if home59: symbols.update(home59=1)
        if home58: symbols.update(home58=1)
        if home56: symbols.update(home56=1)
    if symbols.get('map65') in (11,12):
        symbols['binding72']=state+state_bytes
        imports+=bytes(16)
    if 'touch78' in symbols:
        assert symbols.get('map65')==12 and ('fixture78' not in symbols or 'refresh80' in symbols)
        symbols['touch78']=state+state_bytes+16
        imports+=bytes(8)
    if 'session89' in symbols:
        assert 'touch78' in symbols and 'fixture78' not in symbols
        assert base+data_rva+len(imports)==state+state_bytes+24
        symbols['session89']=state+state_bytes+24
        imports+=bytes(44 if 'reentry110' in symbols else 28)
    if 'fixture78' in symbols:
        assert symbols.get('map65')==12
        # Allocate the test publisher after all production state including touch78.
        fixture = base + data_rva + len(imports)
        if fixture != state+state_bytes+16+(8 if 'touch78' in symbols else 0):
            raise ValueError('fixture state overlaps retained bindings')
        symbols['fixture78']=fixture
        symbols['phase78']=fixture+16
        imports+=bytes(20)
    code, sites = build_text(compiler, base + code_rva, slots, sources, symbols,
                             tuple(symbol for _, _, symbol in hooks), assets, native_clock=native_clock, media_lab=media_lab, bt_lab=bt_lab)
    if len(code) > data_rva - code_rva:
        raise ValueError('Home code overlaps data')
    result = bytearray(stock)
    for address, original, symbol in hooks:
        pos = pe.get_offset_from_rva(address - base)
        if unpack_from('<I', stock, pos)[0] != original:
            raise ValueError(f'Unexpected stock instruction at {address:#x}')
        pack_into('<I', result, pos, branch(address, sites[symbol]))
    code_size, data_size = (align(len(blob), hdr.FileAlignment) for blob in (code, imports))
    for i,(name,rva,blob,raw,flags) in enumerate((
            (section_names[0], code_rva, code, code_size, 0x60000020),
            (section_names[1], data_rva, imports, data_size, 0xc0000040))):
        start = align(len(result), hdr.FileAlignment)
        pack_into('<8s6I2HI', result, offset+i*40, name, len(blob), rva, raw, start, 0, 0, 0, 0, flags)
        result.extend(bytes(start-len(result)) + blob + bytes(raw-len(blob)))
    pack_into('<II', result, hdr.DATA_DIRECTORY[1].get_file_offset(), data_rva, directory_size)
    pack_into('<H', result, pe.FILE_HEADER.get_field_absolute_offset('NumberOfSections'), len(pe.sections)+2)
    for field,value in (('SizeOfCode',hdr.SizeOfCode+code_size),
                        ('SizeOfInitializedData',hdr.SizeOfInitializedData+data_size),
                        ('SizeOfImage',align(data_rva+len(imports),hdr.SectionAlignment))):
        pack_into('<I', result, hdr.get_field_absolute_offset(field), value)
    return bytes(result)


def coast54():
    # Bottom-up RGB565 runs for a single 352x128 WinCE DIB. No PNG decoder on CE.
    from itertools import groupby
    from PIL import Image
    with Image.open(SRC/'art54/coast.png') as image:
        assert image.size == (352,128)
        pixels=image.convert('RGB').load()
        words=[((r>>3)<<11)|((g>>2)<<5)|(b>>3) for y in reversed(range(128))
               for x in range(352) for r,g,b in (pixels[x,y],)]
    return b''.join(pack('<HH',len(list(run)),v) for v,run in groupby(words)) + bytes(4)


def coast103():
    # No quantization changes. Fail if the approved art no longer fits.
    from struct import iter_unpack
    runs=list(iter_unpack('<HH',coast54()))
    if runs.pop()!=(0,0) or len(runs)!=8548 or sum(n for n,_ in runs)!=352*128:
        raise ValueError('unexpected Home backdrop')
    if not all(1<=n<=255 for n,_ in runs):
        raise ValueError('invalid byte run')
    return b''.join(pack('<H',v) for _,v in runs)+bytes(n for n,_ in runs)


HOME54_API=API+('LoadLibraryW','GetProcAddressW','GetFileAttributesW','LocalAlloc','LocalFree')


HOME55_API=HOME54_API+('FindFirstStore','FindNextStore','FindCloseStore','CeGetVolumeInfoW',
                       'CreateThread','GetExitCodeThread','GlobalMemoryStatus')


NATIVE55_API=HOME55_API+('GetCapture','WindowFromPoint','GetKeyState')


def patch_navigation(stock, compiler, exports, *, native_clock=False, home54=False, home55=False, native55=False, home56=False, home58=False, home59=False, home60=False, home61=False, home62=False, home63=False, map64=False, map65=False):
    sample89=map65==51
    witness108=map65==58
    archive94=map65 in (65,66)
    persist94=map65 in (66,67)
    lab94=map65==65 or persist94
    footer174=map65==64 or lab94
    fresh113=map65==63 or footer174
    retire112=map65==62 or fresh113
    reentry110=map65 in (59,60) or retire112
    controls111=map65 in (60,61) or retire112
    panel103=map65==57 or witness108 or reentry110 or controls111
    trace100=map65==56 or panel103
    next99=map65==55 or trace100
    card96=map65==54 or next99
    route96=map65==53 or card96
    status92=map65==52 or route96
    player89=map65==50 or sample89 or status92
    folder88=map65==45 or player89
    sibling89=map65==47
    soundcard89=map65==49 or player89
    session89=map65==48 or soundcard89
    renderer89=map65==46 or sibling89 or session89
    menupaint87=map65==44 or folder88 or renderer89
    repaint87=map65==43 or menupaint87
    expose87=map65==42 or repaint87
    rejoin87=map65==41 or expose87
    station87=map65==40 or rejoin87
    post86=map65==39 or station87
    last85=map65==37 or post86
    links85=map65 in (36,37) or post86
    if links85: map65=31
    route84=map65 in (31,32)
    switch82=map65 in (29,32)
    intent83=map65 in (30,31,32)
    launch81=map65==28 or switch82 or intent83
    if launch81: map65=26 if switch82 else 25
    media81=map65 in (25,26)
    refresh80=map65 in (23,24,25,26)
    snapshot80=map65 in (22,23,24,25,26)
    bound79=map65 in (19,20,21,22,23,24,25,26)
    touch78=map65==18 or bound79
    route78, fixture78 = map65 in (16,17,18,19,20,21,22,23,24,25,26), map65 in (17,24,26)
    media77 = map65 == 15 or route78
    review76 = map65 in (14, 15) or route78
    backup75 = map65 in (13, 14, 15) or route78
    if backup75:
        map65 = 12  # reuse the clock, shortcut and approved chime configuration
    if map65 and not map64: raise ValueError("65 requires map64 ownership")
    if map64 and not home63: raise ValueError("64 entry requires integrated 63 settings")
    if home63 and not home62: raise ValueError("Integrated settings require home62")
    if home62 and not home61: raise ValueError('62 requires 61')
    if home61 and not home60: raise ValueError('61 requires enhanced product info')
    if home60 and not home59: raise ValueError('60 requires enhanced Home')
    if home59 and not home58: raise ValueError('59 requires enhanced Home')
    if home58 and not home56: raise ValueError('58 requires enhanced Home')
    if home56 and not native55: raise ValueError('enhanced 56 requires the native menu')
    if native55 and not home55: raise ValueError('native menu requires home55')
    if home55 and not (home54 and native_clock):
        raise ValueError("55 requires the joined navigation layout")
    from gd13my_home_faces import home_face_assets

    pe = pefile.PE(data=stock)
    if pe.sections[-2].Name.rstrip(bytes(1)) != b'.i30nav':
        raise ValueError('Existing native menu patch is required')
    menu = pe.OPTIONAL_HEADER.ImageBase + pe.sections[-2].VirtualAddress
    hooks = ((0xab8d8, branch(0xab8d8, menu), '_start'), (0x17ddfc, 0xe1a07002, 'home_viewport'),
             (0xab51c, 0xe5992004, 'home_preprocess'))
    clock_symbols = {}
    if native_clock:
        hooks += ((0xb3fc4, 0xe3a00dba, 'clock_list_alloc'),
                  (0x47bfc, 0xe5952044, 'clock_list_append'),
                  (0x48280, 0xeb0005bb, 'clock_list_paint'),
                  (0xf65a0, 0xe59f0000, 'i30_home_clock_message_map'))
        clock_symbols = {'stock_clock_alloc_resume': 0xb3fc8, 'stock_clock_append_resume': 0x47c00,
                         'stock_clock_paint_resume': 0x48284,
                         'stock_clock_refresh_selection': 0x49974, 'stock_clock_set_caption': 0x3af24,
                         'stock_clock_set_state': 0x1918c, 'stock_clock_other_map': 0x301de0,
                         'stock_clock_other_commands': 0x43acf8}
    assets = {**home_face_assets(),'coast54':coast103() if panel103 else coast54()} if home54 else home_face_assets()
    if home63:
        from home_clock63 import clock_assets
        assets.update(clock_assets())
        # Only the .061 legacy Other-tab branch, never the real AA menu.
        entry = pe.sections[-2].PointerToRawData + 564
        if stock[entry:entry+16] != bytes.fromhex('65005be30000000a520000eabcc0d9e1'):
            raise ValueError('Unknown legacy settings branch')
        # Fall through to the existing resume branch for SHOT_NMN09 too.
        stock = stock[:entry+4] + pack('<I', 0xe1a00000) + stock[entry+8:]
        clock_symbols.update(settings63=1)
        if map64: clock_symbols.update(map64=1)
        if map65: clock_symbols.update(map65=int(map65))
        if backup75: clock_symbols.update(backup75=1)
        if media77: clock_symbols.update(media77=1)
        if route78: clock_symbols.update(route78=1)
        if touch78: clock_symbols.update(touch78=1)
        if bound79: clock_symbols.update(bound79=1)
        if snapshot80: clock_symbols.update(snapshot80=1)
        if last85: clock_symbols.update(last85=1)
        if post86: clock_symbols.update(post86=1)
        if station87: clock_symbols.update(station87=1)
        if rejoin87: clock_symbols.update(rejoin87=1)
        if expose87: clock_symbols.update(expose87=1)
        if repaint87: clock_symbols.update(repaint87=1)
        if folder88: clock_symbols.update(folder88=1)
        if menupaint87: clock_symbols.update(menupaint87=1)
        if renderer89: clock_symbols.update(renderer89=1)
        if sibling89: clock_symbols.update(sibling89=1)
        if session89: clock_symbols.update(session89=1)
        if soundcard89: clock_symbols.update(soundcard89=1)
        if player89: clock_symbols.update(player89=1)
        if status92: clock_symbols.update(status92=1)
        if route96: clock_symbols.update(route96=1)
        if card96: clock_symbols.update(card96=1)
        if next99: clock_symbols.update(next99=1)
        if trace100: clock_symbols.update(trace100=1)
        if panel103: clock_symbols.update(panel103=1)
        if witness108: clock_symbols.update(witness108=1)
        if reentry110: clock_symbols.update(reentry110=1)
        if retire112: clock_symbols.update(retire112=1)
        if fresh113: clock_symbols.update(fresh113=1)
        if archive94: clock_symbols.update(archive94=1)
        if lab94: clock_symbols.update(lab94=1)
        if persist94: clock_symbols.update(persist94=1)
        if footer174: clock_symbols.update(footer174=1)
        if controls111: clock_symbols.update(controls111=1)
        if sample89: clock_symbols.update(sample89=1)
        if links85: clock_symbols.update(links85=1)
        if route84: clock_symbols.update(route84=1)
        if switch82: clock_symbols.update(switch82=1)
        if launch81: clock_symbols.update(launch81=1)
        if intent83: clock_symbols.update(intent83=1)
        if media81: clock_symbols.update(media81=1)
        if refresh80: clock_symbols.update(refresh80=1)
        if fixture78: clock_symbols.update(fixture78=1)
        if review76: clock_symbols.update(review76=1)
        if map65 in (11,12):
            hooks += ((0x19208,0xe92d47f0,'bind72'),)
            clock_symbols.update(update71_back=0x1920c)
        if map65==10:
            hooks += ((0x2840d8,0xe59fc004,'disarm72'),(0x2840f8,0xe59fc004,'arm72'))
        if map65 in (9,10):
            hooks += ((0x8bfe4,0xe92d4070,'clock72' if map65==10 else 'timer71'),(0x19208,0xe92d47f0,'update71'),
                      (0x18ee4,0xe92d4030,'refresh71'))
            clock_symbols.update(timer71_back=0x8bfe8,update71_back=0x1920c,refresh71_back=0x18ee8)
    if home62:
        hooks += ((0xe36b4,0xe92d4070,'menu62'),)
        clock_symbols.update(stock_menu_resume62=0xe36b8)
    imports = NATIVE55_API if native55 else HOME55_API if home55 else HOME54_API if home54 else API
    if home62:
        imports = NATIVE55_API + ('SendMessageW', 'GetWindow', 'IsWindowVisible')
    if home63:
        imports += ('GetSystemTime',)
    if reentry110:
        imports += ('IsWindow',)
    if panel103:
        imports += ('CreateCompatibleDC','CreateCompatibleBitmap','DeleteDC','BitBlt')
    if map65 in (6,8,12):
        from oasis70_bank import APPROVED, bank
        assets['pair70']=bank(APPROVED, approved=True) if map65 in (8,12) else bank()
    if map65 in (3,4,5,6,7,8,9,10,11,12):
        imports += ('waveOutOpen','waveOutPrepareHeader','waveOutWrite','waveOutReset',
                    'waveOutUnprepareHeader','waveOutClose','Sleep')
    return append_code(
        stock, compiler, exports, imports, ('gd13my_home_hook.S', 'gd13my_home.c', 'gd13my_home_clock.c'),
        {'existing_menu': menu, 'stock_consumed': 0xabdf4, 'stock_viewport_resume': 0x17de00,
         'stock_preprocess_resume': 0xab520, 'stock_menu_key': 0xe36b4,
         'stock_destination_key': 0xe38d0, 'stock_position_key': 0xe3420,
         'stock_shot_window': 0xb5930,
         'stock_update_map': 0x18ee4, 'stock_active_shot': 0xb58ac, **clock_symbols},
        'home_state', hooks,
        (b'.i30hom', b'.i30hi'), native55=native55, home56=home56, home58=home58, home59=home59, home60=home60, home61=home61, state_bytes=192+0x368+64*home55 if native_clock else 192,
        code_span=0x192000 if map65 in (6,8,12) else 0x1a000 if map65 in (3,4,5,7,9,10,11) else 0x18000 if home63 else 0x14000 if home62 else 0x13000 if home61 else 0x12000 if home56 else 0x11000 if home54 else 0x7000,
        assets=assets,
        native_clock=native_clock,
    )


def center_map_clock(stock):
    """Remove the two leading spaces the OEM adds to single-digit map hours."""
    pe = pefile.PE(data=stock, fast_load=True)
    result = bytearray(stock)
    for address, original, empty in ((0x19344, 0xd59f20cc, 0xd59f20c8),
                                     (0x19370, 0xd59f20a0, 0xd59f209c)):
        offset = pe.get_offset_from_rva(address-pe.OPTIONAL_HEADER.ImageBase)
        if unpack_from('<I',stock,offset)[0] != original:
            raise ValueError(f'Unexpected map clock padding at {address:#x}')
        pack_into('<I',result,offset,empty)
    return bytes(result)


def patch_bluetooth_lab(stock, compiler, exports, *, bt61=False, bt85=False):
    """In-memory .061 experiment only. Deliberately absent from the package CLI."""
    from hashlib import sha256
    if sha256(stock).hexdigest() != 'a6dbaf2ed67a989ca0d11040b5752fa4824056102f9efb01833df66ef9e56aa4':
        raise ValueError('Unexpected Bluetooth application')
    return append_code(
        stock, compiler, exports,
        ('CreateFileMappingW', 'MapViewOfFile', 'CloseHandle', 'GetTickCount',
         'InterlockedCompareExchange', 'InterlockedExchange', 'FindWindowW', 'GetForegroundWindow',
         'MultiByteToWideChar', 'CreateEventW', 'GetLastError', 'WaitForSingleObject'),
        ('gd13my_home_bt_hook.S', 'gd13my_home_bt.c'),
        {**({'bt85':1} if bt85 else {}), **({'bt61':1} if bt61 else {}), 'bt_resume': 0x111bc, 'bt_singleton': 0xab900, 'bt_transport': 0x67124},
        'bt_owner', ((0x111b8, 0xe28d0000, '_start'), (0x65bb4, 0xe8bd80f0, 'bt_metadata')),
        (b'.i30bt', b'.i30bi'), state_bytes=192,
    )


def patch_av(stock, compiler, exports, *, media_lab=False, bt_lab=False, open79=False, paint80=False, rear81=False, intent83=False, recheck83=False, guard84=False, media85=False, radio91=False, open92=False, pc_rear14=False):
    if pc_rear14 not in (False,True,'dispatch'):raise ValueError('unknown rear trial')
    if pc_rear14 and (not radio91 or not rear81 or open92):
        raise ValueError('R14 PC trial requires the existing R13 AV controls')
    if open92 and not (radio91 and open79 and bt_lab):
        raise ValueError('open92 requires guarded radio, media open and BT observations')
    if radio91 and not media85: raise ValueError('radio91 requires media85')
    if media85 and not guard84: raise ValueError('media85 requires guard84')
    if guard84 and not recheck83: raise ValueError('guard84 requires recheck83')
    if recheck83 and not intent83: raise ValueError('recheck83 requires intent83')
    if intent83 and not (media_lab and open79): raise ValueError('intent83 needs guarded media')
    if rear81 and (paint80 or not (media_lab and open79 and bt_lab)):
        raise ValueError('isolated rear81 only')
    if paint80 and not (open79 and media_lab and bt_lab):
        raise ValueError('paint probe requires isolated AV lab')
    pe = pefile.PE(data=stock)
    if unpack_from('<I', pe.get_data(0x14f98, 4))[0] != 0x9f6bc:
        raise ValueError('Unexpected stock power-state call in the CLOCK branch')
    if unpack_from('<3I', pe.get_data(0x5aed4, 12)) != (0xe59f30a4, 0xe1a0e00f, 0xe593f000):
        raise ValueError('Unexpected stock USB load-status call')
    if unpack_from('<I', pe.get_data(0x5af80, 4))[0] != 0x9f780:
        raise ValueError('Unexpected stock USB load-status import')
    return append_code(
        stock, compiler, exports,
        ('GetModuleHandleW', 'GetProcAddressW', 'FindWindowW', 'PostMessageW', 'GetTickCount',
         'CreateFileMappingW', 'MapViewOfFile', 'CloseHandle', 'CreateEventW', 'GetLastError',
         'WaitForSingleObject', 'InterlockedExchange', 'RegisterClassW', 'CreateWindowExW',
         'DefWindowProcW', 'GetForegroundWindow', 'GetWindowThreadProcessId') +
        (('IsWindowVisible','UpdateWindow') if paint80 else ()),
        ('gd13my_home_av_hook.S', 'gd13my_home_av.c'),
        {'av_resume': 0x25f50, 'av_dispatch_end': 0x25f4c, 'av_clock_resume': 0x24f28,
         'av_usb_load_resume': 0x6aee4,
         'stock_clock_power_iat': 0x9f6bc, **({'open79':1} if open79 else {}),
         **({'intent83':1} if intent83 else {}),
         **({'recheck83':1} if recheck83 else {}),
         **({'guard84':1} if guard84 else {}),
         **({'media85':1} if media85 else {}),
         **({'radio91':1} if radio91 else {}),
         **({'open92':1} if open92 else {}),
         **({'dispatch14':1} if pc_rear14=='dispatch' else {}),
         **({'stock_rear_state14':0x9f6b8,'stock_warning14':0x5314c,'rear_next14':0x53790} if pc_rear14 else {}),
         **({'rear_fill81':0x78d40, 'rear_return81':0x530d0, 'rear_layer81':0x7ef00,
             'rear_after81':0x78db8, 'rear_test81':0x7ef4c, 'rear_plain81':0x7f01c} if rear81 else {}),
         **({'rear_resume80':0x53110} if paint80 else {})}, 'av_bridge',
        ((0x25f4c, 0xe1a00008, '_start'), (0x24f24, 0xe59f3070, 'av_clock_short'),
         (0x6aee0, 0xe594305c, 'av_usb_load_status')) +
        (((0x5378c,0xe3a02000,'rear_ready14'),) if pc_rear14 else ()) +
        (((0x78d3c,0xe5943044,'first_layer81'),(0x7ef48,0xe3130002,'layer_test81')) if rear81 else ()) +
        (((0x5310c, 0xe5923018, 'av_first_show80'),) if paint80 else ()),
        (b'.i30av', b'.i30ai'), state_bytes=152 if media_lab else 132, media_lab=media_lab, bt_lab=bt_lab,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--compiler', required=True, type=Path)
    parser.add_argument('--rom-exports', required=True, type=Path)
    parser.add_argument('--radio', action='store_true')
    parser.add_argument('--pages', action='store_true')
    parser.add_argument('--lift-consent', action='store_true')
    args = parser.parse_args()
    out = validate_output_scope(args.output)
    parts = tuple((args.baseline/n).read_bytes() for n in ARCHIVE_NAMES)
    if tuple(sha256(p).hexdigest() for p in parts) != SEALED:
        raise ValueError('Expected candidate 0e72c4f')
    files = dict(app_files(*parts))
    exports = rom_exports(args.rom_exports)
    patch = {NAVI_EXE: patch_navigation(files[NAVI_EXE], args.compiler, exports)}
    if args.radio:
        patch[AV_EXE] = patch_av(files[AV_EXE], args.compiler, exports)
    if args.pages:
        from reflow_gd13my_native_pages import reflow_navigation
        from reflow_gd13my_av_layout import reflow_av_resources, reflow_radio
        patch[NAV] = reflow_navigation(files[NAV])
        patch[AV_EXE] = reflow_radio(patch.get(AV_EXE, files[AV_EXE]))
        patch[AV] = reflow_av_resources(files[AV])
    if args.lift_consent:
        from retheme_gd13my_native_layout import BOOT_WARNING, SYSTEM, lift_native_consent, load_art
        patch[SYSTEM], patch[BOOT_WARNING] = lift_native_consent(
            files[SYSTEM], files[BOOT_WARNING], load_art('boot', (800, 639)))
    archive = repack(*parts, patch, resize=(AV_EXE,))
    if dict(app_files(*archive)) != files | patch:
        raise ValueError('Home APP did not round-trip')
    out.mkdir(parents=True, exist_ok=False)
    for name,data in zip(ARCHIVE_NAMES, archive, strict=True):
        (out/name).write_bytes(data)


if __name__ == '__main__':
    main()
