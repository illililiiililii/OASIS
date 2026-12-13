# GD 4세대 오디오와 마이크

## 직접 확인

[플랫폼](platform.md)의 HKMC_GalReceiver.odex 및 libautoreceiver_jni.so를 대상으로 했다. 아래 ODEX 주소는 내장 DEX code_item 오프셋이고 네이티브 주소는 Thumb 비트를 제거한 ELF VA다. 재현 도구는 tools/inspect_standard_gen4_odex.py와 tools/inspect_standard_gen4_usb.py LIB --verbose다. 후자는 ELF 해시와 ARM PLT 크기를 고정해 동적 심볼과 분기 목적지를 대조한다.

- AudioFocusManager.processRequestGain 0xc435c에서 AV 전원, activity focus, GPM 상태를 검사한다. +f2와 +15e에서 requestAudioFocusAsGpmMode를 참조한다. 거절 시 LOSS(+fe, +178), USE_NAVI_STREAM 분기에서 GAIN(+112, +146) 또는 GAIN_MEDIA_ONLY(+132, +152)가 나타난다. 마지막 두 경로(+1a4, +1b0)는 MEDIA_ONLY다.
- MediaAudioManager.onStart/onStop(0xc1650/0xc1684)와 GuidanceAudioManager(0xc0bb8/0xc0c08)가 별도다. 후자는 USE_NAVI_STREAM을 검사하며 종료 시 AUDIO_FOCUS_GAIN_TRANSIENT 비교도 있다. 최적화된 가상 호출 번호만으로 볼륨 증감 폭이나 혼합 위치를 단정할 수 없다.
- AudioSource.microphoneRequestCallback 0xaa324는 통화 중 열기를 거절한다. MicrophoneRecorder.microphoneRequestCallback 0xc928c와 ackCallback 0xc922c가 있다. ELF AudioSource::routeMessage 0xa1ed8은 0x8004 ACK와 0x8005 MicrophoneRequest를 구별해 protobuf 파싱 성공 후 각각 0xa1f7a, 0xa1f38에서 전달한다. 이 함수에 SETUP 분기는 없다. 0xa1dec에서 open, EC, ANC, maxUnacked 값을 전달하고 콜백 반환값이 음수면 오류, 그 외에는 성공과 세션 값으로 microphoneResponse를 호출한다. 0xa1db8에서 직렬화하고 0xa1dce에서 송신 큐에 넣는다.
- 별도의 네이티브 MicrophoneAudioRecord 경로는 getMinFrameCount → AudioRecord 생성 → initCheck → latency → start(0x9ac32) 및 실패 시 stopInternal(0x9ac56)을 갖는다. callback의 canSend(0x9a9e0) 뒤에 AudioSource::send(0x9a9f2)가 있다. stopInternal은 0x9aa4c에서 AudioRecord::stop을 부른다. 자바·네이티브 구현이 한 번의 실제 세션에서 모두 선택된다는 근거는 없다.

## 추론과 적용

2세대의 WaveOut USB 음악 48 kHz 16비트 스테레오에는 초당 192,000바이트가 필요하다. RC3 실폰에서 채널 4 대형 보호 패킷만 있던 연속 보고 구간 287,331 ms에 387개, 3,185,397바이트였다. 초당 약 11,086바이트이며 암호화 오버헤드를 포함해도 필요량의 5.8%에 그친다. 빈 창은 원본 관측기가 생략하므로 속도의 상한으로 해석한다. 이 구간에 영상 채널 자체가 없었다. 색 변환 단축만으로 음악과 동시 화면 정지를 해결하기 어렵다. 폰 재생 상태와 게스트의 실제 청취 가능 품질은 구분한다. 호스트 진단 WAV는 44.1 kHz이며 AAP의 원시 PCM으로 간주하지 않는다.

RC3는 순정 화면 선점 시 WaveOut을 반납하고 비요청 LOSS를 전송한다. 뒤따른 폰 일시 정지는 이 동작과 부합한다. 선점 원인이 후진인지 전화인지 판별하지 않고 자동 재생하거나 포커스를 강탈하지 않는다. GAIN_MEDIA_ONLY를 무조건 GAIN으로 바꿀 근거가 없다. 별도 안내 스트림과 양쪽의 볼륨 복원을 검증하기 전까지 음악 혼합은 미확인이다.

4세대의 직접 요청 처리는 2세대에서 OPEN 직후 명시적 MIC_REQUEST가 올 수 있다는 실험 가설을 강화한다. 상위 계층의 SETUP 조건, 실제 통화와 입력 장치 소유권은 미확인이다. RC4는 기존 SETUP 및 첫 화면·전경·단일 미확인 PCM 제한을 유지한다. WHDR_DONE과 WHDR_INQUEUE가 동시에 있는 버퍼의 복사 및 재등록을 막고, 0바이트 폴링 중 선점돼도 마이크를 닫는다. 추가 PCM 버퍼 없이 플래그와 화면을 재검사한다. 이는 모의 드라이버에서 재현한 결함이며 실폰 0바이트의 유일한 원인으로 볼 수 없다.

## 남은 측정

tools/summarize_aap_windows.py로 기존 USB 통계 로그의 보호 패킷을 읽는다. 빈 구간과 중간 재접속 구분이 필요하면 연결별로 로그를 나눠 사용한다. 마이크 채널의 수신 수는 송신한 음성량이 아니다. WaveIn 장치, 실음성, 안내 혼합, 동일 케이블에서의 AOA 재시작, PC와 실제 하드웨어 간 시간 차이를 별도 검증한다.
