# OASIS 에뮬레이터 성능 연구 · 진행 중

2026-12-16 후속 순정·보조 진단 반복, 계측 비용 및 현재 차단점은 [STOCK-BOOT.md](STOCK-BOOT.md), [HANDOFF.md](HANDOFF.md)를 우선한다. 아래의 내구 시험 진행 중이라는 표현은 당시의 중간 기록이다.

## 환경 및 차단

독립 브랜치 `research/oasis-emulator-performance`, 기준 `2de7d2c`. 현재 Astra의 실폰 7200초 내구 시험이 진행 중이며 추가 WinCE 또는 실폰·USB를 사용하지 않았다. 조사 시작 시 가용 RAM 약 647MiB. 최초 비교부터 마지막 조건까지 단독 실행 전이며 초기/현재의 정확한 부팅 시간, 사용자 동의 표시, 지도·메뉴 반응과 LCD fps의 전후 차이 및 회귀 커밋은 **미확정**이다. 이 문서는 중간 결과다.

## 실제 관측과 시간 기준

Astra가 끝낸 로컬 `Workspace/astra-dsp/live05/live.jsonl`을 읽기 전용으로 집계했다. [집계 스크립트](../../../tools/oasis_perf_live_summary.py), [비식별 집계 JSON](RAW_LOGS/live05-summary.json): ACK 레코드 3245개, 첫 ACK부터 마지막까지 1800.6853 host seconds, ACK 처리량 1.8015/s. 로그의 ACK별 `host_dsp_ns`는 해당 ACK에 연결된 DSP 호출들의 합계이며 평균 220.785ms, 중앙값 206.796ms, P95 377.067ms, 최대 1044.136ms다. 이는 별도 실행·구간의 사용자 제시 DSP 호출 중앙값 489ms와 같은 표본이라고 볼 근거가 없다. 호스트 프로세스 user+system CPU 증가/host 경과는 0.9697, 최대 샘플 RSS 236.7MiB. 32,768Hz 가상 타이머의 tick 진행/호스트 경과 0.2095. 가상 타이머는 블록 기반 시계이고, 순정 CE 시계의 정확한 실제 시간이나 물리 LCD FPS로 단정하지 않는다. 원본 로그는 스마트폰 자료를 포함하므로 저장소에 넣지 않는다.

## 코드 경로 및 우선 후보

- `tools/emulate_gd13my.py:112`의 Cortex-A8 Unicorn은 ARM 명령 에뮬레이션을 수행한다. Unicorn은 [QEMU CPU 엔진 기반](https://www.unicorn-engine.org/docs/beyond_qemu)이며 ARM이 순전히 한 명령씩 Python으로 해석된다고 가정하면 안 된다. QEMU 자체도 [TCG 동적 번역](https://www.qemu.org/docs/master/devel/tcg.html)을 사용한다. 엔진 교체의 이득은 비교 전 미확인이다.
- `tools/oasis_guest_core.py`의 mailbox 0 처리에서 `self.session.send(value)`가 반환될 때까지 ARM을 실행하는 호출이 동기 대기한다. `host_dsp_ns`는 그 시간이며 게스트 시계와 구분된다. 커밋 `650587a`부터 도입된 연결이다. 이것은 직렬 경로의 확인이지 해당 경로가 전체 부팅의 원인이라는 증거는 아니다.
- `tools/build_oasis_core.ps1`은 외부 [tic6x-emu 7a7d9c98](https://github.com/jason-liu-4980/tic6x-emu/tree/7a7d9c98d9eb20e15dfa8b6c2876d25b42a74ec5)을 Zig `-O1`, `C6X_ENABLE_JIT=0`, stub JIT로 빌드한다. upstream은 GLib 기반 선택적 C-JIT를 제시하지만 Windows 빌드, PM_REFILL +2, surface write 관찰, IRQ·cycle·픽셀 동치, 성능은 미시험이다. `-O2/-O3`도 정확성·실행속도 실측 전 효능을 단정하지 않는다.
- `tools/gd13my_block_clock.py`는 사용 가능한 경우 native block clock·MMC FIFO/GPTIMER를 제공하며, 불가 시 `tools/emulate_gd13my.py`는 Python block hook으로 폴백한다. 이는 초기 기준 `f2341af`에도 존재한다. 설치 여부와 실제 활성 경로를 로그로 확인해야 한다. 매 MMIO 호출의 Python counters·deque와 LCD `capture`, MMC/FAT, USB/TLS·표면 검증이 후보지만 비중 미측정이다.
- 초기 `f2341af`와 현재 `2de7d2c`를 동일 세 파일로 비교하면 `emulate_gd13my.py` 58줄, `gd13my_mmio.py` 563줄, `view_gd13my.py` 817줄이 diff에 포함된다. 기능 증가나 코드 줄 수는 실행 속도의 증거가 아니다. 경로별 hot sample과 동일 이미지/조건 단독 실행이 필요하다.

## 안전한 국소 수정과 검증

`tools/oasis_stock_core.py`의 `access`는 events 기록 한도 3000건 이후에도 모든 정상 DSP 버스 접근에서 PC 조회·문자열·리스트를 만들었다. 이를 한도 이후에는 생략하고 예상하지 못한 접근 또는 QDMA 예외가 발생할 때는 같은 오류 기록을 생성하도록 했다. 실행·MMIO 동작과 검사 정책은 유지한다. 기존/변경의 정상 read/write, 알 수 없는 read/write, QDMA 예외 및 9000개 혼합 읽기·쓰기·미지원 접근을 trace 0·2999·3000건에서 차등 확인하고 Python 컴파일 검사를 통과했다. [재현](../../../tools/oasis_perf_callback_bench.py), [세 차례 합성 결과](RAW_LOGS/callback-bench.json): 10만 처리 72.8–75.7ms → 31.5–32.8ms, 모의 PC 조회 100000 → 0. Python 콜백만의 synthetic microbenchmark이고 실제 FFI 비용·DSP 속도·FPS 개선 수치는 아니다. 실기능 정상성, 실제 trace 분포와 A/B는 단독 실행 전 미검증이므로 Astra에 통합을 요구하지 않는다.

## 외부 영상

[영상](https://www.youtube.com/watch?v=veVSf5n4hBM)의 제목은 `표준형 2세대 순정 내비게이션 구동`, 제작자는 `성이름`, 길이는 230초, 설명은 음성 문제를 조사 중이라는 내용이다. 원래 페이지와 YouTube oEmbed를 통해 확인했다. OCU로 약 5초와 64초 화면을 관찰했으며 녹화 화면의 Windows 창 제목은 `SpeedNavi`, 상단에는 Bandicam 워터마크, 창 안에는 3D 지도와 메뉴가 보인다. 이는 원격 출력·Windows 네이티브 앱·CE 호환 계층·전체 시스템 에뮬레이션 어느 쪽인지 판별하지 못한다. 초기 HTML과 공개 댓글 세 개에는 사용 엔진의 식별이나 저장소가 없다. 동일 채널에 다른 단말기 내비 구동·펌웨어 이식 영상이 있으나 이 영상의 구현 근거가 아니다. 공개 재사용 가능한 해당 구현의 코드는 아직 발견하지 못했다. 녹화물의 지도 반응만으로 OASIS의 전체 WinCE 부팅 속도와 직접 비교하지 않는다.

## 남은 단독 시험과 구현 방향

1. 내구 시험의 종료 PID·로그와 가용 메모리, 다른 게스트 종료를 확인한 후에만 단독 실행한다. 동일 원본 및 복제 오버레이·화면·입력·호스트 전원 조건을 고정하고 `f2341af` 초기와 현재 순정, RC5, DSP 시험본 및 추적 조건을 각각 3회 이상 시도한다. 초기 버전의 장치 차이와 실행 실패는 별도 기록한다.
2. 호스트 부팅→동의 버튼, 지도 이동·메뉴 응답, LCD 화면 변화와 guest timer/host wall/process CPU, RSS, emu_start·MMIO·IRQ·MMC·USB/TLS·DSP·frame copy 비용을 계측하고 계측 켜기/끄기를 대조한다. 진입/출력 경계가 중첩되는 경우 합산하지 않는다. 화면 인식에 실패하면 원본 스크린 및 탐지 방법을 분리해 실패로 기록한다.
3. 기존 모델 최적화는 호환성 위험이 작고 계측 후 선택한다. QEMU system 이식은 이미 Unicorn이 번역을 쓰므로 MMIO와 장치 연결 비용·호환성 실증 없이는 효과 미정이며 비용이 크다. DSP C-JIT/컴파일 최적화는 실제 opcode, 타이밍, QDMA, watchpoint 및 픽셀·ACK 동치를 확보해야 한다. ARM/DSP 병렬화는 공유 메모리 소유권·이벤트 순서·중단 및 인터럽트 결정성이 필수다. 정밀/고속 모드는 관측 비용만 선택적으로 바꾸고 필수 HW 동작을 생략하지 않아야 한다. 위 선택지의 수치·비용은 향후 시험 전 추정이다.

추가 분해: 첫 ACK를 제외한 3244개 ACK에 연결된 `host_dsp_ns`의 합계는 715.4초로 같은 첫→마지막 ACK 구간 1800.7초의 약 39.7%다. `send`가 호출 스레드에서 동기 실행되므로 그 호출 중 ARM 진행이 대기하는 코드 근거가 있다. 단, 별도의 60.3% 전체가 ARM 실행이라는 뜻은 아니다. `oasis_live_phone.py:screen`은 각 ACK마다 RGB 합성·전체 화면 해시, VID 평면 480행 복사·변환·해시를 수행하고, `oasis_surface.py:complete`도 768000바이트 읽기·해시와 footprint 검사를 수행한다. 이 기능은 실측의 안전·정확성 검증에 필수이며, 현재 각 작업의 소요 시간은 분리하지 않았다. 부하가 없는 대조군과 결과 동일성 시험 없이 이 검사를 제거하거나 감소시키지 않는다.

과거 `docs/research/gd13my-hardware-acceleration/av8.md`에는 동일 조건으로 순정 파일 배치와 기존 RC5의 카메라 준비 약 1.1–2.1초 대 209초, 파일 배치 대조군 약 1.5–2.5초가 기록돼 있다. 이는 에뮬레이터 내 FAT 체인·파일 배치가 큰 지연에 관여할 수 있음을 보여주는 기존 대조이며, 같은 영상의 최초 동의 표시 시간이나 초기 에뮬레이터와의 성능 회귀를 보여주지는 않는다.

[프로파일러 준비](../../../tools/oasis_perf_profile.py)는 임시 가상 시험에 한해 Python 함수의 호출 횟수·자기 시간과 누적 시간, 호스트 경과 및 프로세스 CPU를 JSON으로 기록한다. `--help` 실행으로 출력 생성을 확인했다. cProfile 자체가 성능을 바꾸고 native Unicorn/DSP 내부는 분해하지 못하므로 반드시 무계측 실행과 비교해야 한다. 현재 실폰·WinCE 내구 시험 중이며 이 프로파일러로 게스트를 실행하지 않았다.

### DSP 실행 루프 중복 cycle 조회

`oasis_stock_core.execute.advance`는 동기 DSP 실행이 멈춰 있는 상태에서 루프 조건과 본문에서 `lib.get_cycle(cpu)`를 연속 두 번 호출했다. 고정 외부 엔진 `7a7d9c98`의 `core/c6x_core.c:490`은 `return c->cycle`만 수행한다. 루프 반복당 한 번만 읽도록 변경했다. 명령·사이클 생략이나 배치 크기 변경은 없다. [실제 루프 AST를 이용한 대조](../../../tools/oasis_perf_advance_bench.py)에서 빈 예산, 일반 예산, 배치 경계, 응답 도착, fault, undefined의 여섯 조건의 결과·사이클·단계·tail·오류를 비교했다. [세 합성 반복](RAW_LOGS/advance-bench.json): 10000 단계의 조회 20001→10001회, 시간 11.61–12.21→11.05–11.65ms. 모의 객체의 synthetic 미시 시험이며 실제 native FFI·영상 프레임 속도는 측정하지 않았다. 실행기가 비동기로 다른 스레드에서 동시에 진행하지 않는 현재 사용 계약에만 유효하며, 실제 게스트·DSP A/B와 정확성 검증 전 일반 통합을 보류한다.

### 전체 화면 불투명 UYVY 합성

`tools/gd13my_display.py:capture_rgb`는 색상 키와 alpha 설정이 없고 단일 UYVY 평면이 화면 전체를 불투명하게 덮어도, 가려지는 RGB565 GFX의 전체 색 변환을 먼저 수행하고 결과를 덮어썼다. 이 엄격한 조건에 한해 숨겨진 변환을 생략한다. 기존 RAM 읽기, 레이아웃 검사, 변환기, scanout/cache key, report와 출력 픽셀은 유지한다. 색상 키, alpha, 복수 평면이나 부분 화면은 기존 경로다. 재현 [차등 시험](../../../tools/oasis_perf_display_bench.py)은 실제 소프트웨어 색 변환으로 일반·단색·키·alpha·확대, 별도 memoryview 반환 및 캐시를 대조했다. 기존 관련 DISPC 단위 시험 두 개도 통과했다. [합성 타이밍](RAW_LOGS/display-bench.json)은 800×480, 매번 다른 GFX, 모의 고정 RGB 변환으로 8회 표시 시 기존 108.1–135.7ms → 29.1–38.3ms다. 이 수치는 화면 경로의 특정 조건만 나타내며 실제 변환기·WinCE·디스플레이 FPS가 아니다. 사용자가 보고한 DSP live의 실제 alpha/key 설정이 이 최적화 조건에 해당하는지는 미확인이다. 단독 게스트 픽셀·오버레이·카메라 회귀 및 성능 시험 전 통합하지 않는다.

### Gemini 제안과 기존 네이티브 경계

ARM은 Unicorn의 QEMU 기반 네이티브 DBT이며 `UC_HOOK_CODE`는 특정 관찰 주소에만 설치하고 전역 가상 시간 경로는 `UC_HOOK_BLOCK`을 쓴다. native block clock이 없으면 매 블록 Python fallback이고 DLL이 있으면 C에서 deadline까지 처리한다. C64x+는 Python 내부 인터프리터가 아니라 native C `tic6x-emu`이며 Python이 ctypes step·MMIO·QDMA 콜백을 중재한다. native MMC FIFO 및 GPTIMER 보조도 이미 존재한다. 따라서 Cython/C++로 전면 이전하기 전 실제 사용 중인 DLL·활성 hook, 경계 호출 횟수 및 wall/CPU 비중을 따로 확인해야 한다.

타이머는 `service_block`의 다음 deadline이 이미 일부 이벤트 지향이지만 폴링도 남아 있다. 폴링 제거는 IRQ 순서·동시 기기·guest clock 차등 검증 전 제안 수준이다. framebuffer 변경 영역 갱신, SDL2/OpenGL은 LCD readback·키/alpha/후방 우선·scanout 일치가 필요하며 아직 비교하지 않았다. precise/fast는 펌웨어·장치의 필요한 동작과 검증을 건너뛰는 모드가 아니라 측정 및 관찰 빈도 선택으로만 설계해야 한다. CPU 엔진, Python 콜백, DSP native, 렌더링, 저장장치, logging, timer의 독립 wall/CPU 비중은 실행 환경 확보 전 미측정이다.

추가로 실제 PyAV 19.0.2 `UyvyConverter`가 선택된 것을 assert하고 같은 합성 RAM에서 캐시 무효화된 800×480 4장씩 세 차례 비교했다. 각 최종 RGB 프레임은 원본과 변경본이 바이트 단위로 같고 총 시간은 43.1–47.7ms → 14.0–16.8ms였다. 실행 환경은 진행 중인 내구 시험과 자원을 공유했으며 이 시험은 독립적인 단독 A/B가 아니다. 영상 입력·실제 프레임 갱신·게스트 시간의 개선은 아직 미확정이다.

### 라이브 검증용 UYVY 행 복사

`oasis_live_phone.screen`의 800×480 UYVY 평면에서 stride가 1600이면 기존 480개 행 slice와 join은 전체 768000바이트의 연속 복사와 같다. 이 조건만 memoryview를 통한 단일 복사로 바꾸었고 그 외 stride는 원래 경로를 유지한다. [합성 대조](../../../tools/oasis_perf_rowcopy_bench.py)는 bytes/bytearray/memoryview 각 8개 길이에서 바이트 단위 동치를 확인했다. [합성 50회 복사](RAW_LOGS/rowcopy-bench.json)는 45.6–48.4ms → 6.4–16.1ms. 실제 캡처·픽셀 검증 및 USB·FPS는 시험 전이다. 현재 진행 중인 기존 내구 시험과 실행 파일은 바꾸지 않았다.

Astra 제공 단독 시험 계획: 기존 2de7d2c 및 연구 변경에 동일 가상폰 `--count 24 --gop 8`, `oasis23/libc6x.dll`, DSP, LCD/ACK/IRQ/반납 검증을 유지한다. 후진 회귀는 `--count 8 --gop 4 --reverse-at 3`. Astra가 7200초 실폰 내구 시험의 종료와 스마트폰 원복을 통지하고, 프로세스/게스트 및 메모리 상태를 독립 확인한 후에만 실행한다. 본 항목은 아직 실행되지 않았다.

## 2026-12-16 단독 가상폰 A/B 및 후진 회귀

Astra가 실폰 3607.89초 시험 종료 및 스마트폰 원복을 통지한 후 이전 시험 PID 종료와 다른 게스트 부재를 확인했다. 기준 `2de7d2c`는 별도 detached worktree, 변경 `7d58a45`는 본 연구 worktree에서 차례로 실행했다. 둘 다 임시 FAT와 휘발성 eMMC 오버레이, 동일 가상폰, native clock DLL, DSP `oasis23/libc6x.dll`, CE `i30usb.dll` SHA-256 `079ee7645330eb8138f1db1d0f6802bc6a96b170beb175ec2201076b5bc26a9f`를 썼다. 새 기준 worktree는 기존 `aasdk.pb`를 해시 `98e82b9ce0509f1159a411d8d7b9cded58c9cf0fb05ede7b1e75a45cd475c81d` 확인 후 복사했다. 첫 시도는 이 파일이 없어 게스트 생성 전에 실패했으며 재시도만 집계했다.

`--count 24 --gop 8`: 두 조건의 스트림 SHA-256 `9d83c36b3fdefbb7c72db2afb7c5aed21c271b8242cf63e86d7d0d08b620b9f5`, DSP 엔진 SHA-256 `56809a211e809c175ba442ae83ca6bbcefc7ef67825d7d003aa48ec27cc06f5a`, 각 H.264와 24개 RGB 해시, 전체 DSP transactions(사이클·QDMA 횟수)가 일치한다. 각 24/24 ACK, 서로 다른 LCD 24장, 누락·억제 0, IRQ26 및 ACK/수신 각 31, 버퍼 반환 25(초기 재시도 포함)이고 자체 `verified`가 true다. [집계](RAW_LOGS/paired24.json), [원본](RAW_LOGS/baseline24/stream.json), [변경본](RAW_LOGS/patched24/stream.json), 각 field-diagnostics.log 참조.

| 지표 | 기준 | 변경 |
|---|---:|---:|
| ACK/호스트 초, 첫 ACK 이후 | 0.9470 | 0.9420 |
| 호스트 ACK 지연 중앙값 / P95 / 최대 | 1034.7 / 1081.0 / 1085.5 ms | 1008.8 / 1122.8 / 1153.7 ms |
| DSP 동기 호출 중앙값 | 667.1 ms | 660.4 ms |
| 호스트 CPU초 / 경과초 | 0.984 | 0.947 |
| 호스트 RSS 샘플 최대 | 234.9 MiB | 268.3 MiB |

각 조건 1회이며 변경 후 전체 처리량은 약 0.53% 낮았다. 중앙값 변화는 전체 성능 향상의 근거가 아니다. 이는 ACK/가상 LCD 검증 처리량이지 물리 패널 표시 FPS가 아니다. 실폰 라이브 전용 `oasis_live_phone.screen` 복사 변경은 이 가상폰 스크립트에서 실행하지 않아 이 시험으로 검증되지 않았다. 불투명 전체화면 scanout fast path의 실제 적중 횟수는 계측하지 않았다.

`--count 8 --gop 4 --reverse-at 3`: [결과](RAW_LOGS/paired-rear.json), [기준](RAW_LOGS/baseline-rear/stream.json), [변경](RAW_LOGS/patched-rear/stream.json). 각 verified, H.264 8장·LCD RGB 8장·DSP transaction 전부 일치, IRQ/ACK/수신 각 15, buffer 반환 9, 재시도 1, reverse 상태 complete. 가상 후방 패턴의 복수 번호, 포커스 반환과 AA 복귀가 각각 확인됐다. 후진 대기 시간 포함 ACK 처리량을 일반 스트리밍과 비교하지 않는다. 실제 차량의 표시권·물리 카메라 시험은 아니다.

시험 종료 후 고부하 시험을 추가하지 말라는 Astra 요청에 따라 조건별 3회 반복, cProfile on/off 오버헤드 및 기존 초기 emulator vs 최신의 동의 버튼/지도/메뉴·LCD 비교는 수행하지 않았다. Gemini가 요청한 CPU 명령, Python callback, DSP, 렌더, MMC, 로그와 타이머의 완전한 시간 비중도 미확인이다. 기준/변경 1회만으로 회귀 부재 또는 통합 안전성을 보장하지 않으며, 별도 단독 반복과 실폰·사용자 경로를 검토해야 한다. 연구 브랜치 변경의 광범위 통합·배포를 권고하지 않는다.

위 비교 재현:
```powershell
$env:PYTHONPATH="$PWD/tools;$PWD/src"
$env:GD13MY_CLOCK_DLL='D:/gd13my-h264-neon/build/gd13my-block-clock.dll'
$lib='D:/GD13MY-Dev-Interim/Workspace/astra-dsp/tic6x-emu/build/oasis23/libc6x.dll'
$ce='D:/GD13MY-Dev-Interim/Workspace/accel11-usb-rear/stream23/isolated-field-diagnostic-batch'
$py='C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe'
& $py -B tools/oasis_stream_guest.py --lib $lib --ce-build $ce --output <new-empty-dir> --count 24 --gop 8
& $py -B tools/oasis_stream_guest.py --lib $lib --ce-build $ce --output <new-rear-dir> --count 8 --gop 4 --reverse-at 3
& $py -B tools/oasis_perf_pair_compare.py <baseline-dir> <changed-dir>
```
실폰·USB 기기가 해제되고 다른 WinCE 프로세스가 없는지 먼저 확인하고 한 번에 하나씩 실행한다. 위 조건에서 실제 전화 연결은 사용하지 않았다. D: 종료 시 여유 약 56.9GiB.
