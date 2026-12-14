# Bluetooth 우선 서비스 협상과 재시작 경합

2026-12-14 · 168a8bf 이후 격리 검증 · 설치 보류

## 폰의 서비스 선택과 수신기 오디오 점유

[실폰 4조합](bluetooth.md)에서 양쪽 서비스가 모두 있으면 영상 시작에 도달했다. 첫 실폰 비교에서 같은 e0497073 DLL의 입력 형식 질의 결과만 바꾼 두 경우를 우선 비교한다. 두 번째 혼동 요인은 음악 없는 빌드가 별도 DLL이었다는 점이다. 시간 초과와 startRequiredServices failed는 관측 결과다. 특정 AA 버전의 필수 서비스 목록 또는 내부 거부 분기를 입증하는 휴대폰 측 추적은 없었다. 이 결과로 모든 폰에 동일한 조건이 있다고 가정하지 않는다.

- ce_aa_usb_settings.c의 STOCK_AUDIO 및 USB_AUDIO 버튼, 초기 설정 읽기, 저장은 기존 UI로 유지한다. DiskA3의 i30-aa-usb-audio.opt를 생략하면 순정 Bluetooth 우선이다. [이전 OEM 설정 시험](../../testing/GD13MY_RC5_GATE.md)의 RC5 범위는 그대로 유지한다.
- ce_aa_tls.c의 서비스 응답은 기본 경로에서 playback이 참이다. 논리 OR 단락으로 WaveOut 질의도 생략한다. 채널 4는 48 kHz 16비트 2채널 PCM 싱크다. 채널 5는 입력 형식 질의 성공 시에만 16 kHz 16비트 모노 PCM 소스로 제공한다. USB 오디오 선택 시에는 출력 형식도 질의한다. 지원 없는 마이크를 공지하지 않는다.
- ce_aa_projection.c의 audio_message와 microphone_message는 OPEN과 SETUP에서 상태와 설정을 교환한다. audio_focus가 USB 오디오, 재생 가능, 유효 요청, 전면 표시 조건을 확인해야 출력 장치를 빌린다. 마이크 실제 입력은 별도 요청, 설정, 화면 가시성과 첫 프레임 등 추가 조건을 거친다. OPEN이나 SETUP만으로 녹음하지 않는다.
- 단순 서비스 공지와 실제 채널 설정을 분리했다. 이전 비교기의 가상폰은 채널 4와 5를 열지 않았다. [신규 시험](../../../tools/verify_ce_bt_channels.py)은 이 두 채널의 OPEN과 SETUP 응답을 암호화된 AAP로 확인한 뒤 포커스 요청 1, 2, 3, 4를 각각 보낸다. 기본 검사기의 허용 채널은 유지하고 이 시험에서만 응답 채널 4·5를 허용한다. 접속마다 임시 TLS 세션을 만들며 같은 ARM 이미지와 시계를 유지한다. WaveIn 형식 질의만 성공시킨다. WaveOut 호출이나 실제 WaveIn 열기는 시험 오류다.

## 자동·수동 재시작의 경합

ce_aa_usb_session.c의 listen은 종료 시 Gate 이벤트를 설정하고 임시 등록과 이벤트를 정리한다. ce_aa_usb_client.c의 USBDeviceAttach는 별도 참조를 가지고 반환 직전에 닫는다. 이전 커밋에서는 메뉴가 다시 뜰 때 기존 Gate가 잠깐이라도 남으면 이미 세션이 실행 중이라는 오류로 즉시 실패했다.

신규 projection_gate는 전달된 취소 핸들이 있는 네이티브 표시 작업자에서만 사용한다. 기존 Gate가 **이미 중지 신호를 받은 경우** 자기 참조를 닫고 25 ms씩 최대 40번 취소 가능하게 대기한다. 새 Gate 생성 성공 뒤에만 다음 절차를 밟는다. 다른 실행 중인 세션, 대기 오류, 닫기 실패 시 즉시 중단한다. 대기는 최대 1초분의 요청이며 스케줄러 지연은 별도다. 중지된 Gate를 재설정하거나 살아 있는 세션에서 등록을 가져오지 않는다. 기존 자동 실행 기본 OFF와 연속 실패 제한, 수동 종료 보류를 유지한다.

[ARM 대역](../../../tests/ce_usb_gate_drain.c) 10조건에서 최초 생성, 이전 사용자 실행 중, 3회 대기 후 반환, 영구 미반환, 대기 도중 취소, 시작 전 취소, 다른 재시작 선점, 대기 실패, 생성 실패, 닫기 실패를 점검했다. [단위 묶음](../../../tests/test_ce_audio_preemption.py) 12건 통과. 이 실험은 Windows CE 커널 동작이나 OEM 드라이버의 실제 반환 시간 측정이 아니다.

기존 연결에서 AOA 상태가 그대로인 경우 USBD가 새 USBDeviceAttach를 호출하지 않을 수 있다. 새 리스너를 등록해도 단말 앱이 이전 AAP 프레임을 정리하거나 ClientHello에 답한다는 보장은 없다. 소프트웨어 Gate 수정이 이런 모든 오류를 해결하지 않는다. 본체의 독립 재열거 또는 세션 유지 기능은 확인하지 못했다. 임의 장치 리셋이나 TLS 완화는 적용하지 않았다.

## 재현

```powershell
. ../Ops/Enter-GD13MY.ps1
$env:PYTHONPATH="$pwd/tools;$pwd/src"
$py=$env:GD13MY_PYTHON
& $py -B -m unittest discover -s tests -p test_ce_audio_preemption.py -v
& $py -B tools/verify_ce_bt_channels.py --rom-exports $env:GD13MY_HOME_EXPORTS --openssl 'C:/Program Files/Git/mingw64/bin/openssl.exe' ../Workspace/accel6/ref-field-diagnostic ../Workspace/accel7/priority-field-diagnostic-exchange-worker-batch
```

초기 작업자 빌드 1e8f2f1d와 동기 기준 e0497073에서 각각 3세션을 음악→마이크 순서로 확인했다. 세션별 12장·12 ACK·터치 6건, 형식 질의 1건, WaveOut 0건, 포커스 상실 응답 4건을 확인했다. 실제 삼성폰 재열거, 실기 A2DP·HFP, 순정 장치와 통화 동시 실행, 음향 출력 및 전후방 전환은 이 시험에 포함하지 않는다.

최종 priority 빌드와 동기 기준에서 순서를 4→5, 5→4, 4→5로 바꿔 다시 확인했다. 6세션 모두 같은 입력 SHA-256 2bb742952207486ba873f9b15bf781ef568e8d2835de84bb069664399c540b50, 출력 BGRA SHA-256 e56fa28f83f7bf6f4d125021da396a8f4d8ed216ad85ce8d2344f3056371bf6d다. 72장, ACK 72건, 터치 36건, 채널별 OPEN·SETUP 각 6건, 포커스 응답 24건, WaveOut 0건, 실제 녹음 열기 0건이다. 추적 힙 할당·파이프·전송 핸들은 세션 종료마다 비었다. 별도 이름 있는 이벤트는 동기 0개, 작업자는 같은 RenderPending 1개가 유지됐다. 반복 시 추가 증가가 없었다. 힙 최고값은 동기 3,184,082 B, 작업자 3,220,946 B다.

- i30usb.dll 동기 e0497073fc1ee507bf1fc55c0799602acaf2ee48fdccb0982edac061065a3939
- i30usb.dll priority b5fbe635600c2eed2d5d742ab6918eb4d233a56319a32790461358d3fc0774bc
- i30nav.dll priority 518d5e7e0daec8727027897c52d47b84a62110d01b0e39732c17567fc49ae610. Gate 코드는 리스너 쪽이다. i30usb.dll의 반복 시험과 소스 ARM 시험을 구분한다.
- 로컬 결과 Workspace/accel6/bt7-priority.json. ARM 링크에서 newlib 메모리 함수 wchar_t 폭 경고가 있었다. 6세션은 실시간 장기 안정성 증거로 사용하지 않는다.

## 같은 주소 공간 100회

[ARM 장기 시험 절차](arm7.md)의 두 번째 명령. 최초 100회 시험은 UC_ERR_MAP으로 중단됐다. emulate_ce_usb.py에서 주소를 해제해도 next_heap이 계속 증가했다. 시작 0x50000000, 세션당 매핑 합계 3,317,760 B, measure_ce_pipeline.py의 별도 작업자 스택 0x61000000–0x6100ffff다. 첫 세션 시작 주소만 heap + 85 × 3317760으로 바꾼 격리 대조에서 같은 오류와 다음 주소 0x61009000을 확인했다. 펌웨어의 실제 메모리 고갈로 해석할 수 없다.

매 연결 전 추적 할당이 비어 있고 해당 범위의 Unicorn 매핑도 없을 때만 시험 힙 주소를 재사용하도록 수정했다. 같은 DLL·가상 주소 공간에 새 TLS 세션 100회, 매회 서비스 설정 순서 교대, 영상/ACK 각 1,200건, 터치 600건, 포커스 거부 응답 400건, WaveOut 0건, 실제 녹음 0건. 매회 동일한 이름 있는 이벤트 1개, 힙·전송·파이프 추적 잔량 0. Workspace/accel7/repeat100.json SHA-256 3110be1cf1292e755f4def71390a119513752ec8d9a7edfd9b67256dfb02d27a. CE 프로세스의 전체 핸들 수, 실폰 AOA 재열거, 실제 A2DP/HFP 경로는 이 시험에 포함되지 않는다.
