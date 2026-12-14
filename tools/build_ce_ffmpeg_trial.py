"""Generate a non-deployable test DLL in scratch space only. Use build_ce_usb flags."""
import shutil
import sys
import tempfile
from pathlib import Path
import build_ce_usb as build


def patch(path, pairs):
    text = path.read_text(encoding='utf8')
    for key, value in pairs:
        assert text.count(key) == 1, key
        text = text.replace(key, value)
    path.write_text(text, encoding='utf8')


if __name__ == '__main__':
    planar = '--planar-trial' in sys.argv
    if planar:
        sys.argv.remove('--planar-trial')
    out = Path(sys.argv[-1]).resolve()
    if not __debug__ or any('--device'.startswith(a.split('=')[0]) or a.startswith('--device')
                            for a in sys.argv[1:] if a.startswith('--')) or out.exists() or out.name != 'unicorn-only':
        sys.exit('Use a fresh unicorn-only output directory, no device flags')
    with tempfile.TemporaryDirectory() as root:
        src = Path(root) / 'src/ce'
        shutil.copytree(build.ROOT / 'src/ce', src)
        for name in ('ce_ffmpeg_trial.h', 'ce_ffmpeg_trial.inc'):
            shutil.copy(build.ROOT / 'tests' / name, src)
        include = '#define I30_UNICORN_ELF 1\n#include "ce_ffmpeg_trial.h"\n'
        if planar:
            include = '#define I30_FF_PLANAR 1\n' + include
        patch(src / 'ce_aa_video.c', [
            ('struct I30Video {', include + 'static void trial_stop(I30Video *);\nstruct I30Video {\n    unsigned trial;\n    uint8_t *au;'),
            ('video->picture = 0;', 'video->picture = 0;\n    video->trial = acceleration == I30_ACCEL_DDRAW || acceleration == I30_ACCEL_DSP;'),
            ('i30_dsp_video_close(video->dsp);', 'trial_stop(video);\n        i30_dsp_video_close(video->dsp);'),
            ('typedef struct DspOutput {', '#include "ce_ffmpeg_trial.inc"\ntypedef struct DspOutput {'),
            ('return decode_software(out->video,', 'return trial_decode(out->video,')])
        patch(src / 'ce_aa_projection.c', [
            ('static int present_ddraw(', include + 'static int present_ddraw('),
            ('__builtin_memcpy(video->ddraw_frame + sizeof(*geometry), pixels, size);',
             '''if (pixels)
        __builtin_memcpy(video->ddraw_frame + sizeof(*geometry), pixels, size);
    else if (tag != TRIAL_TAG ||
             !pack_current(video->ddraw_frame + sizeof(*geometry), size, geometry->width * 2))
        return 0;'''.replace('TRIAL_TAG','I30_DDRAW_FRAME_TAG' if planar else 'I30_DDRAW_UYVY_TAG'))])
        build.ROOT = Path(root)
        build.main()
