# ST.GD.KOR.E553.251022 영상 처리와 스레드

## 순정 파일에서 확인한 사실

로컬 추출본 selected 기준이다. ODEX는 [메서드 인덱서](../../../tools/inspect_standard_gen4_odex.py)의 `--trace 'VideoSink;.*'` 결과, JNI는 ARM GNU objdump 14.2 도구 모음의 `-dC` 및 `-TC`와 Capstone의 Thumb 해석, ELF 동적 심볼과 가상 함수 테이블을 교차 대조했다. 아래 숫자는 ELF 가상 주소이며 Thumb 함수 포인터의 최하위 비트를 제외했다.

|대상|SHA-256|
|---|---|
|app/HKMC_GalReceiver.odex|29daa24e5dd526d8be5f7df17659631ed5e9b4392d227a11d09cf6f120fa2f60|
|lib/libautoreceiver_jni.so|4fe9e99f9f343776ce6f8bc7335d40f6da1ae4c8827a2a14c5b28d5eb2d8ff3e|

- ODEX 내 com.google.android.projection.protocol.VideoSink의 메서드 12076–12079가 nativeInit, nativeSetSurface, nativeSetVideoFocus, nativeShutdown을 선언한다. 생성자 0xafce8에서 LinkedList를 만들지만 그것이 압축 영상 큐라는 근거는 없다. init 0xafd18의 quick slot 12는 호출 대상 단정에서 제외했다.
- JNI VideoSink_nativeInit 0x97ae0에서 비디오 설정 추가(0x97b68), VideoRendererAndroid 생성(0x97b96), 헬퍼(0x97bb6 → 0x979b0)와 initInternal(0x97a5c → 0x99ac8)로 이어진다. 출력이 존재하고 디코더가 생성되지 않은 분기에서 0x99aee가 DecoderH264를, 0x99b0a가 VideoDecoder를 생성한다. 생성자 스택 인수 30은 FrameList(0x989e4–0x989e6)에, 24는 VideoDecoder +72(0x98a1c–0x98a26)에 들어간다.
- 가상 함수 테이블의 8바이트 헤더 뒤 슬롯을 읽었다. VideoSinkCallbacks(0x189640) +8은 0x99940, 거기서 부르는 VideoDecoder(0x189548) +8은 dataAvailableCallback 0x98440이다. VideoDecoder +52는 decoderLoop 0x985fc, DecoderH264(0x189960) +16은 decodeFrame 0x9f7d4다. playbackStartCallback은 DecoderH264::start와 VideoDecoder::start를 부르며 후자는 pthread_create(0x985c2)를 호출한다. decoderThread의 0x98236–0x9823a는 +52를 호출한다.
- 수신 콜백은 FrameList에서 프레임을 빌려 세션, 시각을 기록하고 assign(0x9846a)을 수행한다. assign의 0x9fe78–0x9fe92에서 realloc, memcpy 및 패딩 0 채우기를 한다. 0x9fca4는 재사용할 프레임이 없으면 144바이트 객체를 신규 할당한다. 0x9fd84는 프레임을 돌려받을 때 빈 목록의 수가 설정값 이상이면 객체를 파기한다. 30은 재사용 목록 제한이다.
- setSurface(0x98744)는 출력 포인터 유무에 따라 +68에 1 또는 0을 쓰며 +64에는 1을 기록하고 Cond::notify를 호출한다. 그러므로 +64가 언제나 실제 연결 목록 길이와 일치한다고 가정할 수 없다. 첫 프레임은 +56, +60에 등록되고 후속 프레임은 꼬리의 +40에 연결된다. +68이 0일 때는 ACK를 먼저 보내고(0x984ec) 목록이 비지 않았고 +64가 +72 이상이면 새 프레임을 ACK 후 반납한다(0x984d0–0x984de). +68이 1인 경로는 이 제한 검사를 건너뛴다. 24를 정상 재생의 큐 상한으로 사용할 근거가 없다.
- 소비자는 실행 플래그(+48), 출력 플래그(+68), 머리(+56)를 확인해 Cond::wait(0x9864a)한다. 0x98650–0x98660에서 목록 전체를 분리하고 공유 머리·꼬리·카운터를 초기화한 뒤 Mutex를 푼다. 0x986e4는 각 항목에 decodeFrame을 호출한다. 일부 분기에서 계산한 bool 인자는 이 DecoderH264 구현이 PushData에 전달하지 않는다. 입력을 빼먹는 근거나 타임스탬프 기반 폐기 근거를 확인하지 못했다.
- 0x9f7f0 → 0x1478d8 → 0x147908 → 0x147f20 경로가 H264Player::pushData로 이어진다. 입력 잠금 중에는 1,000 µs씩 최대 10,001회 대기하는 분기가 있다. 0x147f9e에서 다시 복사하고 0x147fba가 컴포넌트를 호출한다. OnEmptyInputBuffer에서 UnlockInputBuffer(0x147e3c)를 호출한다. 입력 복사 생략이나 수신 스레드의 즉각적인 디코드 완료를 가정할 수 없다.
- H264Player::start는 initQueue(0x14826a) 후 loadComponent를 두 번 호출한다. PC 상대 리터럴 네 곳(0x148348–0x148354)을 복원한 인자는 아래와 같다. 0x1482b4에서 첫 컴포넌트 포트 1과 두 번째 포트 0을 Link하고 각 상태를 2, 3 순서로 요청한다.

|호출|컴포넌트 이름|역할|
|---|---|---|
|0x14827c|OMX.Freescale.std.video_decoder.avc.v3.hw-based|video_decoder.avc|
|0x14828c|OMX.Freescale.std.video_render.overlay.sw-based|video_render.overlay|

## 호출 관계에서 추론한 동작과 한계

표면이 연결된 경로의 ACK는 디코더 함수가 반환한 뒤 0x986e6에서 프레임 +33을 검사하고 0x986f2에서 ackFrames(session, 1)을 호출한다. 이 위치는 물리 표시나 OMX 완료 통지를 보증하지 않는다. 특히 0x9f7fc의 프레임 반환과 FrameList::returnFrame 내부의 +33 초기화(0x9fd96)가 검사보다 앞선다. 이미 표면 없이 ACK했던 프레임의 중복 방지가 보장된다고 해석하지 않았다. 실제 ACK 횟수는 동적 관측이 필요하다.

순정 구조는 수신과 장시간 디코더 대기가 분리될 수 있음을 보여 준다. 그러나 출력 연결 이전 조기 ACK, 임계치 도달 시 입력 반납, 긴 입력 잠금 대기, 프레임 반납 이후 상태 조회는 GD13MY로 가져오지 않는다. Freescale OMX 구성명은 요청을 증명한다. 실제 컴포넌트 로드, DMA 공유, 무복사 표시, TI VID1의 형식·속도·안전성은 이 파일로 입증되지 않는다.

## 2세대 적용과 검증할 가설

|항목|RC3 비교와 기대 효과|비용·위험 및 판정|
|---|---|---|
|별도 영상 스레드|RC3는 i30_video_push가 돌아올 때까지 다음 메시지를 받지 못한다. 단일 TLS 소유자가 압축 입력 한 건을 넘기면 PING과 포커스 처리가 먼저 진행될 수 있다.|최대 2 MiB 추가 압축 버퍼, 1회 복사, 작업 스레드 스택과 이벤트 4개. 디코더는 하나다. 종료와 포커스 경합을 확인할 때까지 PC 실험에 한정한다.|
|여러 프레임 큐·조기 ACK|순정의 표면 부재 분기를 옮기면 참조 프레임이 누락되거나 오래된 화면이 표시될 수 있다.|2 MiB 상한 입력을 24개만 보유해도 최대 48 MiB다. 256 MiB 환경에서 적용하지 않는다.|
|OMX 디코더 및 오버레이|GD13MY는 h264bsd와 GDI가 기본이다. [순정 DMB 비교](../../testing/GD13MY_RC3_DSP.md)의 TI 경로는 별도 검증한다.|VID1 실패 시 DMA 격리와 DMB 재획득 위험이 있다. 후방카메라와 자원 공유를 입증하기 전에는 기본값을 변경하지 않는다.|

[연결 DLL 시험](../../testing/GD13MY_RC3_STAGE_COST.md)에 단일 슬롯 실험 결과를 기록했다. 관측된 제어 응답 순서가 실제 WinCE의 시간 단축이나 USB·오디오 개선으로 이어지는지, 네이티브 창의 후방카메라 선점 및 중단 시 데드라인을 지키는지는 추가 검증해야 한다.
