# 국내 GD 표준형 4세대 AA 서비스·재연결·소리 제어 명세

ST.GD.KOR.E553.251022. 이 문서에서 **확인**은 추출 사본의 DEX 명령, 호출 인수, 분기 및 테이블을 대조했다는 뜻이다. **복원**은 Dalvik 최적화 슬롯과 클래스 상속을 결합한 해석이다. **미확인**은 실차 실행 결과, 기기별 기본값, 해당 분기의 실제 빈도다. 펌웨어를 실행하거나 USB·MICOM에 명령을 보내지 않았다.

재검증 대상은 `update/system/update.zip → system.img → app/HKMC_GalReceiver.odex`(SHA-256 `29daa24e5dd526d8be5f7df17659631ed5e9b4392d227a11d09cf6f120fa2f60`)다. `G`는 GalReceiverService, `C`는 G$ConnectionHandler.handleMessage, `F`는 AudioFocusManager다. 주소는 내장 DEX의 16진 code_item 오프셋, +값은 첫 명령부터의 16진 바이트 거리다. 메시지 번호·시간·슬롯은 십진이다. 원본 식별은 [플랫폼](platform.md), ELF Thumb 주소는 [세션](session.md)·[마이크](microphone-deep.md)를 따른다.

## 기동 및 연결 상태

```mermaid
stateDiagram-v2
    [*] --> Service: BOOT_COMPLETED 후 지연
    Service --> Idle: G.onCreate / 0
    Idle --> Host: host 이벤트, 허용 / 2
    Idle --> Accessory: accessory 이벤트, 허용 / 3
    Idle --> Transport: 부팅부터 장치 있음
    Host --> Transport: init(reason)
    Accessory --> Transport: init(reason)
    Transport --> Connected: callback, 기존 상태 4 미만 / 4
    Connected --> Preparing: initGalReceiver / 5
    Preparing --> Prepared: 영상 준비, 비상 아님 / 6
    Preparing --> Closing: 연결 종료
    Prepared --> Closing: 제거 또는 ByeBye
    Closing --> Released: 1 설정, 입력과 출력 및 USB 정리
    Released --> Host: 양수 원인, 장치 유지, 정책 허용
    Released --> Waiting: 일반 종료 또는 조건 불충족
    Waiting --> Transport: 새로운 허용 이벤트
```

그림은 주요 경로를 압축한 것이다. Host의 AOA 재열거로 Accessory 이벤트가 별도로 도착할 수 있다. Released·Waiting은 분석상 단계다. 이 지점에 독립적인 수치 상태를 할당한 명령은 확인하지 못했다.

- **확인·복원** StartReceiver.onReceive `c19cc+3c…80`은 action 확인 후 메인 Looper에 Handler를 만든다. +7c의 const-wide/16 0x0bb8과 +80 슬롯 27은 3000 ms 뒤 Runnable을 예약하는 형태다. `framework/core.odex` Object 가상 메서드 11개에 `framework/framework.odex` Handler 가상 메서드 인덱스 16을 더하면 postDelayed `15fbc8`과 일치한다. StartReceiver$1.run `c1978+24`가 서비스를 시작한다. 예약값은 실행 상한이 아니다.
- **확인** G.onCreate `be810+0/+206`은 0을 전달한다. +2c6…306에서 UVO가 꺼져 있고 AA가 허용되며 USB 상태 문자열이 '1'을 포함하고 비상 상태가 아닐 때 USBTransport.init(context,1)을 요청한다. G.isAAEnabled `bb520+10…34`는 Settings.System의 `android_device`가 정수 1일 때만 참이고 누락 예외에는 초기 false를 유지한다. G.getUSBState `bad74+6…aa`는 기본 문자열 '0'에서 시작해 `/proc/usbstatus`를 MS949로 읽는다. 이 경로는 별도 부팅 자동실행 토글이나 화면 점유를 보장하지 않는다.
- **확인** G.setGpmStatus `bf57c+0…4c`는 모니터 안에서 mGpmStatus를 기록하고 notifyGpmStatus `bb7bc+32`로 IGpmListener.onConnectStatus를 호출한다. USB 검출, 콜백 통지, 영상 표시, 실제 LCD 갱신은 별개다.

### C의 정상 분기와 중복 처리

`b5954+10…24`에서 arg1을 reason에 저장하고 +34에서 세마포어를 획득한다. +3e의 packed-switch 실제 분기 표는 아래와 같다. +7e와 +1f8의 별도 표를 정상 경로에 이어 붙이지 않는다. 예외 처리 블록에 유사 코드가 있다.

|what|진입|관측 및 결과|
|---:|---|---|
|0|+17f6|transport 부재 시 생성. +18f6…191e UVO·isAAEnabled·비상 검사 후 +1928에서 상태 2와 +1946 init(reason).|
|1|+195c|+196a에서 상태가 3 미만이면 +1cb2로 분기한다. 이상이면 이미 연결됨으로 처리한다. +1d6e…1d8e 정책 검사 후 +1d98에서 3, +1db6 init(reason).|
|2|+198c|상태 4 미만일 때만 +1dcc 경로다. +1ddc에서 4, +1e1a initGalReceiver, +1e24 startGalReceiver, +1e2e access$5100 → galReceiverConnected 순이다. initGalReceiver `bdc88+20e`에서 5로 바뀐다.|
|3|+19d2|+1b6e에서 1이면 중복 종료로 처리한다. 그 외 +1e66에서 1로 변경하고 조건별로 정리한다.|
|4|+1b9a|UVO 검사 후 +22d4에서 arg1=1인 재시도만 카운트 감소, access$6200 → resetUSB. UVO 활성 시 access$6000 → releaseUSBResetResource.|
|5|+1bce|대기 팝업이 표시되면 dismiss 후 +1c0c에서 reset 자원을 해제한다.|
|6 / 7|+1c22 / +1c4e|상태가 각각 5일 때 FRX 대화상자, 5 이상일 때 첫 연결 대화상자를 요청한다. 7은 mIsCheckedInitPopUp도 설정한다.|
|8|+1c84|상태가 1이 아니면 +2332 경로에서 종료 요청 전송을 시도한다.|

G$7.onPreparedVideo `b46d0+c…2e`의 비상 분기는 requestByeByeMsg를 호출한다. +d4 경로에서는 상태 6, 클러스터 갱신, GPM_ACTIVATED 브로드캐스트(+106), ModeManager가 있을 때 미디어 키 활성화(+12c, 289)가 이어진다. +2ae…352의 별도 분기에서 screenOn·후방·사용자 동의·홈 전경·전원·초기 안내 활동을 구분한다. +2f6/+34c는 OSD 요청이고, +146 및 +378 이후에는 후방 중 주행 상태 마스크 처리도 있다. 상태 6만으로 전경 획득을 판정할 수 없다.

## 동일 케이블과 정리 순서

1. **확인** G.requestByeByeMsg `bf444`는 기존 메시지 8을 제거하고 지연 요청을 하나 예약한다. C+234c는 sendByeByeRequest(1)이다. 상대 요청은 G$8.onByeByeRequest `b4cfc+3e`에서 우선 응답하고 상태 6과 mIsDisconnectingOsd를 검사해 OSD 15 또는 16을 한 번만 요청할 수 있다. +84와 응답 콜백 `b4dc4+14`는 모두 onDisconnected(0)을 부른다. 물리 제거도 `b850c+1f2`에서 원인 0이다.
2. **확인** G.onDisconnected `bed30+0…6c`은 mDisconnectLock에서 상태 1 또는 메시지 3 중복을 거른다. +42/+56은 what=3과 인자를 그대로 arg1에 넣는다. 먼저 큐에 실린 원인이 후속 중복 원인과 합쳐진다고 볼 수 없다. G$7.onUnrecoverableError `b4b1c`는 상태 5일 때 OSD 16을 요청하는 경로만 보여 준다. 이 메서드가 양수 원인을 생성한다고 단정하지 않는다.
3. **확인** C+2022 포커스 반납, +2060 녹음 중지, +2082/+2094 GalReceiver.stop/destroy, +20ca USBTransport.shutdown 경로가 있다. GalReceiver.doStop `ac1ac+16`의 AtomicBoolean.getAndSet(true)는 중복 종료를 막는다. 첫 진입은 센서 생성기 중지 → nativePrepareShutdown(+50) → 입력·센서·디스패처·영상 종료(+62/+74/+86/+98) → 오디오 싱크 배열 unregister(+b2) → 오디오 소스·Bluetooth 종료(+ca/+dc) → nativeShutdown(+e2) 순이다. 유효 객체 조건이 붙는다. 네이티브 USB 읽기·송신·정리 스레드와 join 상한은 [기존 분석](queues-deep.md)을 따른다.
4. **핵심 분기** C+20e4가 읽은 reason에 +20e8의 `3d01bd00`(if-lez v1,+2262)을 적용한다. 0 이하에서는 재초기화를 건너뛴다. 양수에서는 transport 재생성 가능, UVO OFF·AA 허용·USB 상태 '1' 포함·비상 OFF(+21f2…2236)일 때 상태 2 및 init(context,1) 요청(+2240/+225c)이 있다. USBTransport.onDisconnectedCallback `40320+1a`이 원인을 전달하지만 실제 각 장치의 원인 분포는 미확인이다. **정상 ByeBye로 나간 직후 자동으로 다시 연다는 근거가 없다.**
5. **별도 리셋** G.resetUSB `bbefc+c…34`는 Freescale EHCI 전용 sysfs에 쓰고 스트림을 닫는다. 이는 [JNI usbReset의 빈 구현](usb-rear-deep.md)과 다른 호출이다. `bc680+48`은 남은 수가 0이면 mUSBAddEventSkip 설정, 자원 해제, 500 ms 뒤 G$31.run `b3980+6`으로 플래그 해제 예약, 실패 팝업 요청을 수행한다. 0이 아닌 경우 메시지 4의 기존 예약을 제거한 뒤 arg1=1로 재예약한다. 범용 USB 전원 제어나 WinCE 이식 근거는 없다.

## 미디어가 시작되지 않을 때의 복구와 마이크

**새로 복원한 조건**은 음악 재생 요청과 오디오 포커스를 구별한다. 이전 [재생 경로](playback-deep.md)의 안내 종료 타이머와 별개다.

- Protos$AudioFocusStateType `45b50`의 생성자 `45c4c+6/+a`가 두 값을 각각 객체 +0x10/+0x14에 기록한다. getNumber `45d34`는 +0x14를 읽는다. 전송값은 1 GAIN, 2 GAIN_TRANSIENT, 3 LOSS, 4 LOSS_TRANSIENT_CAN_DUCK, 5 LOSS_TRANSIENT, 6 GAIN_MEDIA_ONLY, 7 GAIN_TRANSIENT_GUIDANCE_ONLY다. 순번과 혼동하지 않는다.
- F.setPhoneFocusState `c530c+6…58`은 GSA 종료 중이면 두 번째 인자에 따라 보류 상태를 기록하거나 무시한다. 일반 경로에서 mMediaUpdateCheckStatus가 0이고 요청 상태가 6이면(+12a…13a) 기존 메시지 10을 제거하고 즉시 10을 보낸다. +18c의 setAudioFocus 전송 뒤 +19a에서 이전과 같을 때 리스너 호출만 건너뛴다.
- F$MediaStatusHandler.handleMessage `c4184+6`은 10→+e, 11→+1a, 12→+34다. 10은 슬롯 49의 updateMediaStatus `c5664`로 연결된다. mMediaStart가 참이면 +b8에서 카운트를 0으로 하고 10·11·12 대기를 해제한다. 거짓이면 +56에서 **100 ms** 뒤 메시지 10을 예약한다. +64에서 기존 카운트가 10 미만이면 증가한다. 10 이상이면 방금 예약한 것까지 제거하고 11을 즉시, 12를 **500 ms** 뒤 예약한다. +aa의 공통 증가도 실행된다. 0부터 시작해 방해가 없으면 최초 검사 포함 11번째, 약 1초 뒤다.
- 메시지 11은 access$502 `c430c`로 검사 상태 1을 기록하고 슬롯 45에 (5,true)를 전달한다. +1dc…1fa는 이 조합에서 메시지 12를 보존한다. 12는 (6,true)를 전달한 뒤 검사 상태를 0으로 되돌린다. 상태가 아직 1일 때 6을 요청하므로 새 10을 재귀적으로 예약하지 않는다. 다른 전환은 +20a에서 취소할 수 있다. **판정 대상은 미디어 START의 존재다. PCM 에너지나 들리는 소리, 음악 진행 시간은 검사하지 않는다.**
- MediaAudioManager.onStart `c1650+1c`는 슬롯 40에 true를, onStop `c1684+1c`와 onShutdown `c161c+1c`는 false를 준다. GpmAudioManager.registerAudioFocusManager `bffb8+2`와 세 메서드의 필드 +8이 일치한다. F.setMediaPlayStatus `c51e8`가 쓰고 getMediaPlayStatus `c4b98+34`가 읽는 필드는 mMediaStart다.
- F$1.onAudioFocusChange `c3a08+e`에서 로컬 변화값 1→+52, −3→+10e, −2/−1→+15c다. 로컬 GAIN일 때 이전 폰 상태가 LOSS(3)인 경우에만 +c0의 startMusicPlay를 거친다. G.startMusicPlay `bfb40+18/+24`는 키 126에 (0,0)과 (1,0)을 순서대로 전달한다. `aceb8+e → ae0b0+0/+6a`에서 키 변환과 조건부 네이티브 전송이 있다. 다른 호출자인 G.onStartMusicCommand `bb9ac+108…144`는 포커스 획득 실패 시 LOSS와 이전 모드 복귀를 요청한다. 획득 성공 시 shortcutReason 9는 +168부터 별도 상태 전송 경로를, 그 외는 +1c8의 재생 요청을 사용한다. 후진 해제마다 PLAY를 보내는 규칙은 아니다.

### 통화와 음성 세션

BluetoothEndpoint$2.onCallStateChanged `aac14+4`는 전화 상태 1·2를 +c에 연결한다. +20의 lossAudioFocusForCall `be6ec`은 폰 상태가 이미 LOSS 또는 LOSS_TRANSIENT가 아닐 때만 (5,false)를 요청한다. 상태 0의 +28 경로는 Bluetooth 분리 보류 여부를 별도로 본다. 통화 PCM 전송 자체는 입증하지 않는다.

G$14.onVoiceSessionNotification `b1c8c+3a…70`은 VOICE_SESSION_START 중 GPM 상태 1이면 조기 반환하고 나머지는 GSA 상태 2를 기록한다. MICOM 전원 상태 6·255인 경우 +98의 중단 분기를 탄다. 진행 경로에서 +be의 blower 제어와 +ea의 GPM 녹음 모드 요청, +1a6…1e6의 현재 모드·AV OFF·활동 포커스에 따른 일시 포커스 요청을 관찰했다. 이 명령을 GD13MY에 복사하지 않는다.

G.startGalReceiver `bf7b8+72…9c`는 미디어·안내·시스템 리스너 배열을 구성하고 +100/+11a에서 미디어·안내를 F에 등록한다. +220/+236/+24c의 타입 지정과 +266…292의 녹음 포맷 설정은 별개다. [마이크 상세](microphone-deep.md)의 JNI AudioSource `a1f10 → a1dec → a01c4`는 서비스 OPEN 이후 명시적 요청을 처리한다. `aa324+30…54`에서 통화 중 열기는 거절한다. 성공 상태만으로 캡처를 판정하지 않는다. Java MicrophoneRecorder 작업자와 네이티브 AudioRecord 경로를 같은 PCM 이중 송신으로 계산하지 않는다.

## 재검증 방법과 2세대 적용 판단

`tools/inspect_standard_gen4_odex.py`의 Index.trace로 위 클래스명·메서드를 조회한다. packed-switch는 opcode 0x2b 위치에 signed 32비트 상대값의 두 배를 더해 payload를 찾고, 0x0100 식별자, 크기, 첫 키, 각 32비트 분기 거리를 읽는다. 각 목적지도 opcode 기준이다. vtable 복원은 동일 이미지의 `framework/core.odex` Object class_def `839cc`와 GalReceiver의 F class_def `3c278`에서 class_data의 virtual_methods만 인덱스 차분으로 복원했다. Object 11개, F 직접 메서드 11개 제외 후 가상 39개, 부모 재정의 이름 없음. F의 0부터 센 인덱스 29·34·38에 11을 더하면 40·45·49다. 이 결과는 타입·필드·상수와 일치하는 정적 추론으로, 실행 추적은 남아 있다.

[RC5](../../testing/GD13MY_RC5_GATE.md) 및 [G80 검증 범위](../genesis-premium-gen2/10_EXISTING_RESEARCH_CROSS_VALIDATION.md)를 적용한다. G80은 i386 HU와 MOST IBOX 관계까지 확인됐고 수신기 내부 바이너리가 확보되지 않아 아래 세부 분기와의 일치 여부는 모두 미확인이다.

|구분|RC5와 차이 및 적용 판단|비용과 위험|
|---|---|---|
|1 유지|수동 실행 기본, TLS 검증, 비상 및 후방 우선. 4세대의 android_device는 연결 허가만 증명한다.|기존 자원. 부팅 자동 전환의 화면 선점 위험을 피한다.|
|2 로직 적용 대상|원인별 종료, 중복 종료 억제, 같은 세션의 미디어 START 확인을 명시적으로 구분한다. 자동 PLAY는 별도다.|세션별 원인·세대·시각·상태는 수십 바이트로 가능하다는 설계 추정이다. 사용자가 종료한 세션의 재기동을 막는다.|
|3 경량 재구현 대상|RC5 ce_aa_projection.c audio_focus는 1→6 또는 일시 요청→2, 상실→3이다. 상태 6부터 START까지 시간을 기존 poll에서 기록하고 STOP·후방·통화·종료·새 세션은 취소한다.|정수 비교와 이벤트 계수, 추가 스레드와 PCM 보관 불필요. 실제 재생 실패 원인 구분에 유용하다.|
|4 격리 시험|상태 5→6 재통지, 비동기 믹서, 별도 SETUP 없는 MIC_REQUEST, 양수 오류 뒤 재열거. 실제 세션의 START·STOP 순서, 녹음 소유권·허가·ACK·일시정지 의도 선확인이 필요하다.|초기 START 이후 정지는 이 타이머로 설명할 수 없다. 48 kHz 16비트 스테레오 20 ms는 3840바이트, 16 kHz 모노 둘을 더하면 입력 5120바이트다. 드라이버 큐와 출력은 별도다.|
|5 제외|Freescale 허브 리셋, Android 전원·공조·통화 서비스와 Binder, 실폰에 무조건 PLAY 또는 강제 포커스 전송.|WinCE에 동일 장치 API를 가정할 수 없다. 다른 장치와 기존 순정 오디오에 영향을 줄 수 있다.|

이 문서의 적용 대상은 설계 판단이다. 실제 반영과 빌드 여부는 별도 시험 결과를 따른다.
