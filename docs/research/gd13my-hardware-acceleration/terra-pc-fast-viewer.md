# Terra · 선택형 PC 화면 스냅샷 실행기

`tools/oasis_fast_viewer.py`는 기존 `view_gd13my.py`와 동일한 인자를 받는 Windows 전용 선택형 실행기다. 이미 개발 브랜치에 있는 `oasis_perf_snapshot.py`를 해당 뷰어의 각 `WindowedRun`에 설치한다. 일반 실행기와 기본 동작, USB 옵션 및 하드웨어 모델을 변경하지 않는다. 프로세스 내에서 뷰어가 종료하거나 예외를 내면 클래스 생성자를 원복한다. 이 기능은 실기 펌웨어가 아니다.

```powershell
$env:PYTHONPATH='tools;src'
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B tools/oasis_fast_viewer.py --help
```

Terra 독립 브랜치의 수정된 reader는 진단 보조·RTC·software GL 지도 3+3회에서 시작→메뉴 ACK 후 프레임 변화 중앙 173.62→165.39초, 최종 지도 6장의 시계 제외 픽셀 일치를 기록했다. 독립 원본은 `research/oasis-emulator-performance` 브랜치의 `docs/research/oasis-emulator-performance/SNAPSHOT-OPTIMIZATION.md`와 `RAW_LOGS/fixed-map/`에 있다. 같은 reader 구조의 Astra PC 비동기 DSP·후방 연구 결과는 `dsp25.md`에 있다. 비교 환경은 다른 full-screen UYVY 표시 분기를 포함하므로 이번 개발 브랜치의 전체 기능과 속도가 동일하다고 가정하지 않는다. 실제 이 실행기로 GUI·장시간·실폰을 실행한 검증은 아직 없고 기본 활성화하지 않는다.

이번 검증은 `--help`, wrapper 초기화·정상/예외 시 원복 및 기존 viewer 27개 단위 시험이다. 실제 게스트나 화면 출력 시험은 아니다. 성능·정확도 판정에는 단독 자원, 동일 이미지·입력, 세 번 이상의 기준/후보 시험과 GUI·DSP·후방 및 실제 LCD 버퍼 대조가 추가로 필요하다. 물리 LCD나 차량 속도에 적용하지 않는다.

## 개발 브랜치 WinCE 3+3회

개발 브랜치 `2f88983`의 동일 reader와 display를 Terra 독립 worktree의 `oasis_perf_boot.py`에서 각각 선택하여 교차 순서로 실행했다. 기존 R4 시작 보조, RTC, software GL, 동일 APP/kernel과 USB 없음 조건이다. 이 harness는 실행기의 reader 설치 경로를 사용하지만 `oasis_fast_viewer.py` GUI wrapper 자체는 실행하지 않았다. 시작→메뉴 ACK 뒤 프레임 변경은 기준 86.15 / 84.96 / 84.85초, 후보 81.47 / **동의 화면 전 idle** / 83.73초였다. 후보 2는 host RAM 가드 중단이 아니며 시작 보조 mode 로그도 생성되지 않았다. 이 현상이 reader에 의한 것인지 또는 기존 시작 경로의 비결정성인지는 알 수 없다. 실패를 성공으로 대체하거나 제외하여 세 표본의 성능 향상을 주장하지 않는다.

다섯 성공 회차의 [최종 PNG 10쌍 비교](terra-fast-viewer/pixel-comparison.json)는 시계 영역을 제외하고 일치했다. 실패 회차의 PNG와 [여섯 원본 probe](terra-fast-viewer/)도 보존한다. 후보의 성공 회차는 각각 hit 2,315 / 2,387, miss 40 / 37, fallback 0이다. 실행 중 최저 가용 RAM은 1,811–1,972MiB였으며 page fault는 소프트 fault를 포함한다. 메뉴 ACK 및 화면 변경은 실제 메뉴 진입 증거가 아니다. 비식별 요약만 저장소에 두고 원본 serial은 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/main-snapshot-*.serial.log`에 보존한다. 이 결과로 기본 모드 승격이나 실차 안전을 승인하지 않는다.

## 보정 단계 유휴와 시험기 보완

원래 연구 probe는 동의 전 `guest_idle`을 즉시 종료했다. 일반 viewer는 이때 `run_window`에서 입력을 기다릴 수 있으므로 진단 보조·메뉴 시험에서만 기존 유휴 대기와 300초 제한을 유지하는 [probe](../../../tools/oasis_perf_boot.py)를 개발 브랜치에 보존했다. 비보조 유휴 기준은 즉시 종료하는 원래 방식이다. 이 변경은 viewer나 게스트를 변경하지 않는다.

새 probe의 탐색 회차는 후보 1회와 기준 1회가 지도까지 도달했으나 후보 두 번째는 300초 후에도 보정 화면에서 `guest_idle`이었다. [원본 probe와 PNG](terra-fast-viewer/). 실패 화면에는 두 번째 보정 표적 `(160,96)`의 검은 팔 네 곳과 흰 배경이 보이며 touch 장치의 샘플은 70개다. 이전 실패도 같은 70개 및 표적을 보였다. [요약 스크립트](../../../tools/oasis_perf_calibration_evidence.py), [결과](terra-fast-viewer/calibration-evidence.json). 이 샘플 수는 게스트가 보정점을 수락했음을 뜻하지 않는다. 즉, 조기 종료는 시험기의 문제였지만 유휴 대기를 허용해도 이 실패가 재발했으므로 그것만으로 실패 원인을 설명할 수 없다.

`view_gd13my.py`는 화면에서 점을 인식하면 터치 샘플을 큐에 넣으면서 즉시 `calibration_points`에 방문 처리하고, 이후 동일 점을 무시한다. 실제 보정 화면 전환이나 수락 전에 방문 처리될 수 있는 구조다. 다만 실패 회차의 방문 집합이 기록되지 않아 이 구조가 실제 정체 원인인지는 아직 모른다. 이를 확인하도록 새 probe는 이후 회차에서 보정점 큐 등록과 그때의 touch 소비 수를 숫자로 기록한다. 검증 전 시간 기반 재전송이나 중복 터치 폐기는 적용하지 않았다. 동일 실패를 재현하는 추가 게스트 실행은 중단했고, 기존 기록 비교와 선택 계측을 먼저 사용한다.

새 큐 등록 계측을 켠 후보 1회는 성공했다. [원본](terra-fast-viewer/main-calibration-trace-1.probe.json)에서 `(400,240)`, `(160,96)`, `(160,384)`, `(640,384)`, `(640,96)`, 확인 `(400,230)` 순서로 큐에 넣을 때 누적 touch 샘플은 각각 0 / 35 / 70 / 105 / 140 / 175였다. 표적 변화와 큐 등록의 시간은 8.84–10.12초, 동의 화면은 18.11초다. 이 한 번은 실패 시 visited 집합을 확인해 주지 않으며 터치 입력 수락과 장치 샘플 수를 동일하게 취급하지 않는다. 검증 부담 때문에 추가 동일 실패 반복은 하지 않았다.

이후 유휴 시 방문 집합, 화면에서 무조건 인식되는 표적, 미처리 touch 유무를 기록하도록 probe를 확장했다. [선택 계측 후보 1회](terra-fast-viewer/main-calibration-idle-1.probe.json)는 여섯 점을 같은 샘플 수에 등록하고 성공했으며 유휴가 없어 실패 조건의 집합을 얻지 못했다. 화면에서 표적을 인식한 시각과 게스트의 수락은 구별한다. 이 추가 1회는 성능 비교 표본이나 실패 원인 확정에 사용하지 않는다.

Sol과 자원 일정을 조율한 뒤 성공한 단독 회차에서 `--calibration-observe`로 현재 화면의 표적, 접촉 큐 등록, SPI 소비 수를 별도 기록했다. 화면 인식은 각 35개 샘플 뒤 기존 표적→미인식→다음 표적 순서였으며 동의 화면에 도달했다. [관측 원본](terra-fast-viewer/cal-observe-instrumented-1.probe.json), [미관측 대조](terra-fast-viewer/cal-observe-control-1.probe.json). 시작→메뉴 ACK 뒤 프레임 변화는 각각 95.49초와 86.04초였지만 각 1회로 관측 오버헤드를 분리·확정할 수 없다. [저장된 실패 화면의 오프라인 단위 대조](../../../tests/test_oasis_calibration_stall.py)는 실제 두 번째 표적이 있어도 방문 집합에 `(160,96)`을 넣으면 같은 점이 다시 반환되지 않음을 확인했다. 실패 당시의 집합과 실제 GUI의 터치 수락은 여전히 기록되지 않았으므로 이것만으로 원인을 확정하지 않는다. 추가 계측은 입력을 주입하거나 재전송하지 않는다.

Sol 협업 이후 같은 선택 계측의 추가 1회도 여섯 입력이 0 / 35 / 70 / 105 / 140 / 175 샘플에서 큐에 들어가 지도로 진행했다. [원본](terra-fast-viewer/solcoord-calibration-cached-1.probe.json). Sol의 저부하 개발이 병행된 시간이라 속도 비교에 사용하지 않으며, 유휴가 없어 실패 원인이나 실제 화면 입력 수락을 입증하지 않는다. 실패 재발을 확정할 때까지 무조건 재전송하지 않는다.

## 순정 보정 호출 경계

핀된 00.061 ROM의 `Touch_Calib.exe` code SHA-256 `10e5034b81467e05ba54d5d69481ff7a22a99556da2647653ef8575138d4e98e`, entry RVA `0x1968`. 정적 ARM 명령 `0x11628`은 `0x118d8` thunk를 통해 `[0x12030]`을 호출하고 이 슬롯은 `coredll!TouchCalibrate` `0x40023968`, ordinal 877을 가리킨다. coredll 해당 코드는 간접 테이블 `+0x330`을 호출한다. [원본 명령·주소](terra-fast-viewer/calibration-rom-trace.json), [핀·부정 대조 포함 추출 스크립트](../../../tools/oasis_calibration_rom_trace.py), `tests.test_oasis_calibration_rom_trace`. 이는 정적 호출 경로이며 개별 표적 수락, GUI thread 또는 실패 원인을 확인하지 않는다.

후속 guest probe의 `--calibration-call-trace`는 진입 `0x11628`과 복귀 `0x1162c`에서만 물리 매핑 `0x80d60628/62c`와 순정 opcode를 함께 확인하고, 일치하는 경우 host wall·guest tick 및 복귀 값만 기록한다. CE 프로세스별 가상 주소 중복에 의한 다른 모듈 오인과 firmware 데이터 로그를 피하기 위한 조건이다. 선택 계측이므로 기본 동작을 바꾸지 않는다. 추가 WinCE 실행은 Sol과 충돌을 피하도록 직접 조율한다. 실제 호출·계측 비용 확인 전에는 정적 후보로만 취급한다.

## 오프라인 입력 경로 추가 검증

`tests.test_oasis_calibration_stall`은 실제 `WindowedRun.publish_frame`을 격리 호출하여 같은 표적이 화면에 남아 있을 때 첫 프레임에서 방문 집합이 즉시 갱신되고 34개 down과 1개 up이 큐에 들어간 뒤, 큐를 비워도 다음 동일 프레임에는 추가 샘플이 생성되지 않음을 확인한다. 별도로 저장된 실패 PNG의 실제 표적 검출을 대조한다. 큐 비우기는 합성 조건이며 실제 게스트의 입력 수락을 재현하지 않는다. 두 시험은 설계상 재시도 부재를 입증하지만 기존 실측 정체의 원인을 입증하지 않는다. viewer 로직은 변경하지 않았다. 관련 31개 단위 시험 통과.

2026-12-17 추가 호출 경계 시험 전에 별도 OASIS26 WinCE 뷰어의 실행을 발견해 단독 성능 비교를 시작하지 않았다. 기존 프로세스와 저장 데이터를 건드리지 않고 Sol에 일정 변경을 전달했다. 실행 가능해지면 같은 조건에서 계측 유무 각 1회로 먼저 호출 주소와 시간 차를 살펴보고, 실패 조건에서만 추가 원인 검증을 진행한다. 단일 쌍은 계측 오버헤드의 통계적 결론이 아니다.

기존 probe의 Python 실행기 감지는 `observe-phases-26.py` 래퍼를 누락했다. [PC 시험기의 감지 함수](../../../tools/oasis_guest_guard.py)에 기존 실행기 패턴을 추가했고, 실제 실행 중인 Python 부모·자식 두 프로세스를 식별하는 것을 읽기 전용으로 확인했다. 별도 단위 시험은 대소문자, 일반 viewer 및 무관한 프로세스를 대조한다. 33개 관련 시험 통과. 이 감지는 이름 기반의 보조 장치이며 알 수 없는 실행기, 접근 불가 프로세스, 비 Python 엔진과 경쟁 시작을 막는 운영체제 잠금이 아니다. 단독 측정 전 전체 프로세스와 자원 점검 및 Sol과의 조율은 여전히 필요하다.

## TouchCalibrate 호출 실제 관측

사용자 승인과 Sol의 미사용 확인 후 기존 뷰어를 창 닫기로 종료하고 USB 없는 단독 guest를 한 번씩 실행했다. 두 회차 모두 기존 R4 진단 시작 보조, RTC, software GL, cached scanout 및 보정 화면 관측을 사용했다. 비보조 순정 부팅 성능은 아니다. 대조군의 메뉴 ACK 후 프레임 변화는 host 84.207초, 호출 경계 계측군은 87.278초다. 각 1회이므로 이 차이 3.071초를 계측 오버헤드로 확정할 수 없다. 두 회차 모두 메모리 가드 중단은 없었고 최저 가용 RAM은 각각 약 2.58/2.58 GiB였다.

계측군에서 순정 `TouchCalibrate` 호출은 host 8.504초, tick 3,675,044, 반환은 host 10.256초, tick 4,064,233, 반환값 1이었다. 호출 전체 구간은 host 1.753초, guest 11.877초(32,768 Hz 환산)이며 개별 입력 수락 시간이나 CPU 사용 시간으로 해석할 수 없다. 다른 물리 매핑 또는 명령으로 판별되어 무시된 실행은 16회다. 여섯 표적이 큐에 들어가고 화면이 전환된 성공 회차이므로 기존 유휴 정체의 원인은 여전히 미확인이다. 두 회차 동의 화면 픽셀은 각각 host 18.203/18.139초에 관찰됐고, 동의 ACK는 77.678/80.256초였다. 메뉴 ACK 후 화면 변화가 메뉴 진입 자체를 증명하지는 않는다.

[대조 probe](terra-fast-viewer/cal-api-control-1.probe.json), [호출 추적 probe](terra-fast-viewer/cal-api-trace-1.probe.json) 및 동명의 PNG가 원본이다. 전체 serial은 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/cal-api-{control,trace}-1.serial.log`에 보존했다. 시험 후 원래 뷰어 인수와 저장 상태로 재기동했다. 최초 복원 시 누락된 Python 검색 경로 때문에 실행이 실패해 작업 디렉터리의 원래 모듈 경로와 native clock DLL을 지정해 다시 기동했다.

같은 두 원본에서 동의 터치 SPI up → `InitNavi_Step1` 시작 로그는 host 7.422/7.476초, Step1 시작 → 종료 로그는 17.484/17.875초, `InitMap` 시작 → `SetRegPointInfoToMd` 종료 로그는 16.957/17.283초였다. 로그 마커 간격에는 스케줄링과 대기가 포함되며 개별 함수의 순수 실행 시간이나 단일 병목을 뜻하지 않는다. 두 회차에서 같은 큰 구간이 관찰됐지만 각 조건 1회로 계측 영향·재현성은 판단하지 않는다. 후속 계측에서는 해당 구간의 기존 IRQ·저장장치·LCD·CPU 경계를 같은 host/guest 시계로 나누고 중첩 시간을 이중 합산하지 않는다.

## 동의 이후 PC 경계 계측

Sol과 조율하고 기존 통합 홈 뷰어를 정상 종료한 뒤, USB 없는 단일 guest에서 캐시 실험을 끄고 동일 R4 시작 보조·RTC·software GL·보정 관측 조건으로 대조 및 선택형 `--phase-profile`을 각 1회 실행했다. 동의 SPI up→ACK는 대조 70.122초, 계측 72.089초, 시작→메뉴 ACK 후 프레임 변화는 각각 103.045/101.906초였다. 단일 쌍이므로 프로파일 오버헤드나 성능 차이의 크기와 부호를 확정하지 않는다. 로그 기반 메뉴 ACK 및 프레임 변화가 메뉴 진입의 증거는 아니다.

계측 회차에서 로그 마커 사이의 host 경과와 해당 구간에 반환 완료된 Python 경계 누적치는 다음과 같다. CPU engine 전체 시간이나 게스트 함수의 순수 실행 시간은 아니다.

| 마커 구간 | Host 초 | IRQ poll 횟수 / 초 | LCD capture 횟수 / 초 | MMC 명령 횟수 / 초 |
|---|---:|---:|---:|---:|
| 동의 SPI up → Step1 시작 | 9.083 | 235,477 / 1.457 | 266 / 0.451 | 2,260 / 0.050 |
| Step1 시작 → 종료 | 20.929 | 433,341 / 3.045 | 609 / 1.029 | 5,264 / 0.126 |
| InitMap 시작 → 중간 종료 마커 | 20.986 | 563,992 / 3.116 | 606 / 1.046 | 2,717 / 0.070 |

후자의 backing read는 837회/0.026초로 MMC 명령 내부에 포함될 수 있다. `devices_poll`과 LCD 등 경계도 중첩되고 시간 측정 wrapper 자체의 호출 비용이 포함된다. Windows thread CPU의 개별 호출 해상도가 거칠어 합산을 CPU 비율로 사용하지 않는다. OS 파일 캐시, guest FAT 연산, ARM 실행·스케줄링과 실제 MMC 장치 지연은 이 표로 분리할 수 없다. IRQ poll은 검토 대상이지만 그 수치만으로 전체 지연의 원인을 확정하지 않는다.

[대조 원본](terra-fast-viewer/init-phase-control-1.probe.json), [계측 원본](terra-fast-viewer/init-phase-profile-1.probe.json), [마커 차분](terra-fast-viewer/init-phase-summary-1.json), [차분 도구](../../../tools/oasis_perf_phase_summary.py). PNG도 같은 디렉터리에 보존했다. 이번 관측의 guest·host 속도와 오래된 별도 메모리 압박 회차를 직접 비교하지 않는다. 종료 후 기존 뷰어를 원래 입력 및 상태로 다시 시작했다.

`OmapIntc.pending()`의 임시 리스트 생성을 없애기 위해 모든 소스 콜백은 계속 호출하면서 첫 IRQ만 보관하는 Python 루프를 탐색했다. 부작용 없는 가짜 소스 네 개·모두 비활성인 독립 마이크로 실험에서 20만 회 × 5의 중앙값은 기존 대비 약 1.04배의 시간이었다. 실행 중 통합 홈이 있어 노이즈가 있으며 실제 Unicorn·타이머 부작용을 포함하지 않는다. 개선 근거가 부족해 코어에는 적용하지 않았다. 특히 첫 pending에서 조기 탈출하면 뒤쪽 마스크된 타이머의 latch 갱신을 생략할 수 있으므로 허용하지 않는다.

## 보정 중 순정 드라이버 입력 관측

순정 `digen_touch.dll`의 `0xc0841350` 경로가 `0xc0841368`의 SPI 읽기 호출 뒤 `0xc084136c`부터 반환 워드를 상태·X·Y로 분리함을 확인했다. 상위 바이트가 `0xc1`이면 상태 3, 그 밖에는 상태 1로 작성한다. [해석 코드](../../../tools/oasis_touch_decode.py)는 핀된 순정 ROM에서 직접 읽은 `0xc084136c..0xc08413a8` ARM 명령을 Unicorn에서 실행하여 15개 합성 입력의 세 출력과 대조했다. 이 드라이버 입력 자체는 GWES의 보정점 수락 여부를 나타내지 않는다.

선택형 `--calibration-driver-trace`는 `--calibration-call-trace --calibration-observe`와 함께 쓰며, USB 없는 probe의 `TouchCalibrate` 호출 중에만 driver PC의 ARM 명령과 물리 매핑을 확인하고 합성 값·host wall·guest tick·SPI 소비 수를 기록한다. 최대 512건이며 초과·미일치 건수도 별도로 남긴다. 한 단독 정상 회차에서 PC `0xc084136c`는 물리 `0x80caa36c`로 관찰됐고 표적 여섯 개 각각 34개 상태 3과 1개 상태 1, 총 210개가 기록됐으며 누락·매핑 거부는 0이었다. API는 host 8.438초 진입해 10.117초에 1을 반환했다. [원본 probe](terra-fast-viewer/cal-driver-trace-1.probe.json), [화면](terra-fast-viewer/cal-driver-trace-1.png), 전체 serial `D:/GD13MY-Dev-Interim/Workspace/terra-perf/cal-driver-trace-1.serial.log`. 이는 정상 시 드라이버 입력과 API 반환을 연결한 사례이며 기존 두 정체 회차의 원인은 확인하지 못한다. 계측의 오버헤드도 한 회로 판정할 수 없다. 입력은 추가하거나 재전송하지 않았다.

## 합성 접촉 유실과 제한적 재입력 대조

USB 없는 별도 probe에서만 `--calibration-drop-second-test`로 `(160,96)` 표적의 합성 35개 응답을 의도적으로 0으로 바꾸었다. 정상 viewer·펌웨어·원본 이미지는 수정하지 않았다. [유실 회차](terra-fast-viewer/cal-fault-drop-1.probe.json)는 소비 수 70, 대기 중 touch 없음, 방문 집합에 해당 점 포함, 보이는 표적 `(160,96)` 상태에서 host 25.971초에 `guest_idle`이었고 45초 제한까지 완료되지 않았다. [유실 화면](terra-fast-viewer/cal-fault-drop-1.png)은 저장된 자연 발생 정체 [화면](terra-fast-viewer/main-idlefix-cached-2.png)과 800×480 전체 픽셀이 일치한다. 이는 같은 현상을 만들 수 있는 합성 조건일 뿐 자연 발생 실패에서 실제로 유실됐음을 증명하지 않는다.

같은 고의 유실과 `--calibration-retry-fault-test`를 함께 쓰는 [별도 회차](terra-fast-viewer/cal-fault-retry-1.probe.json)는 유실 35개, idle, 빈 큐, 대기/유지 touch 없음, 방문한 동일 표적 등 조건이 모두 맞을 때만 한 번 재입력했다. driver에는 `(160,96)` 누름 34개와 해제 1개가 전달됐고 표적 표시가 변했지만, host 150초 제한까지 API 성공이 관측되지 않았다. [마지막 화면](terra-fast-viewer/cal-fault-retry-1.png)에서 십자 중심은 `(160,132)`이며 기존 고정 표적 인식은 이를 찾지 못했다. 화면의 위치는 직접 픽셀로 확인했지만 이동이 왜 중단됐는지는 미확정이다. 조건부 1회 재입력만으로 복구가 입증되지 않았으므로 일반 viewer의 정책을 변경하지 않았다. [그림 비교 도구](../../../tools/oasis_calibration_image_compare.py), [격리 입력 장애와 재입력 조건 시험](../../../tests/test_oasis_calibration_fault.py). 두 실험의 전체 serial은 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/cal-fault-{drop,retry}-1.serial.log`에 보존한다. 단독 실행 뒤 기존 통합 홈은 복원했다.

재입력 큐 등록부터 종료 기록까지 guest tick은 6,501,576→65,008,379로 진행했다(32,768 Hz 환산 약 1,785.49초, 같은 구간 host 약 130.07초). 마지막 guest 보고의 종료 이유는 `time_limit`, fault는 없었다. 이는 guest 시계가 진행한 사실이며 보정 UI 스레드가 실행됐거나 표적 애니메이션이 정상 완료됐다는 증거는 아니다. 반면 유실만 넣은 회차의 마지막 보고는 `guest_idle`이었다. 두 상태를 같은 종류의 정체로 단정하지 않는다.

기존 전체 guest 보고를 [동일 형식으로 추출](terra-fast-viewer/cal-fault-stop-summary.json)하면 정상 관측, 유실만 주입, 유실 후 재입력의 전체 실행 GPTIMER1 읽기는 각각 1,388,754 / 893,362 / 56,638,463회이고 timer IRQ는 60,907 / 14,810 / 11,645회였다. 실행 길이와 경로가 달라 속도나 오류 비율로 단순 비교하지 않는다. 재입력 회차의 종료 시점 PC는 순정 `kernel.dll` `0x8402779c`, 물리 `0x8002779c`이고 정적 명령은 `ldr lr, [pc, #0x124]`다. 이는 단 한 종료 시점이며 5,664만 읽기의 발생 함수가 아니다. 일부 native timer 읽기는 일반 MMIO 주소별 집계에서 빠지므로 별도의 GPTIMER1 누계를 사용한다. 다음 독립 계측은 timer 읽기 호출의 **샘플 PC와 IRQ 상태를 시간순으로 함께 관측**해 busy loop 여부를 확인하고, 실제 장치 시각과 구별해야 한다. [재현 요약 도구](../../../tools/oasis_calibration_stop_summary.py)는 원래 guest 보고를 변경하지 않는다.

## 합성 재입력 후 타이머 읽기 위치 표본

별도 USB 없는 고의 유실+재입력 회차에서 기존 native GPTIMER1 읽기 값을 그대로 반환하는 [v1 연구 DLL 소스](../../../tools/oasis_timer_pc_sampler_v1.c)를 사용했다. 재입력 등록 후 offset `0x28`, 4바이트 읽기 32,768회마다 C에서 `uc_reg_read(PC)`를 한 번 호출했다. [원본](terra-fast-viewer/cal-fault-timer-pc-1.probe.json)에서 해당 읽기는 49,990,557회, 표본 1,525개, 읽기 오류 0, 저장 한도 4,096개 미도달이었고 표본 PC는 모두 `0x8400c348`이었다. **고정 간격 표본은 주기적 alias가 가능하므로 모든 읽기가 같은 위치라고 증명하지 않는다.** 전 구간 IRQ 상태와 읽기 호출자도 이번에는 기록하지 않았다.

Unicorn 격리 MMIO 대조에서는 instruction count가 없는 실행에서 `uc_reg_read(PC)`가 실제 load 명령이 아닌 번역 블록 시작을 반환할 수 있었고, instruction count가 있으면 load 위치를 반환했다. 따라서 표본 `0x8400c348`은 읽기 명령 자체라고 표기하지 않는다. 핀된 순정 ROM의 [정적 블록](terra-fast-viewer/cal-timer-rom-block.json)은 `0x8400c348`에서 시작하며 첫 조건 분기 전에 `0x8400c35c: ldr r7, [r3,#0x28]`을 포함한다. 이는 관련 OAL 코드 후보를 좁히지만 실행 중 코드가 정적 ROM과 같다는 별도 런타임 검증, 반복 호출의 상위 원인과 UI 스레드 상태를 대체하지 않는다. 정적 추출은 [핀 확인 도구](../../../tools/oasis_timer_block_evidence.py)로 재현한다.

연구 DLL과 Python sampler는 이 합성 fault probe에서만 선택하고 일반 실행에 적용하지 않는다. 실제 v1 시험 DLL SHA-256 `bb2e3087454eace59e0cd25f4ddb33de412e59034ce584faa87f274ac40ffb27`; [v1 sampler](../../../tools/oasis_timer_pc_sampler_v1.py)와 [격리 시험](../../../tests/test_oasis_timer_pc_sampler.py)은 동일 timer 반환값, PC 보고 특성, 비활성/빈번 표본 및 0 stride 거부를 대조했다. 재빌드된 DLL의 해시는 빌드 경로 등에 따라 달라질 수 있다. 초기 격리 실험에서 null CPU로 직접 timer 함수를 호출할 때 sampler가 잘못 역참조하는 결함을 발견해 guest 실행 **전에** 수정하고 해당 native timer 회귀를 다시 통과시켰다. 계측 DLL 및 `uc_reg_read`의 overhead는 독립적으로 정량화하지 못했으며 watchdog으로 끝나는 두 회차의 총 시간을 성능 차이로 쓰지 않는다. 전체 guest 보고와 serial은 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/cal-fault-timer-pc-1.{json,serial.log}`에 보존했고, 시험 후 통합 홈을 복원했다. 실제 차량이나 자연 발생 정체의 원인으로 일반화하지 않는다.

```powershell
& 'C:/Users/Admin/AppData/Local/i30-phase5-tools/zig/zig-x86_64-windows-0.15.2/zig.exe' cc -shared -O2 -o build/oasis-research/oasis-timer-pc-sampler.dll tools/oasis_timer_pc_sampler.c
$env:PYTHONPATH='src;tools;tests'
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B -m unittest test_oasis_timer_pc_sampler test_oasis_timer_block_evidence test_gd13my_native_timer
```

## 타이머 재호출의 LR 및 IRQ 마스크

별도의 동일 합성 유실+재입력 단독 회차에서 [v2 sampler](../../../tools/oasis_timer_pc_sampler.c)는 선택한 timer 읽기 48,877,288회 중 32,768회마다 PC·LR·CPSR을 읽었다. [원본](terra-fast-viewer/cal-fault-timer-lr-1.probe.json)의 1,491개 표본은 모두 PC `0x8400c348`, LR `0x84022ec8`, CPSR `0x600001d3`였고 레지스터 읽기 오류 0이었다. 이 CPSR의 mode는 SVC이고 IRQ 및 FIQ 마스크가 설정돼 있지만, 각 표본이 특정 짧은 임계 구간이라는 가능성을 배제하지 못한다. 정기 표본 alias와 계측 overhead는 미확정이다.

핀된 [정적 ROM 코드](terra-fast-viewer/cal-timer-wrapper-rom.json)는 `0x84022eb0`에서 저장한 포인터의 `+0x3c` 함수를 `0x84022ec4: bx r3`으로 간접 호출하고 복귀점이 `0x84022ec8`임을 보여 준다. 이는 표본 LR과 일치한다. `0x8401ff40`에는 그 wrapper의 직접 `bl` 명령이 있지만 그 명령이 이번 동적 호출자라는 증거는 아직 없다. 다음에는 가상 주소 번역과 읽기 실패를 안전하게 처리하는 제한된 stack/호출점 관측으로 상위 호출과 IRQ 마스크 지속 구간을 분리한다. 해당 정체가 고의 입력 유실에서만 재현된 사실과 실제 차량 미검증은 그대로다. 이번 DLL SHA-256은 `ca74d96fc41c2e14fae8a3854d3471a31fa6d54fc9c4f44dd4f97f73f6a35ece`이며 source와 실제 빌드 DLL은 연구 worktree에만 둔다. 기존 통합 홈은 시험 뒤 복원한다.

## 합성 재입력 후 상위 복귀 주소 표본

별도의 고의 유실·1회 재입력 회차에서 연구용 [stack sampler](../../../tools/oasis_timer_stack_sampler.c)는 timer 읽기의 524,288회마다 PC·LR·SP·CPSR을 읽고 최대 128회만 Python으로 전달했다. PC `0x8400c348`, LR `0x84022ec8`, SVC mode와 정렬된 SP일 때만 가상 주소를 각각 변환해 RAM의 `SP+24`, `SP+28`을 읽었다. 순정 정적 코드의 7개 레지스터 push와 wrapper의 LR 저장에 대응하는 첫 워드가 LR과 같고 다음 워드가 정렬된 ROM 범위일 때만 주소 후보를 기록한다. 원시 스택 내용은 기록하지 않는다. 이 구현은 guest 메모리와 timer 반환값을 변경하지 않는다. 일반 viewer에는 연결하지 않고 별도 probe의 고의 유실 및 재입력 조건에만 허용한다.

[원본 probe](terra-fast-viewer/cal-fault-stack-1.probe.json)는 35개 응답 유실 후 host 37.989초에 동일 표적에 재입력을 큐에 넣었고 host 151.050초까지 보정 완료를 관측하지 못했다. 재입력 이후 timer 읽기 42,626,535회, 표본 81개, 레지스터 읽기 오류 0, 조건 불일치 0이며 81개 모두 상위 복귀 후보 `0x8401ff44`다. 순정 ROM의 `0x8401ff40: bl 0x84022eb0`과 일치한다. 새 [넓은 정적 코드 추출](terra-fast-viewer/cal-timer-caller-loop.json)은 그 앞에서 두 필드 차이를 r0에 넣고 호출한 뒤 조건에 따라 `0x8401fed4` 쪽으로 되돌아가는 분기를 보여 준다. 변수의 의미, 반복 목적, 실시간 IRQ 마스크 지속 여부와 자연 발생 정체의 원인은 확인되지 않았다. 고정 간격 alias와 callback overhead도 미측정이다. 표본 SP의 정확성은 같은 push와 실제 native→Python MMIO callback을 수행하는 합성 Unicorn 대조로 확인했으나, 이로써 guest의 실행 중 코드가 정적 ROM과 동일함을 별도 검증한 것은 아니다.

추가 정적 대조에서 이 호출 경로 앞의 `0x8401ff10`은 `0x840229a8`을 호출해 CPSR IRQ 마스크 비트를 설정하고, 호출 다음의 `0x8401ff4c`는 `0x84022998`을 호출해 그 비트를 해제한다. [핀된 코드](terra-fast-viewer/cal-timer-irq-switch.json)를 그대로 Unicorn에서 실행한 8개 격리 대조에서도 IRQ 비트만 설정·해제되고 FIQ 마스크 비트는 보존됐다. 따라서 timer 표본의 IRQ 마스크는 정적 코드가 의도한 임계 구간과 부합하며, 그 자체를 IRQ가 영구적으로 막힌 결함의 증거로 해석하지 않는다. 각 표본 사이의 실제 경로 및 활성화 시간 비중은 여전히 미관측이다.

원본 전체 guest·serial은 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/cal-fault-stack-1.{json,serial.log}`, probe와 화면은 같은 접두사다. 연구 DLL SHA-256 `caa587bd0e4502f385ebe63868242f9ab05b7b633f60bbc26e79f1e3dd7ccab5`. 보호된 원본 이미지를 바꾸지 않았고 USB는 사용하지 않았다. 아래 빌드·부정 대조는 별도 worktree에서 실행하며, guest 시험 전에는 Sol과 자원을 조율하고 D: 여유·메모리를 확인한 뒤 기존 홈을 정상 종료하고 완료 후 복원한다.

```powershell
& 'C:/Users/Admin/AppData/Local/i30-phase5-tools/zig/zig-x86_64-windows-0.15.2/zig.exe' cc -shared -O2 -o build/oasis-research/oasis-timer-stack-sampler.dll tools/oasis_timer_stack_sampler.c
$env:PYTHONPATH='src;tools;tests'
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B -m unittest test_oasis_timer_stack_sampler test_oasis_timer_block_evidence test_oasis_timer_pc_sampler
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B tools/oasis_perf_boot.py --repo . --out <새-출력-접두사> --seconds 150 --diagnostic-assist --through-menu --software-gl-app 'D:/gd13my-h264-neon/build/gd13my-final-recovery/stock-GDdNavi.exe' --guest-rtc --calibration-observe --calibration-call-trace --calibration-driver-trace --calibration-drop-second-test --calibration-retry-fault-test --timer-stack-sampler build/oasis-research/oasis-timer-stack-sampler.dll
```

## PC timer 산술 특수화 탐색 · 미채택

현재 native GPTIMER counter 읽기에서 자주 쓰는 4.5MHz→32768Hz 나눗셈을 상수로 특수화한 [연구 DLL](../../../tools/oasis_timer_fast_research.c)을 별도로 만들었다. 그 밖의 주파수·너비·정지 조건은 기존 함수를 호출하며 정수 overflow도 기존 C 부호 없는 연산을 그대로 따른다. [20,000개 결정적 경계·무작위 입력](../../../tests/test_oasis_timer_fast_research.py)과 기존 Python timer 대조에서 반환값·읽기 계수가 일치했다. 이는 전체 주변장치·인터럽트의 동등성을 입증하지 않는다.

Unicorn 없이 동일 DLL 내부에서 3천만 회씩 기존·후보 순서를 교차한 다섯 쌍의 [원본](terra-fast-viewer/timer-fast-microbench-1.json)은 wall 중앙값 102.53ms→37.69ms였고 checksum은 일치했다. 뷰어 실행 중의 짧은 합성 산술 시험이며 컴파일러 인라인·호스트 부하가 포함된다. 앞선 실제 guest의 4,263만 timer 읽기는 151초 합성 fault 회차에서 관측됐을 뿐 이 마이크로 실험과 같은 실행 비용이 아니다. 전체 부팅·AA 성능 증가를 입증하지 못하며 예상 절감 규모도 전체 시간에 비해 작아 보이므로 일반 에뮬레이터에 적용하거나 guest A/B에 쓰지 않았다. 이는 PC 산술 후보의 선별 결과이며 실제 차량 개선으로 보고하지 않는다.

```powershell
& 'C:/Users/Admin/AppData/Local/i30-phase5-tools/zig/zig-x86_64-windows-0.15.2/zig.exe' cc -shared -O2 -o build/oasis-research/oasis-timer-fast.dll tools/oasis_timer_fast_research.c
$env:PYTHONPATH='src;tools;tests'
$env:GD13MY_CLOCK_DLL=(Resolve-Path build/oasis-research/oasis-timer-fast.dll).Path
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B -m unittest test_oasis_timer_fast_research test_gd13my_native_timer
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B tools/oasis_timer_fast_bench.py build/oasis-research/oasis-timer-fast.dll
```

## 정상 보조 부팅의 IRQ 마스크 표본

기존 native block-clock 함수를 그대로 호출하는 별도 [연구 DLL](../../../tools/oasis_irq_mask_sampler.c)에서 일정이 된 서비스 경계 256회마다 CPSR을 한 번 읽었다. prefetch 복귀 및 VFP 재시도 감시가 켜진 경계는 제외한다. 기존 `service_block` 및 IRQ·장치 호출 순서는 변경하지 않는다. 이 서비스 경계는 **IRQ와 장치 poll 양쪽을 포함**하므로 모든 표본을 IRQ poll이라고 부르지 않는다. 정상 서비스 전에 취한 표본이기 때문에 제외하지 못한 다른 상태 전이와 고정 주기 alias의 가능성도 남는다. 합성 Unicorn 명령 루프에서는 sampler on/off의 서비스 주소·크기·단위와 최종 레지스터가 일치했고, 마스크/비마스크 및 잘못된 주기를 대조했다.

USB 없는 단일 guest 한 회에서 R4 내비 시작 보조·RTC·software GL과 정상 자동 보정을 사용했고 고의 유실은 주입하지 않았다. [원본](terra-fast-viewer/irq-mask-map-1.probe.json)의 서비스 가능 2,380,457회에서 표본 9,298개 중 IRQ 마스크 362개(3.89%), 비마스크 8,936개, 레지스터 읽기 오류 0이었다. Step1 시작→종료 로그 마커 사이는 표본 1,522개 중 89개, InitMap 시작→중간 종료 마커 사이는 1,591개 중 79개가 마스크였다. 이는 단일 경로의 표본이며 시간 비율·모든 IRQ의 비율·최적화 효과가 아니다. 표본화 영향의 대조 반복이 없어 오버헤드도 확정하지 않는다. 이 조건에서 마스크된 경우만 서비스 경계를 생략하는 후보는 적중 범위가 제한적일 수 있으므로 구현·적용하지 않았다.

동의 픽셀 host 21.523초, 동의 ACK 97.584초, 메뉴 ACK 뒤 프레임 변경 105.187초였다. [마지막 PNG](terra-fast-viewer/irq-mask-map-1.png)는 지도이며 메뉴 진입을 확인하지 않는다. 이 회차의 host CPU 시간은 100.344초, 최저 가용 메모리는 약 2.41GiB였으며 로그 마커 사이 값은 함수 순수 시간으로 해석하지 않는다. 원본 전체 guest·serial은 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/irq-mask-map-1.{json,serial.log}`에 보존했고, 실제 연구 DLL SHA-256은 `c5a09c9b9b08708919c82db132ea467328b496b90c19e1b6447d91e624a4c097`다. 단독 시험 후 원래 통합 홈을 복원한다.

```powershell
& 'C:/Users/Admin/AppData/Local/i30-phase5-tools/zig/zig-x86_64-windows-0.15.2/zig.exe' cc -shared -O2 -o build/oasis-research/oasis-irq-sampler.dll tools/oasis_irq_mask_sampler.c
$env:PYTHONPATH='src;tools;tests'
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B -m unittest test_oasis_irq_mask_sampler
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B tools/oasis_perf_boot.py --repo . --out <새-출력-접두사> --seconds 200 --diagnostic-assist --through-menu --software-gl-app 'D:/gd13my-h264-neon/build/gd13my-final-recovery/stock-GDdNavi.exe' --guest-rtc --calibration-observe --irq-mask-sampler build/oasis-research/oasis-irq-sampler.dll
```

## 보정 확인 이미지 해시 탐색 · 미채택

보정 다섯 점 뒤 확인 화면의 228×64 RGB 해시는 기존에 `scanout_pixel`을 픽셀마다 호출한다. 별도 [연구 함수](../../../tools/oasis_calibration_fast.py)는 이미 합성된 `_last_capture`의 RGB 행을 사용하고, 해당 화면이 아니거나 capture가 없거나 UYVY 오버레이가 있으면 기존 함수로 돌아간다. 운영 경로를 변경하지 않았다. 실제 `capture_rgb`로 합성한 RGB565 단일·색상키 배경과 두 stride 조건에서 원본·후보의 일치/불일치 결과를 대조했고, 강제로 맞춘 해시의 양성·틀린 해시의 음성도 확인했다. 실제 확인 화면 전체와 모든 구성의 동치는 아직 아니다.

같은 합성 색상키 화면에서 30회씩 교차한 [다섯 쌍](terra-fast-viewer/calibration-fast-microbench-1.json)의 함수 wall 중앙값은 기존 503.89ms, 후보 2.95ms였다. 호스트 통합 홈 실행 중이고 컴포지팅 및 guest는 포함되지 않는다. 위 정상 보조 부팅 1회에서 다섯 번째 표적 큐 등록→확인 큐 등록은 host 10.462→10.987초로 약 0.525초였다. 이 구간은 해시만의 시간이 아니며 다른 회차의 상한도 아니지만, 105초 전체 부팅의 주된 병목을 이 함수가 해결한다는 근거가 되지 않는다. 실제 성능·기능 3+3 검증 전에 일반 경로에 적용하지 않았다. 아래는 합성 재현이다.

```powershell
$env:PYTHONPATH='src;tools;tests'
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B -m unittest test_oasis_calibration_fast test_oasis_calibration_stall
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B tools/oasis_calibration_fast_bench.py
```

## 정상 보조 부팅의 ARM 서비스 블록 표본

별도 [native block sampler](../../../tools/oasis_block_sampler.c)는 IRQ 또는 장치 서비스 기한에 도달한 블록 2,048개마다 현재 가상 PC를 Python에 전달하고, 그 순간의 short-descriptor MMU 표와 기존 ROM 섹션 목록으로 물리 주소·모듈을 확인한다. prefetch/VFP 감시 경계는 제외하며 변환 실패·모듈 미확인은 그대로 기록한다. 일반 서비스 콜백과 guest 명령은 변경하지 않는다. 동일 코드의 합성 Unicorn 대조는 sampler on/off의 서비스 순서·레지스터·clock 단위가 일치한다. 이것은 **실행된 모든 블록의 균등 표본도 host CPU 시간 표본도 아니다**. 고정 주기 alias, 서비스 간 실행량 차이, 주소 공간·메모리 비용 및 계측 오버헤드를 고려해야 한다.

USB 없이 R4 시작 보조·RTC·software GL·정상 자동 보정을 사용한 [단독 회차](terra-fast-viewer/block-map-1.probe.json)는 적격 서비스 2,379,253건 중 1,161개 표본, 변환 예외 0건이었다. 모듈을 연결하지 못한 261개는 추정하지 않았다. guest tick 기준 [마커별 집계](terra-fast-viewer/block-map-1-summary.json)에서 Step1 시작→종료 구간의 192개 중 `exfat.dll`은 62개, `kernel.dll` 41개였다. 그 `exfat` 표본 중 `0xc02cf540`과 `0xc02cd898`은 각각 8개였으며, 앞선 [독립 순정 코드 분석](av8.md#파일시스템-측-검증)의 범위/섹터 조회 및 FAT32 계열 인덱스 경로와 같은 코드 위치다. 단, 이번 표본은 호출 스택·파일명·볼륨·읽은 클러스터를 기록하지 않아 **특정 파일의 단편화나 MMC를 해당 지연의 원인으로 결론낼 수 없다**. InitMap 시작→중간 종료 마커의 199개는 모듈 미확인 82개, `kernel.dll` 37개, `coredll.dll` 36개, `exfat.dll` 10개였다. 각 마커도 스케줄링·대기가 섞인 로그 시점이다.

이번 회차의 Step1 마커 간 host 시간은 20.472초, InitMap 구간은 21.848초, 동의 픽셀은 20.466초, 메뉴 ACK 후 프레임 변경은 101.236초였다. [최종 PNG](terra-fast-viewer/block-map-1.png)는 지도이며 메뉴 진입은 미확인이다. host CPU 98.375초와 최저 가용 RAM 약 2.22GiB를 기록했다. 계측 없는 대응 회차가 없어 이번 숫자로 계측 오버헤드나 성능 개선을 판정하지 않는다. 연구 DLL SHA-256 `c818c4fc2db2616f7af42c56fa43e0e95b9055e3cc90319416b11123ed347d61`; 전체 guest와 serial은 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/block-map-1.{json,serial.log}`다. 다음에는 같은 구간에서 파일 핸들·읽기 호출·FAT 클러스터 조회를 읽기 전용으로 연결하고 계측 비용을 대조한다. 실기 지연과 PC의 파일시스템 비용을 혼동하지 않는다.

```powershell
& 'C:/Users/Admin/AppData/Local/i30-phase5-tools/zig/zig-x86_64-windows-0.15.2/zig.exe' cc -shared -O2 -o build/oasis-research/oasis-block-sampler.dll tools/oasis_block_sampler.c
$env:PYTHONPATH='src;tools;tests'
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B -m unittest test_oasis_block_sampler
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B tools/oasis_block_sample_summary.py docs/research/gd13my-hardware-acceleration/terra-fast-viewer/block-map-1.probe.json
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B tools/oasis_perf_boot.py --repo . --out <새-출력-접두사> --seconds 200 --diagnostic-assist --through-menu --software-gl-app 'D:/gd13my-h264-neon/build/gd13my-final-recovery/stock-GDdNavi.exe' --guest-rtc --calibration-observe --block-sampler build/oasis-research/oasis-block-sampler.dll
```

## 지도 초기화 중 가상 MMC와 FAT 범위 대조

같은 보조 부팅에서 service block 표본과 가상 MMC의 **완료된 읽기 요청**을 함께 기록했다. [기록기](../../../tools/oasis_mmc_read_trace.py)는 기존 마지막 32건 deque의 동작을 보존하면서 최대 30,000건의 LBA·섹터 수·guest tick·host monotonic 시각만 별도 저장한다. 전송 데이터와 파일 내용은 기록하지 않으며 관측 오류가 기존 요청 기록을 막지 않도록 했다. 두 단위 시험에서 deque와 상한·관측 실패, 파티션 경계 및 필터 사이의 다른 요청을 확인했다. 기록 지점은 이미지 읽기와 메모리 overlay 적용 이후이므로 개별 backing read의 소요 시간이나 물리 MMC 완료 시간이 아니다.

[원본](terra-fast-viewer/block-mmc-1.probe.json)은 7,938개 요청, 기록 누락·오류 0, block 표본 1,162개를 보존한다. [MBR/BPB와 앱 이미지 해시를 대조한 집계](terra-fast-viewer/block-mmc-1-summary.json)는 Step1 시작→종료 guest tick 구간의 요청 3,132건 중 첫 파티션 932건·14,388섹터, 두 번째 파티션 2,200건·2,874섹터를 확인했다. 두 번째 파티션 FAT에 해당하는 2,183개는 서로 다른 단일 섹터 요청이다. 그중 FAT 요청만 추려 보면 이미지 LBA `528887..531067`의 2,181개가 오름차순으로 연속되며, **그 사이 전체 MMC 요청에는 다른 862건이 섞여 있다**. 첫 FAT 요청 완료부터 마지막까지 host 16.858초, guest 2,750,673 tick(32,768Hz 기준 83.944초)이다. 다른 요청, ARM 실행, 스케줄링 및 계측을 포함하므로 어느 쪽도 2,181개 FAT 읽기의 순수 장치 I/O 시간이라고 할 수 없다. 같은 Step1 구간의 block 표본 190개 중 `exfat.dll`은 53개였다.

실행에 사용한 원본 full media는 읽기 전용으로 열었다. [별도 체인 검사](../../../tools/oasis_fat_trace_match.py)는 파일 내용을 읽지 않고 `/Map/map/HM_LE_3d.hafp` 디렉터리 항목과 두 FAT 사본을 비교했다. 파일 크기는 1,143,225,932바이트, 4,096바이트 클러스터 279,108개가 `322478..601585`로 연속이고 두 FAT가 일치하며 마지막 EOC는 `0x0fffffff`다. 이 체인에 대응하는 첫·마지막 FAT 섹터는 위 관측 범위 `528887..531067`과 정확히 같다. [원본 계산](terra-fast-viewer/block-mmc-1-file-match.json), 순환·짧은 체인·초과 체인·잘못된 EOC에 대한 부정 시험을 보존했다. 이 일치는 큰 지도 파일의 전체 체인 순회라는 **강한 가설**을 제공하지만 현재 기록에는 파일 핸들, 개별 클러스터 조회 및 FAT 요청의 스레드 연결이 없어 직접 증명하지 않는다. 이 파일의 체인은 연속이므로 이 관측을 단편화 자체의 증거로 삼지 않는다.

InitMap 시작→중간 종료 마커에서는 845개 요청 중 두 번째 파티션 639건·32,651섹터, 그중 FAT 영역 195섹터였다. Step1과 동작 양상이 다르다. 한 회차만으로 성능 개선이나 실제 차량의 저장장치 비용을 판정하지 않는다. R4 시작 보조·RTC·software GL을 사용했고 consent 픽셀 19.238초, Step1 마커 27.061→44.606초, InitMap 마커 44.606→62.143초, 메뉴 ACK 후 프레임 변경 87.912초였다. [최종 화면](terra-fast-viewer/block-mmc-1.png)은 지도이고 메뉴 진입은 미확인이다. 전체 guest·serial은 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/block-mmc-1.{json,serial.log}`다. 순정 파일과 RC5를 바꾸지 않았고 실행 뒤 통합 홈을 복원한다.

```powershell
$env:PYTHONPATH='src;tools;tests'
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B -m unittest test_oasis_mmc_read_trace test_oasis_fat_trace_match
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B tools/oasis_mmc_trace_summary.py docs/research/gd13my-hardware-acceleration/terra-fast-viewer/block-mmc-1.probe.json --disk 'D:/gd13my-h264-neon/build/recovery/media/gd13my-media-v2.img' --app 'C:/Users/Admin/astra27/geometry/stock-guarded.img'
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B tools/oasis_fat_trace_match.py 'D:/gd13my-h264-neon/build/recovery/media/gd13my-media-v2.img' docs/research/gd13my-hardware-acceleration/terra-fast-viewer/block-mmc-1.probe.json docs/research/gd13my-hardware-acceleration/terra-fast-viewer/block-mmc-1-summary.json
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B tools/oasis_perf_boot.py --repo . --out <새-출력-접두사> --seconds 200 --diagnostic-assist --through-menu --software-gl-app 'D:/gd13my-h264-neon/build/gd13my-final-recovery/stock-GDdNavi.exe' --guest-rtc --calibration-observe --block-sampler build/oasis-research/oasis-block-sampler.dll --mmc-read-trace
```

## 순정 exfat extent와 지도 FAT 범위의 동시 관측

후속 단독 회차는 같은 조건에 추가로 순정 `exfat.dll`의 `0xc02ce914`(첫 클러스터 결과)과 `0xc02ce9a4`(순회 종료) 두 명령만 관측했다. [계측기](../../../tools/oasis_fat_extent_trace.py)는 각 지점의 실행 중 opcode를 핀된 순정 ROM과 확인하고 CE owner token과 객체를 내부적으로 짝지으며 원 주소는 로그에 남기지 않는다. 50ms 이상 호출만 저장하고 짝을 맞출 수 없는 오류 또는 상한 초과 시 기록을 중단한다. 순정 명령·스레드·메모리는 수정하지 않는다. 순정 ROM opcode, 다른 스레드·객체, 짧은 호출 및 중첩과 상한에 대한 [격리 시험](../../../tests/test_oasis_fat_extent_trace.py)을 수행했다.

[원본](terra-fast-viewer/extent-mmc-1.probe.json)에는 진입·종료 각각 1,144건, 짝 없는 종료·검사 오류·기록 유실·미종료 0건, 50ms 이상 26건이 기록됐다. 이 중 익명 객체 12의 호출은 첫 클러스터 `322478`, 종료 값 `0x0fffffff`(EOC), 결과 코드 0이었고 host 19.533초·guest 2,777,924 tick(84.776초)이 걸렸다. 앞서 독립 검사한 `/Map/map/HM_LE_3d.hafp`의 첫 클러스터와 마지막 EOC가 같다. [같은 구간의 MMC 대조](terra-fast-viewer/extent-mmc-1-correlation.json)는 가상 요청 3,043건 중 그 파일의 FAT 섹터 범위 `528887..531067`에 해당하는 단일 섹터 요청이 2,181건이고 중복 없이 오름차순이며, 다른 요청 862건이 끼어 있음을 확인했다. 순정 정적 코드의 `0xc02ce948..0xc02ce994`는 다음 클러스터가 현재+1일 때 순회한다. 따라서 이 **연속 파일 체인에 해당하는 순회와 FAT 접근이 같은 구간에서 발생한다는 근거**가 이전 범위 일치보다 강해졌다. 다만 파일명·핸들을 직접 추적하지 않았고, MMC 기록은 전체 장치의 시간 겹침이므로 각 요청의 소유 스레드를 증명하지 않는다.

이 호출은 Step1 마커 33.456→53.772초 안에서 관측됐다. 전체 시각은 guest ARM 처리·선점·다른 요청과 계측을 포함한다. 가상 FAT 2,181개 섹터나 연속 체인이 물리 MMC에서 19.5초를 소비한다고 말할 수 없다. extent hook이 없는 직전 한 회차의 관련 FAT 범위는 host 16.858초였지만 한 쌍의 경로·호스트 부하가 완전히 같다는 보장이 없어 차이를 계측 오버헤드로 확정하지 않는다. 단일 정상 후보의 순정 파일 배치에서 생긴 일이므로 단편화 제거만으로 사라질 병목으로 보지 않는다. 사용자 경험 향상을 위해서는 이 파일의 open/read 호출자 및 extent 재탐색 조건을 먼저 확인하고, 게스트 FAT·IRQ 순서를 보존하는 PC 최적화를 별도 A/B로 검증해야 한다. 순정 커널 패치나 물리 장치 설치 근거는 아니다.

전체 guest·serial은 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/extent-mmc-1.{json,serial.log}`이며 [PNG](terra-fast-viewer/extent-mmc-1.png)는 지도다. 메뉴 ACK 후 프레임 변경은 103.466초이나 메뉴 화면 확인은 아니다. 단독 시험 뒤 기존 통합 홈을 복원한다.

```powershell
$env:PYTHONPATH='src;tools;tests'
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B -m unittest test_oasis_extent_correlation test_oasis_fat_extent_trace test_oasis_fat_trace_match test_oasis_mmc_read_trace
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B tools/oasis_extent_correlation.py docs/research/gd13my-hardware-acceleration/terra-fast-viewer/extent-mmc-1.probe.json docs/research/gd13my-hardware-acceleration/terra-fast-viewer/block-mmc-1-file-match.json docs/research/gd13my-hardware-acceleration/terra-fast-viewer/block-mmc-1.probe.json
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B tools/oasis_perf_boot.py --repo . --out <새-출력-접두사> --seconds 200 --diagnostic-assist --through-menu --software-gl-app 'D:/gd13my-h264-neon/build/gd13my-final-recovery/stock-GDdNavi.exe' --guest-rtc --calibration-observe --block-sampler build/oasis-research/oasis-block-sampler.dll --mmc-read-trace --fat-extent-trace
```

### 지정 지도 파일 열기와 extent는 같은 스레드, 서로 다른 호출

[Microsoft의 CE 5 FSD 인터페이스 문서](https://learn.microsoft.com/en-us/previous-versions/windows/embedded/ms891392(v=msdn.10))는 `MyFSD_CreateFileW`의 세 번째 인자를 파일명으로 명시한다. 순정 `exfat.dll` 수출 `0xc02c2308`의 A32 진입 코드도 R2를 내부 호출에 전달한다. 선택형 [관측기](../../../tools/oasis_fat_open_trace.py)는 진입·반환 opcode를 확인하고 현재 MMU 매핑을 통해 UTF-16 문자열을 제한적으로 읽는다. `map/HM_LE_3d.hafp` 접미사와 일치하는 경우만 기록하며 다른 경로·실제 owner token·핸들 값은 저장하지 않는다. 내부 스레드별 중첩 호출을 추적하고 읽지 못한 이름, 짝 누락 및 용량 초과를 별도 집계한다. 이 접미사만으로 볼륨 절대 경로를 직접 확인하지는 못한다.

[단독 관측](terra-fast-viewer/open-extent-1.probe.json)에서 전체 open 진입·반환은 각각 1,218건, 경로 읽기 실패·짝 누락·기록 유실 0건이었고 대상 접미사 open 한 건이 성공했다. 이 open은 익명 owner 14에서 guest tick `7428196→7428493`으로 끝났다. 동일 owner의 cluster `322478→0x0fffffff` extent는 tick `7447623→10193644`, host 18.750초에 발생했다. open이 extent보다 먼저 반환되어 **open이 실행 중인 상태에서 extent가 중첩된 것은 아니다**. 첫 클러스터·FAT 범위·동일 스레드·파일명은 서로 부합하지만, 현 기록은 반환 핸들과 이후 `FSD_ReadFile` 객체를 연결하지 않았으므로 대상 파일의 호출이라고 확정하지 않는다. 관련 정적 확인 결과 FSD 관리자의 `FSDMGR_CreateFileHandle` 순정 수출 `0xc03144c0`은 R2를 R0로 반환하는 두 명령이다. [Microsoft 설명](https://learn.microsoft.com/en-us/previous-versions/windows/embedded/ms890708(v=msdn.10))은 R2에 해당하는 세 번째 인자가 FSD의 파일별 문맥임을 명시한다. 다음 시험은 이 생성 문맥과 파일 열기 반환·후속 read의 R0, extent 객체를 같은 실행에서 연결하고 close·재사용을 음성 대조한다. 이 단계는 아직 수행하지 않았다.

이번 회차는 추가 hook을 포함해 consent 픽셀 21.345초, Step1 30.252→49.715초, 메뉴 ACK 뒤 화면 변화 101.413초였으며 [마지막 PNG](terra-fast-viewer/open-extent-1.png)는 지도다. 메뉴 진입·순수 CPU 시간·관측 오버헤드를 판정하지 않는다. 전체 guest·serial은 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/open-extent-1.{json,serial.log}`에 보존한다. 홈은 복원한다.

### 대상 파일 문맥과 읽기 호출 대조

추가 [격리 관측기](../../../tools/oasis_fat_read_trace.py)는 대상 open이 활성인 스레드에서만 순정 `FSDMGR_CreateFileHandle`에 전달된 파일 문맥을 캡처한다. open 성공 시 반환 핸들과 문맥이 같은 경우에만 이 문맥의 순정 `FSD_ReadFile`/`FSD_ReadFileWithSeek`을 인식하고 `FSD_CloseFile`에서 추적을 종료한다. 포인터 원값·다른 경로·파일 데이터는 저장하지 않는다. 실제 순정 opcode와 export, 문맥 불일치·중복 생성·다른 스레드·중첩 읽기·close·짝 불일치를 [격리 대조](../../../tests/test_oasis_fat_read_trace.py)했다.

[한 회차 원본](terra-fast-viewer/file-read-1.probe.json)에서는 대상 open의 생성 문맥과 반환 핸들이 한 번 일치했고, 읽기 3,190쌍의 진입·종료가 모두 맞았으며 관측 오류·누락·미완료 0건이었다. 대상 파일 문맥의 첫 장시간 read는 익명 owner 13에서 host 19.412초였고, 앞서의 첫 클러스터 `322478`→EOC extent는 같은 owner의 그 read 시간 안에서 19.395초였다. **그러나** 이 관측기의 직접 객체 동일성 조건(`FSD 파일 문맥 + 0x10`과 extent 객체)은 false였다. 따라서 시간 중첩과 같은 스레드, FAT 범위는 강한 근거지만 extent가 read의 어떤 하위 객체에서 호출됐는지는 아직 검증되지 않았다. 다음 관측은 대상 read가 현재 스레드의 최상위 FSD read인지와 두 객체의 상대 관계를 별도로 기록해 직접 일치 여부를 해석한다. 파일 핸들 원값을 공개하거나 잘못된 동일성 조건을 완화하지 않는다.

이 회차 consent 픽셀은 host 19.531초, Step1은 27.685→47.777초, 메뉴 ACK 뒤 프레임 변경은 92.553초다. [마지막 PNG](terra-fast-viewer/file-read-1.png)는 지도며 메뉴 진입은 미확인이다. 계측 hook이 여러 개인 단일 회차이므로 19.4초는 파일 함수의 순수 CPU·물리 I/O 시간이 아니고, 다른 실행과 차이를 계측 오버헤드로 확정하지 않는다. 전체 guest·serial은 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/file-read-1.{json,serial.log}`에 보존한다.

## 순정 ARM extent의 클러스터 수 격리 대조

기존 `av9_cost.setup`을 재사용해 핀된 순정 `exfat.dll` extent 코드만 별도 Unicorn에서 실행했다. FAT 조회는 RAM 대역, 잠금은 no-op이며 guest 운영체제·스케줄러·MMC는 없다. 논리 크기 1,143,225,932바이트의 합성 연속 체인을 4KiB(279,108개)와 32KiB(34,889개) 단위로 구성하고 순서를 교차해 세 번씩 실행했다. [원본](terra-fast-viewer/fat-cluster-bench-1.json)의 host wall 중앙값은 각각 0.3576초와 0.0413초였고, 반환 상태·체인 길이·올림된 extent 바이트 수를 확인했다. 생성한 4KiB 체인과 실제 지도 FAT는 값이 같은 체인이 아니라 **같은 클러스터 수의 합성 체인**이다. 작은 동등 크기와 잘못된 결과를 확인하는 [시험](../../../tests/test_oasis_fat_cluster_bench.py)도 있다.

이 대조는 순정 함수의 반복 횟수가 클러스터 수에 따라 달라질 수 있음을 격리해 보여 준다. 대역이 실제 조회·잠금·IRQ·저장장치를 생략하므로 위 WinCE의 19.533초에서 빼거나 실제 부팅 향상률로 환산하지 않는다. 32KiB 가상 디스크를 실제로 만들거나 차량 파티션을 재포맷하지 않았고, 기존 순정 이미지의 변경을 권고하지 않는다. 큰 연속 파일도 전체 FAT 순회를 겪을 수 있으므로 다음 최적화는 필요한 게스트 연산·IRQ·I/O 순서를 생략하지 않는 PC 구현과 동치 검증에 한정한다.

```powershell
$env:PYTHONPATH='src;tools;tests'
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B -m unittest test_oasis_fat_cluster_bench
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B tools/oasis_fat_cluster_bench.py 'D:/i30_2013/GD13MY'
```

### 대상 파일 읽기 범위 안의 FAT 전체 순회

동일 스레드의 최상위 FSD 호출 범위와 직접 객체 동일성을 별도 값으로 기록하도록 [관측기](../../../tools/oasis_fat_read_trace.py)와 extent 추적을 확장했다. 중첩된 다른 FSD read, 다른 스레드, close 이후에는 대상 범위를 인정하지 않는다. 게스트 포인터 원값은 남기지 않고 두 객체의 차이가 ±64KiB 이내일 때만 상대 차이를 남긴다. 진입 opcode 및 소유자 검증 실패 시 관측을 중단한다. 관측기 [부정·경계 시험](../../../tests/test_oasis_fat_read_trace.py)과 [extent 시험](../../../tests/test_oasis_fat_extent_trace.py)을 포함해 14건이 통과했다.

[새 원본](terra-fast-viewer/file-context-2.probe.json)에서 대상 open의 생성 문맥과 반환 값은 일치했다. FSD read 진입·종료 3,173쌍, extent 1,155쌍, open 1,220쌍이 모두 짝지어졌고 해당 관측기의 오류·누락·미종료는 0이다. owner 13의 대상 FSD read 진입 R2는 95,656바이트이며 host 24.679초 동안 성공 반환했다. 그 read의 최상위 FSD 호출 범위 안에서 first cluster 322478→EOC의 extent가 24.656초 실행됐다. 최초 관측으로 같은 스레드의 호출 시각 중첩뿐 아니라 대상 FSD read가 추적된 호출 스택 맨 위에 남아 있음을 확인했다. 직접 객체 일치는 여전히 false이며 extent 객체와 파일 문맥+0x10이 가리키는 객체의 상대 차이는 +192바이트다. 구조체의 소유 관계는 디스어셈블리로 확인 전까지 확정하지 않는다. 대형 파일의 작은 읽기에서도 긴 FAT 순회가 호출 안에 나타날 수 있음을 보여 주지만 다른 파일이나 매번 반복된다는 뜻은 아니다.

이 실행은 RTC·R4 보조 시작·소프트웨어 GL, USB 없음과 복수의 읽기 전용 hook을 사용했다. 실행 중 Sol의 경량 ARM 단위 시험이 잠시 겹쳤으므로 경과 시간은 단독 성능 A/B 표본으로 쓰지 않으며 CPU 실행 시간이나 물리 MMC 지연으로 해석하지 않는다. 최종 [PNG](terra-fast-viewer/file-context-2.png)는 지도이고 메뉴 진입은 확인하지 못했다. 원본 guest·serial·콘솔은 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/file-context-2.{json,serial.log,probe.json}` 및 `file-context-2-console.log`에 보존한다. 통합 홈 뷰어는 별도 실행으로 복원 중이다.

### 호스트 저장장치 호출 계측 준비

선택형 [호스트 파일 관측기](../../../tools/oasis_mmc_host_io_trace.py)는 가상 MMC의 기존 backing file에 `seek`와 `read`를 그대로 전달하고 각각 host monotonic 및 호출 스레드 CPU 구간만 기록한다. 데이터·경로는 기록하지 않고 반환 바이트열과 예외를 그대로 전달한다. 실제 디스크 지연 또는 캐시 미스라고 해석하지 않는다. 단축 읽기·예외·기록 용량 초과·관측 실패와 가상 MMC의 정상/단축 읽기 동치는 [격리 시험](../../../tests/test_oasis_mmc_host_io_trace.py)으로 확인했다. 이 기능은 부팅 연구 도구에 명시적으로 `--mmc-host-io-trace`를 줄 때만 실행된다.

[관측 오버헤드 파일럿](terra-fast-viewer/mmc-host-trace-overhead-1.json)은 BytesIO에 대해 seek/read 1만 쌍을 조건별 3회 교차했다. 중앙값은 미관측 0.00118초, 관측 0.02955초다. 메모리 대역에 대한 Python 기록 비용이므로 실제 파일, WinCE 부팅 오버헤드 또는 CPU 비중으로 환산하지 않는다. 게스트 A/B와 이 구간의 원본 대조는 별도로 수행해야 한다. 재현: `python -B tools/oasis_mmc_trace_overhead.py --out <new-output.json>` (`PYTHONPATH=src;tools;tests`).

### 순정 부팅에서 host backing 파일 시간과 FAT 순회 분리

[단독 실행 원본](terra-fast-viewer/host-io-1.probe.json)과 [재계산 요약](terra-fast-viewer/host-io-1-summary.json)은 앞의 파일 문맥·read·extent 관측에 선택형 host 파일 호출 추적을 더한 결과다. Sol의 빌드·ARM 시험은 실행 전부터 종료까지 중지했고 실폰·USB는 사용하지 않았다. 대상 파일 read(R2=95,656)는 host 21.090초였고 같은 스레드의 그 FSD read 범위 내 FAT extent가 host 21.066초였다. 두 객체의 상대 차이는 재차 +192바이트이며 직접 동일성은 false다. 경계에 걸친 host 호출은 0건이다.

extent 안에서 **가상 MMC 전체**의 backing 파일 `seek`와 `read`는 각 3,044건이었다. 다른 요청도 섞인 전체 합이며 그 모두가 지도 파일 요청이라는 뜻은 아니다. 각각의 host 함수 경과 시간 합은 0.01246초와 0.03454초, 합 0.04700초였고 읽기 반환 합계는 8,284,672바이트, 실패와 관측 누락은 0건이었다. 이는 실제 함수 호출 구간만의 합계다. 파일 시스템 캐시, Python 관측 자체, 다른 guest 처리, 인터럽트 및 여러 코드 사이의 시간은 별도이며 물리 MMC 속도를 나타내지 않는다. 개별 `thread_time` 합은 Windows 시계의 거친 양자화 때문에 read 경과 합보다 클 수 있어 구간별 CPU 분해에 사용하지 않는다.

동일 실행의 Step1 마커 사이 host wall은 21.888초, 프로세스 CPU 차이는 21.094초다. 이 수치는 마커 전체와 프로세스의 모든 스레드 기준이며 extent 자체의 순수 CPU 시간은 아니다. 한 회차와 여러 hook의 영향 때문에 개선률이나 다른 기기의 성능으로 일반화하지 않는다. [마지막 화면](terra-fast-viewer/host-io-1.png)은 지도이며 메뉴 진입은 확인하지 못했다. 전체 guest·serial·console은 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/host-io-1.{json,serial.log,probe.json}` 및 `host-io-1-console.log`에 보존했다. 재계산은 `python -B tools/oasis_mmc_host_io_summary.py <probe.json> --out <new-summary.json>`이다. 관측기와 요약의 정상·누락·오류 경계 등을 포함한 관련 시험 19건이 통과했다.

### 지도 FAT 순회 내부의 Python 경계 프로파일

대상 클러스터 `322478` 순회에 한정해 진입·반환 시 기존 선택형 phase counter를 복사하도록 [관측기](../../../tools/oasis_fat_extent_trace.py)를 확장했다. 대상 FSD read 범위, 핀된 코드, 같은 스레드·객체의 짝을 확인한 [단독 실행](terra-fast-viewer/fat-phase-1.probe.json)에서 extent는 host 21.385초였다. [차분](terra-fast-viewer/fat-phase-1-summary.json)은 IRQ poll 415,057회/3.154초, 장치 poll 10,507회/1.303초, LCD capture 621회/1.118초, MMC 명령 5,057회/0.132초, backing read 3,047회/0.036초를 기록한다. 이 값은 Python wrapper 계측 비용을 포함하고 장치 poll에 LCD 등이 중첩되므로 더하거나 CPU 전체 점유율로 해석할 수 없다. 개별 thread CPU 값은 시계 양자화로 신뢰하지 않는다. 관측 호출 18건 관련 단위 시험이 통과했고 누락 여부는 원본에 기록했다. 게스트 ARM 실행과 나머지 시간의 자세한 분해는 아직 미완료다.

[최종 PNG](terra-fast-viewer/fat-phase-1.png)는 지도이며 메뉴 화면이라고 판정하지 않는다. USB 없음, R4 시작 보조, RTC, software GL 및 phase hook을 사용했다. 원본 guest·serial은 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/fat-phase-1.{json,serial.log,probe.json}`에 있다. 재계산: `python -B tools/oasis_fat_phase_summary.py <probe.json> --out <new-summary.json>`; 원본과 대조할 때 프로파일러 간접 비용을 별도로 고려한다.

IRQ 경계에서 기존 `pending()`의 전체 원본 소스 호출 순서와 마스킹된 타이머 샘플을 보존하면서 첫 결과만 돌려주는 [격리 후보](../../../tools/oasis_irq_first_research.py)를 작성했다. IRQ 0, 여러 소스, 마스킹된 소스, cache 무효화 시 원본 초기화 동작의 [대조](../../../tests/test_oasis_irq_first_research.py)를 수행했다. 6개 합성 소스의 10만 회를 교차 3회 비교한 [원본](terra-fast-viewer/irq-first-micro-1.json)은 wall 중앙값 43.20ms→37.42ms다. 소스 상태, 호스트 부하와 Python 경계 비용에 민감한 합성 결과이며 실행 중 뷰어가 있었다. 실제 guest 3+3 성능과 이벤트·타이머 전체 동치가 확인되지 않아 일반 IRQ 경로에는 적용하지 않았다. 매우 작은 합성 차이로 전체 부팅 향상을 주장하지 않는다. 재현: `python -B tools/oasis_irq_first_bench.py --out <new-output.json>`.

### FAT 순회 ARM 블록 집계 준비

기존 native block clock을 호출하는 별도 [연구 DLL](../../../tools/oasis_fat_block_histogram.c)은 대상 FSD read의 핀된 extent 진입 뒤부터 반환 직전까지 4바이트 정렬된 `0xc02c1000..0xc02d5000` 가상 PC별 Unicorn block callback 횟수를 고정 크기 배열에 집계한다. 다른 주소·정렬은 별도 계수한다. 이는 기본 블록 hook 횟수이며 실제 실행 명령어 수·CPU 시간·모든 프로세스의 물리 코드 동일성을 직접 증명하지 않는다. entry의 block hook은 코드 hook보다 앞서 누락될 수 있고 exit를 포함한 block hook은 종료 코드 hook보다 앞선다. 게스트 명령, 인터럽트와 메모리는 변경하지 않는다. 범위 진입·반환은 코드 opcode와 owner·객체·대상 FSD read 범위를 확인하고 중첩 또는 두 번째 대상이 발견되면 관측을 중단한다.

[합성 Unicorn 대조](../../../tests/test_oasis_fat_block_histogram.py)에서 계측 on/off의 레지스터·clock unit·서비스 순서가 일치했고, 지정 범위 밖의 PC 및 대상 외·중복 진입도 시험했다. [3회씩의 합성 루프](terra-fast-viewer/fat-hist-overhead-1.json)는 기존 DLL/연구 DLL off/on 중앙값 각각 5.38/6.49/6.08ms였다. 각 100만 명령 루프에서 레지스터와 서비스 횟수는 같지만, 실행 중인 다른 호스트 부하와 작은 시간 구간의 편차가 있으며 실제 부팅 계측 비용은 별도 측정해야 한다. 이 준비 단계에서는 guest 결과가 없으며 일반 에뮬레이터에 적용하지 않았다.

### 순정 동작을 보존하는 PC 성능 후보 구현

[일반 뷰어](../../../tools/view_gd13my.py)에 Windows 전용 `--fast-scanout` 선택지를 추가했다. 기존 검증된 snapshot reader를 해당 viewer의 실행 스레드에서 설치하고 종료 보고서에 hit/miss/change/fallback을 기록한다. 전체 프레임을 읽고 비교하며 동일할 때만 이전 immutable snapshot을 재사용하므로 DMA나 IRQ를 생략하지 않는다. 기본값은 꺼져 있다. 이 경로의 화면·후방 회귀와 3+3 부팅 자료는 이전 독립 연구에 있지만, **현재 소스와 새 CLI 조합의 전용 guest 반복 검증은 아직 하지 않았다**. 해당 검증 전 기본 활성화하거나 현장 개선으로 단정하지 않는다.

[보정 확인 경로](../../../tools/gd13my_display.py)는 동일한 이전 LCD 스냅샷의 이미 합성된 RGB를 행 단위로 해시한다. 스냅샷이 없거나 길이·화면 크기가 일치하지 않으면 기존 RGB565 픽셀별 경로를 사용한다. 연속·패딩·색상 키 합성과 양성·음성 결과, 빠른 경로가 3개 모서리만 검사하는 점, 캡처가 없을 때 14,592개 픽셀을 기존 방식으로 검사하는 점을 [시험](../../../tests/test_oasis_calibration_fast.py)했다. 관련 LCD 시험 14건 통과. [기존 방식과 후보의 합성 대조](terra-fast-viewer/calibration-production-micro-1.json)는 30회 기준 5쌍 wall 중앙값 0.20877초→0.00132초였다. 이는 확인 화면의 해당 함수만이며 전체 부팅 개선이 아니다. 부팅 대조용 `--legacy-calibration`은 선택적 probe에만 존재하고 예외에도 캡처를 복원한다. 실폰 WinCE 단독 자원을 Sol에게 인계했으므로 실제 3+3회 부팅 및 기능 검증은 반환 후 수행한다.

IRQ의 모든 원래 소스 호출과 순서를 유지하는 CPython C 확장도 별도로 만들어 [예외·목록 변형·IRQ 0·마스크·초기화](../../../tests/test_oasis_irq_native.py)를 대조했다. [1차](terra-fast-viewer/irq-native-micro-1.json), 참조 횟수를 줄인 [2차](terra-fast-viewer/irq-native-micro-2.json) 합성 3회씩의 중앙값은 기존 66.64/51.98ms, native 96.56/74.05ms로 오히려 느렸다. 대역마다 호스트 부하가 다르므로 1·2차를 서로 비교하지 않는다. 이 확장은 에뮬레이터에 연결하지 않았으며, 유의미한 개선이 없는 방식으로 결론 내렸다. 3+3 실폰·부팅 성능 수치로 사용하지 않는다.

현재 소스의 6가지 합성 LCD 구성에 대한 [snapshot 재검증](terra-fast-viewer/fast-scanout-synthetic-current-1.json)은 변경·동일 주소 재사용·오류 뒤 재접근·마지막 유효 픽셀·복사된 display의 독립성과 UYVY/색상 키를 검사했다. 변경 없는 800×480 캡처 100회의 3회 중앙값은 원본 20.90ms, 선택 캐시 10.46ms였다. 이는 합성 RAM 캡처만의 결과이고 실제 부팅이나 화면 FPS 향상 수치가 아니다. 새로운 CLI의 기본 off와 기존 wrapper와 중복 설치 방지, 보정·LCD 및 미채택 IRQ 후보를 포함한 관련 단위 시험 18건이 통과했다.

### 현재 소스의 순정 부팅 3+3 비교

기준 A는 `--legacy-calibration`과 캐시 off, 후보 B는 보정 RGB 행 재사용과 `--cached-scanout-experiment`를 함께 적용했다. 순서는 A1→B1→B2→A2→A3→B3이며 Sol과 빌드·게스트 단독 시간을 조율했다. 두 조건 모두 순정 kernel SHA-256 `272b17f4...`, APP 사본 SHA-256 `a975ae59...`, 동일 media 이미지 경로·크기, software GL SHA-256 `9bd1cc48...`, R4 내비 시작 보조, RTC, 가상 터치 자동 보정, USB 없음, 4.5MHz guest 단위와 동일 화면 폴링을 사용했다. media 전체 SHA-256은 이번 6회에 기록하지 않았으므로 경로·크기 일치 이상의 독립적인 동일성은 주장하지 않는다. 순정 APP·media는 읽기 전용으로 열고 게스트 저장 상태는 재사용하지 않았다.

[원본 probe·PNG와 집계](terra-fast-viewer/lcd-ab-20261217/lcd-ab-summary.json)는 6회 모두 보정 5표적과 확인 입력, 메뉴 ACK 뒤 화면 변화를 기록했고 각 최종 PNG는 지도다. 15개 PNG 쌍은 보이는 시계 사각형 `(0,63)-(110,100)`을 제외한 픽셀이 모두 같다. 보정 정상 및 지도 표시는 확인했으나 이 probe는 실제 메뉴 화면·FM·홈 진입을 확인하지 않는다. 종료 후 기존 통합 홈 뷰어를 별도로 복원한다.

| host 경과 구간 | 기준 A 중앙값 (범위), 초 | 후보 B 중앙값 (범위), 초 |
|---|---:|---:|
| 시작→동의 픽셀 | 20.216 (18.176–32.401) | 18.335 (18.285–21.221) |
| 동의 SPI up→Step1 시작 | 8.933 (7.634–14.223) | 7.668 (7.628–8.401) |
| Step1 시작→종료 | 20.258 (18.552–35.678) | 18.210 (18.052–20.649) |
| InitMap 시작→중간 종료 마커 | 20.838 (18.204–21.574) | 19.070 (18.399–26.336) |
| 시작→메뉴 ACK 뒤 프레임 변화 | 99.275 (90.269–130.422) | 90.596 (90.392–114.020) |

최저 가용 RAM은 기준 2,227–2,685MiB, 후보 2,351–2,594MiB였고 메모리 중단은 없었다. 중앙값 차이는 약 8.7초이나 작은 표본·넓게 겹친 범위·시간 변화와 결합된 두 변경 때문에 안정적인 전체 부팅 향상률이나 개별 변경의 기여도를 확정하지 않는다. 특히 A2 90.269초와 B1 90.392초는 거의 같았다. 기본 `--fast-scanout`은 여전히 off다. 이 결과는 물리 내비게이션 속도나 실폰 회귀 근거가 아니다.

재계산: `python -B tools/oasis_lcd_ab_summary.py <원본_디렉터리> --out <새_요약.json>` (`PYTHONPATH=src;tools;tests`). 전체 guest JSON·serial·console 원본은 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/lcd-ab-{a1,a2,a3,b1,b2,b3}.{json,serial.log,probe.json,png}`와 각 `-console.log`에 별도 보존한다.

### 순정 FAT entry·섹터 캐시·잠금의 실제 ARM 경로

핀된 NK SHA-256 `272b17f4...`의 `exfat.dll`을 읽기 전용으로 풀어 [지정 범위 디스어셈블리와 IAT 대조](terra-fast-viewer/exfat-hotpath-68b1.json)를 만들었다. [재현 도구](../../../tools/oasis_exfat_hotpath.py)는 ROM 해시·섹션 위치·각 import stub 명령과 압축 해제된 IAT·COREDLL/FSDMGR export를 확인한다. FSDMGR target의 `0x803...`/export `0xc03...` 관계는 이 이미지의 주소 alias다. 함수 이름은 export가 없는 내부 구간에 붙인 설명이며 Microsoft 원래 심벌이라고 주장하지 않는다.

| 위치 | 정적 실행 순서 및 부작용 | 미확인 범위 |
|---|---|---|
| `0xc02cd840..d8bc`, 표본 `0xc02cd898` | entry 상한을 확인하고 인덱스를 4배 해 가상 슬롯 `+0x38`을 호출한다. 성공 시 `d898..d8b0`은 볼륨 flag `+0x68`의 `0x20`을 검사하고 반환된 32비트 값을 읽어 조건부로 상위 4비트를 제거한 뒤 호출자의 출력에 저장한다. 오류면 이 성공 블록을 건너뛴다. 이 블록 자체에는 직접 I/O나 잠금 호출이 없다. | 가상 슬롯의 런타임 대상과 반환 데이터는 실행 문맥에 따라 달라질 수 있다. |
| `0xc02cd974..d99c` → `0xc02cf540..f588` | thunk는 객체 `+0xc`을 넘긴다. wrapper는 `0xc02ceb80`을 먼저 호출하고 반환값이 0일 때만 `0xc02cf1f8`을 호출한다. `ceb80`은 요청 범위와 캐시 범위를 비교하고 필요하면 `0xc02ce8f0`으로 범위를 확장한다. | 매 반복마다 확장이나 저장장치 접근이 일어난다는 증거는 없다. |
| `0xc02cf1f8..f35c` → `0xc02d01e0` | 64비트 요청 위치가 객체 `+0x20..+0x2c` 범위 안에 있는지 검사한다. 범위 내에서 `d01e0`의 범위/연속 구간을 조회하고 섹터 위치·길이를 계산한 뒤 `0xc02ce3c4`를 호출한다. 결과 블록 `+0x14`에 섹터 내 오프셋을 더해 호출자 출력 포인터에 저장한다. | 범위 캐시의 구체적 hit 수와 각 요청의 실제 비용은 이 정적 코드만으로 알 수 없다. |
| `0xc02ce3c4..e5b4` 캐시 hit | 캐시 객체 `+0xc`에 `EnterCriticalSection`을 호출한다. 스트림 `+0x10`의 기존 entry가 있고 entry `+0x1c`의 bit 8이 꺼졌으며 entry `+0x10` 키가 요청 키와 같으면 `0xc02ce578`로 간다. `0xc02ce9b8`의 연결 상태 확인과 결과 포인터 게시 뒤 `LeaveCriticalSection`을 호출한다. | lock 경쟁·대기와 hit 횟수는 별도 계측이 없다. 해당 잠금을 건너뛰는 최적화는 검증되지 않았다. |
| 같은 함수의 목록·miss | 기존 entry가 맞지 않으면 `0xc02cea14`로 기존 참조를 해제하고 목록을 탐색한다. entry flag bit 2가 설정된 경로는 lock을 유지하며 `Sleep(2000)` 후 flag를 재검사한다. 다른 miss 경로는 entry 상태를 기록하고 lock을 놓은 뒤 `0xc02c45cc→0xc02c8c20`을 호출한다. dispatch 조건에 따라 `FSDMGR_CachedRead` 또는 `FSDMGR_ReadDisk`로 갈리며, miss 전체를 MMC 읽기로 환산할 수 없다. | 어떤 entry 상태가 실측되는지와 각 경로별 횟수는 미확인이다. Sleep의 2000은 guest API의 ms 인자이며 host wall 2초를 뜻하지 않는다. |

기존 [file-context-2 표본](terra-fast-viewer/file-context-2.probe.json)의 `0xc02ce494`는 PA `0x802c6494`, clock units 1,392,509,123으로 target extent의 tick 범위에 들어간다. [block-mmc-1 표본](terra-fast-viewer/block-mmc-1.probe.json)에도 같은 PC가 있다. 표본에는 owner·호출 스택이 없어 해당 파일의 같은 호출이나 후속 Sleep 실행을 증명하지 못한다. 두 자료에서 `0xc02ce4a4/0xc02ce4a8` 직접 표본은 없다.

### 대상 파일 순회 안의 Sleep 단독 대조

2026-12-17 15:44:32 KST 시작, 단일 guest, R4 시작 보조·RTC·software GL·USB 없음. 순정 타이밍과 동작을 바꾸지 않고 [관측기](../../../tools/oasis_fat_sleep_trace.py)는 대상 FSD read/extent 내부에서만 `0xc02ce4a8` Sleep BL과 `0xc02ce4ac` 복귀를 짝짓는다. 대상 범위 진입 시 두 지점의 실제 PA `0x802c64a8/0x802c64ac`과 opcode를 검증한다. 다른 owner를 제외하고 같은 VA의 다른 PA, 값 불일치, 중첩·짝 누락·대기 중 종료·용량 초과는 결과 무효다. 정상 한 쌍, 유효 0회, 다른 owner, 다른 PA, 미짝 복귀 및 대기 중 종료와 Unicorn 실행 전후 레지스터 동치의 [합성 시험](../../../tests/test_oasis_fat_sleep_trace.py)을 포함해 24건이 통과했다.

[원본](terra-fast-viewer/fat-sleep-1.probe.json) SHA-256 `4a853a4f6421e56d4496f0d3dc16f818993e6871c90e7f631ddd15aea1bc6e6b`: 대상 read owner 14, 요청 95,656B, tick `7397817→10178510`; 내부 cluster `322478→EOC` extent tick `7397998→10176587`, host 17.762초. 대상 진입 시 두 지점의 PA/opcode 검사 1회 성공, Sleep 호출/복귀 **0/0**, 미짝·미완료·오류·유실 모두 0, `valid=true`. 전체 open 1218쌍, read 3173쌍, extent 1153쌍도 오류·유실이 없다. 따라서 이 한 조건의 대상 순회에서 이 Sleep 경로는 관측되지 않았으며 17.762초의 원인으로 채택하지 않는다. 다른 스레드·파일·부팅 조건과 실제 차량은 판단하지 않는다. 최종 [PNG](terra-fast-viewer/fat-sleep-1.png)는 지도다. 전체 guest·serial·console 및 합성 시험 로그는 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/fat-sleep-1.{json,serial.log,probe.json}`와 `fat-sleep-1-console.log`, `fat-sleep-synthetic-1.log`다.

```powershell
$env:PYTHONPATH='src;tools;tests'
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B -m unittest test_oasis_fat_sleep_trace test_oasis_fat_extent_trace test_oasis_fat_read_trace test_oasis_fat_open_trace test_oasis_exfat_hotpath
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B tools/oasis_exfat_hotpath.py D:/gd13my-h264-neon/firmware/extracted/GD13MY/BSP/0002dfc7_kernel --out <새-출력.json>
```

### UART3 단일 레지스터의 선택형 네이티브 경로

`fat-sleep-1.json`의 전체 실행에서 UART3 `0x49020044` 읽기가 356,109회였다. 현재 `DebugUart.read`는 이 주소를 부작용 없는 `RegisterBank.read`로 전달한다. 실험 후보는 `GD13MY_FAST_UART3_EXPERIMENT=1`과 해당 심벌을 포함하는 native clock DLL이 있을 때만 정확히 이 주소의 1·2·4바이트 읽기를 공유 `bytearray`에서 C로 처리한다. 나머지 주소·폭과 모든 쓰기는 기존 Python 경로다. soft reset 후 기존 배열의 내용도 그대로 읽는다. 시간, IRQ, FAT 또는 ARM 실행은 생략하지 않는다. 기본값은 off다. native 읽기 수는 실행 보고서 생성 시 합산하므로 실행 중 직접 `read_counts`를 보는 외부 관측기에는 즉시 반영되지 않는다. 이런 관측기와의 호환성 및 실제 WinCE 타이밍·IRQ 회귀는 아직 확인하지 않았다.

[독립 Unicorn ARM 반복 대조](terra-fast-viewer/uart3-arm-ab-1.json)는 100,000회 읽기를 기준/후보/후보/기준/기준/후보 순서로 실행했다. 중앙 host wall은 223.57→10.75ms, 프로세스 CPU는 218.75→15.625ms였다. 반환값, 읽기 합계, 게스트 clock units, 예정된 서비스 호출의 주소·크기·clock 순서는 일치했다. 이는 해당 합성 루프의 비용이며 부팅 성능이나 실제 IRQ 동치의 증거가 아니다. 기존 UART/reset, 가상 타이머 및 기타 장치 시험을 포함해 54개가 통과했다. USB·스마트폰·WinCE 게스트는 사용하지 않았다. 개선의 실제 크기와 타당성은 단독 부팅 3+3회 및 전체 기능 회귀 전 미확정이며 통합하지 않았다.

```powershell
& 'C:/Users/Admin/AppData/Local/i30-phase5-tools/zig/zig-x86_64-windows-0.15.2/zig.exe' cc -shared -O2 -o build/oasis-research/oasis-uart3-experiment.dll tools/gd13my_block_clock.c
$env:PYTHONPATH='src;tools;tests'
$env:GD13MY_CLOCK_DLL=(Resolve-Path build/oasis-research/oasis-uart3-experiment.dll).Path
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B -m unittest test_oasis_uart3_native test_gd13my_native_timer test_gd13my_peripherals
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B tools/oasis_uart3_bench.py --out <새-출력.json>
```

추가 교차 시험에서는 동일 `DebugUart` 모델에 1·2·4바이트 쓰기와 soft reset을 순서대로 적용하고 각 단계에서 후보의 1·2·4바이트 읽기를 기준과 비교했다. UART DLAB 및 0xbf 모드 변경, 전송 바이트·divisor, 범위 밖 주소와 3바이트 fallback, reset 후 읽기, 최종 레지스터 배열과 출력·읽기 수 합계가 일치했다. 이 추가 시험을 포함한 55개 통과 원본은 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/uart3-unit-2.log`다. 격리 시험 시 D: 여유 44,780,752,896바이트였고 명시적 WinCE·실폰 시험은 수행하지 않았다. 실시간 IRQ·시스템 전체 동치는 아직 확인하지 않았다.

추가 격리 Unicorn 실행에서는 ARM UART 읽기 루프 도중 실제 `GpTimer`·`OmapIntc` 모델을 가상 clock으로 구동하고 IRQ37 pending 및 타이머 ACK·재설정을 반복했다. 기준/후보의 모든 서비스 PC·크기·clock units·pending 순서와 최종 상태가 일치했고 IRQ37 발생도 확인했다. 이는 실 WinCE 예외 진입이나 후방·USB IRQ 전체 회귀가 아니다.

### 기존 CPSR 버퍼 재사용 대조 확인

`tools/oasis_perf_boot.py`의 `--fast-cpsr-experiment`는 이미 게스트별 CPSR 읽기 버퍼를 재사용한다. `stock-boot/current-assist-{1,2,3}.probe.json`의 동의 픽셀 시점은 36.892/50.313/39.143초, `fast-cpsr-{1,2,3}.probe.json`은 45.281/40.410/44.961초였다. 두 묶음의 중앙값은 각각 39.143초와 44.961초이며 6개 동의 PNG의 SHA-256은 모두 `a8fc753ae4c4...`로 같다. 다만 회차가 교차 실행되지 않았고 약 16분 이상 떨어진 별도 묶음이어서 호스트 부하·실행 코드·디스크 전체 내용의 동등성이 확인되지 않았다. USB 없는 R4 보조 조건에서 동의 표시까지의 기록이며 이후 지도·IRQ 전체 동치나 성능 개선을 보여 주지 않는다. 기존 실험을 재구현하거나 이 수치를 성능 저하로 단정하지 않는다. 원본은 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/stock-boot/`에 보존한다.

### 네이티브 RGB565 키 합성 후보 · PC 격리

`be263ae`가 개선한 aligned RGB565 색상 키 선택을 다시 프레임당 한 번의 C 호출로 수행하는 [연구 helper](../../../tools/oasis_rgb565_key.c)와 [명시적 Python wrapper](../../../tools/oasis_rgb565_key.py)를 작성했다. foreground·background의 유효 영역을 각각 검증하고 패딩을 제외해 새로운 packed 결과를 반환한다. 입력 및 guest memory는 바꾸지 않는다. 잘린 입력, 잘못된 크기, 홀수 패딩과 서로 다른 stride, little-endian 키, 입력 보존을 [단위 대조](../../../tests/test_oasis_rgb565_key.py)에서 확인했다. 일반 뷰어·배포·실기 경로에 연결하지 않았다.

[원본](terra-fast-viewer/rgb565-native-ab-2.json)은 Sol `b1e6164`의 `gd13my_display.py` 해시를 기록하고 그 `rgb565_key_matches`를 이용한 기존 packed-row 알고리즘과 동일한 입력을 비교했다. 800×480, foreground stride 3200, background stride 1600에서 조건마다 기준→후보→후보→기준→기준→후보 3+3회다. 중앙 host wall은 키 없음 1.004→0.606ms, 희소 6.211→0.789ms, 혼합 6.157→1.142ms, 전체 키 1.103→0.883ms였다. 매회 전체 packed 픽셀이 기준과 같았다. 이는 키 합성 구간만의 합성 시험으로 RGB 변환·메모리 읽기·LCD·부팅·AA FPS는 포함하지 않으며 단일 부팅의 LCD 계측 1.118초 전체를 이 차이로 환산할 수 없다. 실제 평면 상태·후방 선점·다중 화면 동치와 단독 guest 3+3 측정은 아직 없다. 기본 사용 여부를 판단하지 않는다.

```powershell
& 'C:/Users/Admin/AppData/Local/i30-phase5-tools/zig/zig-x86_64-windows-0.15.2/zig.exe' cc -shared -O2 -o build/oasis-research/oasis-rgb565-key.dll tools/oasis_rgb565_key.c
$env:PYTHONPATH='src;tools;tests'
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B -m unittest test_oasis_rgb565_key
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B tools/oasis_rgb565_bench.py --baseline-tools <기준-worktree-의-tools> --dll build/oasis-research/oasis-rgb565-key.dll --out <새-JSON>
```
