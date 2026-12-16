# OASIS 순정 부팅 독립 시험

## 조건과 결과

2026-12-16에 Astra의 실폰 시험 종료와 단독 사용 동의를 받은 뒤 순차 실행했다. 초기 `f2341af`와 연구 브랜치 `f0aef3a`를 같은 호스트와 입력으로 비교했다. stock `.061` kernel SHA-256 `272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e`, APP overlay `a975ae598b23b0d9071b303fe5c323e4fc13816d4a08597c63badb1cfc1aa197`, 4,094,689,280바이트 media image, native block clock, 4.5 MHz virtual clock, LCD mode 2, 자동 터치 보정을 사용했다. RAM 오버레이 이외 원본 쓰기와 USB는 없다. `assist_navi_start`와 터치 좌표 강제 보정은 끄고, 보정 완료 및 AV 등록 후 기존 MICOM 내비 시작 패킷을 한 번 보냈다. Tk 표시창 없이 동일한 viewer 프레임 수집을 유지했다.

| 조건 | 3회 호스트 경과초 | 중앙값 | 결과 |
|---|---|---:|---|
| 초기 | 49.792, 45.678, 41.751 | 45.678 | 세 번 모두 동의 화면 전 idle |
| 현재 | 42.795, 44.646, 41.249 | 42.795 | 세 번 모두 동의 화면 전 idle |
| 현재 + 실험적 보정 검사 | 45.434, 42.367, 43.463 | 43.463 | 세 번 모두 동의 화면 전 idle |
| 현재 + cProfile | 69.803 | — | 동의 화면 전 idle, 1회 |

측정 대상은 **동의 버튼까지의 부팅 시간이 아니라, 동의 화면에 이르지 못한 상태에서 guest idle에 도달한 시간**이다. 이벤트와 가상 tick 수가 회차마다 달라 두 버전 간 부팅 성능 또는 회귀 커밋을 결론낼 수 없다. 사용자 관측 1–2분과 비교할 수 없으며 지도·메뉴 성능 역시 측정하지 못했다. 코드가 있는 과거 viewer의 `assist_navi_start`는 `tools/view_gd13my.py:509`에서 조건을 확인한 뒤 ARM `0x16708`의 R4를 바꾸는 훅이다. 이 시험은 이를 사용하지 않았다. MICOM 패킷 수신 이후에도 순정 상태 기계는 대기했고, Astra도 R4 강제 없이 성공하는 경로를 아직 확인하지 못했다. 위 결과는 잘못된 응답을 주입해 이 차단을 숨기지 않는다.

시계는 host monotonic, process CPU, 32,768 Hz guest timer tick을 별도 기록한다. 예를 들어 current-input은 idle 시 6,196,375 tick과 wall 42.795초다. 단순 tick/wall은 약 4.42배이지만 idle과 이벤트 진행 중 가상 시계가 뛰므로 실제 CE 시계 정확도나 지속적인 실행 속도로 해석할 수 없다. 원시 비식별 카운터와 이벤트·각 입력 조건은 [JSON](RAW_LOGS/stock-boot-summary.json)에 있다. 전체 원본은 시험 호스트 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/stock-boot/`에 보존하며 serial 내용은 저장소에 옮기지 않았다.

## 프로파일 결과와 한계

현재 조건의 cProfile 1회는 69.803초로 무계측 중앙값 42.795초보다 약 63.1% 길었다. 유휴에 이르는 경로와 tick 수가 완전히 같지 않으며 표본 하나라 오버헤드의 정확한 분포는 아니다. [함수별 원본 집계](RAW_LOGS/stock-profile-summary.json)는 5,389만 호출을 보여준다. Unicorn `emu_start` 자기 시간 23.059초와 누적 69.177초, `service_block` 863,112회/누적 34.242초, `poll_irq` 863,112회/누적 17.814초, `reg_read` 1,106,462회, `calibration_contact` 339회/누적 8.027초, `scanout_pixel` 3,534,089회, `capture_rgb` 1,325회/누적 3.592초다. 함수 누적 시간은 중첩되고 cProfile 비용을 포함하므로 더해서 CPU·MMC·렌더링의 비율로 제시할 수 없다. Unicorn 자기 시간 또한 네이티브 명령 실행만의 시간이 아니다. 순정 환경은 DSP 미실행이라 DSP 비용을 분리하는 대조로 유용하지만, 부팅 성공 및 사용자 응답성의 증거는 아니다.

## 최적화 실험 및 판단

터치 보정의 불투명 RGB565 탐지를 행 단위로 처리하는 [실험 패치](calibration-experiment.patch)는 합성 검사의 25회 실행에서 181.6–186.5ms를 8.2–8.8ms로 줄였다. 색상 키가 있는 경로는 기존 동작을 유지하고 8개 합성 양성·음성 조건을 비교했다. [합성 자료](RAW_LOGS/calibration-bench.json), [재현 코드](../../../tools/oasis_perf_calibration_bench.py). 그러나 실제 세 회차의 idle 시간은 기준 42.795초 대비 43.463초여서 전체 개선을 입증하지 못했다. 사용자 조건에 따라 실행 코드에는 **채택하지 않았다**. 이 패치는 연구용이며 먼저 격리 worktree에 적용해야 합성 코드를 재실행할 수 있다.

## 재현 및 다음 과제

게스트 단독 점유를 Astra와 조정하고 다른 WinCE·스마트폰 시험이 없는지, D: 여유 8GiB 이상인지 먼저 확인한다. 기존 viewer의 `ReadOnlyHsMmc`는 이미지에 직접 쓰지 않고 휘발성 오버레이를 사용한다. 현재 harness는 512MiB 이상의 가용 RAM과 일부 알려진 게스트 프로세스를 검사하지만, 다른 종류의 게스트를 전부 탐지한다고 보장하지 않는다. 사용자 데이터와 원본 보호는 운영자가 별도로 확인해야 한다.

```powershell
$py='C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe'
& $py -B tools/oasis_perf_boot.py --repo <worktree> --out <new-empty-output-prefix>
& $py -B tools/oasis_perf_boot.py --repo <worktree> --out <other-prefix> --profile
& $py -B tools/oasis_perf_boot_summary.py <output-directory> <run-name> <run-name> <run-name>
```

동의 픽셀을 못 찾으면 harness는 실패 코드 2를 반환한다. R4를 수정하지 않는 진짜 내비 시작에 필요한 MICOM 상태와 메시지 순서를 먼저 밝혀야 한다. 이후 세 회 이상 같은 이벤트에서 최초 LCD·동의·지도·메뉴, guest/host 및 CPU/RAM을 대조하고, `service_block`/IRQ 경계와 LCD 판정 빈도를 표본 기반 저오버헤드로 분리한다. MMC·USB·정확한 Python/native 비용과 실제 DSP 경로는 추가 계측이 필요하다. 이벤트 기반 변경이나 계측 축소는 IRQ·장치 순서 및 픽셀 동치 확인 전 채택하지 않는다.
