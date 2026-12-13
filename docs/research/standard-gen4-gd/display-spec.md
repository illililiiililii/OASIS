# 표준형 4세대 GD 영상 협상, 입력, 디코더 및 버퍼 소유권

대상은 ST.GD.KOR.E553.251022 평문 update/system/update.zip의 [system.img](platform.md)다. RC5 비교 기준은 e192292다. [기존 JNI·ODEX 해시](video.md)와 [수신 및 ACK 근거](queues-deep.md)를 이어 검토했다. 아래 주소는 각 ELF 파일의 Thumb 비트를 지운 VA다. ODEX는 code_item 주소와 첫 명령 기준 상대 바이트 위치로 표기한다. **확인**은 파일의 분기 및 호출 관계 또는 명시한 격리 실행을 뜻한다. 실제 4세대 서비스나 물리 VPU는 실행하지 않았다.

## 1. 폰에 제시하는 화면

**확인.** app/HKMC_GalReceiver.odex에서 GalReceiverService.startGalReceiver(12619, 0xbf7b8 +0x1c8) → GalReceiver.init(11839, 0xac534 +0x30e~0x320)에서 mDisplay와 정수 1, mNativeGalReceiver를 VideoSink.init에 넘긴다. init(12075) +0xe의 quick slot 12 대상은 추정으로 남긴다. lib/libautoreceiver_jni.so의 VideoSink_nativeInit은 채널 인수의 하위 바이트를 +12, 코덱 3을 +20에 저장하고 0x97b68에서 VideoSink::addSupportedConfiguration을 한 번 호출한다.

|항목|JNI 전달|프로토콜 객체 값|필드 번호 근거|
|---|---:|---:|---|
|해상도|r1 = 1|1, 800×480|1, 0x173d3c|
|프레임률|r2 = 30|2, 30 FPS|2, 0x174038|
|가로 여백|r3 = 0|0|3, 0x174140|
|세로 여백|sp+0 = 0|0|4, 0x173e0c|
|density|sp+4 = 160|160|5, 0x173f54|

- 0x97b3c 및 0x97b46은 3 + 157로 160을 만든다. 0xa53b8~0xa53be는 60만 열거값 1, 나머지는 2로 만든다. ODEX 11624(0xa93f8)도 VIDEO_FPS_60과 VIDEO_FPS_30의 wire 값이 각각 1, 2인 순서다. 0xa5394의 +8/+12/+16/+20/+24 설정을 0xa5224 addDiscoveryInfo가 MediaSinkService +48의 목록으로 복사하고 0x125ec2가 +28 존재 비트를 검사하여 직렬화한다. **계산한** VideoConfiguration 본문은 `08 01 10 02 18 00 20 00 28 a0 01`이다. USB 캡처와 프로토콜 객체 재구성을 구분한다.
- 0xa4eec의 해상도 변환 함수를 ARM Unicorn으로 실행했다. 값 1/2/3은 각각 800×480, 1280×720, 1920×1080과 반환값 0이다. 0 및 4는 -8, 출력 불변이었다. 720p·1080p 및 60 FPS가 이 GD에서 광고됐다는 근거는 없다. 이 경로에서는 320×240이나 640×360을 협상할 수 없다.
- 재현은 JNI ELF 첫 PT_LOAD(파일·VA 0, 길이 1569772)를 Thumb 모드에서 사용했다. SP=0x2f0000, r0=0x220000(빈 수신기 객체), r7=0x210000(빈 대체 테이블), r10=1로 0x97b1a부터 0x97b68 직전까지 실행했다. 다음 0xa5394에서 0xa53a2 직전까지 진행하고 할당자·생성자를 대체했다. r0=0x230000(영 초기화 객체)로 0xa53a6 한 명령, 0xa53ac~0xa53b0 직전 실행 후 r0=0x240000(참조 카운터)으로 0xa53b4~0xa5410 직전 실행. +8부터 32비트 여섯 개는 (1,2,0,0,160,31)이다. 해상도 검사는 r1에 이 객체 주소, r2/r3에 별도 출력 두 칸을 주고 +8만 바꿔 0xa4f26 직전까지 실행했다. JNI 진입, 실제 할당과 폰의 선택은 모의 범위 밖이다.
- RC5 [discover](../../../src/ce/ce_aa_tls.c)의 video_channel은 채널 3, 본문 `08 01 10 02 28 a0 01`이다. 여백의 명시적 존재 여부가 다르다. 해상도·density·프레임률 값은 같다. **추론.** 5:3 전체 영역을 계속 쓰는 것이 타당하다. 폰의 UI 배치가 완전히 동일하다는 보장은 없다. 160을 실제 패널의 물리 DPI로 해석하거나 광고 30을 처리 성능으로 계산하지 않는다.

## 2. 터치와 뷰포트

- 12619 +0x1f2는 registerKeyCodes, +0x202~0x20a는 registerTouchScreen(800,480)을 호출한다. JNI InputSource_nativeRegisterTouchScreen 0xa0334에서 +20/+24에 두 축, +17에 사용 플래그 1을 저장한다. RC5는 입력 가능 창에서 800×480 터치만 광고한다.
- GalReceiverService$1.onSendTouchEvent(12190, 0xb2d68)는 GalReceiver.sendTouchEvent(11886, 0xad04c) 호출 후 MotionEvent.recycle을 부른다. InputSource.sendTouchEvent(11964, 0xae1ec)는 +0x5a~0x80에서 0/5/2/6/1만 통과시킨다. +0x82부터 포인터 수에 따라 int 배열 3개를 만들고 두 float를 int로 변환한다. +0xd4 nativeSendTouchEvent, JNI 0xa042c 및 InputSource::populateTouchEvent(0xa6da0)에서 포인터마다 첫 배열 값을 +16, 나머지 둘을 +8/+12로 복사한다. 반복 간격은 4바이트다. 이 배열 작성 구간에는 별도 비율 보정이 없다. 상위 UI가 보내기 전 좌표를 가공할 가능성은 남아 있다.
- DimensionUtils.checkAndFixVideoSize(13104, 0xc74ac)의 상수는 1920·320 및 1080·200이다. makeViewport(13106, 0xc753c)는 조건부 Math.min, round 및 2로 나누고 곱하는 연산으로 짝수 경계를 만든 뒤 중앙 Rect를 구성한다. ODEX 내 이 도우미를 실제 서비스 협상에 연결한 직접 호출은 확인하지 못했다. onSourceVideoConfigChanged(12248, 0xb4afc)는 로그 후 반환하고 JNI VideoSinkCallbacks::sourceVideoConfigCallback(0x99994)은 bx lr이다. H264Player::setViewport(0x147bac)는 PlayerLogInfo만 호출하고 돌아간다. **판단.** RC5에서 여백 추가나 임의 확대를 적용할 근거가 없다.

## 3. 디코더와 표시 경로

**확인.** system.img의 etc/component_register는 ext4 inode 316, 파일 시작 0x8b7c000, 크기 14162다. 0x8b7db1b의 avc.v3.hw-based 이름과 바로 앞 overlay.sw-based 이름은 각각 0x14827c, 0x14828c의 요청과 일치한다. 두 레코드의 role_priority는 3이다. 로컬 ext4 extent를 메모리에서 읽고 ELF .dynsym, .rel.plt와 Capstone의 분기 대상을 대조했다. ARM PLT의 첫 20바이트와 항목당 12바이트를 섹션 크기와 교차 확인했다.

|system.img 내부 파일|SHA-256|
|---|---|
|etc/component_register|49b47bf0a230e8d8ff99eafcc80c6225f858b8f4533f8a3e9011f23a7b9f9b53|
|lib/lib_omx_vpu_dec_v2_arm11_elinux.so (VpuDecoderInit 0x3d68)|13efdedee109d1f617ded9e1818d50ced7331a899edb5c405bd113adf1f792de|
|lib/lib_omx_overlay_render_arm11_elinux.so (OverlayRenderInit 0x291c)|e35544a38ed00c0f0112c78ffd11bc4df7cfb0970e0c62aa2eb61709853a436e|
|lib/lib_vpu_wrapper.so|a16a3bc3b69cae07fc83110f026ac7d022083b209f1792583f210b7fdd32dee6|
|lib/libvpu.so|7e7d2853c2a9f45996ac97a584b583dd7b04ae4c22b93a17ca3b22455b9449f8|

### 데이터와 생명 주기

1. JNI의 CODEC 분기 0xa18e8 → 0xa4ee0 → 가상 표 +16(0x189640의 헤더 뒤) → 0x99974는 디코더가 있으면 그 +16(표 0x189548) → 0x98270을 부른다. 여기서 원래 포인터와 길이를 스택에 저장하고 r1~r3을 0으로 하여 +8(0x98440)의 일반 데이터 콜백을 재사용한다. 0x9845c~0x9846a에서 64바이트 패딩을 요청한다. 따라서 코덱 구성 바이트도 순서를 지켜야 한다. 해당 구간에 SPS/PPS 재작성은 보이지 않는다. 폰의 실제 NAL 분할, 프로파일·레벨, B 프레임 지원 여부는 미확인이다.
2. DecoderH264::start(0x9f8e8)는 +40을 증가시키고 +20 또는 +16이 0이면 0x9f9a8로 건너뛴다. +44가 0이 아니면 internalStop(0x9f956) 선행 후 SetVideoSurface와 Start를 재호출한다. 반환 0에서 +44=1이다. H264Player::stop(0x14811c)은 +24가 1 또는 2일 때 렌더러와 디코더 순으로 상태 2→1, 파기 및 deinitQueue를 처리한다. 이 경로에서 별도의 소프트웨어 AVC 디코더 전환은 확인하지 못했다.
3. OMX VPU 모듈의 FilterOneBuffer(0x4bfc)는 메모리 조회(0x4caa)·할당(0x4cf6), OpenVpu(0x4d60 → 0x40b4 → 0x4138 VPU_DecOpen), 능력 조회(0x4daa), VPU_DecDecodeBuf(0x4eb6), 오류 측 Reset(0x4efa) 및 초기 정보 처리(0x4f4a) 분기를 갖는다. 매 프레임 전체를 수행한다는 의미는 없다. InitFilter에서 0x4a3a 프레임 구조 작성 후 세마포어 대기, 0x4a8e VPU_DecRegisterFrameBuffer, 0x4a98 반환으로 이어진다.
4. 래퍼 VPU_DecDecodeBuf(0x52b8)의 0x5398은 VpuSeqInit, 0x53c2는 VpuDecBuf다. VpuFillData(0x44b4)에서 bitstream 영역 조회와 memcpy(0x4522 또는 0x455a), UpdateBitstreamBuffer가 보인다. 0x48a0 vpu_DecStartOneFrame → 0x492e VpuWaitBusy(0x3926/0x3950 vpu_WaitForInt) → 0x4952 VpuGetOutput(0x3a24 vpu_DecGetOutputInfo). 하위 libvpu.so의 StartOneFrame은 0x5f64, GetOutputInfo는 0x5688이다. 0x953c의 SetMaverickCache 호출은 CPU 캐시와 DMA 동기화 전체를 입증하지 않는다.
5. OMX 모듈 GetOutputBuffer의 0x2bde는 VPU_DecGetOutputFrame, SetOutputBuffer의 0x319e는 VPU_DecOutFrameDisplayed를 부른다. 후자의 래퍼 0x39da에서 vpu_DecClrDispFlag를 호출한다. **추론.** 입력 소비, 출력 선택, 표시 완료 후 재사용은 분리해야 한다. 입력 N번째와 출력 N번째가 항상 같다는 가정을 TI VID1에 적용하지 않는다.

### 헤더 전달, 큐와 반환

- JNI Component::PreparePortBuffers 0x148b30에서 할당 유형 1은 물리 버퍼(0x148834 → GetPMBuffer → AddHwBuffer), 2·3은 각각 0x148bb2·0x148bde로 분기한다. 일반 경로는 0x148b88 fsl_osal_malloc_new다. FreePhysicalBuffer(0x148818)는 RemoveHwBuffer 후 FreePMBuffer를 호출한다. 특정 포트가 항상 물리 할당을 사용한다는 보장은 없다.
- OnFillBufferDone(0x1485ac)은 +1496 플래그가 0이고 헤더 +16 길이, 연결 객체와 짝 헤더(+24)가 있을 때 길이(+16), 오프셋(+20), 플래그(+64), 시각(+56)을 상대 헤더로 옮겨 하위 +64 슬롯을 부른다. 이 구간은 픽셀 전체를 복사하지 않는다. 포트 설정 변경(0x147d88) 시 해당 포트를 끄고, 디코더 포트 1인 경우 렌더러 포트 0도 끈 뒤 재연결(0x147de2)하고 순서대로 다시 켠다.
- 렌더러 OverlayInit(0x1d2c)은 +0x1ac 값 0x13/6/0x15/0x16을 각각 0x13/4/0x12/0x14로 매핑한다. 기타 값은 오류 분기다. 이 숫자만으로 활성 색 포맷과 실제 YUV 배열·스트라이드는 단정하지 않는다. 0x1f12 및 0x1f60은 Overlay::setParameter(0x81,1), (0x82,1)이다.
- WriteDevice(렌더러 0x2160)는 mutex를 잡고 +0x280이 2이면 헤더 +8의 데이터를 +16 길이만큼 별도 영역으로 복사(0x2182) 후 반환한다. 그 외 0길이 또는 +0x298=1이면 표시 없이 반환하는 경로가 있다. 정상 경로는 GetHwBuffer(0x21d0), 필요 시 OverlayInit, OverlayRenderFrame(0x21e8) → android::Overlay::queueBuffer(0x1c46)다. 성공 시 헤더를 Queue::Add하고 **크기가 2를 초과하면 한 개를 꺼내** Port::SendBuffer(0x222a)한다. 실패 시 현재 헤더를 0x21f6에서 반환한다. FlushComponent는 0x1ca8/0x1cb2에서 대기 헤더를 반환한다. 이 두 헤더는 압축 프레임 ACK 수와 다르다. 오버레이의 sw-based라는 이름만으로 CPU H.264 디코드라고 해석할 수 없다.
- Component::OnEventHandler(0x148794)는 완료값을 +1480/+1484/+1488에 기록하며 오류 플래그는 +1492다. ChangeState의 0x149040이 부르는 WaitCommand(0x148ce0)는 세 값이 일치하거나 오류 플래그가 1일 때 빠져나간다. 0x148d26~0x148d2e의 10,000 μs 대기 반복에는 자체 제한 횟수가 보이지 않는다. **적용 제외.** 화면 선점이 디코더 종료를 동기 대기하면 후방 표시가 지연될 수 있다.

## 4. 적용 판정

G80 고급형 2세대의 [기존 플랫폼 비교](../genesis/original/genesis-premium-gen2/03_PLATFORM_ANALYSIS.md)에는 1280×720이 제시된다. [재검토](../genesis/original/genesis-premium-gen2/EVIDENCE_VERIFICATION.md)의 증거 기준에 따라 실제 광고 DPI·여백, GStreamer·GL 경로와 출력 큐 수는 여기서 미확인으로 둔다. 아래 비용은 기하 계산이며 실기 벤치 수치가 아니다.

|기능|4세대와 RC5 차이|256 MiB 기준 비용·위험·편의성|판정|
|---|---|---|---|
|화면·터치|같은 800×480, 30 FPS, density 160. 4세대는 0 여백도 명시하며 다중 포인터 배열을 만든다.|기존 좌표 유지 시 추가 RAM 없음. 저항식 단일 터치에 다중 포인터 광고 이점 미확인. 여백 조정 시 명중 회귀 위험.|1 유지|
|코덱 구성|4세대는 데이터 콜백으로 전달한다. RC5 [소프트웨어 경로](../../../src/ce/ce_aa_video.c)는 프로파일 66과 매크로블록 크기를 제한한다.|참조·구성 순서 유지. 무작위 프레임 삭제 시 다음 참조 오염 위험. 프로파일 완화 이점 미입증.|1 유지|
|제출·출력·반환 구분|4세대의 별도 OutputFrame·Displayed 단계. RC5의 [고정 스트림 검사](../../testing/GD13MY_RC5_GATE.md)는 이전·부분 프레임을 검출한다.|버퍼별 세션·순번·소유 상태는 수십 바이트 규모로 설계 가능. 실제 드라이버 반환 규약을 먼저 검증해야 한다. 난도 높음.|3 경량 설계, 실제 장치 적용은 4 실험|
|압축 큐·ACK|4세대의 maxUnacked 30과 표면 부재 ACK 경로. [RC5](../../../src/ce/ce_aa_projection.c)는 CONFIG 필드 2가 1이고 한 건 완료 후 반환한다.|단일 2 MiB 상한을 30건으로 늘리면 최악 60 MiB다. [표면 복귀 시 ACK 재호출](queues-deep.md) 위험이 있다. 작업자만 추가해도 송신측 한 건 제한에서는 다음 입력과 중첩이 제한된다.|1 유지, 무제한 적재·조기 ACK는 5 제외|
|YUV 직접 표시|4세대는 등록된 오버레이 핸들을 전달한다. 2세대에는 DirectDraw UYVY 시험 경로가 있다.|800×480 한 장은 I420 576000 B, UYVY 768000 B, BGRA 1536000 B다. 30 FPS 출력 쓰기만 비교하면 UYVY는 BGRA보다 초당 23.04 MB 적다. 변환·버스 읽기·정렬과 드라이버 복사는 별도다. 후방 충돌 검증 필수.|4 실험|
|4세대 라이브러리 이식|Android ELF, Freescale OMX, VPU, ISurface 및 Overlay에 결합됐다. WinCE와 TI VID1은 ABI와 소유권 API가 다르다.|로더와 드라이버 전체 의존성이 필요하다. ISA가 같아도 직접 호출 불가. 2세대 [DMB 시험](../../testing/GD13MY_RC4_DSP.md)은 별도 유지한다.|5 제외|

추가로 실제 장치의 디스커버리 응답과 선택 인덱스, SPS/PPS와 프레임 유형, 각 포트의 negotiated color format·stride·slice height, 버퍼 반환 순번, 후진 직전·해제 직후 LCD 픽셀을 같은 시간축에서 검증해야 한다. 개인정보나 비밀키 수집 없이 기록 가능한 카운터와 합성 H.264 패턴을 우선한다. 이번 분석으로 하드웨어 디코딩 성공 또는 RC6 승격을 판정하지 않는다.
