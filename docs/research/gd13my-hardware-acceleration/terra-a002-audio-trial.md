# OASIS A002 음성 혼합 경계 시험

기준 `6820337`, 독립 브랜치 `experiment/terra-a002-guidance`. 실험 코드는 CE 서비스 광고, AAP 채널, WaveOut 및 빌드 대상에 연결되지 않는다. A001을 변경하지 않는다.

고정 aasdk `9bf6adf933665dee26532201719fac14a047ccf1`의 `AudioStreamType.proto`는 guidance=1, system=2, media=3이다. CE 채널 4와 5는 각각 미디어와 마이크이므로 실험 descriptor는 6과 7을 별도로 사용한다. 안내의 16 kHz 모노는 기존 PC receiver 설정이다. 시스템의 16 kHz 모노는 확인되지 않은 가정이며 실폰의 광고 수락이나 출력을 의미하지 않는다.

`ce_guidance_trial.h`는 이전 `d8b9081`의 단일 스레드 큐와 기존 리샘플러를 결합한 격리 모형이다. 최대 스트림당 3840바이트, 미디어 48 kHz 스테레오 및 안내 16 kHz 모노 입력, 혼합 후 48 kHz 스테레오 출력이다. 각 STOP은 다른 큐를 보존하고 busy/error는 큐를 소비하지 않는다. callback 재진입은 거절한다. 출력 callback 성공은 버퍼를 복사하거나 소유했다는 **호출자 계약**일 뿐 WaveOut 또는 스피커 출력을 검증하지 않는다. 이미 드라이버가 수락한 블록은 STOP으로 취소할 수 없다. 같은 session 번호 재사용 시 입력 자체에 세대를 증명할 수 없으며, 실제 AAP 수신 순서와 경합은 별도다.

검증: 핀된 `aasdk.pb`를 `src/i30_receiver`에 준비하고 `PYTHONPATH=src;tools;tests`에서 `python -B -m unittest test_guidance_services test_guidance_resampler test_ce_audio_preemption`. ARM GNU, Unicorn, 호스트 Zig 필요. 모의 출력의 busy/error/재시도, 재진입 거부, 포화와 STOP, session 번호 재사용을 시험한다. OEM 전화·후방 음향 우선권, 실제 CE 채널 ACK 및 실제 WaveOut 완료/close·재진입은 미검증이므로 제품 통합과 서비스 광고를 보류한다.

`ce_guidance_channels.h`는 별도 **모형**이다. 입력 스트림당 최대 16 KiB 사본을 보유하고 3840바이트 큐가 가득 차면 ACK를 보류한다. 전체 PCM이 큐에 들어간 뒤에만 모의 ACK를 보내며, 실패한 ACK는 전송 여부가 불명확하므로 재전송하지 않고 해당 모형 세션을 오류로 표시한다. 이때도 전역 STOP으로 대기 데이터를 버릴 수 있다. ARM 시험은 장문 패킷의 대기·재개, 독립 STOP과 같은 번호 재시작, ACK 실패와 정리를 포함한다. 실제 메시지 바이트 파싱, TLS 전송 실패 경계, 재생 완료 및 기기의 오디오 우선권을 검증한 것은 아니다.

ACK callback은 정확히 1일 때만 성공이다. 다른 반환 뒤에는 출력 진입을 차단하며 이미 OS가 수락한 버퍼에는 적용되지 않는다. 단독 안내가 한 블록보다 짧으면 현재 모형은 ACK 후 그 부분을 재생하지 않고 대기한다. 기존 PC `AudioMixer.tick`은 최초 큐 후 20ms에 모자란 샘플을 0으로 채우지만, 이 수치는 PC 정책이며 실폰·OEM이 요구하는 한계가 아니다. 제품 적용에 앞서 시간·STOP 경계 및 기존 음향 우선권 근거가 필요하다.

선택형 `i30_trial_channels_render_tail`은 호출자가 등록한 deadline 이후에만 짧은 안내를 0으로 채우는 격리 정책이다. 실제 타이머는 제공하지 않는다. 한 번 등록한 deadline은 busy/error에 교체되지 않고 수락, 안내 STOP 또는 세션 교체 때 폐기된다. 일반 블록과 같은 합산 및 티켓 코드를 쓰며 부분 미디어는 소비하지 않는다. ARM 모의 시험은 deadline 전·후, busy/error 재시도, 3 스테레오 프레임과 나머지 0, 부분 미디어 보존, 같은 세션 번호 재사용 때 이전 deadline 미적용을 확인한다. 완전 블록은 별도 참조식으로 전체 바이트를 대조했다. 이는 실폰의 허용 지연이나 WaveOut 소유권 보장이 아니다. 폰 음원과 승인된 호스트 재생 증거가 없으므로 계속 연구 브랜치에만 둔다.

## CE guidance-only 첫 접점

`--guidance-trial`은 기본 off이며 `--device-build`에서 거부한다. 격리 virtual LCD, TLS, 영상과 WaveOut 설정을 요구하고 출력 경로에 `-guidance-trial` 접미사를 붙인다. Discovery는 USB 음향과 playback 모두 가능할 때 안내 6만 광고하며 system 7은 광고하지 않는다. TLS의 별도 guidance 수신 버퍼와 projection receive dispatch에서 OPEN/SETUP/START/DATA/STOP/CLOSE를 연결했다. PCM은 기존 WinCE WaveOut lease에 내보내고 실패하거나 focus가 없으면 ACK 없이 세션을 실패시킨다. 오디오 중재가 확인되지 않아 미디어 STREAMING 중 안내 DATA는 **실패**하며, 이는 해당 실험 세션 전체를 끊으므로 사용 가능한 제품 동작이 아니다. 또한 미완성 블록은 ACK 후 STOP 때 버려지며, OS가 이미 받은 PCM은 이 STOP으로 회수할 수 없다. 후방·전화 실제 선점과 두 음원의 동시 재생은 미검증이다. 따라서 실기 및 A002에는 적용하지 않는다.

ARM wire fixture는 실제 projection receive 루프에서 안내 OPEN→SETUP→START→DATA→ACK→STOP→CLOSE→GOODBYE를 실행하고 모의 WaveOut 기록을 확인한다. 별도 부정 대조는 잘못된 순서, 미디어 STREAMING, 포커스 외 화면, WaveOut busy, 같은 session 재시작 및 release 시 정리를 확인한다. 모의 WaveOut 성공은 호스트/차량 가청 출력이 아니다. `test_guidance_build_guard`는 장치용 및 비격리 빌드 거부를 확인한다.

예시 시험: `PYTHONPATH=src;tools;tests`에서 `python -B -m unittest test_ce_audio_preemption.AudioPreemption.test_guidance_trial_real_projection_wire_dispatch test_ce_audio_preemption.AudioPreemption.test_trial_guidance_service_descriptor_bounds test_ce_audio_preemption.AudioPreemption.test_native_pcm_and_focus_after_stock_preemption test_ce_audio_preemption.AudioPreemption.test_wave_retries_pending_closes_without_acquiring_or_touching_active_leases test_guidance_build_guard test_guidance_services`. 실제 빌드에는 `tools/build_ce_usb.py --virtual-lcd-bench --audio-playback --guidance-trial` 및 로컬 GNU ARM·ROM exports·BearSSL·h264bsd 경로가 필요하다. 출력 DLL과 `abi.json`의 해시는 시험마다 기록한다.
