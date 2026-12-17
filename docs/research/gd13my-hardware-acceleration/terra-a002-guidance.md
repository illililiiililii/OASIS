# OASIS guidance 오디오 격리 연구

## A001 확인 범위

보존된 `INSTALL-HOLD/USB/GD13MY/APP.hdr`와 `APP.spd.000`을 메모리에서 해제해 `/Application/NAVI/i30usb.dll`, `i30nav.dll`, `i30aa.exe`가 `device-worker` 빌드 결과와 바이트 일치함을 확인했다. 각각 SHA-256 `61068c63c3d7d4b6c22e9b54b6cd52631bd4869960b2f96e30401e032605c43f`, `110f2e6ce07fe35ab54cf10974cbf9e62c065b7c14143604145c39d53ea0cba9`, `baf962a461af4dc14248fae922e33db74bc86cdff7cb1602e8af33492e0e8c4c`. `abi.json`은 장치 빌드, h264bsd, 오디오 재생·입력 포함, VID1 물리 펜스 부재로 차단을 기록한다. 해제 검사는 실행이나 실기 검증이 아니다.

A001 CE는 단일 미디어 재생 채널 4와 입력 채널 5를 사용한다. 별도 내비 안내 sink는 없다. PC 수신기는 media 4(48kHz stereo), guidance 5(16kHz mono), microphone 9를 별도 사용하며 두 재생 채널의 큐를 소프트웨어로 혼합한다. CE의 입력 채널 5에 PC 번호를 그대로 재사용할 수 없다. 실제 폰의 채널 선택과 시간·소유권, 순정 BT/HFP 및 경고·후방 우선권은 아직 확인하지 못했다.

기존 실폰 기록 [renew-27](../../testing/GD13MY_RENEW27_BENCH.md)은 AAP 채널 4 수신을 관찰했으나 호스트 SAF7730 지점의 음악 PCM은 확인하지 못했다. 가상폰의 합성 톤 캡처는 실제 스피커 청취가 아니다. A001에서 실제 PC 스피커 음악, 순정 믹서·앰프 및 차량 스피커 출력을 확인했다는 증거는 없다.

## 안내 PCM 변환 연구

`src/ce/experiments/ce_guidance_resample.h`는 16kHz mono S16LE를 48kHz stereo S16LE로 바꾸는 독립 함수다. 호출자가 비중첩 입출력 버퍼와 고정 크기 상태를 소유한다. 첫 샘플은 세 번 반복하고 이후 각 샘플에서 직전→현재 선형 보간의 1/3, 2/3, 현재 값을 낸다. 정수 나눗셈은 0 방향 절삭이다. 이 인과적 방식은 전환을 최대 입력 한 프레임만큼 지연시키며, 주파수 응답 또는 청취 품질을 보증하지 않는다. 부분 출력 시 소비·생산 바이트와 미완료 위상을 유지하고 STOP 시 reset으로 직전 세션을 버린다.

호스트 Zig C DLL을 Python 독립 기준값과 비교하고 264개 경계·난수 샘플, 전체/분할 입력·작은 출력·invalid·reset을 검사했다. ARM GNU/Unicorn 격리에서 6개 입력의 18개 golden output, 좌우 복제, 분할, 부분 출력, reset과 오류를 검사했고 호스트에서도 같은 golden sample을 대조했다. 두 환경의 오디오 관련 22개 시험이 통과했다. Cortex-A8 ARM `-mfloat-abi=soft` 객체 disassembly의 해당 fixture에서 VFP/NEON 명령은 발견되지 않았다. ARM 링크에서 기존 newlib wchar_t 폭 경고가 있다.

이 코드는 실험 헤더와 시험 외 어디에도 연결하지 않았다. AAP 서비스 광고, 채널/ACK, 두 재생 흐름의 시간 정렬·믹싱, WaveOut slot/버퍼 수명, OEM 믹서·통화/후방 우선권은 구현·검증하지 않았으며, 이 변환기만으로 안내 기능이나 A002 펌웨어를 만들지 않는다. 실기 설치 HOLD와 NEON 강제 금지는 계속한다.

## 20ms PCM 큐·합산 격리 실험

`src/ce/experiments/ce_pcm_queue.h`는 호출자 소유 고정 상태에 48kHz stereo S16LE 미디어·안내를 각각 최대 3,840바이트 보관한다. 부분 블록은 보관하며 가득 찬 다른 스트림만 준비될 경우 부분 블록을 유지한다. 공간이 부족한 입력은 일부도 복사하지 않고 backpressure를 반환한다. 완성된 블록은 두 입력을 unity gain으로 합산해 16비트로 포화한다. 이는 PCM 블록 계산이며 덕킹·포커스·타임스탬프 정책이 아니다.

단일 호출자가 `prepare`로 출력과 ticket을 얻은 뒤 mock 출력의 수락 여부를 `finish`에 전달한다. busy/error는 큐 바이트를 소비하지 않으며 기존 ticket을 닫는다. 재시도에는 새 ticket이 필요하고 중복 승인이나 STOP 이전 ticket의 늦은 승인은 거부한다. 특정 스트림 STOP은 다른 큐를 보존하고, 전역 선점은 두 큐를 비운다. pending 중 새 입력은 거부한다. `init`은 참조가 없는 새 객체에만 쓰며 세션 간에는 ticket 재사용을 막도록 전역 STOP을 사용한다. 생성 번호가 소진되면 감싸지 않고 거부한다. 이미 OS가 받은 버퍼의 물리 취소, 다중 스레드 동기화와 reentrant driver 호출의 안전은 이 모형이 보장하지 않는다.

동일 fixture를 PC Zig 실행 파일과 ARM GNU/Unicorn에서 실행해 부분 입력·backpressure, 양쪽 입력 합산의 양/음 포화, 한쪽 부분 블록 보존, busy/error 후 재시도·중복 승인 거부, 개별 STOP·전역 선점 후 이전 ticket 거부와 새 세션 입력 보존, generation 고갈을 확인했다. 이 경로도 A001, CE 서비스, WaveOut과 연결하지 않았다. 핵심 재현: `python -B -m unittest test_guidance_resampler.GuidanceResampler.test_pc_runs_the_same_pcm_queue_fixture_as_arm test_ce_audio_preemption.AudioPreemption.test_isolated_pcm_queue_transaction`.

재현: `PYTHONPATH=src;tools;tests`에서 `python -B -m unittest test_guidance_resampler test_ce_audio_preemption.AudioPreemption.test_guidance_resampling_packet_boundaries_and_reset test_ce_audio_preemption.AudioPreemption.test_three_source_pcm_render test_ce_audio_preemption.AudioPreemption.test_native_pcm_and_focus_after_stock_preemption test_phase3.Phase3Tests.test_audio_stop_discards_only_its_stream_before_same_session_restart test_phase3.Phase3Tests.test_video_stop_preserves_audio_queues test_gd13my_guest_audio`. host Zig 및 ARM GNU, Unicorn 필요. `aasdk.pb`는 핀된 기존 빌드 산출물을 별도 worktree에 준비한다.
