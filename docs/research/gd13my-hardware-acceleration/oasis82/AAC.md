# 82 · 정수 AAC

`tools/build_oasis50_fixed.py --cpu82 arm1136jf-s --unroll81` 또는 cortex-a8로 81과 같은 FFmpeg 7.1.1과 seed를 사용했다. soft ABI, ARM 상태, 벡터화 비활성. 바뀐 대상은 소스에서 다시 빌드한 단위이고 기존 라이브러리 전체의 ISA를 바꾼 것이 아니다.

|대상|DLL B|매핑 B|기존 대비 8장 ARM 블록 크기 합/4 감소|
|---|---:|---:|---|
|planes81 ARM926|897024|913408|기준|
|ARM1136|883712|897024|11304,11825,11453,11358 각각 두 번|
|A8 + 기존 지원 라이브러리|883200|897024|12745,12602,13359,12842,12746,12603,13360,12843|

두 후보 모두 tests/oasis79_pack.py 가드와 PCM 일치, oasis50_compare.py raw·ADTS 각 33장 최대 오차 0, check79_cycles.py 각 32주기 peak 773520, high 786432, 분리 후 0. tests/check82_integer.py로 실행 블록 2886/2890/2886개에서 VFP·NEON 및 SMMUL·SMMLA 계열 미관측. 미실행 경로를 포함하는 보증은 아니다. [FFmpeg mathops](https://ffmpeg.org/doxygen/7.1/arm_2mathops_8h_source.html)의 MULH는 HAVE_ARMV6_INLINE에 의존한다. 현지 config의 ARCH_ARM 및 HAVE_ARMV6_INLINE은 0이다. 공통 아카이브와 맞지 않는 전역 매크로 강제 설정을 하지 않았다.

처음 A8 GCC가 선택한 thumb/v7-a/nofp 지원 조합은 0x3605fc60에서 MOVW/MOVT로 0xc30e8을 구성하고 0x3605fc6c에서 미매핑 읽기 실패. 본체 -mword-relocations만으로 고쳐지지 않았다. ARM926 지원 아카이브 경로를 우선해 해결했다. 실패 PE는 사용 금지. SHA-256은 oasis58_live.py --integer82에 고정했다. pre82a에서 --lc78 --prefix81 --integer82 a8base와 PC DSP 이미지 검사 통과. 실시간 처리율과 실폰 음악 효과는 미측정.
