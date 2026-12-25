# 79 · AAC 출력 검증

`build_oasis50_fixed.py --pack79`는 78 PC 후보의 디코더만 별도 생성한다. FFmpeg 7.1.1 고정 아카이브와 기존 lc.elf 표를 사용한다. ARM little endian의 4바이트 정렬인 경우에만 두 채널의 상위 16비트를 묶어 쓴다. 비정렬 halfword 출력은 기존 경로를 사용한다. AAC 입력의 소유권 복사와 패딩은 비동기 슬롯 수명을 위해 남겼다. ADTS 검사, 손상 검사, ACK와 재합류는 그대로다.

- `tests/oasis79_pack.py` 두 실제 PE의 같은 4개 메모리 내 테스트 단위. 출력 4096 B와 양 끝 16 B 불변 확인. ADTS 정렬 전후 ARM 블록 바이트 합/4는 333202→330385, 299107→296290, 305135→302318, 316232→313415. 출력 정렬이 2인 raw 네 건은 각 4 증가. 분기 실행 비용을 반영한 CPU 시간으로 환산할 수 없다.
- `tests/oasis50_compare.py` 후보 단독 ADTS 33, raw 33. 최대 오차 0. 호스트 Unicorn 평균 각각 31.853, 29.673 ms/AU. 동시 CE 실행 중 수치다. 피크 힙 773520 B, commit 786432 → 0 B. DLL 파일 896512 → 897024 B, PE 매핑 913408 B 동일. 기존 newlib 가변 enum 링크 경고 잔존.
- `Workspace/astra79/i30lc50.dll` SHA-256 `48ae4004ed1f1f41e17306ed03c14efe8325877f3858c46b86eefa0ba4c3b2f9`. 78 USB 후보에만 `--lc78 --pack79` 명시. PC DSP 사전검사 통과. 기본 라이브러리는 변경하지 않았다.
- 재생 전 확인에서 ADB 시간 초과. A2DP 수신, 실폰의 동일 START, 영상 전송, GOODBYE 개선으로 인정하지 않는다.

## 두 번째 후보 clip79

- tools/oasis79_cost.py로 원래 스칼라 ELF의 ADTS 4개에서 ARM 블록 크기/4의 합 1183800을 기호별로 집계했다. 주파수 계수·역양자화 252611, 역MDCT 진입 함수 244680, 출력 클리핑 139308(11.8%). FFT는 별도 함수로 집계한다. 이 ELF와 CE PE의 값을 섞어 전후를 비교하지 않는다.
- FFmpeg 7.1.1의 고정된 템플릿을 임시 디렉터리로 읽어 기존 64비트 곱셈 후 포화를 동치인 세 구간으로 처리한다. 입력이 −16777216 미만이면 INT32_MIN+32768, 16776959 초과이면 INT32_MAX, 그 사이는 128배 후 32768을 더해도 int32 범위 안이다. 원본 라이브러리와 기존 후보는 그대로다. 포화·편향 및 채널 조건을 유지한다. ARM 경계와 정수 표본 1221개 일치.
- 동일한 CE PE 입력 4개 정렬 시 320144, 286049, 292077, 303174. 기존 대비 13058씩 감소(합계 4.17%). 2바이트 정렬 raw도 각 10237 감소. 가드·출력 일치. 파일 896512 B, 매핑 913408 B, 힙 최대 773520 B, 커밋 최대 786432 B 모두 기존과 같다. 비교 DLL 및 후보 각각 시작/잘못된 중복 시작/잘린·이중 헤더 거부/3 AU/이중 종료 32주기, 매회 원본과 동일하고 마지막 예약·커밋 0. AAP 포커스 재획득 시험과 구분한다.
- 후보의 ADTS 33, raw 33 최대 오차 0. 호스트 15.482, 16.084 ms/AU. 동시 CE 실행 여부가 달라 pack79와 호스트 시간을 비교할 수 없다. 실차 속도와 USB 음악 중 영상 정체는 미확인이다.
- clip79는 PC 선택형이다. 고정 템플릿 해시와 시드 검사를 유지한다. Workspace/astra79/clip/i30lc50.dll SHA-256 `30d750f2e0813c700d39562d2fe749bcbb3bcca70c77853d7682890190fe9542`. 사전 검사는 합격했다. OEM 배포용 파일은 없다.

```text
# Repo 기준. tools와 tests를 PYTHONPATH에 포함. 빌드 대상은 존재하지 않는 새 파일만 사용.
python -B tools/oasis79_cost.py ../Workspace/astra50/lc.elf
python -B tools/build_oasis50_fixed.py --clip79 ../Workspace/accel9-ce/ffmpeg-7.1.1 ../Workspace/astra79/clip/i30lc50.dll ../Workspace/astra50/lc.elf
python -B tests/oasis79_pack.py ../Workspace/astra50/prepared/i30lc50.dll ../Workspace/astra79/clip/i30lc50.dll
python -B tests/check79_cycles.py ../Workspace/astra50/prepared/i30lc50.dll ../Workspace/astra79/clip/i30lc50.dll
python -B tests/oasis50_compare.py ../Workspace/astra79/clip/i30lc50.dll
python -B tools/oasis58_live.py --preflight --name clip79pre --first dsp --prompt59 --probe60 --product61 base --trace-primary61 --manual-exit --controls --stage64 late71 --independent69 --lc78 --clip79
```
