"""Build an offline ARM ELF or local PC emulator DLL, reusing the local FFmpeg 7.1.1 scalar build."""
from pathlib import Path
import os
import subprocess
import sys
from tempfile import TemporaryDirectory

SRC = Path(__file__).resolve().parents[1]
UNITS = """allcodecs aacsbr aac/aacdec_usac aac/aacdec aac/aacdec_tab aac/aacdec_fixed aactab aacsbr_fixed
aacps_common aacps_fixed kbdwin sbrdsp_fixed aacpsdsp_fixed cbrt_data_fixed
adts_header mpeg4audio mpeg4audio_sample_rates""".split()


def tables(ff,work,seed,clip79=False,unroll81=False):
    """Freeze only AAC LC constants computed by the pinned scalar ARM build."""
    import struct
    from hashlib import sha256
    from oasis50_fixed import Fixed
    if sha256(seed.read_bytes()).hexdigest()!='6626762dac19495cb9bdba94247ad0e4bc51b92ae3e736a03756651d63df9110':
        raise ValueError('unreviewed scalar table source')
    f=Fixed(seed)
    assert f.start(b'\x11\x90')==0

    def values(name,count):
        raw=f.cpu.mem_read(f.sym[name],count*4)
        return '{'+','.join(map(str,struct.unpack('<%di'%count,raw)))+'}'

    gen=Path(work)/'pre.c'
    src=(ff/'libavcodec/aac/aacdec_fixed.c').read_text()
    windows='\n'.join('DECLARE_ALIGNED(32, static int, %s)[%d] = %s;'%(key,n,values(key,n))
                      for n in (96,120,128,480,512,768,960,1024)
                      for key in ['sine_%d_fixed'%n])
    src=src.replace('#include "libavcodec/sinewin_fixed_tablegen.h"',windows)
    src=src.replace('    init_sine_windows_fixed();','')
    for n in (1024,128,960,120):
        key='aac_kbd_%s_%d_fixed'%('long' if n>128 else 'short',n)
        decl=key+')['+str(n)+']'
        assert src.count(decl+';')==1
        src=src.replace(decl+';',decl+' = '+values(key,n)+';')
    src='\n'.join(line for line in src.splitlines() if 'ff_kbd_window_init_fixed(' not in line)
    src=src.replace('    ff_cbrt_tableinit_fixed();','')
    src+='\nuint32_t ff_cbrt_tab_fixed[8192] = '+values('ff_cbrt_tab_fixed',8192)+';\n'
    assert f.stop()==0
    if clip79:
        # Modify only the temporary translation unit. Refuse a different
        # template rather than assuming its clipping contract is identical.
        template = ff/'libavcodec/aac/aacdec_dsp_template.c'
        if sha256(template.read_bytes()).hexdigest() != '7a5b23f958b184dd7be7bf13ea18c5c4f6c9506906ed5408a322db76338d989c':
            raise ValueError('unreviewed clip contract')
        body = template.read_text()
        start = body.index('    /* preparation for resampler */',body.index('static void AAC_RENAME(clip_output)'))
        end = body.index('#endif',start)
        body = body[:start]+"""    int stereo = type == TYPE_CPE || (type == TYPE_SCE && ac->oc[1].m4ac.ps == 1);
    for (int j = 0; j < samples; j++) {
        che->ch[0].output_fixed[j] = clip79_sample(che->ch[0].output_fixed[j]);
        if (stereo)
            che->ch[1].output_fixed[j] = clip79_sample(che->ch[1].output_fixed[j]);
    }
"""+body[end:]
        if unroll81:
            # Hoist channel selection out of the sample loop. Keep the
            # original fixed-point saturating conversion and scalar tail.
            body = body[:start]+"""    int channels = 1 + (type == TYPE_CPE || (type == TYPE_SCE && ac->oc[1].m4ac.ps == 1));
    for (int c = 0; c < channels; ++c) {
        int *p = che->ch[c].output_fixed;
        #pragma GCC unroll 4
        for (int j = 0; j < samples; ++j)
            p[j] = clip79_sample(p[j]);
    }
"""+body[body.index('#endif',start):]
        if src.count('#include "aacdec_dsp_template.c"')!=1:
            raise ValueError('unexpected decoder source')
        (Path(work)/template.name).write_text('#include "clip79.h"\n'+body)
        (Path(work)/'clip79.h').write_bytes((SRC/'tests/clip79.h').read_bytes())
    gen.write_text(src)
    return gen


def build(ff, dest, seed=None, *, pack79=False, clip79=False, unroll81=False, cpu82=None, sat84=False,
          bench86=None, rotations172=False):
    if rotations172 and not (sat84 and pack79 and bench86 is None):
        raise ValueError('rotations172 requires the audited sat84 profile')
    if sat84 and not (cpu82=='cortex-a8' and clip79 and unroll81 and seed):
        raise ValueError('sat84 requires A8 + seeded unroll81')
    if cpu82 is not None and (not unroll81 or cpu82 not in ('arm1136jf-s','cortex-a8')):
        raise ValueError('82 requires planes81 and one integer target')
    if unroll81 and not clip79:
        raise ValueError('unroll81 requires clip79')
    if clip79 and not seed:
        raise ValueError('clip79 requires a pinned seed')
    ff = ff.resolve()
    dest = dest.resolve()
    if dest.exists() or (ff/'RELEASE').read_text().strip() != '7.1.1':
        raise ValueError('fresh ELF destination and FFmpeg 7.1.1 required')
    import json
    from hashlib import sha256
    if not __debug__:
        raise ValueError('checks required')
    assert [sha256((ff/p).read_bytes()).hexdigest() for p in
            ('libavcodec/libavcodec.a','libavutil/libavutil.a')]==[
        '2fe796ad11330a96d9f76247e8d522f24205a267279f2723a6d4c1d2b5007ad3',
        '21e8dcaa8158d57a5eec4c738e3670afd8bf5ed498131ff3e0b6e3b10ee91aa8']
    for flag in ('HAVE_NEON','HAVE_VFP','HAVE_VFPV3','CONFIG_GPL','CONFIG_NONFREE'):
        assert '#define '+flag+' 0' in (ff/'config.h').read_text().splitlines()
    with TemporaryDirectory(dir=dest.parent) as work:
        (Path(work)/'libavcodec').mkdir()
        (Path(work)/'libavcodec/codec_list.c').write_text(
            'static const FFCodec * const codec_list[] = {&ff_aac_fixed_decoder, NULL};')
        args = [os.environ['GD13MY_HOME_CC'], '-mcpu='+(cpu82 or 'arm926ej-s'), '-marm', '-mfloat-abi=soft',
                '-O3', '-fno-strict-aliasing', '-Wno-error=incompatible-pointer-types', '-fno-tree-vectorize', '-fno-short-enums', '-ffunction-sections',
                '-fdata-sections', '-std=gnu11','-DHAVE_AV_CONFIG_H', '-I.',
                '-I'+str(ff), '-I'+str(SRC/'src/ce/experiments')]
        if sat84:
            args.append('-DOASIS_SAT84')
        if cpu82:
            # Keep the ARM926 support archives: the Thumb v7-a libc uses
            # split MOVW/MOVT addresses outside the CE word relocations.
            libc = Path(subprocess.check_output([args[0], '-mcpu=arm926ej-s',
                        '-marm','-mfloat-abi=soft','-print-file-name=libc.a'],text=True).strip())
            if not libc.is_file():
                raise ValueError('missing ARM support archive')
            args.append('-L'+str(libc.parent))
        for name,defs in [('config.h',['ADTS_HEADER','MPEG4AUDIO']),
                          ('config_components.h',['AAC_FIXED_DECODER'])]:
            conf = (ff/name).read_text()
            for d in defs:
                old = '#define CONFIG_'+d+' 0'
                if old not in conf:
                    raise ValueError('unexpected config '+d)
                conf = conf.replace(old,old[:-1]+'1')
            (Path(work)/name).write_text(conf)
            args += ['-include',name]
        # Bound AVTX to the fixed AAC workload. No edits to shared FFmpeg sources.
        util = ff/'libavutil'
        tx = (util/'tx.c').read_text()
        tx = tx.replace('    ff_tx_codelet_list_float_c,','').replace('    ff_tx_codelet_list_double_c,','')
        if 'if (!len || type' not in tx:
            raise ValueError('unexpected AVTX revision')
        (Path(work)/'tx.c').write_text(tx.replace('if (!len || type','if (len <= 0 || len > 4096 || type'))
        template = (util/'tx_template.c').read_text().splitlines()
        if rotations172:
            from oasis172_mdct import generate
            template=generate(util/'tx_template.c',seed)
        for i in range(13,22):
            n = str(1<<i)
            template = [line for line in template if not line.strip().startswith(
                ('SR_TABLE('+n+')','DECL_SR_CODELET('+n+',','&TX_NAME(ff_tx_fft'+n+'_ns_def)'))]
        (Path(work)/'tx_template.c').write_text(chr(10).join(template)+chr(10))
        (Path(work)/'tx_int32.c').write_bytes((util/'tx_int32.c').read_bytes())
        args += ['-iquote',str(util),'tx.c','tx_int32.c',str(SRC/'tests/oasis50_fixed.c')]
        if pack79:
            args.append("-DOASIS_PACK79")
        units=UNITS
        if seed:
            units=[unit for unit in units if unit not in ('aac/aacdec_fixed','cbrt_data_fixed')]
            args += [str(tables(ff,Path(work),seed,clip79,unroll81)),'-iquote',str(ff/'libavcodec/aac')]
        args += [str(ff/'libavcodec'/(unit+'.c')) for unit in units]
        pe = dest.name=='i30lc50.dll'
        target = Path(work)/'lc.elf' if pe else dest
        if bench86 is not None:
            if dest.name != 'aac_decode_bench.exe' or seed or cpu82 or dest.exists():
                raise ValueError('fresh scalar standalone only')
            from build_aac86 import link_bench
            target,api=link_bench(Path(work),args,bench86)
        elif pe:
            import build_ce_usb as build_usb
            from build_ce_minimal import import_assembly, native_sections, pe_image
            api=('VirtualAlloc','VirtualFree')
            names=('start50','step50','stop50','used50')
            rom=Path(os.environ['GD13MY_HOME_EXPORTS'])
            exports={e['name']:e['ordinal'] for e in json.loads(rom.read_bytes())['modules']['coredll.dll']['exports']}
            (Path(work)/'import.S').write_text(import_assembly(exports,api))
            (Path(work)/'lc.ld').write_text((SRC/'src/ce/ce_minimal.ld').read_text().replace(
                '*(.data .data.*)','*(.data .data.*) *(.bss .bss.* COMMON)'))
            args += ['-DI30_AAC50_DLL','-I'+str(SRC/'tests'),'-mword-relocations','import.S',
                     '-Wl,--emit-relocs,--gc-sections,-T,lc.ld'+''.join(',-u,'+n for n in names)]
        elif dest.suffix=='.elf':
            args += ['-Wl,--gc-sections,-Ttext=0x10000,-e,start50,-u,step50,-u,stop50,-u,used50']
        else:
            raise ValueError('use .elf or i30lc50.dll')
        args += ['-nostdlib',
                 '-Wl,--start-group',str(ff/'libavcodec/libavcodec.a'),
                 str(ff/'libavutil/libavutil.a'),'-lm','-lc','-lgcc','-lnosys',
                 '-Wl,--end-group','-o',str(target)]
        subprocess.run(args,cwd=work,check=True)
        if bench86 is not None:
            from build_ce_minimal import native_sections, pe_image
            with dest.open('xb') as out:
                out.write(pe_image(*native_sections(target),api=api))
        if pe:
            sections,entry,directory,iat=native_sections(target)
            data=pe_image(build_usb.dll_sections(target,sections,dest.name,names),entry,directory,iat,api,dll=True)
            with dest.open('xb') as f:
                f.write(data)
            print(sha256(data).hexdigest(),len(data))


if __name__=='__main__':
    sat84=sys.argv[1:2]==['--sat84']
    if sat84:
        del sys.argv[1]
    cpu82 = None
    if sys.argv[1:2]==['--cpu82']:
        cpu82=sys.argv[2]
        del sys.argv[1:3]
    unroll81 = sys.argv[1:2]==['--unroll81']
    clip79 = unroll81 or sys.argv[1:2]==['--clip79']
    pack79 = clip79 or sys.argv[1:2]==['--pack79']
    build(*map(Path,sys.argv[1+pack79:]),pack79=pack79,clip79=clip79,unroll81=unroll81,cpu82=cpu82,sat84=sat84)
