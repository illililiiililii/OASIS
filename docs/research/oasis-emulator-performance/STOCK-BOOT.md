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

## 기존 시작 보조를 켠 별도 진단

위 차단을 구분하기 위해 Astra와 사용 시간을 조정한 뒤 기존 viewer의 `assist_navi_start`를 명시적으로 사용해 초기와 현재를 교차 실행했다. 이 보조는 게스트 R4를 0에서 1로 변경한다. 따라서 이 실험은 **게스트 상태를 보정한 진단이며 실제 비강제 순정 부팅이 아니다**. 다른 조건은 위와 같다. 각 회차는 로그의 `Showing NAVI AGREE BUTTON`과 실제 LCD 버퍼의 동의 버튼 픽셀을 모두 확인한 시각이다.

| 조건 | 동의 픽셀까지 호스트 초 | 중앙값 | 게스트 tick 범위 |
|---|---|---:|---|
| 초기, 보조 | 36.751, 36.927, 39.723 | 36.927 | 5,688,703–5,714,652 |
| 현재, 보조 | 36.892, 50.313, 39.143 | 39.143 | 5,729,094–5,772,362 |
| 현재, 보조와 cProfile | 63.339 | — | 5,755,046 |

현재 중앙값은 초기보다 약 6.0% 길지만 회차 간 변동과 경로 차이가 있어 특정 커밋에 의한 회귀로 결론낼 수 없다. 사용자 관측 1–2분과의 차이는 화면·이미지·실행 설정이 같다고 확인되지 않아 해명하지 못했다. 본 시험은 헤드리스 viewer의 LCD 버퍼 검사이며 물리 LCD의 프레젠테이션 완료 시각이 아니다. 프로파일 1회는 현재 무계측 중앙값보다 약 61.8% 길고, 시계 tick과 화면 검사 횟수도 완전히 같지는 않다. [각 원시 이벤트](RAW_LOGS/assisted-boot-summary.json), [프로파일 집계](RAW_LOGS/assisted-profile-summary.json). 아래의 지도·메뉴 파일럿도 비강제 순정 경로는 아니다. `rss_bytes`는 종료 시 RSS이며 peak RAM이 아니다.

차단 경로를 분리하기 위해 위 APP overlay SHA `a975ae59…`의 `/Application/uComH_New.exe`를 오프라인 읽기 전용 추출했다. 파일 SHA-256 `be9fbee622233b65a6f6c5775cee98fa93017ccf115ab53beb181a2ca6b3c029`, 이미지 베이스 `0x10000`이다. 동명 `stock-guarded.img`라도 기존 `binding9.md`의 해시 `34809b62…`와 동일한 이미지라 가정하지 않는다. [재현 가능한 Capstone 명령과 바이트](RAW_LOGS/ucom-start-branch.json), [추출물 검사 스크립트](../../../tools/oasis_perf_ucom_branch.py):

1. `0x166b4`는 호출 인자 R3를 R4에 복사하고, `0x16708`은 R4를 0과 비교한다.
2. `0x16718`의 `BNE 0x16968`은 `CStateStandBy:: From App` 로그 분기다. 이 분기 `0x169b0`–`0x16a24`는 `E0/04` 또는 `E0/05`를 확인하고 상태 갱신과 가상 호출을 수행한다.
3. 비강제 시험의 동일 패킷은 원본 로그에서 `From UCom`으로 수신됐다. 로그와 분기 근거를 합치면 기존 훅은 이 요청을 App 분기로 보내는 보조다. 어떤 정상 앱이 `E0/04`를 언제 발신해야 하는지, 실제 차량 입력과 등가인지, 성능에 미치는 영향은 **미확인**이다.

## 동의 후 내비·메뉴 파일럿

현재 버전에서 기존 R4 시작 보조와 기존 `GuestGL` 모델을 켜고 가상 터치로 동의, 기존 MICOM 경로로 메뉴 요청을 시도했다. 이 단일 예비 시험은 지도 이동이나 화면 FPS의 반복 비교가 아니다. 동의 픽셀은 시작 후 53.818초, 동의 터치 큐 입력도 그때, NAVI의 동의 처리 로그는 235.252초, 내비 준비 로그 및 메뉴 입력 큐는 235.900초였다. 240초 제한에서 메뉴 ACK에 도달하지 못했다. 터치 큐부터 내비 동의 로그까지 약 181.4초는 여러 순정 작업을 포함하며 특정 함수의 소요 시간으로 추정하면 안 된다. 원본 serial에는 동의 버튼 명령 로그가 두 차례 있으나 두 번 실제 눌렸는지 이 실험만으로 확정할 수 없다.

GL 보고서는 `Microsoft Corporation / GDI Generic / 1.1.0` software, guest swap 총 2회, ready 후 0회를 기록했다. 종료 시 [LCD 스냅샷](RAW_LOGS/menu-pilot-final.png)은 동의 화면이나 캐시된 마지막 영상일 수 있어 실제 LCD 표시 시점을 증명하지 않는다. [이벤트·카운터](RAW_LOGS/irq-and-menu-summary.json), 원본 호스트 로그는 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/stock-boot/current-menu-pilot.*`. 해당 파일럿 당시 consent 이벤트의 `lcd_stats`는 가변 객체 참조 때문에 시험 종료 때의 누계가 들어갔다. 이벤트 시각과 tick은 정상 별도 값이며 이후 probe는 통계를 복사하도록 고쳤다. 상태 변화마다 재현 가능한 스냅샷 및 최초 지도 픽셀 판정, GL 경로·호스트 부하 구분, 반복이 필요하다.

이 파일럿은 `guest_rtc=False`다. 원본 serial의 [문자열 집계](RAW_LOGS/menu-serial-summary.json)는 RTC I²C 주소 `0x51` 읽기 실패 문자열 2,433회, `ID_READ_RTC COMMAND FAILED` 804회, `[DrFish]` 4,828회를 기록한다. 문자열 출현 횟수이지 개별 I/O 호출 횟수로 단정하지 않는다. SysMag의 guest 시각 2:21.863부터 5:27.353까지 해당 프로세스 로그가 없는 구간에도 다른 로그 3,657줄 중 DrFish 관련 2,614줄이 있어 모든 게스트가 정지한 것은 아니다. 해당 숫자는 guest 로그 시각이며 host 지연으로 직접 환산할 수 없다. 현재 viewer는 별도 `EpsonRtc` BCD 레지스터 모델을 제공한다. 이 파일럿과 동일 조건에서 모델 유무를 대조하여 실제 읽기 성공, 로그량, 동의·지도 단계별 시각 및 LCD를 검증해야 한다. 아직 반복 대조가 없으므로 RTC 실패를 이 지연의 원인으로 확정하지 않는다. 모델은 저장 상태 없이 격리 실행하며 강제 성공 응답을 새로 만들지 않는다.

## RTC와 GPS 모델, 터치 소비 및 내비 초기화

현재 viewer의 기존 Epson RTC 모델은 `0e85fc4`에서 추가된 선택 기능이다. 아래 시험은 **모두** RTC 모델을 켰고, 동일 APP·kernel·native clock·소프트웨어 GL·R4 시작 보조를 사용했다. GPS 조건의 `VirtualGnb`는 고정된 합성 `#STAT` 메시지를 포함하는 기존 가상 모델이며 실기 GPS가 아니다. 조건별 3회 중 첫 회는 터치 SPI 관측 전 파일럿, 나머지 2회는 SPI 관측을 사용했다. 타이밍은 host monotonic 초다. [원시 이벤트·조건·카운터](RAW_LOGS/consent-stages.json), [집계 코드](../../../tools/oasis_perf_consent_summary.py).

| 조건 / 회차 | 동의 픽셀·터치 큐 | 게스트 SPI down / up | 앱 동의 로그 | 메뉴키 ACK 뒤 프레임 변화 | GPS reset 로그 / 모델 송신 |
|---|---:|---:|---:|---:|---:|
| GPS 없음 1 | 38.49 | 미계측 | 168.09 | 182.53 | 842 / — |
| GPS 없음 2 | 38.55 | 38.62 / 38.93 | 165.29 | 179.68 | 840 / — |
| GPS 없음 3 | 37.68 | 37.68 / 37.81 | 169.60 | 186.68 | 838 / — |
| 가상 GNB 1 | 39.40 | 미계측 | 170.70 | 185.28 | 840 / 0 |
| 가상 GNB 2 | 38.40 | 38.41 / 38.54 | 165.00 | 180.06 | 832 / 0 |
| 가상 GNB 3 | 45.55 | 45.55 / 45.70 | 178.59 | 193.26 | 834 / 0 |

SPI 계측 네 회의 큐→down은 2.6–65.6ms, down→up은 0.125–0.312초, up→앱 로그는 126.36–132.90초다. 이 조건의 긴 구간은 첫 SPI 전달 대기가 아니다. 다만 장치가 명령을 소비한 시각은 WinCE 터치 메시지 전달이나 앱의 동의 이벤트 수신 시각과 같다고 보장하지 않는다. 각 회차 종료 PNG를 직접 확인해 모두 순정 지도 이미지임을 확인했다. 메뉴키 로그와 이후 다른 프레임은 확인됐지만 메뉴 화면의 픽셀은 확인되지 않았다. [대표 화면](RAW_LOGS/rtc-map-capture.png)은 물리 LCD가 아닌 에뮬레이터 버퍼다. peak working set은 350–417MiB이며 종료 후 RSS가 아니다.

GNB 관측 두 회에서 GPIO 리셋 assert/release는 각각 834/833회와 836/835회, 최종 상태 `reset asserted`, UART 시작 메시지 전송 0건이었다. 마지막 회의 release→다음 assert 간격은 835개, guest tick 중앙값 3,606, 최대 34,121이다. 모델의 120ms 준비 시작 시점은 첫 장치 서비스 호출이며 UART 조건도 필요하므로 이 간격만으로 송신 실패의 단일 원인을 확정할 수 없다. 두 조건을 정상 GPS 응답 유무 비교로 보고하지 않는다. RTC off 파일럿은 오류가 발생했고 on 시험에서는 해당 오류 문자열이 없었지만, 서로 1회와 3회이고 조건·계측이 완전히 같지 않아 지연 개선의 인과는 미확정이다.

## 내비 단계와 에뮬레이터 경계 계측

선택적 경계 계측 한 회는 SPI up→동의 로그 148.24초였다. SPI 계측만 켠 두 회 126.36/131.79초와 비교하면 오버헤드가 상당하다. 재현 탐색용이며 총 두 phase-profile 회차만 있어 정밀한 구성 비중은 아니다. 동일한 방식의 다음 한 회에서 실제 NAVI serial 마커를 매 LCD 관측 시 확인하고 host wall과 guest tick을 기록했다. [마커 간 원시 차이](RAW_LOGS/navi-phase-markers.json), [동일 조건 대조](RAW_LOGS/consent-profile-comparison.json), [재현 코드](../../../tools/oasis_perf_phase_summary.py). 마커가 화면 폴링 사이에 생성되면 확인이 늦으며, 누적 계측은 아직 반환하지 않은 경계 호출을 마커 시점에서 포함하지 않을 수 있다.

| 로그 마커 구간 | 호스트 초 | IRQ poll 횟수 / 누적 초 | LCD capture 횟수 / 누적 초 |
|---|---:|---:|---:|
| 터치 SPI up → InitNavi Step1 시작 | 19.39 | 231,096 / 3.74 | 548 / 1.80 |
| Step1 시작 → Step1 종료 | 38.66 | 432,711 / 6.66 | 1,098 / 3.04 |
| InitMap 시작 → SetRegPointInfo 종료 | 38.32 | 520,213 / 6.62 | 1,081 / 2.95 |
| Step2 시작 → 백업 설정 복원 로그 | 21.66 | 288,489 / 4.07 | 619 / 1.71 |
| DSIM 생성 로그 → 앱 동의 로그 | 13.09 | 158,077 / 1.80 | 367 / 1.16 |

이 숫자는 로그 마커 간 시간이며 해당 NAVI 함수만의 CPU 시간이나 단독 원인이 아니다. 전체 SPI up→앱 로그 137.20초에서 IRQ poll 1,696,658회/23.89초, LCD capture 3,885회/11.13초, MMC command 13,133회/0.79초, 그 내부 backing read 6,016회/0.46초, UART write 266,893회/0.50초다. `devices_poll` 12.34초에는 LCD가 포함되고 MMC command에는 backing read가 포함되므로 항목들을 합산하면 안 된다. 호스트 파일 읽기 시간은 OS 캐시의 영향을 받으며 guest FAT 순회나 다른 ARM 작업을 제외한다. Windows thread CPU 타이머는 호출별 해상도가 거칠 수 있어 원본 CPU 합계는 참고만 한다. 1회에서 특정 병목의 해결이나 개선 폭을 주장하지 않는다.

## 직접 CPSR 읽기 후보: 미채택

추가로 IRQ active 상태일 때 기존 코드가 pending 검사를 하지 않으면서도 CPSR을 읽는 점에 착안한 조기 분기 후보를 [가짜 CPU·INTC 시험](../../../tools/oasis_perf_irq_active_bench.py)으로만 점검했다. active 상태 10만 회 중앙값 38.45→27.13ms, inactive는 39.06→52.22ms였다. [원본](RAW_LOGS/irq-active-bench.json). inactive 후보는 실험용 Python wrapper에서 기존 함수를 다시 호출하므로 이 수치를 실제 통합 후 오버헤드로 예측하면 안 된다. 실제 active 비율, Unicorn 레지스터 읽기 오류, IRQ 전달과 타이머 부작용을 검증하지 못했다. 이 후보는 제품 코드에 적용하지 않았으며 실제 성능 개선도 미확정이다.

이후 R4 진단 보조·RTC on·software GL·USB 없음의 WinCE 지도 경로 한 회에서 `poll_irq` 진입을 선택적으로 계수했다. 기한이 된 poll 2,320,198회 중 active는 0회, active 없음 2,320,198회였고 기한 전 호출 548,851회였다. 이 표본에서는 위 후보의 active 분기가 한 번도 적중하지 않았으므로 적용 근거가 없다. 계수기 자체가 Python 호출을 추가한다. 같은 설정의 비계수 대조 한 회는 동의 픽셀 19.87초·메뉴 ACK 후 화면 변화 93.50초, 계수 회차는 20.54초·93.94초였다. 각각 1회이고 동작 경로와 호스트 상태가 완전히 고정되지 않아 차이를 정확한 계측 오버헤드로 간주하지 않는다. 각각의 최종 캡처는 시계 영역 제외 픽셀 일치다. [계수 원본](RAW_LOGS/irq-active-map-1.json), [대조 원본](RAW_LOGS/irq-control-map-1.json), [캡처 비교](RAW_LOGS/irq-active-map-pixels.json). 과거 3+3 시험의 165–176초와 직접 비교하면 안 된다. 이 두 회의 실행 중 최저 가용 RAM은 약 3.2–3.3GiB였고 과거 회차는 약 456–642MiB였다. RAM 외 호스트 상황도 다르므로 시간 차이를 메모리 하나의 원인으로 확정하지 않는다. 메뉴 ACK는 메뉴 화면 확인이 아니며 실기 속도도 아니다.

`poll_irq`의 CPSR 읽기만 Unicorn Python wrapper 대신 같은 공개 C API `uc_reg_read`로 호출하고 반환 오류를 검사하는 실험을 probe에 격리했다. ARM 모드·IRQ 마스크·조건 플래그 7종의 실제 Unicorn 값은 일치했다. [3회 미시 시험](RAW_LOGS/cpsr-bench.json)은 5만 호출 중앙값 wrapper 245.7ms, 직접 86.7ms이나, 이것은 독립 API 비용이고 guest 속도는 아니다.

동일한 보조 동의 조건에서 기존 36.892/50.313/39.143초, 후보 45.281/40.410/44.961초로 후보 중앙값 44.961초가 기존 39.143초보다 길었다. baseline 세 회와 후보 세 회는 교차 배치하지 않았고 tick과 호스트 부하가 달라 후보가 실제로 느리다는 결론도 불가능하다. 그러나 개선이 입증되지 않았으므로 제품 실행 코드에 채택하지 않았다. [원시 요약](RAW_LOGS/irq-and-menu-summary.json), [API 대조](../../../tools/oasis_perf_cpsr_bench.py), 실험은 `oasis_perf_boot.py --fast-cpsr-experiment`다. 이 세 회는 동의 픽셀 및 시리얼 표시만 확인하며 IRQ 이벤트별 순서, 오류 전달, 후방·DSP 회귀는 검증하지 않았다.

IRQ 소스가 하나일 때 `pending()`이 반환하는 임시 리스트를 만들지 않는 별도 후보도 [격리 대조](../../../tools/oasis_perf_irq_first_bench.py)했다. 호출 순서·소스 조합 42개와 마스킹된 타이머의 latch가 일치했으며, 아무 인터럽트가 없는 합성 소스 10만 번의 [세 회 중앙값](RAW_LOGS/irq-first-bench.json)은 18.71ms→14.16ms였다. 실제 타이머·게스트·호스트 시간과는 다르며, 절대 차이가 작고 실제 경로의 1개 소스 비율도 고정돼 있지 않으므로 WinCE를 추가 기동하거나 제품 코드에 채택하지 않았다.

## 프로파일 결과와 한계

### Unicorn 블록 경계 독립 실험

기존 소스의 `KernelRun`은 가상 타이머를 사용할 때 `install_block_clock`으로 이미 네이티브 C 블록 훅을 설치한다. C 훅은 매 블록 명령 크기를 누적하고 deadline이나 예외 감시 조건에 도달할 때만 Python `service_block`을 호출한다. DLL 부재 시 Python 블록 훅으로 폴백한다. 따라서 모든 블록에서 Python으로 전환하는 비용을 현재 기본 경로의 미해결 비용으로 해석하면 안 된다. 부팅 probe는 native clock 활성화를 기록했다.

실제 Unicorn ARM 엔진에서 `subs`/`bne` 20만 회를 실행하는 [격리 대조](../../../tools/oasis_perf_block_boundary_bench.py)를 작성했다. DLL SHA-256 `de47267a41d852c35871f4c6b45e0b4e4789f7e4c1915a2f584126e0540656e5`, 3회에서 Python 훅과 기존 네이티브 훅의 최종 레지스터와 400,000 가상 단위 및 deadline 서비스 390건의 순서·주소·크기가 일치했다. 중앙 host wall은 no hook 2.69ms, 매 블록 Python 248.20ms, native→deadline Python 4.28ms였다. [원본](RAW_LOGS/block-boundary-bench.json). 첫 no-hook 회차는 9.57ms로 작은 시간값의 변동이 크며 Windows CPU 타이머 해상도도 거칠다.

같은 실험을 2만 루프와 세 가지 고정 deadline으로 나눈 탐색적 시험에서는 서비스 20,000회(매 블록)일 때 Python/native 중앙 37.55/43.64ms, 625회일 때 26.31/1.76ms, 39회일 때 30.56/0.59ms였다. [원본](RAW_LOGS/block-boundary-dense.json), [중간](RAW_LOGS/block-boundary-medium.json), [낮은 빈도](RAW_LOGS/block-boundary-sparse.json). 이는 빈번한 Python 경계 호출의 비용과 이미 적용된 필터의 중요성을 보여주지만, 장치·MMU·IRQ·DSP가 없는 2명령 합성 루프다. 관찰한 비율을 전체 부팅 속도 또는 적용 가능한 성능 향상으로 환산하지 않는다. deadline을 늘리면 IRQ·타이머·VFP 예외 순서가 바뀔 수 있으므로 변경하지 않았다. 기존 native timer/MMC 관련 선택 단위 시험 3건 통과만으로 실제 WinCE 동치가 입증되지는 않는다.

### MMC FIFO 경계 독립 실험

기존 native block-clock DLL은 MMC FIFO의 일반적인 4바이트 읽기를 C에서 처리하고 각 512바이트 경계는 Python에 돌려 상태를 갱신한다. 실제 `ReadOnlyHsMmc`와 Unicorn ARM 읽기 루프를 사용해 미리 채운 합성 FIFO 256KiB를 같은 DLL·블록 시계에서 Python MMIO와 native FIFO로 각 세 번 교차 대조했다. 최종 데이터 SHA-256, 262,144바이트 읽기 및 BRR/TC 상태가 일치했다. Python MMIO 호출은 65,536→512회, host wall 중앙값은 300.32→14.15ms였다. [재현 코드](../../../tools/oasis_perf_mmc_boundary_bench.py), [원본](RAW_LOGS/mmc-boundary-bench.json). 각 섹터 경계에서 IRQ 전달 순서까지 검사한 결과는 아니며 실제 FAT, 파일 읽기, 디스크 캐시와 게스트는 포함하지 않는다. 이미 존재하는 경로를 비교한 결과이므로 별도 신규 최적화나 실제 부팅 개선치가 아니다.

### 전체 경로 cProfile의 한계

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
