"""Create a scalar PE or an isolated emulator-only AA bridge with a distinct ABI tag."""
from pathlib import Path
import json
from hashlib import sha256
import subprocess
import sys
import runpy
import shutil
from tempfile import TemporaryDirectory
import build_ce_usb as build
from build_ce_ffmpeg_trial import patch
from build_ce_ffmpeg_pe import API,NAMES
from build_ce_minimal import import_assembly, native_sections, pe_image
from elftools.elf.elffile import ELFFile

ROOT = build.ROOT


def bridge(root):
    shutil.copytree(ROOT/'src/ce',root/'src/ce')
    (root/'tests').mkdir()
    for ext in ('inc','h'):
        shutil.copy(ROOT/f'tests/ce_ffmpeg_trial.{ext}',root/'tests')
    patch(root/'tests/ce_ffmpeg_trial.inc',[
        ('0x46465438 || FF->owner || !IsProcessorFeaturePresent(I30_PF_ARM_NEON)',
         '0x534f4654 || FF->owner')])
    build.ROOT = root
    runpy.run_path(str(ROOT/'tools/build_ce_ffmpeg_trial.py'),run_name='__main__')


PACK = """
int decoder_pack(uint8_t *dst, size_t capacity, size_t pitch) {
    if (!frame || frame->format != AV_PIX_FMT_YUV420P || !dst ||
        frame->width!=800 || frame->height!=480 || pitch<1600 || capacity/pitch<480) return 0;
    for(int i=0; i<3; ++i)
        if(!frame->data[i] || frame->linesize[i]<(i ? 400 : 800)) return 0;
    for(int row=0; row<480; ++row) {
        const uint8_t *y=frame->data[0]+row*frame->linesize[0];
        const uint8_t *u=frame->data[1]+(row/2)*frame->linesize[1];
        const uint8_t *v=frame->data[2]+(row/2)*frame->linesize[2];
        uint8_t *d=dst+row*pitch;
        for(int col=0; col<400; ++col) {
            *d++=*u++; *d++=*y++; *d++=*v++; *d++=*y++;
        }
    }
    return 1;
}
"""


def scalar(root,compiler,rom,ff,out,*,paged=False):
    label='i30sf48.dll' if paged else 'soft.bench'
    assert not out.exists() and out.name==label
    api=('VirtualAlloc','VirtualFree') if paged else API
    if paged:
        assert [sha256(p.read_bytes()).hexdigest() for p in
                [ff/'libavcodec/libavcodec.a', ff/'libavutil/libavutil.a']]==[
            '2fe796ad11330a96d9f76247e8d522f24205a267279f2723a6d4c1d2b5007ad3',
            '21e8dcaa8158d57a5eec4c738e3670afd8bf5ed498131ff3e0b6e3b10ee91aa8']
    config=(ff/'config.h').read_text().splitlines()
    for flag in ('HAVE_NEON','HAVE_VFP','HAVE_VFPV3','CONFIG_GPL','CONFIG_NONFREE'):
        assert f'#define {flag} 0' in config
    exports={e['name']:e['ordinal'] for e in json.loads(rom.read_bytes())['modules']['coredll.dll']['exports']}
    src,imp,ld,elf=[root/n for n in ('scalar.c','import.S','probe.ld','soft.elf')]
    body=(ROOT/'tests/ffmpeg_arm_probe.c').read_text().split('#include "../src/ce/experiments/ce_uyvy_planes.h"')
    assert len(body)==2
    src.write_text(body[0]+PACK)
    patch(src,[('!(av_get_cpu_flags() & AV_CPU_FLAG_NEON)',
                'av_get_cpu_flags() & (AV_CPU_FLAG_NEON | AV_CPU_FLAG_VFP | AV_CPU_FLAG_VFPV3)')])
    if paged:
        patch(src,[('ce_ffmpeg_heap.h','ce_ffmpeg_heap48.h'),
                   ('int decoder_step(', 'static int step_internal(')])
        # FFmpeg may translate a failed allocation into invalid-data. Preserve
        # the distinction without retrying a failed inter picture.
        with src.open('a') as f:
            f.write('''
int decoder_step(uint8_t *input, int size, uint32_t *planes) {
    denied=0;
    int rc=step_internal(input,size,planes);
    return rc && denied ? -12 : rc;
}
''')
    imp.write_text(import_assembly(exports,api))
    ld.write_text((ROOT/'src/ce/ce_minimal.ld').read_text().replace('*(.data .data.*)','*(.data .data.*) *(.bss .bss.* COMMON)'))
    subprocess.run([compiler,'-mcpu=arm926ej-s','-marm','-mword-relocations','-mfloat-abi=soft',
                    '-fno-short-enums','-O3','-DI30_CE_PE_BENCH','-ffunction-sections','-fdata-sections',
                    '-I.',f'-I{ROOT}/tests','-nostdlib',f'-Wl,--emit-relocs,--gc-sections,-T,{ld}'+''.join(',-u,'+n for n in NAMES),
                    src,imp,'libavcodec/aom_film_grain.c','libavcodec/libavcodec.a','libavutil/libavutil.a',
                    '-Wl,--start-group','-lm','-lc','-lgcc','-lnosys','-Wl,--end-group','-o',elf],cwd=ff,check=True)
    with elf.open('rb') as s:
        for section in ELFFile(s).iter_sections():
            if section['sh_type']=='SHT_REL':
                assert not any(rel['r_info_type'] in (43,44,47,48) for rel in section.iter_relocations())
    sections,entry,directory,iat=native_sections(elf)
    data=pe_image(build.dll_sections(elf,sections,label,NAMES),entry,directory,iat,api,dll=True)
    with out.open('xb') as f:
        f.write(data)
    print(sha256(data).hexdigest(),len(data))


if __name__=='__main__':
    if not __debug__:
        sys.exit('Enable assertions')
    with TemporaryDirectory() as tmp:
        if sys.argv[1]=='--bridge':
            sys.argv.pop(1)
            bridge(Path(tmp))
        else:
            paged=sys.argv[1]=='--paged48'
            scalar(Path(tmp),*map(Path,sys.argv[2 if paged else 1:]),paged=paged)
