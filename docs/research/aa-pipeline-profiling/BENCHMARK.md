# 출력 모드 비교 현황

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
