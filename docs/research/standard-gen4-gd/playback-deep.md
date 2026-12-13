# 국내형 GD 오디오 출력과 안내 우선권 심층 대조

대상은 [고정된 4세대 원본](platform.md)이다. LeanREA 절차에 따라 별도 ext4 사본의 필요한 모듈만 선택하고 DEX 명령, Thumb 호출, 읽기·쓰기 주소, 제한된 Unicorn 실행 결과를 대조했다. 기기와 MICOM은 실행하지 않았다. DEX 주소는 code_item, +값은 명령 시작부터의 바이트 수다.

## 채널에서 실제 출력까지

GalReceiverService.startGalReceiver(0xbf7b8, +220/+236/+24c)는 AudioSink 배열 0/1/2에 MEDIA/GUIDANCE/SYSTEM_AUDIO를 지정한다. GalReceiver.init(0xac534)에서는 각각 서비스 4/5/6이며 init에 주는 정수는 3, 13 또는 10, 1이다. +368의 USE_NAVI_STREAM이 0이면 +51c 쪽 13이다. GPMUtils.<clinit>(0xcbacc)은 +4의 0을 +4a에서 기록한다. 이 DEX 정적 필드 3403에 대한 sput-boolean은 이 한 곳이다. 외부 반사 호출이나 현물 런타임 변경까지 배제하지 않는다.

libautoreceiver_jni.so AudioSink_nativeInit(0x9a600)은 r8의 5/6/4에 따라 분기한다. 0x9a71a/794/81c에서 addSupportedConfiguration을 호출한다. 렌더러가 아직 없을 때 생성자 인자의 r1은 시스템 2, 안내 1, 음악 0이다. 특히 음악 0x9a828에서 기존 포인터가 0일 때만 0x9a836에서 r7의 0을 사용한다. 0x9ca12는 그 값을 객체 +0x2c에 보존한다. 0x9c818의 조회 반환값이 0x9c836에서 AudioTrack 생성 인자로 들어간다.

|서비스|PCM|설정 함수에 주는 값|렌더러 인덱스|조회 결과와 framework.odex 이름|
|---|---|---|---|---|
|4 음악|48 kHz 16비트 2채널|3|0|3 MUSIC|
|5 안내|16 kHz 16비트 1채널|13 또는 10|1|5 NOTIFICATION|
|6 시스템|16 kHz 16비트 1채널|1|2|1 SYSTEM|

**반증 실험**. tools/inspect_standard_gen4_audio.py LIB로 고정 ELF의 Thumb leaf 함수들을 실행했다. 설정 함수(0x9c734, 0x9c728, 0x9c740)는 .data 0x190bb0에 기록한다. 실제 조회 함수(0x9c6f8)는 .rodata 0x14a1bc에서 읽는다. 두 표에 재배치 항목이 없다. 초기, 음악, 안내, 시스템, 대안 안내 순으로 쓴 뒤에도 인덱스 0~3 조회 결과는 계속 3/5/1/3이었다. 마지막은 범위 밖 기본값이다. 즉 서비스에 넘긴 값만으로 최종 트랙을 판단할 수 없다. 실제 JNI 등록·기기 출력 전체를 모사한 시험은 아니다.

libaudiopolicy.so의 getStrategy(0x5d7c) TBB 0x5d88에서 3과 1은 0x5ddc로 가서 0, 5·10·13은 0x5de0으로 가서 4를 반환한다. libaudioflinger.so는 MixerThread::prepareTracks_l과 AudioMixer의 genericResampling 및 두 트랙 처리를 포함한다. 이 함수들의 존재만으로 해당 세션의 믹싱 위치나 동시 재생을 입증하지 않는다. JNI AudioRendererAudioTrack.callback(0x9cc18)은 memcpy, 반환 및 ackFrame(0x9cc88/0x9ccd0), 무음 채움과 stop 경로를 가진다. 두 ACK 명령 주소를 같은 버퍼의 이중 ACK로 해석하지 않는다.

## 포커스와 안내

- AudioFocusManager.processAudioFocusRequest(0xc4d90)는 MICOM 전원 상태와 활성 블루투스 통화를 본다. processRequestGainTransientDuck(0xc4528)은 현재 GPM, AV off, 전원 상태와 안내 점유 여부를 확인한다. MEDIA_ONLY 또는 TRANSIENT_GUIDANCE_ONLY 전송과 별도로 안내 열기 경로가 있다. setPhoneFocusState(0xc530c)는 +18c에서 setAudioFocus를 호출하는 경로와 +1c2의 상태 변경 리스너를 구별한다. 동일 요청을 단순 무시하는 근거가 아니다.
- USE_NAVI_STREAM이 꺼져 있고 GPM 상태가 6일 때 sendOpenMicomAudioCarPlayNaviMessage(0xc50cc)는 startGpmNavi(0)를 호출한다. processRequestRelease(0xc4680)의 지연 종료 경로는 0xc5048에서 기존 닫기 메시지를 제거하고 3번 메시지를 500 ms 뒤로 예약한다. 0xc4008의 처리기는 시작 상태를 확인하고 +e2에서 stopGpmNavi를 호출한다. 0xc5274의 200 ms 메시지 4는 별도 사용 상태 변경이다. 즉시 닫기 분기도 있으므로 모든 종료에 고정 500 ms를 적용하면 안 된다.
- GPMUtils.getIdeaBankVersion(0xcbdd4) → com.windriver.odex BuildInfo(0xa1678) → framework.odex internal.BuildInfo(0x4c97c4, +560 **십진 바이트**)가 ro.product.ideabank_ver를 읽는다. 최소값 1600, 이 배포본 build.prop은 2410이다. GpmMicomAudioInterface.startGpmNavi/stopGpmNavi(0xc09f4/0xc0a9c)의 경계 1740 이상이면 startAAGuidance/endAAGuidance를 사용한다. 이전 버전의 CarPlay 이름 경로와 구분한다.
- com.windriver.odex의 MicomAudioManager 0x137734/0x134e58에서 IMicomAudioService로 전달한다. MicomAudioService.startAAGuidance 0x1cd9b0은 중복 활성 확인 뒤 adjustPriorityExclustion(18)을 호출한다. 0x1c4fb0의 packed-switch 값 18은 +57a에 도달하며 VUI 종료 등 조건부 상호 배제를 포함한다. 종료 0x1c8a14도 별도 서비스 동작이다. 이 호출을 GD13MY MICOM에 복제하지 않는다.

## 적용 판단

2세대는 음악 하나에 대한 WaveOut 경로다. 안내와 음악을 독립 관리하는 방향은 유효하다. 20 ms당 음악 3840바이트, 안내 640바이트다. 별도 입력, 3배 리샘플링, 16비트 포화 혼합, 해제·전화·후진 때 지연 작업 취소 및 한 번만 소유권 반환이 필요하다. 현재 실폰 음악부터 대역폭이 부족하다. 4세대의 감쇠 계수와 복원 램프, 실제 오디오 하드웨어의 합성 지점, 스피커 출력은 미확인이다. 추정 감쇠값과 새 스트림을 RC4에 넣지 않는다.

추출 모듈 SHA-256

- framework/com.windriver.odex 84b0d7e4b7f0886af8beb11802068a64c2237b500076d925ce8be5d47f684ddc
- lib/libaudiopolicy.so f2306241d2e85839a187b453acb1ec71fcc682bd09c2f5ef0de96b6a3c267d70
- lib/libaudioflinger.so c22e6a0a923338606839d1ec1dcf5630bb33fe456625ace999b87f498dab468d
- lib/libmedia.so a240aa567ea994a8060267f9e13957cba54a8e3b8edb9fdf2f765e6014b2350a
