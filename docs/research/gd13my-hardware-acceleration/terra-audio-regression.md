# OASIS 음악·안내 오디오 독립 대조 벡터

`tests/test_terra_pc_pcm_oracle.py`는 20ms의 48kHz stereo 음악과 16kHz mono 안내 정현파를 생성한다. 좌 400Hz/우 700Hz 및 안내 1200Hz를 각각 공급해 기존 PC `AudioMixer`의 출력 두 채널을 매 샘플 참조식과 비교한다. 안내 시 음악 25%, 잔여 duck 뒤 100% 복귀는 **PC 기존 정책**이며 CE 또는 순정 음향 정책으로 확정하지 않는다. 400Hz 동위상 고진폭 입력은 양·음 포화를 확인한다. `close()` 뒤 큐가 비고 무음 새 세션에 이전 PCM이 섞이지 않는지 검사한다. 이는 호출자가 전역 정지를 요청한 모형이며 후방 감지, OS가 이미 소유한 버퍼 취소 또는 실제 차량의 무음을 증명하지 않는다.

재현: `PYTHONPATH=src;tools;tests`에서 `python -B -m unittest -v test_terra_pc_pcm_oracle`. 출력을 메모리 모의 객체에 보관하며 오디오 장치와 WinCE를 사용하지 않는다. Sol의 CE 혼합 구현과 연결한 시험은 별도로 결과와 커밋을 명시해야 한다. 기존 PC WinMM→WASAPI 루프백 `experiment/sol-host-audio-proof` `eab1ae7`와도 별개다.

`test_terra_shared_pcm_oracle.py`는 실험용 C 공통 큐와 16→48kHz 선형 보간기를 호스트 Zig DLL로 실행해 동일 파형을 독립 정수 보간식과 샘플별 대조한다. busy 후 수락, 양·음 포화, 전역 stop 뒤 앱 큐 비움과 무음 재시작을 검사한다. 이 공통 큐의 혼합은 **unity gain**이므로 PC 정책과 달리 안내 중 음악 감쇠 또는 복원을 제공한다고 판정하지 않는다. CE projection 수신 경로·후방 이벤트·OS 버퍼는 아직 시험하지 않았다.

Sol `483391c`의 실제 CE projection 수신 루프를 실행하는 별도 ARM fixture `ce_terra_mix_wire.c`와 `test_terra_ce_mix_wire.py`를 추가했다. 400/700/1200Hz 좌·우·안내 정현파와 400Hz 고진폭 포화 정현파 두 조합의 3840바이트 전체를 독립 선형보간·포화 참조식과 비교한다. 각 경우 안내·미디어 각각의 START/DATA/ACK를 지나 모의 WaveOut 수락을 기록하고, 후방 표면 대역으로 소유권을 잃은 뒤 앱 큐가 비고 쓰기가 더 없으며 포커스와 세션을 재시작할 때 모의 무음 출력에 이전 데이터가 섞이지 않는지 확인한다. 출력은 **unity gain**이고 안내 시 감쇠 및 복원 기능은 이 CE 시험에서 구현·확인되지 않았다. ARM WaveOut 대역은 이미 드라이버에 수락된 샘플을 보관·재생하지 않으므로 실제 후방 선점 뒤 하드웨어 잔여음이 없다는 증거가 아니다.

재현: `PYTHONPATH=src;tools;tests`에서 `python -B -m unittest -v test_terra_ce_mix_wire.CeMixedWaveform` 및 ARM GNU·Unicorn 필요. Python이 임시 헤더에 입력과 독립 기대값을 생성한다. 게스트·오디오 장치·실폰은 사용하지 않는다.

`test_terra_rear_wave.RearWaveOwnership`은 별도 ARM 실행에서 실제 `ce_wave.c`와 공통 PCM 큐를 결합하고 모의 드라이버가 이미 큐에 넣은 헤더를 반환하지 않은 상태를 재현한다. 후방 선점의 앱 큐 정리→WaveOut release 순서를 모형으로 호출했을 때 reset이 `WAVERR_STILLPLAYING`이면 드라이버 소유 PCM과 `I30Playback` 저장공간이 유지되고, 반복 acquire 및 retry는 새 장치를 열거나 버퍼를 해제하지 않았다. reset 실패가 해소된 뒤 retry가 닫고, 새 무음 버퍼가 이전 PCM과 섞이지 않았다. **미반환 버퍼가 안전하게 보존된다는 뜻이지 소리가 즉시 멈췄다는 뜻이 아니다.** 이 시험의 후방 전환 순서는 수동 호출이고 실제 CE projection→실제 드라이버·AMP 경로 전체를 실행하지 않는다. 위 projection wire 시험의 선점 대역과 별개로 판독한다.

## 가상 CE 안내 감쇠 대조

Sol `302d8e8`의 실험 CE 경로에 대해서는 위 `483391c` unity 결과와 분리해 [ARM wire fixture](../../../tests/ce_terra_duck_wire.c)를 실행했다. 별도 Python 정수 참조식은 좌·우 음악 각각을 유효한 안내 프레임에서만 `sample*3/4`로 0 방향 절삭하고 16→48kHz 선형 보간 안내를 더해 S16으로 포화한다. 400/700/1200Hz 좌·우·안내와 고진폭 400Hz 두 조합 각각에서 3840바이트 전부 일치했다. WaveOut busy 후 1ms 재시도 전후 동일 출력, 한 샘플짜리 안내 패킷 두 개의 6프레임 경계, 첫 padding 프레임부터 원래 음악 레벨, 안내 STOP 뒤 음악 전체 복원을 확인했다.

별도 대조에서 단독 짧은 안내를 deadline 1ms 전에 STOP한 뒤 새 미디어가 이전 deadline이나 안내를 물려받지 않으며, 후방 화면 대역으로 포커스를 잃으면 앱 큐가 비워지고 추가 모의 쓰기가 없는 것을 확인했다. 모의 WaveOut이 이미 수락한 버퍼나 실제 후방 스피커 잔여음에 대한 보장은 없다. `test_terra_shared_pcm_oracle.SharedPcmOracle`은 기본 큐의 unity 기대값으로 따로 유지된다. `PYTHONPATH=src;tools;tests`에서 `python -B -m unittest -v test_terra_shared_pcm_oracle.SharedPcmOracle test_terra_duck_wire.CeDuckingWaveform`: 3개 테스트 통과, 두 정현파 조합 각각 ARM 실행. 실제 폰·게스트·스피커 미사용, 실기 설치 HOLD.

The integration branch subsequently matches PC media gain at 1/4. The original 3/4 result belongs to 302d8e8 only. The integration tests use revised sample oracles.
