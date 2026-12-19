# OASIS A007 · USB 안내 공백 후 첫 블록

[결과](audio.json) · [실행 코드](../../../../tests/oasis36_continuous.py)

A007 설치본 SHA-256 33ca8c56…에서 오디오 두 채널을 열고 첫 혼합 블록 뒤에 터치 지연과 여덟 영상 프레임을 거친 다음, 음악과 안내를 각각 40ms 또는 80ms로 보냈다. 두 경우 모두 2번째 쌍의 첫 스테레오 샘플이 (16004, -16004)였다. 기대값은 25% 음악과 16→48kHz 보간 안내를 합한 (8097, 95)다. 안내가 먼저 도착하거나 연속 재생 중인 모든 경우에 같은 현상이 있다는 의미는 아니다.

ce_aa_projection.c의 pump_shared_audio는 기존 마감 시각이 지난 경우 새 20ms 패킷에만 최대 60ms 동안 먼저 도착한 음악을 보류했다. 추가 빌드 옵션 --pair-multiblock은 40·80ms 패킷도 오프셋 0이며 큐가 빈 첫 블록에서만 같은 처리를 한다. 진행 중인 재시도, 안내 선착, 비활성 안내, 무음 상대 채널에 대한 기존 탈출 조건과 USB 크레딧은 그대로다. 입력이 끊긴 뒤 음악만 오는 경우 첫 블록에 최대 60ms 지연이 생길 수 있다.

- A007과 같은 --device-build --runtime-acceleration --night-sensor --audio-playback --audio-capture --aoa-manufacturer Hyundai --directdraw-output --neon-bgra-opt-in --video-worker --usb-guidance --playback-four --join-20 --bounded-exit --return-probe 조합에 --pair-multiblock만 추가해 astra35/pair36-worker로 분리했다. A007 보관본과 USB 내용은 그대로다. 빌드 시 기존 ARM libc wchar_t 4/2바이트 경고가 있어 실제 OS에서 동작 확인이 더 필요하다.
- PYTHONPATH=src;tools;tests 환경에서 python -B tests/oasis36_continuous.py 2, 이어 --gap80도 실행하면 기존 DLL은 샘플 불일치로 중단한다. 각각 --revised를 추가한 시험은 모두 통과했다. python -B tests/oasis36_continuous.py 4300 --revised 결과 12,900쌍, 채널별 응답 합계 25,801, 음악 단독 복귀 포함 30,101블록을 모두 대조했다. 첫 장기 시험에서 PC 시험기의 90초 ARM 실행 한도에 걸려 장시간 시험만 별도 호스트 한도를 사용했다. 펌웨어 타이머는 변경하지 않았다.
- 합성 음원과 임시 인증서로 실제 DLL의 TLS·AAP·믹서를 실행했다. 영상 8·9 사이에 오디오를 집중시켰고 602.02초는 PCM 길이다. WaveOut 대역은 즉시 수락하므로 실시간 동시 스트리밍, OS 정체, 스피커, 차량 경고·통화가 검증된 것은 아니다. STOP은 이전 대기 음원을 폐기하므로 마지막 패킷 크레딧 직후에 STOP을 보내면 남은 블록이 사라질 수 있다. 연속 시험은 마지막 블록이 소비된 뒤 STOP을 보냈다. 후진·통화 중단에 반해 강제로 잔여 음원을 재생하지 않는다.
