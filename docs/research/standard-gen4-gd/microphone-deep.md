# 국내 GD 4세대 마이크의 실제 호출 경로

**이 빌드의 수신기는 채널 OPEN 뒤 별도 SETUP 없이 명시적 마이크 요청을 처리할 수 있다.** OPEN만으로 녹음을 시작하지 않는다. Java가 통화 여부를 판단하고, JNI에서 생성한 네이티브 `MicrophoneAudioRecord`가 PCM을 보낸다. 성공 응답과 실제 입력 시작은 독립적으로 확인해야 한다.

[오디오 분석](audio.md)의 상위 라우터와 구현 선택에 관한 미확인 사항을 추적했다. 아래는 정적 분석이다. 실기 마이크, 폰의 요청 순서, 실제 송신 횟수는 관측하지 않았다.

## 대상과 재현 기준

| 추출물 | SHA-256 |
|---|---|
| app/HKMC_GalReceiver.odex | `29daa24e5dd526d8be5f7df17659631ed5e9b4392d227a11d09cf6f120fa2f60` |
| lib/libautoreceiver_jni.so | `4fe9e99f9f343776ce6f8bc7335d40f6da1ae4c8827a2a14c5b28d5eb2d8ff3e` |

ODEX는 [인덱서](../../../tools/inspect_standard_gen4_odex.py)의 내장 DEX code_item 오프셋과 첫 명령 기준 바이트 변위를 쓴다. `--trace 'GalReceiverService;.onCreate|GalReceiverService;.startGalReceiver|GalReceiver;.(init|start|doStop)|AudioSource;.|MicrophoneRecorder;.'`로 대조할 수 있다. 최적화된 가상 호출 슬롯만 보고 메서드 이름을 추정하지 않았다.

ELF는 [기존 검사기](../../../tools/inspect_standard_gen4_usb.py)의 VA 변환과 PLT 계산 방식을 사용했다. 추가 범위는 Capstone ARM Thumb로 시작 VA부터 해독하고 pyelftools의 `.dynsym`, `.rel.dyn`과 PC 상대 리터럴을 대조했다. 아래 VA는 Thumb 비트를 제거한 값이다. 함수 진입점부터 읽고 후행 리터럴 풀은 코드에서 제외한다. 기존 검사기의 기본 출력만으로 모든 추가 범위가 나오지는 않는다.

## 서비스 생성과 입력 장치 선택

1. `GalReceiverService.onCreate` 0xbe810 +0x6c~76에서 Java `MicrophoneRecorder`를 만들고 mAudioSourceListener에 저장한다. `startGalReceiver` 0xbf7b8 +0x6a에서 setGalReceiver를 호출하고 +0x176에서 이 객체를 읽어 +0x1c8에서 init에 전달한다. +0x266, +0x278, +0x28a에서 읽는 값은 16000 Hz, 16비트, 1채널이다. 각 getter는 0xc9274, 0xc9248, 0xc9260에 있다.
2. `GalReceiver.init` 0xac534 +0x16c~18c에서 PCM AudioSource를 만들고 +0x3c4에서 **서비스 ID 7**을 지정해 +0x3d0에서 초기화한다. `AudioSource.init` 0xaa2b0 +0x50이 nativeInit을 부른다. `GalReceiver.start` 0xad194 +0x7c에서 register, +0x82에서 nativeStart가 이어진다.
3. JNI nativeInit 0xa0e8c에서 0xa0f10~40에 AudioSource를 생성하고 ID를 객체 +0x0c에 저장한다. 0xa0f44~5e에서 전역 포인터가 비어 있으면 0x828바이트를 할당하고 **0xa0f5a에서 MicrophoneAudioRecord 생성자 0x9ad68을 직접 호출**한다. 0xa0f6e에서 해당 입력 객체 +0x0c에 AudioSource를 넣는다. 0xa0f7c~96에서 AudioSourceCallbacks를 연결하고 0xa0fa4~ae에서 `setConfig(16000,16,1)`를 호출한다. 0xa1d24가 저장한 +0x20/24/28 값을 0xa1ff4~2010의 서비스 광고 코드가 사용한다. 이 로컬 설정과 AAP 채널의 미디어 SETUP 메시지는 별개다.
4. `AudioSource.nativeSetConfig` 0xa0cc4~ce2, `nativeSend` 0xa0cf4~d14의 실행 코드는 로그 호출 후 반환한다. Java `MicrophoneRecorder.microphoneRequestCallback` 0xc928c에는 Semaphore와 스레드를 다루는 별도 코드가 있으나 JNI가 실제로 조회하는 메서드는 **AudioSource.microphoneRequestCallback(Z)I**다. 0xa0c92/94의 PC 상대 참조는 각각 0x14c56c와 0x14c586이며 메서드 ID는 0xa0ca4에서 +0x18에 저장된다. Java 녹음 스레드의 존재를 이 경로의 PCM 전송 증거로 쓸 수 없다.

| 독립 대조 지점 | 관찰 |
|---|---|
| GOT 0x18ff44 → 0x198f30 | g_AudioInput. 생성, 요청, ACK, 종료에서 같은 전역 슬롯을 참조한다. |
| GOT 0x18ff54 → 0x189a98 | AudioSource vtable. 0x189aa8/ac/b0/b4에 onChannelClosed, mayOpenChannel, onChannelOpened, AudioSource::routeMessage가 순서대로 있다. |
| GOT 0x18ff40 → 0x1899c8 | AudioSourceCallbacks vtable. 0x1899d8/dc가 ACK와 마이크 요청을 처리한다. |
| GOT 0x18fef0 → 0x1896f8 | MicrophoneAudioRecord vtable. 0x189708은 AudioInput::ackCallback, 0x18970c는 MicrophoneAudioRecord::microphoneRequestCallback이다. |

## OPEN과 마이크 요청의 분리

- `ChannelManager::queueIncoming` 0xa30dc~ea가 플래그 비트 2를 검사한다. 제어 프레임은 0xa3054~62에서 하위 두 비트가 모두 설정돼야 0xa306e의 routeChannelControlMsg로 간다. 일반 프레임은 0xa3110의 조각 검사와 0xa3140의 재조립을 거쳐 0xa316a에서 routeMessage로 간다.
- 0xa4026에서 제어 타입 7 OPEN을 구분하고 0xa403e에서 파싱한다. 0xa4068이 호출하는 handleChannelOpenReq 0xa3d00은 기존 매핑, 요청 서비스의 유효성, mayOpenChannel을 검사한다. 0xa3d38 → 0xa3cfc는 **수신 채널 번호를 인덱스로 서비스 ID를 기록**한다. 두 값이 숫자상 같을 필요는 없다. 0xa4082에서 채널 등록, 0xa4090에서 타입 8 응답, 성공 시 0xa409e에서 열린 채널을 통지한다. ProtocolEndpointBase 0xa5a9c는 객체 +5에 채널, +4에 열린 상태만 기록한다.
- 일반 경로 0xa3f04~56은 이 매핑으로 엔드포인트를 선택한다. AudioSource 생성 시 +0x10은 0이고, 일반 분기에서 extractType 후 vtable +0x14를 호출한다. AudioSource::routeMessage 0xa1ee6~f00은 **0x8004 ACK와 0x8005 MIC_REQUEST**만 선택한다. 다른 값은 `~0xfc = -253`으로 돌아가며 0xa3f58~62에서 sendUnexpectedMessage를 호출한다. 따라서 이 경로에서 0x8000 SETUP은 필수 선행 조건이 아니며, 해당 타입을 보내면 예외 응답 대상이다. 폰이 실제 어떤 순서로 전송했는지는 별도 측정 대상이다.

## 응답 성공과 녹음 실패가 공존하는 이유

- 0xa1f10의 protobuf 파싱에 성공하면 0xa1f38 → 0xa1dec로 간다. open이 참이면 요청 객체 +9, +10의 두 불리언과 +0x0c의 maxUnacked를 전달한다. 거짓이면 부가 인자를 0으로 만든다. 0xa1e10의 가상 호출은 AudioSourceCallbacks 0xa01c4로 연결된다.
- 0xa01de에서 Java에 open만 전달한다. 0xaa324 +0x30~52는 열기 요청 중 GPMUtils.isCalling이 참이면 -1을 반환하고 다른 경우 +0x54에서 0을 반환한다. 0xa01e6에서 이 값을 r6에 보관하고, 0일 때만 전역 입력 객체가 있는지 확인한 뒤 0xa0200에서 그 객체의 네이티브 요청 콜백을 부른다. **0xa0228은 네이티브 콜백 반환값을 사용하지 않고 저장해 둔 r6을 반환한다.**
- 0xa1e12~2c는 음수일 때 오류 상태를 보내며, 0 이상일 때 상태 0과 콜백 반환값을 세션으로 보낸다. 0xa1d9a~a2는 상태 0에서만 세션 필드를 포함한다. 이 Java 분기의 성공값은 0이므로 **세션 필드가 존재하고 값이 0인 응답**이 가능하다. 0xa1da6의 타입은 0x8006이고 0xa1dc4~ce는 열린 채널에만 큐잉한다.
- 실제 입력은 0x9ab68에서 열기와 닫기를 구분한다. 이미 열려 있으면 0x9ab90에서 중지 후 다시 초기화한다. 0x9abc8의 getMinFrameCount 실패 경로 자체가 0을 반환한다. 정상 분기는 0x9ac04 생성, 0x9ac0c initCheck, 0x9ac18 latency, 0x9ac32 start 순서다. initCheck 또는 start 오류는 0x9ac56에서 정리 후 -254를 반환한다. 이 값은 위의 JNI 호출자에서 사라진다. 따라서 응답만 보고 장치 획득, 첫 버퍼, 음성 인식 중 어느 것도 통과 처리할 수 없다.

## PCM과 ACK

| 항목 | 정적 관찰 |
|---|---|
| 입력 이벤트 | 생성자에 전달하는 GOT 0x18feec의 값은 Thumb 0x9aa31이다. 0x9aa30에서 사용자 포인터가 유효하면 0x9a950을 호출하고 이벤트 0만 처리한다. 버퍼 +0x10과 +0x14에서 길이와 데이터 포인터를 읽는다. |
| 조립 | 0x9a964의 크기는 0x800바이트다. 잔여 데이터는 객체 +0x21, 누적 길이는 +0x824다. 0x9a97c~86의 unsigned `bls` 때문에 입력 길이가 남은 공간과 **같아도** 0x9aa06에서 보관한다. 다음 입력이 와서 초과할 때 완성 블록을 보낸다. 16 kHz·16비트·모노 2048바이트는 64 ms 분량이다. 정확히 2048바이트씩 들어오면 첫 콜백만으로 송신하지 않는다. |
| 송신 | 0x9a9e0에서 canSend, 0x9a9e6에서 AudioSource 포인터를 검사한다. 0x9a9ea~f2에서 64비트 시각 인자를 0으로 보내며 0xa1e34는 타입 0 두 바이트, 시각 여덟 바이트, PCM을 구성한다. 0xa1ebc~c8에서 열린 채널만 큐잉한다. canSend 거절이나 포인터 부재도 0x9a9f8에서 누적 길이를 0으로 만든다. 보류한 블록의 재시도는 확인되지 않았다. |
| 요청 한도 | MicrophoneRequest::SharedCtor 0x131a6a~80이 +0x0c를 0으로 초기화한다. 0x129012, 0x1290dc~fc에서 태그 0x20, 즉 필드 4 varint를 그 위치로 읽는다. 0x9ab6e~74가 이 값을 AudioInput +0x10에 저장한다. Java에서도 hasOpen 0x7d9b4와 isInitialized 0x7d9cc의 검사 위치가 같고 hasMaxUnacked 0x7d99c는 별도다. |
| 미확인 수 | AudioInput 생성자 0x98984가 +0x14를 0으로 초기화한다. canSend 0x983f0~414는 +0x18 잠금 아래 부호 있는 비교로 **+0x14 값이 +0x10 이하**이면 참이다. 두 값이 모두 0일 때도 허용된다. 0xa1d2c~3a가 ACK의 세션과 수량을 전달하고 0xa0190~a2가 전역 입력 객체로 넘긴다. 0x98418~43e는 수량만 사용해 0 미만으로 내려가지 않도록 뺀다. 이 함수 안에는 세션 일치 검사가 없다. |

검토한 네이티브 callback, canSend, AudioSource::send에서는 +0x14 카운터 증가를 확인하지 못했다. 정상적인 슬라이딩 윈도나 실제 허용 송신 수를 이 비교식만으로 확정할 수 없다. Java Recorder의 Semaphore 동작을 네이티브 카운터와 결합해 해석할 근거도 없다.

## 닫기와 2세대 검증 지침

- 명시적 open=false는 0x9ac82에서 stopInternal로 간다. 0x9aa42~4c는 실행 중에만 AudioRecord::stop을 호출하고 0x9aa72~82에서 잔여 길이와 실행 표시를 지운다. 0x9aaa4~b0은 객체가 있으면 가상 소멸자를 호출한 뒤 포인터를 비운다.
- 제어 타입 9 CLOSE는 0xa40e4 → 0xa3d48 → 0xa5aac에서 열린 상태를 지우고 매핑 해제 후 0xa40fa에서 채널 등록을 해제한다. 이 체인만으로 AudioRecord::stop은 확인되지 않는다. 채널 송신 중지와 녹음 장치 해제를 별개로 검사해야 한다.
- 전체 종료는 GalReceiver.doStop 0xac1ac +0xca → AudioSource.shutdown 0xaa450에서 송신 차단(+0x10), listener.stop(+0x18), nativeShutdown(+0x1e) 순서다. 네이티브 0xa0dfe~e0a는 AudioSource를 파기하고 JNI 포인터를 지운다. 0xa0e18~28은 초기화된 전역 입력 객체의 두 번째 vtable(0x18972c → Thumb 0x9aad5 → 0x9aadc)을 통해 stopInstanceOnce로 연결되며 0x9ab06에서 stopInternal을 호출한다. 동시 콜백의 종료 동기화는 정적 순서만으로 보증하지 않는다.

2세대의 `ce_aa_projection.c`는 통상 CONFIGURED 상태를 요구하며 `I30_MIC_DIRECT_TRIAL`만 가상 화면에서 OPENED 상태의 명시적 요청을 허용한다. 현 증거는 **OPEN → MIC_REQUEST와 OPEN → SETUP → MIC_REQUEST를 별도 대조**할 근거다. 현행 2세대 서비스 5를 7로 바꾸거나 세션 0, 시각 0, 2048바이트, ACK 비교식을 그대로 복제할 근거는 없다.

대조 시험에서는 채널과 서비스 ID, 요청 필드 1·4의 존재 및 값, 전경·통화·후방 상태, WaveIn 획득 결과, 첫 완료 버퍼 길이, 송신 바이트, 세션별 ACK, 닫기와 재획득을 순서대로 계수한다. 음성 원문은 기록하지 않는다. 장치 열기 실패, 빈 읽기 중 선점, ACK 지연, 명시적 닫기 없는 채널 종료에서도 새 송신 차단과 캡처 해제를 따로 확인한다. 실제 입력 소유권과 사용자 허가 조건은 유지한다.
