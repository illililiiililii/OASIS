# GD 4세대 USB 종료와 후방 화면 복귀 심화 검증

2026-12-14 · `ST.GD.KOR.E553.251022` · [기본 세션 분석](session.md)에서 미해결이던 종료 소유권과 표시 복귀를 추적했다. 이 문서의 실행 대조는 Thumb 명령 조각에 한정된다. 실제 본체·폰·WinCE를 실행하지 않았다.

## 검증 범위

[플랫폼](platform.md)의 system.img, GalReceiver APK/ODEX, RearCamera ODEX, libautoreceiver_jni.so를 SHA-256으로 재대조했다. 추가로 다음 파일을 확인했다. core와 com.windriver는 7-Zip `x -so`로 해당 system.img에서 메모리로만 읽었다.

|system.img 내 경로|SHA-256|
|---|---|
|lib/libusb-1.0.9.AA.so|`d13fd101e40f91a3ee518516dc5a1e5efb1e4cd1668812b967bbe8a16a666ac6`|
|framework/com.windriver.odex|`84b0d7e4b7f0886af8beb11802068a64c2237b500076d925ce8be5d47f684ddc`|
|framework/framework.odex|`80b3cd87b8db1b6f339981b6c0bcbad1f3babd1f7cf999ff1914cd307003ff71`|
|framework/core.odex|`ca2f0c8d2782e66268081091dfa8e01654eee74cd1726801984085624cd697c1`|

주소는 16진수로 JNI와 동봉 libusb 각각의 ELF VA 또는 각 내장 DEX의 code_item 시작점이다. DEX `+`는 첫 명령으로부터의 바이트 거리다. `tools/inspect_standard_gen4_odex.py`의 trace 및 `tools/inspect_standard_gen4_usb.py`의 기준 해시·ELF 해석을 사용하고 추가 범위는 pyelftools와 Capstone으로 확인했다. switch의 상대 점프는 16비트 코드 단위에서 바이트로 환산했다. Dalvik의 빠른 호출은 core의 Object 가상 메서드 11개와 각 클래스의 class_data 가상 메서드 순번 및 상속 관계를 대조했다. 아래 사용하는 USBTransport 12/13은 nativeInit/nativeShutdown, PgsStatusListener 17/18은 onRearCameraReady/onRearViewStatusChanged, View 148/334는 getVisibility/setVisibility다. 이 대응은 이번 이미지에 한정한다.

## USB 재열거와 동일 케이블 재시작

**직접 관찰.** GalReceiverService$GPMUEventObserver.getEventType `b7fac` 및 onUEvent `b850c+60`의 switch는 아래처럼 이어진다. ConnectionHandler `b5954+3e`의 정상 분기와 예외 정리 분기를 구별했다.

|분류|처리|
|---|---|
|1, 일반 호스트 부착|`+1a8`에서 what=0, arg1=1. 서비스 상태·AA 허용 등 조건 확인 후 USBTransport.init(context, reason).|
|2, 액세서리 부착|`+1ca`에서 what=1, arg1=2. 이미 연결된 상태를 거르는 별도 분기를 거쳐 JNI 인자 2로 연결 가능.|
|3, 제거|`+1ec`에서 onDisconnected(0). `bed30`은 해제 중 및 중복 메시지 3을 검사한다.|
|특수 초기화 이벤트|`G$16.onReceive b20d8`의 REQUEST_AA에는 delay 기본 7000ms, count 기본 1, 최초 메시지 4 지연 1000ms가 있다. 재시도 메시지 arg1=1일 때만 count를 감소시킨다(`+22d4…22ee`). 일반 제거에 일괄 적용하는 시간이 아니다.|

특수 초기화 후 제거 시 `b7fac+3b8`은 메시지 5를 1000ms 뒤 예약하고 분류 3을 반환한다. add 진입 `+48`은 5를 취소한다. 메시지 5 처리 `b5954+1bce`는 팝업·초기화 상태 정리다. **1초 동안 모든 연결 종료를 보류한다는 해석은 틀리다.** 해제 이후 `+20e8`은 reason이 0 이상이면 재초기화 블록을 건너뛴다. 음수일 때만 별도 조건을 거쳐 `+225c`의 init 호출이 가능하다.

Java의 특정 PRODUCT 비교는 18d1:2d00/2d01만 확인한다. JNI handleDevice `9ba86…9baac`는 VID 확인 후 PID−2d00을 0~5로 제한하고 VA `14a1ac`의 `01 01 00 00 01 01`을 조회한다. 따라서 네이티브의 해당 분기는 2d04/2d05도 받는다. GD13MY의 네 가지 데이터 PID를 축소할 이유가 없다.

### 네이티브 소유권과 상태

JNI `9e744`와 `9d8a8`이 공유하는 전역 기준은 `198ee4`다. +4는 종료 스레드, +8은 세션, +0x10은 콜백 객체, +0x14는 전송 매체 객체다. 새 세션은 0x24바이트이며 내부 +0/+4/+8/+0xc는 매체·연결/RX·탐색·TX, +0x10/+0x14/+0x18은 상태·중단 플래그·시도 계수로 해석된다.

- `9e756…9e77a`에서 기존 상태 2·6·8이면 사전 종료 경로다. 7은 인자 1일 때만 여기에 들어간다. 상태 1은 `9e8d4 → 9e804`에서 **기존 세션 +0x18에 1**을 쓴다. 인자 2를 그대로 기록하지 않는다. 상태 3·4·5도 사전 종료로 직행하지 않는다.
- `9e806`에서 매체가 없을 때만 0x48바이트 객체를 만든다. 모드 2는 `9e284`의 연결 스레드 생성으로 들어간다. 다른 모드는 세션이 없을 때 `9e694`의 탐색 스레드를 만든다. 기존 세션이 있으면 `9e862`에서 공통 resetFirstPlug로 건너뛸 수 있다. JNI 반환 0 자체는 새 스레드 또는 폰 응답의 증거가 아니다.
- 탐색 `9e330`에는 조건부 7회, 회당 300000µs sleep이 있고 `9e416`에서 initAoap를 호출한다. 결과 0과 중단 플래그 해제 조건이면 연결 스레드를 만든다. 결과 1에서 상태 7을 쓰더라도 `9e4c4 → 9e55c`에서 6으로 다시 기록한다. 7은 지속 대기 상태로 단정할 수 없다.
- 연결 `9dbe4`는 `9ddd2`의 이전 계수 검사 후 init을 호출한다. 성공 분기는 Cond.notify, 상태 2, onConnected 순이다. `9dc60`에서 시작 신호 또는 중단을 확인한 뒤 상태 3과 TX 스레드를 만들고 RX로 진입할 수 있다. `99398 → a1c48 → a362c`는 GalReceiver.start에서 Controller.sendVersionRequest로 이어진다. 부착·연결·버전 응답은 서로 다른 단계다.

## 시간 제한과 종료 순서

**첫 읽기에 2초 상한이 없다.** `LibUSBTransportMedium`의 vtable `1897c8`에서 앞 8바이트를 제외하면 +0x14/+0x18/+0x1c는 stop/read/write다. RX `9d9d8`은 첫 헤더 4바이트 요청의 다섯 번째 인자를 0으로 준다. 다음 루프 `9db70`과 본문 `9db0e`는 2000을 쓴다. 매체 read `9b75a…9b76a`는 이 값을 libusb_bulk_transfer의 여섯 번째 인자로 전달한다. 헤더 timeout 반환 1 경로에는 `9da44`의 ping이 있지만 본문 timeout 경로는 동일하게 처리하지 않는다.

동봉 libusb `6bc8 → 6aec → 6644 → 604c`는 timeout 0이면 절대 기한 계산을 생략한다. `6a90`은 완료까지 이벤트 처리를 반복하며 `6610`의 60초 값은 이벤트 대기 한 번에 적용된다. 전체 전송 상한으로 사용할 수 없다. 오류·물리 제거에 의한 완료 가능성은 남는다. 양수 기한도 각 bulk 호출 단위다.

- RX `9db6c → a1b88 → a3084`에는 decodeFrame, checkFragment, enqueueIncoming, framesToMessage, routeMessage까지 직접 호출이 있다. queueIncoming이라는 이름만으로 TLS·AAP 전체가 다른 스레드에 있다고 볼 수 없다.
- TX `9dcc4 → 9e098 → 9decc`는 별도 스레드다. `a2cac`는 직전 송신 채널 다음부터 최대 256개를 회전 탐색하고 선택한 뒤 잠금 해제, dequeueOutgoing, encodeFrame을 수행한다. 해당 탐색에서 오디오 절대 우선순위는 확인되지 않았다.
- 해제 정상 분기 `b5954+1fa6/+2010`에 홈 또는 이전 모드 복귀, `+2022/+2034`에 오디오 포커스 반환, `+2060`에 마이크 중단, `+2082/+2094`에 GalReceiver.stop/destroy, `+20ca`에 USBTransport.shutdown이 있다. 각각 조건부다.
- GalReceiver.doStop `ac1ac+50`의 nativePrepareShutdown은 `a2aa8`에서 ChannelManager +0x804를 0으로 만들고 +0x80c 세마포어를 깨운다. 대기자 `a2d50`이 같은 플래그를 재검사한다. 이는 TX 큐 대기를 끝낼 수 있다. 이미 진행 중인 USB 읽기 취소 여부는 별개다.
- `9d8e6`에서 세션이 없으면 기존 종료 스레드만 조건부 join한다. 상태 1이면 `9d928`의 로그 후 반환한다. 나머지는 `9d956`의 safe_shutdown 및 `9d968`의 조건부 join 경로다. safe_shutdown `9d828`은 중복 생성을 막고 `9e0e4` 작업자를 만든다. 작업자는 상태 1인 경우 Cond.wait를 거칠 수 있다. `9d74c`의 정리 루틴은 중단 표시 후 +4 및 +8 스레드 join, 그 뒤 매체 stop을 호출한다. stop `9b834`은 인터페이스 해제·close·unref·exit 후 관련 필드를 지운다. 매체 객체 자체의 수명과 열린 USB 핸들 수명은 다르다.

**해석.** TX 깨우기와 RX 종료를 따로 확인해야 한다. 이 경로에서 join의 유한 상한이나 모든 블로킹 전송의 취소를 입증하지 못했다. 실제 교착을 관측했다는 의미도 아니다. CE에서는 후방 표시·입력 차단을 USB 종료 완료에 종속시키지 않고, 이전 세션의 완료와 새 버전 응답을 구분하는 편이 안전하다.

## 후방 신호와 실제 화면 복귀

### 차량 서비스와 카메라

`com.windriver.odex`의 PgsService$ServiceListenerProxy.onReverseStatus `204258`에는 카메라 형식 및 동일 신호 검사, handleRearViewStatus `203b18+1b0`에는 IPgsStatusListener.onRearViewStatusChanged가 있다. Binder 프록시 `25c27c`와 `25c22c`는 각각 transaction 6과 5에 null reply, flags=1을 사용한다. PgsManager$ListenerDelegate의 로컬 Handler `25c33c`에서는 상태 메시지 8, 카메라 준비 메시지 5다. Binder 번호와 로컬 메시지 번호를 혼동하지 않는다.

**후진 감지와 카메라 준비는 별도다.** PgsServiceHandler `203530`의 이벤트 5는 제어권 인계 플래그(+0xd0)가 켜져 있을 때 callOnRearCameraReady를 호출한다. 미인계 상태면 보류 플래그(+0xc0)를 설정한다. 이벤트 9는 VIDEOSETUP_CONTROL_HANDOVER_DONE으로 인계 플래그를 세우고 보류 상태면 같은 함수를 호출한다. `202fe0+5a`에서 실제 리스너 통지를 확인했다. 신호 탐지기 `2043e4`에는 별도 영상 신호 발견·재시도 분기가 있다.

`HKMC_RearCamera.odex`의 RearMode 분기에 한정한 추적은 다음과 같다.

1. `23290+148…170`에서 커버, UI 메시지 0, preparePreview를 처리한다. UI 핸들러 `2360c`는 0을 창 표시, 1을 숨김으로 연결한다.
2. onRearCameraReady `231e8+38`은 requestReverseStatus를 다시 읽는다. 아직 후진 중일 때만 준비 표시 후 startCameraPreview를 요청한다. `26bec`의 열기 실패 재시도도 후진 여부를 다시 검사하며 계수 30과 500ms 지연 메시지를 사용한다. 실제 복구 시간을 보장하지 않는다.
3. 해제 측 `23290+246`은 준비 표시를 지운다. `+2d6…2fe`에서 대기 중인 열기와 UI 메시지를 제거하고 숨김을 보낸다. hideRearCameraWindow `25550`은 View와 SurfaceView를 GONE으로 바꾸고 setReverseAppStatus(0)을 호출한다.
4. surfaceDestroyed `285b8` → releaseDisplay `26a5c`는 홀더 콜백을 제거하고 카메라가 존재하면 열기·닫기 대기 메시지를 정리해 닫기 1을 요청한다. CameraHandler `2275c+ee` → closeCamera `24e64`에서 stopPreview, release, 참조 해제가 이어진다. 숨김 시각과 디바이스 반환 시각이 같다고 볼 수 없다.

### AA 화면의 별도 커버

서비스 리스너 외에 **MainActivity가 자체 후방 리스너를 등록**한다(`c8ae4+a6`, 해제 `c8c18+22`). `res/layout/activity_main.xml`에서 SurfaceView 0x7f080001과 검정 LinearLayout 0x7f080002는 같은 부모의 별도 자식이다. initializeViews `c8968`가 두 ID를 각각 필드에 연결한다. framework의 android.R$color에서 0x0106000c=black, View에서 VISIBLE=0, GONE=8을 확인했다.

|MainActivity$RearViewStatusListener `c8450`|CoverControlHandler `c8308`|
|---|---|
|ON `+26/+2a`|400ms 후 메시지 0. 검정 레이아웃이 보이지 않으면 VISIBLE로 바꾼다.|
|OFF `+50/+68`|대기 중인 메시지 0을 제거한다.|
|OFF `+72…a6`|doCheckAVM 참이면 1000ms, 거짓이면 700ms 뒤 메시지 1로 검정 레이아웃을 GONE으로 만든다.|

이 값은 **AA 커버 시간**이다. 후방 카메라 표시를 400ms 늦추라는 기준으로 쓰면 안 된다. 이 메서드의 ON 분기에서 이미 대기 중인 OFF 메시지 1을 취소하는 호출은 확인되지 않았다. 빠른 반복 전환에서 늦은 해제가 새 표시를 덮는지는 별도 시험이 필요하다.

### 표면이 실제로 소멸하는 경우

- `surfaceDestroyed c7f8c`는 상태 2를 전달한다. GalReceiverManager `b0e3c`는 대기 중인 표면 메시지가 있고 상태가 2이면 이전 메시지를 제거한다. ThreadHandler `b03b0`는 서비스 존재 시 재시도 수를 초기화하고 IGalReceiverService.setSurface를 호출한다. 서비스가 없으면 `b0f00`에서 계수를 증가시켜 기본 한도 10 미만일 때만 100ms 지연 재예약한다. 이 정책은 서비스 연결 대기용이다.
- `G$1.setSurface b2e48`의 상태 2는 GPM 상태가 1보다 클 때 NATIVE를 전달한다. `mNeedToStartActivity`가 설정된 경우 지우고 startMusicView를 호출한다. 이 플래그는 `bceec`의 활동 일시중지 중 음악 화면 요청에서 설정된다. 무조건 AA로 복귀하는 코드로 볼 수 없다.
- `surfaceChanged c7e38`와 서비스의 상태 1 분기는 GPM 상태를 검사한다. 유효한 경우 GalReceiver.setSurface 이후 PROJECTED를 전달한다. 화면이 유지됐다면 커버 해제만으로도 노출될 수 있다. 실제 후진마다 surfaceDestroyed가 발생한다는 증거는 없다.
- `c8570`의 화면 오류 검사 계수 기본값은 15(`c852c`)이며 `c8824`에는 1000ms 재예약이 있다. 판정값은 `cc048`의 mVideoPlaybackStartCallback으로 VideoSink playbackStart/Stop이 바꾼다. 픽셀 갱신이나 정상 프레임을 직접 검증하지 않는다.

## 독립 명령 대조 및 남은 질문

Unicorn 2.1.4 ARM Thumb 모드로 아래 명령 조각을 별도 메모리에서 최대 80명령씩 실행했다. 모든 외부 호출 직전에 정지했다. 원본 파일 변경, USB 접근, 기기 코드 전체 실행은 없었다.

- `9e744`부터 세션 없음 및 상태 0~8 × 인자 1·2의 20조합. `9e77a` 또는 `9e806` 도달점과 +0x18을 대조했다. 상태 1에서 두 인자 모두 기존 값 77이 1로 바뀌었다.
- `9ba86`부터 VID 18d1, 여섯 PID를 대입했다. 2d00/01/04/05는 `9baae`, 2d02/03은 `9babc`로 분기했다.
- `9d9d8` 및 `9db70`에서 시작해 `9da22` 직전의 길이·기한이 각각 (4,0), (4,2000)이었다. 중단 플래그가 이미 1이면 `9db80`으로 빠졌다. `9b734`의 빈 버퍼 조건도 따로 실행해 `9b76a` 직전 길이 131080, 기한 0 또는 2000 전달을 확인했다.

실기 미확인 항목은 무응답 첫 읽기 중 종료를 실제로 깨우는 경로, 동일 케이블 폰의 새 버전 응답, 후진 중 프레임 처리 지속 여부, 빠른 ON→OFF→ON의 잔여 커버 메시지, 사양별 AVM·후방 전환 시간이다. 2세대에는 서비스의 상태 재검사와 소유권 분리를 참고할 수 있다. Android 전용 리셋·대기 시간·장치 제어를 복제하거나 이 결과로 후방 안전 판정을 해제하지 않는다.
