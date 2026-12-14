#!/usr/bin/env bash
# Requires a clean, signed, extracted FFmpeg 7.1.1 source tree and GNU Make.
# Use from Git Bash with arm-none-eabi-* on PATH. Creates an ELF for Unicorn only.
set -eu
root=$(cd "$(dirname "$0")/.." && pwd)
src=$(cd "${1:?FFmpeg 7.1.1 source}" && pwd)
out=${2:?absolute output ELF path}
[[ "$out" = /* && ! -e "$out" ]] || { echo 'Choose a new absolute ELF path.' >&2; exit 1; }
cd "$src"
[[ "$(cat RELEASE)" = 7.1.1 && ! -e ffbuild/config.mak ]] || exit 2
bash configure --enable-cross-compile --cross-prefix=arm-none-eabi- --arch=arm \
 --host-cc=arm-none-eabi-gcc --host-ld=arm-none-eabi-gcc --host-ldflags=--specs=nosys.specs \
 --cpu=cortex-a8 --target-os=none --disable-everything --disable-autodetect --disable-programs \
 --disable-doc --disable-debug --disable-network --disable-pthreads --disable-w32threads \
 --disable-avfilter --disable-swscale --disable-swresample --disable-avformat --disable-avdevice \
 --enable-decoder=h264 --enable-neon --disable-runtime-cpudetect \
 --extra-cflags="-mfpu=neon -mfloat-abi=softfp -marm -ffunction-sections -fdata-sections" \
 --extra-ldflags="--specs=nosys.specs -mcpu=cortex-a8 -mfpu=neon -mfloat-abi=softfp"
# opt.c passes enum pointers to int*. Keep the enum ABI consistent across all units.
sed -i 's/^CFLAGS= /CFLAGS= -fno-short-enums /' ffbuild/config.mak
grep -q '^CFLAGS= -fno-short-enums ' ffbuild/config.mak
make -j4 libavcodec/libavcodec.a libavutil/libavutil.a
# h2645_sei_reset also references the film-grain destructor in this minimal build.
arm-none-eabi-gcc -mcpu=cortex-a8 -mfpu=neon -mfloat-abi=softfp -marm -fno-short-enums -O3 \
 -ffunction-sections -fdata-sections -I. -nostartfiles --specs=nosys.specs \
 -Wl,--gc-sections,-Ttext=0x10000,-e,decoder_open,-u,decoder_close,-u,decoder_step,-u,heap_used,-u,decoder_pack \
 "$root/tests/ffmpeg_arm_probe.c" libavcodec/aom_film_grain.c libavcodec/libavcodec.a libavutil/libavutil.a \
 -lm -lc -lgcc -o "$out"
