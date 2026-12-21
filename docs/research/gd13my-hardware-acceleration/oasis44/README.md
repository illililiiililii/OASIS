# OASIS 44 · .061 무설치 시험 준비

2026-12-21 · 기준 3ca5ccf. Gate 0 PC 준비 완료. 물리 매체 작성·삽입·실기 실행·설치 HOLD. A009 보존, A010 동결. [현장 순서](../oasis40/FIELD.md) · [실행 파일 및 ZIP 해시](media.json) · [480장 결과](bench.json)

[설치기, APP 복원과 비상 모드](RECOVERY.md) · [RAM 실행, 제어 지연과 DSP 소유권](OWNERSHIP.md)

Gate 0는 순정 조사만 준비됐다. 승인된 독립 Explorer 진입·복귀와 매체 분리가 선행 조건이다. Gate 1A SW는 독립적으로 진행할 수 있다. DSP는 dry-run만 준비됐다. 1B 설치, 2 DSP 통합, 3 정식 사용은 미승인이다. 기존 [43의 PCM과 PHONE 분석](../oasis43/README.md)은 유지한다.

## 진단 매체

PC 보관 위치 `..\Workspace\astra44\OASIS44-{gate0,sw,dry}-HOLD.zip`. 한 단계만 선택한다. all은 PC 대조용이다. 기존 프로그램의 경로 검사를 유지하기 위해 폴더는 `\DiskB\OASIS43`이다. Gate 0와 DSP는 [43에서 검증한 동일 바이너리](../oasis43/README.md)다. DSP는 일반 RAM 배치와 카나리만 검사하고 실제 드라이버를 열지 않는다.

- `python tools/gates44_media.py gate0 <ZIP 또는 드라이브 루트>`로 빈 로그 티켓까지 대조한다. 허용 목록 밖 설치 트리거, 링크, 추가 디렉터리, 중복, 누락, 변조는 거부한다. 설치·포맷·자동 제거 기능이 없다.
- `src/ce/gates/gate.c`의 볼륨·스토어 판별 후 기존 전용 로그만 독점 개방한다. 짧은 쓰기·FlushFileBuffers·위치 이동·재독 불일치는 중단한다. 내부 APP 읽기 및 SW 모드 표지는 OPEN_EXISTING 읽기 전용이다. 영구 레지스트리 쓰기, 장치 파일 Open, IOCTL, DirectDraw 초기화가 없다. Gate 0의 동적 API는 프로세스 스냅샷용이다. OS 자체 마운트나 메타데이터 변경까지 금지할 수는 없다.
- `tests/gates44_arm.py`로 최종 세 PE의 ROM import 목록과 ZIP 해시, 경로·티켓 거부 5종과 짧은 쓰기·동기화·재독 실패를 확인했다. SW는 저메모리·디렉터리·비어 있지 않은 표지·중복 모드·STOP도 차단했다. `tests/gates44_media_test.py`는 PC 파일 구성 실패 시험이다.
- 기존 개발 환경에서 `python tools/build_gates44.py <새ID>`가 벤치만 빌드한다. `tools/gates44_media.py`의 package는 verified 폴더와 기존 kit43에서 새 보관본만 만든다. `python tools/gates44_guest.py <새구성ID> <새실행ID>`는 가상 USB에만 MID.RUN을 추가한다. 결과는 `python tools/gates44_results.py <SW로그사본>`으로 검사한다. 잘린 로그, CRC·장수·힙 변조를 거부했다.

## SW 복호와 색 변환

.061 빈 APP 가상 Explorer에서 최종 SW 단독 실행. QPC 32,768 Hz. 동일 800×480 H.264 12장 GOP를 세션당 20번 반복했다. 한 번 열고 240장 후 닫았다. I420, UYVY, RGB565 모두 매 프레임 참조 CRC 일치. RGB는 AA의 정수 변환식이며 변환 순서를 번갈아 적용했다. [입력과 결과](bench.json)의 시간은 게스트 기준이다.

| 코덱 | 복호 ms/장 | UYVY 추가 ms | RGB565 추가 ms | 복호 / +UYVY / +RGB FPS | 매 12장 관측 힙 B |
|---|---:|---:|---:|---|---:|
| h264bsd | 297.057 | 95.043 | 525.867 | 3.366 / 2.550 / 1.215 | 1,486,184 |
| 정수 FFmpeg | 155.188 | 92.020 | 526.005 | 6.443 / 4.045 / 1.468 | 3,207,960 |

두 세션 모두 추적 힙 시작·종료 0 B, 각 GOP 끝 증가 0 B. END OK 이후 가상 장비를 정지했다. 내부 파티션별 휘발 오버레이 0/0/4섹터, 디스크 쓰기 오류 0. 프로그램의 쓰기 대상과 게스트 전체 기록량은 구분한다. 장기 누수나 실차 FPS를 입증하지 않는다. 3,600장은 현장으로 이관한다.

입력 준비·검산·로그·대기는 구간 FPS에서 제외한다. 게스트 스케줄링은 포함될 수 있다. 기본 48장은 ABBA 순서다. MID와 LONG은 비어 있는 표지 파일 하나만 허용한다. 디블로킹 기본값 유지, NEON 강제 없음. [순정 출력 연구](../oasis39-stock.md)는 DMB 소유 화면에서 얻었다. 독립 프로세스의 overlay 소유·반환과 후방 선점이 미확인이라 화면을 열지 않았다. UYVY 메모리 변환은 실제 DirectDraw 출력 측정과 구별한다.
