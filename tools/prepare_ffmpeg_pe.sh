#!/usr/bin/env bash
# Git Bash, GNU make, arm-none-eabi GCC. Use a fresh private unpack of FFmpeg.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
cd "${1:?new FFmpeg 7.1.1 working source}"
[[ "$(cat RELEASE)" = 7.1.1 && ! -e ffbuild/config.mak && ! -e config8.sh ]]
sed -n '/^bash configure/,/^make /p' "$root/tools/build_ffmpeg_arm_probe.sh" |
    tr -d '\r' | sed 's/-mfpu=neon/-mword-relocations -mfpu=neon/g' > config8.sh
# The six ARM movrel pairs in the linked decoder otherwise need MOV32 fixups.
# Use one branch over a relocatable literal in ARM state. No Thumb build.
awk '
/movw .*#:lower16:\\val/ {
    if (getline <= 0 || $0 !~ /movt .*#:upper16:\\val/) exit 1
    print "        ldr             \\rd, [pc, #0]"
    print "        b               .Ltrial\\@"
    print "        .word           \\val"
    print ".Ltrial\\@:"
    n++
    next
}
{print}
END {if(n!=1)exit 1}' libavutil/arm/asm.S > asm8.S
cp asm8.S libavutil/arm/asm.S
bash -e config8.sh
