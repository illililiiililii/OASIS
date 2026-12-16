# OASIS 화면 메모리 스냅샷 최적화

**2026-12-16 수정:** Astra가 `ed344d4`의 인스턴스별 캡처 클로저가 `copy(display)`에서 원본 display의 캐시를 수정할 수 있음을 발견했다. 독립 [수정 전 재현](RAW_LOGS/snapshot-copy-before.json)은 원본 캐시 오염과 복사본 결과 소유 실패를 확인했다. 그 상태에서 수행한 아래 3+3 지도 및 동기 후방 결과는 당시의 관측으로 보존하되 복사본 안전성이나 수정 후 구현 성능의 증거로 사용하지 않는다. Astra `2d1e5e0`의 객체별 호출 구조를 반영해 현재 구현을 고쳤고, [격리 수정 후 검사](RAW_LOGS/snapshot-copy-after.json)는 원본 캐시 분리, 복사본 결과, 다른 스레드 폴백 및 audit 대조를 확인했다. 수정 후 별도 WinCE 반복과 회귀는 아래에 별도 기록하기 전까지 미검증이다. 기존 `ed344d4`를 그대로 통합하거나 사용하지 말 것.

## 구현과 범위

기존 `Uc.mem_read`는 매 캡처에 네이티브 임시 버퍼와 별도 Python `bytearray`를 만들고, `LcdDisplay.capture_rgb`는 이전 scanout과 내용을 비교한다. 순정 지도 경로의 실제 GFX 읽기는 800×480 RGB565, stride 3,200, 읽기 범위 `479×3,200+1,600 = 1,534,400`바이트였다. 매번 전체 범위를 공개 Unicorn C API `uc_mem_read`로 읽는 동작을 유지하고 C `memcmp`로 이전 immutable snapshot과 **전체 바이트**가 일치할 때만 기존 객체를 재사용하는 [후보 구현](../../../tools/oasis_perf_snapshot.py)을 작성했다. 달라진 첫 바이트부터 마지막 유효 바이트까지 감지하며 같은 물리 주소가 다른 데이터로 재사용돼도 재독출한다. 실패 시 Unicorn 오류를 그대로 전달하고 한도를 벗어나면 기존 `mem_read`로 폴백한다. 최대 4MiB 읽기 2개를 보관하므로 scratch와 immutable 데이터의 총 상한은 약 16MiB다. 멀티스레드에서 Unicorn 메모리를 동시에 변경하는 동작의 안전성은 이 시험으로 보장하지 않는다.

`LcdDisplay.capture_rgb`에 선택형 reader dispatch를 추가했으며 기본 동작은 reader 없이 기존 경로다. [선택형 Windows 래퍼](../../../tools/oasis_fast_viewer.py)는 같은 뷰어 인자를 받아 LCD 읽기만 이 후보로 교체한다. `--help`와 설치 함수는 테스트했으며 래퍼 자체의 상호작용 GUI 및 비동기 DSP·실폰은 시험하지 않았다. 게스트 시험은 별도 probe/virtual stream wrapper에서 동일한 읽기 알고리즘을 연결해 수행했다. 따라서 기본 활성화나 물리 장치 사용을 권고하기 전에 Astra가 UI·비동기·장시간 회귀를 검토해야 한다.

[격리 재현](../../../tools/oasis_perf_snapshot_bench.py)은 실제 Unicorn RAM에서 읽기 오류 뒤 재접근, 주소 재매핑, 같은 주소의 길이 변경, 캐시 축출, 한도 초과 폴백, padded 화면의 마지막 유효 바이트 변경을 검사했다. RGB565, 컬러키와 배경, UYVY, alpha를 포함한 6개 작은 화면 구성에서 baseline과 매 픽셀·보고서가 같았다. 소유한 예전 스냅샷도 다음 변경 이후 불변이었다. [합성 결과](RAW_LOGS/framebuffer-snapshot-bench.json): 정지 800×480 프레임 100회 기준 중앙 약 74.8ms, 후보 8.9ms. 변경 화면 8회는 변환 작업이 포함되며 결과 JSON을 별도 참조한다. 이는 게스트 FPS나 성능 배율이 아니다.

뷰어 설치 helper의 기존 판독기 폴백과 닫힌 display 참조 해제도 격리 확인했다. 기존 DISPC 관련 단위 시험 4개와 viewer 단위 시험 25개가 통과했다. 이는 GUI 실사용이나 비동기 DSP의 대체 검증은 아니다.

## 순정 지도 3+3회

RTC 모델 on, 가상 USB 없음, 시작 시 R4 라우팅 보조, stock GDdNavi GL을 소프트웨어 `GDI Generic`으로 실행했다. 터치 SPI, 메뉴키 ACK, ACK 이후 프레임 변화와 가용 메모리 감시를 모두 유지했다. 기준과 후보를 교차 실행했으며 첫 후보는 한도가 1MiB여서 실제 요청 전부 4,978회가 폴백했으므로 성능 표본에서 제외했다. 기준 1–3회, 후보 2–4회가 유효하다. [원시 계측](RAW_LOGS/snapshot-map-ab.json), [개별 PNG·probe](RAW_LOGS/snapshot-maps/).

| 조건 | 시작→메뉴 ACK 이후 프레임 변화, host 초 | 중앙값 | 실행 중 최소 가용 RAM MiB | 프로세스 page fault 총수 |
|---|---|---:|---|---|
| 기준 | 178.67 / 180.29 / 192.54 | 180.29 | 506 / 462 / 880 | 4,062,660 / 4,095,049 / 4,318,864 |
| 후보 | 172.22 / 165.39 / 167.03 | 167.03 | 476 / 691 / 808 | 328,832 / 295,499 / 293,040 |

이 경로의 중앙값은 약 7.4% 감소했으나 표본은 작고 호스트 여유 메모리가 회차별로 달랐다. page fault는 소프트 폴트를 포함하며 디스크 페이징 횟수가 아니다. 후보에서 동일 1,534,400바이트 요청은 각 4,744/4,558/4,622회 hit, 45/43/42회 miss, fallback 0이었다. 정상 변경도 각각 43/41/40회 감지했다. 이 수치는 관측 조건의 에뮬레이터 속도이며 물리 LCD FPS나 차량 성능이 아니다.

6개 최종 PNG를 직접 확인해 모두 지도였다. 시계 영역 `(0,0)–(125,110)`만 제외한 [15쌍 비교](RAW_LOGS/map-ab-pixel-comparison.json)에서 기준 1·2와 후보 2·3·4는 서로 일치했다. 기준 3은 다른 다섯 이미지 각각과 525픽셀이 달랐고 차이는 `(615,71)–(792,74)`, NAVI VOLUME 패널 아래쪽에 집중됐다. 이 차이는 기준군 내부에도 있으므로 후보 결함이라고 결론낼 근거가 없지만, 화면 상태·캡처 시점 차이라고 단정할 수도 없다. 메뉴 ACK→마지막 프레임 관측은 각 1.37–1.61초였고 ACK는 메뉴 화면 픽셀 확인이 아니다.

## 가상 DSP와 후방 회귀

동기 C64x+ 실행, 동일 테스트 CE DLL `079ee764…`, 동일 H.264 및 엔진의 24장 시험은 기준·후보 각 1회 모두 verified였다. [비교](RAW_LOGS/snapshot-dsp24-pair.json): RGB 24장, H.264 24장, DSP transaction과 cycles, IRQ26 31, ACK 24, 버퍼 반환 25가 일치한다. 후보는 1,534,400바이트 GFX 1,465회 및 768,000바이트 UYVY 24회를 읽었고 hit 1,364, miss 125, fallback 0이었다. ACK 처리량 0.961→0.984/s는 단일 표본이라 개선을 확정하지 않는다. 이는 가상 DSP와 가상 LCD 검증이며 물리 DSP 벤치마크가 아니다.

기존 DLL `079ee764…`의 캐시 미사용 후방 기준은 **실패**했다. 카메라 패턴과 focus 복원 후 ACK4에서 DSP UYVY는 참조와 같았고 반납도 ACK 전에 이뤄졌지만 활성 VID2는 없었으며 RGB는 SHA-256이 800×480×3 zero와 동일한 검은 화면이었다. [실패한 원본](RAW_LOGS/snapshot-dsp-base-rear/stream.json)은 `verified=false`로 보존한다. 해당 연구 소스는 54164ee 이전의 단일 overlay 재시도 방식이지만 DLL 파일 시각만으로 정확한 빌드 출처를 단정하지 않는다.

Astra의 재획득 변경 DLL `8348ce6f…`를 양쪽에 사용한 별도 후방 시험은 각 1회 verified였다. [비교](RAW_LOGS/snapshot-rear-pair.json), [실패·성공 세부](RAW_LOGS/snapshot-rear-details.json). 양쪽 입력과 RGB 8장, DSP transaction/cycles, IRQ26 15, ACK 8, 버퍼 반환 9가 일치했다. 첫 복귀 ACK4의 VID2·DSP UYVY와 RGB는 독립 참조에 각각 일치했으며 focus 반환→ACK4는 32,867/32,565 guest ticks, 세션 전체 overlay retry 로그는 각 1건이었다. 후진 중 의도적 억제는 정상 AA 프레임으로 세지 않는다. 카메라 번호 패턴이 여러 번 바뀐 것은 확인했으나 **카메라 전체 프레임 해시는 수집하지 않아** 이전 화면 잔류의 완전한 부재를 증명하지 못한다. 이 시험은 동기 DSP와 가상 카메라 한 쌍이다.

원본 serial에는 기기 로그가 섞일 수 있어 저장소에 올리지 않았고 로컬 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/`의 `snapshot-*` 폴더에 유지한다. 비식별 `stream.json`, field diagnostics 및 메모리 요약은 `RAW_LOGS/snapshot-*`에 보존했다. 첫 WinCE A/B 시도는 512MiB 시작 가드로 guest 생성 전에 중단됐고 [별도 기록](RAW_LOGS/host-memory-preflight.json)했다. 이후 각 게스트는 단독 실행했고 1초 RAM 감시와 256MiB 미만 중단을 추가해 기준·후보 모두 같은 조건으로 시험했다. 대용량 원본 이미지에 쓰지 않았다.
