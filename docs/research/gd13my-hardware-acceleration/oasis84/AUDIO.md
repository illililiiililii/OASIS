# 84 · Cortex-A8 정수 전용 AAC

PC 시험용 sat84는 A8에서 25비트 부호 포화 후 7비트 이동, QADD로 0x8000 가산을 포화시킨다. 입력 하한은 −2²⁴, 상한은 2²⁴−1로 제한하므로 이동은 부호 범위 내다. 하단 결과는 INT32_MIN+32768, 상단 결과는 INT32_MAX다. 기존 scalar 클리핑과 같다. Q 플래그를 변경할 수 있어 전역 치환하지 않고 분리했다. 실차 ABI·성능 미확인.

```
python -B tools/build_oasis50_fixed.py --sat84 --cpu82 cortex-a8 --unroll81 ../Workspace/accel9-ce/ffmpeg-7.1.1 ../Workspace/astra84/sat84/i30lc50.dll ../Workspace/astra50/lc.elf
```

- SHA-256 05aeb401263fac2bb639cd1502ceccf2bcc1b2fc199de7b12d9c18396f0365c9. 파일 883200B, 매핑 897024B. 외부 C 헤더 포인터 형식 경고와 링크 enum·wchar_t 경고는 별도다.
- tests/ce_clip79.c 경계값·의사난수 비교 통과. tests/oasis79_pack.py에서 A8 baseline과 같은 입력 8회, PCM·가드 동일. 각 실행의 ARM 블록 크기 합/4가 9217 감소(기존 268868~304269). 시간이나 차량 FPS로 환산하지 않는다.
- tests/check82_integer.py 실행한 2871개 블록에 VFP·NEON 없음. tests/check79_cycles.py 각 32회 종료, 피크 773520B, 예약 최고 786432B, 분리 후 0. tests/oasis50_compare.py에서 ADTS 및 raw 각 33회 최대 오차 0. PC 동시 부하에서 17.925/17.561 ms/AU. 이 값만으로 실시간 처리율을 판단하지 않는다.
- tests/ce_stream84.c에서 기존 prefix81과 borrow83의 실시간 모드 각각 4096회 호출, 1781회 전송, 719309바이트 일치. 짧은 완료와 길이 0을 포함한다. 비상주 모의 20ms 제한은 380회 제출·닫기 후 실패를 반환한다. ACK·TLS·보호 시간 변경 없음.
