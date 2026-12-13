# GD 4세대 USB 세션과 후방 화면

2026-12-13 · [원본 식별 및 재현](platform.md) · [프로세스와 서비스 선언](components.tsv). `G`는 GalReceiverService다. 아래 ODEX 숫자는 내장 DEX 시작 기준 code_item 바이트 오프셋, `+`는 첫 명령 기준 바이트 오프셋이다. JNI는 Thumb 비트를 지운 ELF 가상주소다. 모두 16진수다. 같은 핸들러에 여러 분기와 중복된 예외 정리 블록이 있으므로 주소 순서를 단일 실행 기록으로 해석하지 않는다.

## 순정에서 직접 확인한 사실

### 부팅과 연결

- `HKMC_GalReceiver.odex` SHA-256 `29daa24e5dd526d8be5f7df17659631ed5e9b4392d227a11d09cf6f120fa2f60`. `BOOT_COMPLETED` 수신기 StartReceiver.onReceive `c19cc+42`에서 메인 Looper의 Handler와 StartReceiver$1을 만든다. $1.run `c1978+16/+24`는 G를 지정하고 startService를 호출한다. MainActivity는 별도 MAIN 액티비티다.
- G.onCreate `be810`에서 연결 메시지와 uevent용 세마포어 두 개(+30/+3e), VideoFocusHandler(+62), RearViewStatusListener(+9a), 활동 상태 리스너 등록(+15e), uevent 감시(+1e4), USBTransport 생성(+1fc)을 확인했다. AA 허용 여부(+2d2)와 USB 상태(+2de) 검사 및 조건부 USBTransport.init(+306)이 있다. `onStartCommand bee08+24/+34`의 MEDIA_GPM_SHORTCUT은 `receiveShortcutFromModeManager bbc7c`로 들어간다. 활성 검사와 이전 모드 복원(+86/+96), 음악 명령(+da) 분기가 있다. 서비스 기동만으로 AA 화면 자동 전환을 입증할 수 없다.
- `startUeventObserve bd020`는 usb_device 관찰을 시작/중지한다. `G$GPMUEventObserver.getEventType b7fac`는 host/accessory/skip 분류와 PRODUCT 누락 시 UsbManager.getDeviceList(+1c6), VID/PID 검사(+20a/+21a)를 포함한다. `checkGoogleAccessoryDevice b7e78`는 '/' 분리·소문자 변환 후 18d1, 2d00, 2d01을 비교한다. 이 한 함수의 ID를 2세대 지원 목록에 덮어쓸 근거는 없다.
- `onUEvent b850c`에는 세마포어 획득(+4a), getEventType(+50), 메시지 전송(+124/+144), onDisconnected(+152)가 있다. `G.onConnected be780`은 중복 메시지(+c)와 AA 허용 여부(+18)를 검사해 큐에 전달한다. `G.onDisconnected bed30`도 이미 해제 중인 상태와 대기 메시지를 검사한다.
- `G$ConnectionHandler.handleMessage b5954`는 세마포어 획득(+34) 후 USB_TRANSPORT_INIT, USB_AOAP_INIT, CONNECTED, DISCONNECTED, USB_RESET 분기를 둔다. UVO, 긴급 상태, AA 허용 여부에 대한 검사, 이미 연결된 상태를 건너뛰는 분기, USBTransport.init(+1d6/+350/+7f6), initGalReceiver(+860), startGalReceiver(+86a)가 있다.
- `USBTransport.init 40294+2`와 `shutdown 40354+e`는 최적화된 가상 호출 슬롯 12/13이다. 명칭이 맞는 JNI 심볼은 있지만 슬롯과의 일대일 대응은 추론이다. `onConnectedCallback 402ec+1a` 및 `onDisconnectedCallback 40320+1a`는 각각 Callback 인터페이스를 호출한다.

### AOA, 버퍼 및 서비스 검색

`libautoreceiver_jni.so` SHA-256 `4fe9e99f9f343776ce6f8bc7335d40f6da1ae4c8827a2a14c5b28d5eb2d8ff3e`. ELF 동적 심볼·PLT 재배치와 Capstone 명령을 대조했다. `tools/inspect_standard_gen4_usb.py --verbose`로 인자·조건 분기까지 재현한다.

|위치|관측|
|---|---|
|USBTransport_nativeInit `9e744`|기존 상태에 따라 safe_shutdown(9e7be), pthread_join(9e7d0)을 거쳐 LibUSBTransportMedium 생성자(9e816)를 호출할 수 있다.|
|LibUSBTransportMedium::initAoap `9bdcc`, init `9be08`|각각 search(9bcfc)로 들어가는 분기가 있다. init은 open, get_config_descriptor, claim_interface, set_interface_alt_setting을 참조한다. search는 장치 목록, 버스·주소, handleDevice(9bd7a)를 사용한다.|
|handleDevice `9ba4c`|libusb_control_transfer의 요청 0x33(9bb30, 길이 2), 0x34(9ba42, 인덱스 0~5, strlen+1), 0x35(9bb98, 길이 0)를 확인했다. 각 호출에 0x7d0 = 2000을 타임아웃 인자로 넣는다. 이 값은 AAP/TLS 전체 기한이 아니다.|
|생성자 `9b8f8` 및 read `9b734`|할당 크기(9b924 → 9b930)와 bulk_transfer 길이(9b764 → 9b820)가 모두 131,080바이트다. +0x38은 버퍼, +0x3c/+0x40은 읽기 위치·유효 끝이다. 남은 바이트를 먼저 소비한 뒤 부족할 때만 추가 전송한다. memcpy(9b7f0/9b804)가 있으므로 무복사 처리가 아니다.|
|read `9b76e–9b81a`|성공, -7, 그 외 오류를 구분한다. -7은 실제 전송량을 +0x40에 남기고 상태 1, 기타 오류는 상태 2, 요청 길이 충족은 상태 0을 반환한다. +0x45가 켜진 -7 경로에서 +0x45를 지우고 +0x44를 설정한다. 실제 상위 호출의 재시도 회수는 이 함수만으로 알 수 없다.|
|Controller::handleServiceDiscoveryRequest `a393c`|+0x11 상태가 거짓이면 전송을 건너뛴다. 참인 분기에서 간접 콜백(가상 호출 a395c) 및 sendServiceDiscoveryResponse(a3960), MessageRouter::populateServiceDiscoveryResponse(a3900), marshallProto(a3914)가 연결된다. AudioSource, AudioSink, VideoSink, InputSource, SensorSource 등에 addDiscoveryInfo 심볼이 있다. 매 연결의 실제 채널 제안 목록은 미측정이다.|

`G.startGalReceiver bf7b8`의 호출 지점에는 인증 초기화(+50), MicrophoneRecorder.setGalReceiver(+6a), AudioFocusManager.init·리스너 등록(+e6/+100/+11a), 미디어·안내 포커스 등록(+134/+14e), GalReceiver.init(+1c8), 터치 등록(+20a), 오디오 타입과 입력 설정(+220/+236/+24c/+292), 후방 상태 검사(+298), 주행 상태 전송(+2da), GalReceiver.start(+2ea)가 있다. `GalReceiver.start ad194+82`에서 nativeStart를 확인했다. `G.galReceiverConnected baba8`은 RemoteCallbackList로 IGalReceiverServiceCallback을 알린다. 프로세스가 같아도 인터페이스를 분리했다.

### 분리, 재진입 및 종료

- `G.sendUSBPhysicalRemoveMessage bc614`는 메시지 5에 대해 hasMessages, removeMessages, sendEmptyMessageDelayed를 사용한다. `cancelUSBPhysicalRemoveMessage baab8`는 이를 취소한다. `sendUSBResetMessageAtFirstTime bc74c`는 별도 메시지 4와 arg1=0을, `sendUSBResetMessage bc680`는 남은 retryCnt에 따라 arg1=1로 지연 재전송하거나 자원 해제 및 실패 팝업을 사용한다. 실제 재열거 중 remove와 영구 물리 분리를 구분할 수 있는 구조다.
- `ConnectionHandler b5954`의 해제 처리에는 대기 메시지 제거(+45a/+470/+49a), 타이머 취소(+4d0), 미디어 키(+4f6) 및 녹음 모드(+524) 처리, 홈(+9f2) 또는 이전 모드(+a5c) 복귀 분기, MicrophoneRecorder.stop(+aac), GalReceiver.stop/destroy(+ace/+ae0), USBTransport.shutdown(+b16)이 있다. `GalReceiver.doStop ac1ac`는 nativePrepareShutdown(+50)과 nativeShutdown(+e2)을 구분한다. `USBTransport_nativeShutdown 9d8a8`에서 safe_shutdown과 조건부 pthread_join이 보인다. join 상한은 입증하지 못했다.
- **USB 리셋을 한 가지 동작으로 해석하면 안 된다.** LibUSBTransportMedium::usbReset `9b620`은 bx lr 한 명령이다. resetFirstPlug는 플래그 두 개만 갱신한다. stop `9b834`은 release_interface, close, unref_device, exit를 호출한다. 같은 ELF 내부의 다른 클래스 UsbAccessory::locateGoogleDevice(9b178) 및 ::stop(9b240)은 libusb_reset_device를 직접 호출한다. 별도로 G.resetUSB `bbefc`에는 FileOutputStream 쓰기가 있다. Android 기기 전용 제어 경로를 CE에서 사용하거나 세션마다 포트를 재설정할 근거가 없다.

### 후방 영상과 표시권

- `HKMC_RearCamera.odex` SHA-256 `ca813a3ce3e313046be2de94cab846d0b67f895d57c263e68405eced39114631`. 별도 앱의 StartReceiver는 PRE_BOOTSTART_PROC, PRE_BOOT_COMPLETED, AV_VARIANT_CODING_CHANGED를 받는다. CameraService.onCreate `191cc+28`에서 StartCamera `18f14`를 부른다. 모드 및 사양에 따라 서비스 시작과 재조회 분기가 나뉜다. RearMode, PgsMode, AvmMode 모두 선언되어 있어 셋 중 특정 실차의 동작을 단정하지 않는다.
- RearMode.onCreate `27cb8`에서 CameraHandler·UiHandler 생성(+ba/+c8), BCMManager.addDriveListener(+17e), 윈도 추가(+196), MicomPowerManager.registerSystemOffResponder(+1b2), PgsManager.registerPgsStatusListener(+214)를 확인했다. RearViewStatusListener.onRearViewStatusChanged `23290+170`의 접근자는 preparePreview `268f8+46`의 requestRearCameraPowerOn으로 이어진다. CameraHandler `2275c`는 중복 열기 검사, 열기·재시도·닫기 분기를 갖는다. openCamera `26230`에서 Camera.open(+5a), 미리보기 크기 설정(+258), setCameraPreviewDisplay(+33a), Camera.startPreview(+362), closeCamera `24e64`에서 stopPreview(+b4), release(+cc)가 보인다.
- AA 쪽 `G$RearViewStatusListener.onRearViewStatusChanged b9324`는 접근자(+8)를 거쳐 `G.setRearCameraStatus bca28`에서 모니터를 사용해 상태를 갱신한다. 상태 1 측에 음성 동작 관련 조건부 sendKeyLongPress(84)와 DRIVING_STATUS_MASK 보고(+58), 반대 측에 전경 및 규제 상태 검사(+64/+98)와 주행 상태 재보고(+c4/+f2)가 있다. 이 리스너에 직접적인 USB 종료나 디코더 정지 호출은 확인되지 않았다.
- MainActivity$1.surfaceChanged `c7e38+5a` 및 surfaceDestroyed `c7f8c+32`는 setSurfaceStatus를 호출한다. G$1.setSurface `b2e48`에서 setSurface(+60) 및 PROJECTED 포커스(+72/+76), 해제 측 NATIVE(+112/+116)가 분리된다. G$7.onVideoFocusRequest `b4b98`에는 요청 무시와 NATIVE 응답 분기도 있다. `sendRequestVideoFocusMessage bc568`는 대기 중인 포커스 메시지를 정리한다. VideoFocusHandler `b9584`에서 현재 포커스를 검사한 뒤 홈 또는 MainActivity로 전환할 수 있다.

## 추론 및 2세대 검증 가설

|정적 근거에서 얻은 해석|GD13MY 적용성·비용·회귀 위험|별도로 검증할 항목|
|---|---|---|
|일시적 remove, 세션 종료, 재열거를 구별할 필요가 있다.|`ce_aa_usb_session.c`의 listen/wait_for_projection과 `ce_aa_usb_client.c`의 AOA 시작 통지가 이미 분리되어 있다. 세션별 세대 번호·만료 시각·취소 상태만 추가하는 방법은 RAM 수십 바이트 수준의 설계 추정이다. 중복 시작·잘못된 종료가 회귀 위험이다.|케이블 유지 종료와 물리 분리를 따로 시험하고, 이전 세션의 늦은 완료를 새 세션이 받지 않는지 확인한다. 폰이 실제로 버전 응답을 재개하는지는 USB 상태만으로 보장할 수 없다.|
|전송 버퍼와 상위 읽기 요구량을 분리하면 호출 수를 줄일 수 있다.|`ce_aa_usb_client.c` read_link도 staged 512바이트와 선택적 4096바이트 배치가 있다. 131,080바이트로 늘리면 약 128KiB와 복사 비용이 추가될 수 있다. CE에서 short packet 미완료 시 제어 응답에 지연이 생긴다. 기존 TLS 경계를 유지한다.|동일 조건의 rx_calls, rx_bytes, rx_ms 및 포커스 응답 지연을 측정한다. 대형 버퍼 자체는 성능 근거가 없다.|
|후방 화면 소유권과 AA 세션 수명을 따로 다루는 설계가 가능하다.|`ce_aa_projection.c`의 i30_projection_surface와 i30_stock_display_safe는 순정 전경을 확인한다. 차단 중 늦게 완료된 디코드의 출력·입력을 폐기하려면 표시 세대와 소유권을 실제 출력 직전에 다시 검사한다. 수 바이트 상태 비용에 비해 후방 안전 회귀 위험이 크다.|DMB 선국 중 미디어 전환, 장시간 디코드, USB 무응답 상태에서도 후진 전환 시간과 실제 LCD 픽셀을 확인한다. 후진 해제 뒤 사용자 선택이 달라졌다면 AA를 무조건 재표시하지 않는다.|
|서비스·표면·콜백 경계는 제어 처리와 디코딩을 분리할 단서다.|비동기 큐에는 별도 압축 버퍼·스레드 스택·동기화 비용이 든다. 이 증거만으로 ACK를 앞당기거나 참조 프레임을 버릴 수 없다.|장시간 지연·종료 중 늦은 ACK, 자원 반환, 마이크와 포커스 응답, 회귀를 별도 측정한다.|

4세대의 실제 후진 중 영상 스트림 유지 여부, MICOM 하위 전송 순서, 기기별 복귀 지연, 동일 케이블 성공률은 정적 분석만으로 확인되지 않는다. 이 자료로 2세대 후방카메라 또는 독립 복구의 P0를 해제하지 않는다.
