# OASIS guidance 오디오 격리 연구

## A001 확인 범위

보존된 `INSTALL-HOLD/USB/GD13MY/APP.hdr`와 `APP.spd.000`을 메모리에서 해제해 `/Application/NAVI/i30usb.dll`, `i30nav.dll`, `i30aa.exe`가 `device-worker` 빌드 결과와 바이트 일치함을 확인했다. 각각 SHA-256 `61068c63c3d7d4b6c22e9b54b6cd52631bd4869960b2f96e30401e032605c43f`, `110f2e6ce07fe35ab54cf10974cbf9e62c065b7c14143604145c39d53ea0cba9`, `baf962a461af4dc14248fae922e33db74bc86cdff7cb1602e8af33492e0e8c4c`. `abi.json`은 장치 빌드, h264bsd, 오디오 재생·입력 포함, VID1 물리 펜스 부재로 차단을 기록한다. 해제 검사는 실행이나 실기 검증이 아니다.

A001 CE는 단일 미디어 재생 채널 4와 입력 채널 5를 사용한다. 별도 내비 안내 sink는 없다. PC 수신기는 media 4(48kHz stereo), guidance 5(16kHz mono), microphone 9를 별도 사용하며 두 재생 채널의 큐를 소프트웨어로 혼합한다. CE의 입력 채널 5에 PC 번호를 그대로 재사용할 수 없다. 실제 폰의 채널 선택과 시간·소유권, 순정 BT/HFP 및 경고·후방 우선권은 아직 확인하지 못했다.

기존 실폰 기록 [renew-27](../../testing/GD13MY_RENEW27_BENCH.md)은 AAP 채널 4 수신을 관찰했으나 호스트 SAF7730 지점의 음악 PCM은 확인하지 못했다. 가상폰의 합성 톤 캡처는 실제 스피커 청취가 아니다. A001에서 실제 PC 스피커 음악, 순정 믹서·앰프 및 차량 스피커 출력을 확인했다는 증거는 없다.

## 안내 PCM 변환 연구

`src/ce/experiments/ce_guidance_resample.h`는 16kHz mono S16LE를 48kHz stereo S16LE로 바꾸는 독립 함수다. 호출자가 비중첩 입출력 버퍼와 고정 크기 상태를 소유한다. 첫 샘플은 세 번 반복하고 이후 각 샘플에서 직전→현재 선형 보간의 1/3, 2/3, 현재 값을 낸다. 정수 나눗셈은 0 방향 절삭이다. 이 인과적 방식은 전환을 최대 입력 한 프레임만큼 지연시키며, 주파수 응답 또는 청취 품질을 보증하지 않는다. 부분 출력 시 소비·생산 바이트와 미완료 위상을 유지하고 STOP 시 reset으로 직전 세션을 버린다.

호스트 Zig C DLL을 Python 독립 기준값과 비교하고 264개 경계·난수 샘플, 전체/분할 입력·작은 출력·invalid·reset을 검사했다. ARM GNU/Unicorn 격리에서 6개 입력의 18개 golden output, 좌우 복제, 분할, 부분 출력, reset과 오류를 검사했고 호스트에서도 같은 golden sample을 대조했다. 두 환경의 오디오 관련 22개 시험이 통과했다. Cortex-A8 ARM `-mfloat-abi=soft` 객체 disassembly의 해당 fixture에서 VFP/NEON 명령은 발견되지 않았다. ARM 링크에서 기존 newlib wchar_t 폭 경고가 있다.

이 코드는 실험 헤더와 시험 외 어디에도 연결하지 않았다. AAP 서비스 광고, 채널/ACK, 두 재생 흐름의 시간 정렬·믹싱, WaveOut slot/버퍼 수명, OEM 믹서·통화/후방 우선권은 구현·검증하지 않았으며, 이 변환기만으로 안내 기능이나 A002 펌웨어를 만들지 않는다. 실기 설치 HOLD와 NEON 강제 금지는 계속한다.

재현: `PYTHONPATH=src;tools;tests`에서 `python -B -m unittest test_guidance_resampler test_ce_audio_preemption.AudioPreemption.test_guidance_resampling_packet_boundaries_and_reset test_ce_audio_preemption.AudioPreemption.test_three_source_pcm_render test_ce_audio_preemption.AudioPreemption.test_native_pcm_and_focus_after_stock_preemption test_phase3.Phase3Tests.test_audio_stop_discards_only_its_stream_before_same_session_restart test_phase3.Phase3Tests.test_video_stop_preserves_audio_queues test_gd13my_guest_audio`. host Zig 및 ARM GNU, Unicorn 필요. `aasdk.pb`는 핀된 기존 빌드 산출물을 별도 worktree에 준비한다.
