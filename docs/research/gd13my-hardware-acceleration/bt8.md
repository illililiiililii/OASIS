# Bluetooth 우선 모드의 녹음 권한과 USB 등록 취소

2026-12-14 · 기준 7831397 · ARM 소스 시험 · 실기 HOLD

## 확인한 동작

- [기존 시험](bt7.md)의 100세션에서 녹음 열기 0건은 서비스 OPEN과 SETUP의 결과다. 녹음 시작 요청 0x8005까지 적용하면 기존 코드가 순정 Bluetooth 모드에서도 WaveIn 획득 함수에 진입할 수 있다. AA 전면 표시, 첫 영상, 입력 형식 지원 및 설정 완료가 모두 충족된 경우다. 이때 실제 순정 HFP와 충돌하는지는 미확인이다.
- ce_aa_usb_settings.c에는 순정과 USB 오디오 선택만 있다. 마이크 단독 선택은 없다. ce_aa_tls.c는 세션 협상 때 DiskA3의 i30-aa-usb-audio.opt가 일반 파일인 경우에만 USB를 선택한다. 채널 4와 입력 형식 지원 시 채널 5의 광고는 유지했다. ce_aa_projection.c의 capture_allowed가 이 USB 선택도 확인하게 했다. 순정 모드에는 녹음 불가 응답을 보내며 USB 선택 시에도 기존 요청과 가시성 등의 조건을 모두 요구한다. 음성 비서가 USB 마이크를 요구하면 순정 모드에서는 해당 입력을 제공하지 않는다. 손실된 마이크를 전화기가 다른 장치로 자동 전환할지는 확인하지 못했다.
- ce_aa_usb_session.c는 projection_gate 획득 이후 취소돼도 6개 키를 열고 5개 DLL 값을 쓴 뒤 수신 대기에 진입할 수 있었다. 키마다 호출 전, DLL 값 쓰기 전, 대기 진입 전에 취소를 다시 확인한다. 취소나 대기 오류가 관측되면 기존 정리 경로로 게이트를 중지하고 이번 실행이 만든 키만 삭제한다. 이미 시작된 시스템 호출을 중단하거나 레지스트리 트랜잭션을 보장하지는 않는다. 기존 키에 이미 쓴 값도 되돌리지 않는다.

## 재현

~~~powershell
. ../Ops/Enter-GD13MY.ps1
$env:PYTHONPATH="$pwd/tools;$pwd/src"
& $env:GD13MY_PYTHON -B -m unittest discover -s tests -p test_ce_audio_preemption.py -v
~~~

- tests/ce_audio_preemption.c의 신규 검사에서 수정 전 ARM 반환값 88, 수정 후 0. 순정 경로에서 입력 획득 시도 0회와 거절 응답, USB 경로에서 획득과 선점 시 반환을 검증했다. 기존 immediate_receive는 입력 장치가 열려 있는 상황을 직접 주입하므로 USB 선택을 명시했다. ce_mic_surface.c도 USB 선택에서 가시성 회귀를 계속 검사한다.
- tests/ce_usb_cancel_registration.c의 ARM 반환값은 수정 전 1, 수정 후 0. 이벤트 생성 중 1곳, 키 열기 6곳, DLL 값 쓰기 5곳에 취소를 주입하고 정상 대조를 더했다. 열린 키와 이벤트를 닫고 사전 존재하는 키 2개는 삭제하지 않는지 검사했다.
- 13개 시험 모두 통과. 일부 ARM 링크에서 newlib 메모리 함수 wchar_t 폭 경고가 있다. 실제 CE 레지스트리·전화기·차량 오디오를 사용하지 않았다. 전화기의 동일 케이블 AOA 재열거, 전면 LCD 복귀, A2DP·HFP 출력 및 USB 마이크 음성 전달은 이 결과로 판정할 수 없다. [APP 외부의 복구 진입](recovery7.md)과 저장장치 보호는 변경하지 않았다.
