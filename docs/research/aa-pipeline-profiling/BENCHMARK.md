# 출력 모드 비교 현황

## 609b07f 후속 WinCE 실행

아래 최초 현황 이후, 가상폰 동일 36 입력으로 h264bsd GDI·h264bsd DD·정수 FFmpeg I420 DD·정수 FFmpeg UYVY DD·DSP 요청 후 폴백을 각 3회 실행했다. [조건·시간 분해](WINCE_609.md), [통합 수치](RAW_LOGS/terra14-all-modes-v2.csv), [DSP 초기화](DSP_609.md). 게스트 출력·유실 카운터와 세션 ACK를 별도 열로 기록한다. 실제 패널 FPS, 중복 표시 수, 실기 CPU·RAM, 일부 타임아웃 원인과 실 DSP 연산은 미측정이다. 최초 현황의 '모두 미측정'은 이 새로운 에뮬레이터 결과에는 적용하지 않는다.

동일 입력 모드별 3회 반복, LCD 표시 FPS·지연 분포·CPU·RAM·ACK·중복·드롭·타임아웃·폴백 비교는 완료되지 않았다. GDI, DirectDraw, NEON, VID1, DSP 모두 해당 지표는 미측정이다. NEON은 변환 옵션이고 VID1은 장치 경로여서 출력 백엔드와 디코더 선택을 별도로 기록해야 한다. 가상 VID1/DirectDraw 구현이 실제 DSP 연산을 뜻하지 않는다. 기존 원시 fixture 결과와 P95 계산은 `RAW_LOGS/repeat-summary.csv`; 이는 모의 GDI 경로에서의 ACK 지연으로 화면 FPS가 아니다.

USB 없는 로컬 디코드와 화면 없는 디코드, YUV 직접 출력, USB+TLS 단독, 실제 DSP 초기화/완료는 동일 조건의 새로운 비교가 없다. [기존 구간 분리](../gd13my-hardware-acceleration/trials.md)와 [RC5 보고서](../../testing/GD13MY_RC5_GATE.md)의 수치를 대신 사용할 수 있는 범위만 BASELINE에 적었다. 실기 연산, 실제 표시 및 단일 WinCE 환경에서의 구간별 계측은 별도로 필요하다.

이 작업에서 ARM 작업자 회귀를 한 번 다시 실행했다. `python -B tools/verify_ce_video_worker.py D:/GD13MY-Dev-Interim/Workspace/after5/test-field-diagnostic-worker --rom-exports D:/GD13MY-Dev-Interim/Tools/phase1-rom.json --baseline D:/GD13MY-Dev-Interim/Workspace/accel6/ref-field-diagnostic` 종료 0. 정상, burst, 철회, 늦은 철회, 작업자/event 실패가 확인됐다. 성능 시험이 아니다.

## 신규 ARM fixture 3회 반복

기존 12장 입력 SHA-256 `2bb742952207486ba873f9b15bf781ef568e8d2835de84bb069664399c540b50`, 합성 USB, GDI 대역, 일회용 인증이다. 4개 DLL을 A B C D D C B A A B C D 순서로 실행했다. 모두 12프레임, 같은 출력 해시였으며 실행별 원시 수치는 `RAW_LOGS/repeat-20261214.json`과 `repeat-20261214-summary.csv`에 있다. 호스트 부하를 독점하지 않았으므로 속도 우열을 확정하지 않는다.

|DLL / 구조|반복별 ACK 중앙값 host ms|반복별 디코드 host ms/장|모의 bulk 요청/회|
|---|---|---|---|
|e0497073 동기|307.23, 324.88, 368.46|222.08, 264.88, 262.66|265|
|d3c01965 동기 묶음|425.88, 376.83, 449.79|306.55, 274.87, 323.56|69|
|7f8e51de 작업자|332.09, 445.10, 404.24|222.97, 277.24, 261.23|265|
|b764c805 작업자 묶음·교환|452.81, 356.52, 284.12|323.46, 242.37, 212.49|69|

이 값은 실시간 표시나 실제 전송에 대한 측정이 아니다. 재현은 `tools/measure_ce_pipeline.py --rom-exports D:/GD13MY-Dev-Interim/Tools/phase1-rom.json --openssl 'C:/Program Files/Git/mingw64/bin/openssl.exe'` 뒤에 `Workspace/accel6/ref-field-diagnostic`, `Workspace/accel6/sync-field-diagnostic-batch`, `Workspace/after5/test-field-diagnostic-worker`, `Workspace/after5/mix-field-diagnostic-exchange-worker-batch`의 절대 경로를 위 순서로 전달한다.

동기 묶음 및 작업자 묶음·교환 빌드에 `--fragment`를 적용한 별도 실행은 각각 513 B short 완료 212회, 12장과 동일 픽셀 해시를 확인했다. 원본은 `RAW_LOGS/fragment-20261214.json`이다. 실제 USB 장치의 short 완료 성능은 아니다.

## 추적 오버헤드의 ARM 격리 확인

같은 소스 및 동일 옵션에서 추적만 켜고 끈 작업자 DLL을 A B B A A B 순서로 각 3회 실행했다. 추적 OFF `42bf882a…`의 실행별 ACK 중앙값은 226.96, 403.11, 288.88 ms, ON `50c590fd…`은 241.72, 302.75, 242.47 ms다. 순서별 원본과 메시지별 호스트 함수 구간은 `RAW_LOGS/trace-overhead-unicorn.json`이다. 이 결과의 변동 폭은 관측 차이보다 크며 부하가 통제되지 않아 음수 오버헤드 또는 속도 개선으로 해석하지 않는다. 실제 WinCE·하드웨어 오버헤드는 미측정이다. 이 두 바이너리는 이후 DSP 전용 추적 경계 추가 전 빌드다.

새 `profile_aa_fixture.py`의 실제 동작 확인에서도 같은 A B B A A B를 실행했다. OFF 중앙값은 527.49, 460.82, 443.28 ms, ON은 411.55, 394.39, 407.13 ms이며 원본은 `RAW_LOGS/wrapper-check.json`, 실행별 통계는 `wrapper-check-summary.csv`다. 기존 출력 파일 덮어쓰기 거부도 확인했다. 이 역시 통제되지 않은 호스트 값이다.

`RAW_LOGS/trace-worker-unicorn.json`은 추적기 기능 확인 실행이다. 메시지 12개 모두 조립·처리·ACK 여섯 경계와 동일 ID, 버퍼 유실 0을 확인했다. 이 fixture의 `GetTickCount`는 모의 시계라 0 ms 디코드 값 등을 실제 소요로 사용하지 않는다. `parse_trace.py` 출력에는 제어 메시지도 있고 ACK가 없는 행은 빈 값으로 둔다.

DSP 계측 지점을 추가한 진단 DLL의 동기 GDI 경로에서도 동일하게 12건의 경계와 유실 0을 확인했다(`trace-sync-unicorn.json`). `vid1-mock-trace-regression.txt`는 같은 DLL의 VID1 CPU 대역에서 정상·오류·재생·재열기를 검사한 로그이며 실제 DSP 시험이 아니다. DSP 전용 경계의 실제 장치 타이밍은 미검증이다.
