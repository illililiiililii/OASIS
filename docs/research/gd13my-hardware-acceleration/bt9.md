# 자동 USB 수신 종료와 다음 세션 인계

2026-12-14 · fe25087 후속 · ARM 대역과 설정용 CE PE만 시험했다.

## 확인한 문제와 변경

[USB 세션](../../../src/ce/ce_aa_usb_session.c)의 자동 버전 협상 경로는 종료 직전에 자동 시작 파일만 조회했다. 임시 레지스트리 키 삭제 중 설정이 바뀌거나 수신 중 안전 모드가 켜져도 버전 응답 성공을 반환할 수 있었다. Gate 중지 신호 실패와 이벤트 핸들 닫기 실패도 이 반환을 막지 못했다. [설정 프로그램](../../../src/ce/ce_aa_usb_settings.c)의 test_usb가 이 성공 문자열을 사용해 DiskA에 i30-aa-usb-pending.opt 파일을 생성할 수 있다. 별도 네이티브 창도 자동 실행 조건과 안전 모드를 검사하므로 이 문제만으로 잘못된 화면 실행을 입증한 것은 아니다.

- 자동 수신은 이벤트 생성 전, 등록 전후, 각 대기 반복 경계와 종료 정리 뒤에 자동 시작 파일과 안전 모드 파일을 다시 확인한다. 기존 1000 ms 대기 요청량은 유지한다. 신호가 바뀐 즉시 모든 진행 중인 OS 요청을 취소하는 방식은 아니다.
- Gate 중지 및 각 이벤트 닫기의 실패를 누적한다. 중간 실패 시에도 이번 실행이 생성한 키와 남은 핸들 정리를 계속 시도한다. 실패한 핸들에 무조건 재시도하지 않는다. 정리 오류가 관측되면 자동 인계 성공을 반환하지 않는다.
- 기본 자동 시작 OFF, 수동 실행, 순정 Bluetooth 및 USB 선택, [녹음 장치 점유 조건](bt8.md), 인증과 ACK 시점은 유지했다. 자동 버전 협상을 생략하는 네이티브 USB 자동 시작은 기존 경로를 사용한다.

## 검증

[ARM 회귀](../../../tests/ce_usb_handoff9.c)는 정상 1건, 처음부터 해제 또는 안전 모드 2건, 이벤트 생성 후·등록 후·대기 중 안전 모드 3건, 정리 중 자동 해제·안전 모드 2건, 중지 신호 실패 1건 및 핸들별 닫기 실패 4건으로 구성했다. 정상 인계, 대기 횟수, 등록 키의 역순 정리, 핸들별 닫기 시도와 성공 반환 여부를 함께 검사한다. 원본 fe25087의 세션 파일을 임시 폴더에 추출해 동일 시험을 링크했을 때 반환 비트는 8190(1–12번 시나리오 실패), 수정 후 0이다. 일부 초기 해제 시나리오는 불필요한 등록·대기 시도 때문에 실패한 것이며 모든 실패가 잘못된 인계를 의미하지 않는다.

[CE 설정 PE 시험](../../../tests/ce_settings_handoff9.py)에서 device-build, runtime-acceleration, settings-only 조합 i30aa.exe의 SHA-256은 d557e734a1fafc4852da30932df854ccc056d4f9283d933154d5950cdf9ea4ba다. ARM PE를 Unicorn에 적재했다. 중지·닫기 오류와 정리 중 안전 모드 주입 3건에서 pending 생성과 wake 요청이 없었다. 별도 시작 조건 16개와 기존 설정 저장·재열기 시험을 실행했다. 자동 버전 응답 정상은 pending 생성, 네이티브 자동 시작은 자체 키 등록 없이 wake 요청 2회를 유지했다. 기존 오디오·USB ARM 묶음 13건도 통과했다. ARM 링크 중 기존 newlib wchar_t 폭 경고가 있었다.

~~~powershell
. ../Ops/Enter-GD13MY.ps1
$py=$env:GD13MY_PYTHON
$env:PYTHONPATH="$pwd/tools;$pwd/src"
& $py -B tests/test_ce_usb_handoff9.py
& $py -B -m unittest discover -s tests -p test_ce_audio_preemption.py
$out='../Workspace/accel9-bt-rebuild'
if(Test-Path $out){throw 'Choose a fresh output folder'}
& $py -B tools/build_ce_usb.py --compiler $env:GD13MY_HOME_CC --rom-exports $env:GD13MY_HOME_EXPORTS --device-build --runtime-acceleration --settings-only $out
& $py -B tests/ce_settings_handoff9.py "$out/i30aa.exe" $env:GD13MY_HOME_EXPORTS
~~~

## Terra와 한계

검토 당시 별도 브랜치 research/aa-pipeline-profiling의 HEAD는 768c230이다. git show로 docs/research/aa-pipeline-profiling/RAW_LOGS의 trace-sync-unicorn.csv와 trace-worker-unicorn.csv를 읽었다. 양쪽 모두 메시지 5–16에서 push_end ≤ ack_begin ≤ ack_end, 이후 메시지의 assembly_begin은 직전 ack_end와 같거나 늦다. 12장 각각의 ack_ms는 33, 33, 34, 33, 33, 34, 33, 33, 34, 33, 33, 21이고 합은 387이다. 두 경우의 push_ms 합이 모두 0인 합성 시계이므로 ACK 병목 또는 처리량 개선량에 대한 근거가 아니다. [이전 ARM 계측](runtime8.md)과 같이 조기 ACK·프레임 삭제를 적용하지 않았다.

파일 조회 실패와 파일 부재를 구분하지 않는 기존 조건 및 마지막 확인과 실제 파일 쓰기 사이의 경합은 남는다. 물리 AOA 재열거, 동일 케이블 재연결, 실제 HFP·A2DP와 AA 터치 동시 동작, 전원 차단 후 설정 유지 및 실기 안전성은 미검증이다. 실제 장치, WinCE 뷰어, 인증 자료를 사용하지 않았고 신규 APP을 제작하지 않았다.
