#!/usr/bin/env bash
# Build only an emulator test library from pinned FFmpeg sources. No NEON/VFP.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
cd "$1"
[[ "$(cat RELEASE)" = 7.1.1 && ! -e ffbuild/config.mak && ! -e config9.sh ]]
sed -n '/^bash configure/,/^make /p' "$root/tools/build_ffmpeg_arm_probe.sh" |
 tr -d '\r' | sed -e 's/cortex-a8/arm926ej-s/g' \
                  -e 's/--enable-neon/--disable-asm --disable-neon --disable-vfp/' \
                  -e 's/-mfpu=neon -mfloat-abi=softfp/-mword-relocations -mfloat-abi=soft/g' > config9.sh
bash -e config9.sh
grep -q '^#define HAVE_NEON 0' config.h
grep -q '^#define HAVE_VFP 0' config.h
