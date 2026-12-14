# 병목 및 미확인 가설

확인된 비용: 기존 Unicorn 격리 시험에서 동기 기준 `h264bsdDecode`는 장당 호스트 평균 116.26 ms, TLS 수신 20.53 ms, BGRA 15.03 ms, USB read_link 4.99 ms다. 서로 중첩을 제외한 호스트 계측이며 게스트 시간, 실기 시간 또는 표시 완료 시간이 아니다. 이 실험의 가장 큰 계측 구간은 디코더다. 재현 입력과 명령은 [trials](../gd13my-hardware-acceleration/trials.md)에 있다.

확인된 직렬 구조: [ACK 분석](ACK_ANALYSIS.md). 완료까지 반환하지 않는 단일 크레딧은 여러 프레임을 동시에 진행하지 못하게 하나 실제 지연 기여량은 미측정이다.

추적 대상: `src/ce/experiments/ce_dsp_video.c` `i30_dsp_video_push` → `start` → `ioctl_call`(동기 `DeviceIoControl`, VID_INIT/VID_DECODE), 오류 또는 표시 실패 → `fallback` → `stop` → 저장 이력 소프트웨어 재생 → 현재 패킷 소프트웨어 디코드. 이것은 중복 연산이 가능한 조건부 경로이지 실제 관측된 10~20초 지연의 확정 원인이 아니다. `software_only` 설정 뒤 동일 인스턴스에서 반복 초기화하지 않는다. 새 세션·새 인스턴스는 별도 계측해야 한다. 비정상 완료에서 드라이버 버퍼는 격리되며 소유권 불명이다. 호출별 대기, 드라이버 내부 타임아웃 및 자원 점유는 미측정이다.

`can_restart`에는 IDR과 이전 SPS/PPS가 필요하다. 미충족시 해당 경로는 대기를 계속하는 대신 폴백한다. 스트림 시작 지연이나 이후 새 IDR 도착까지의 실측은 없다. `video_worker`의 250 ms 이벤트 대기는 유휴 폴링 상한이지 프레임당 250 ms 지연의 증거가 아니다. 종료 대기는 상한이 없지만 정상 재생 지연으로 단정할 수 없다.

기존 [VID1 fixture 시험](../standard-gen4-gd/implementation.md)은 FFmpeg가 장치 출력을 대체했다. 실제 DSP 완료, 버퍼 반환, 자원 충돌, 화면상 프레임 중복 및 표시 타임아웃은 미확인이다. 느린 모드별 동일 입력의 시간 분해가 확보되기 전에는 10~20초의 함수·원인을 확정하지 않는다.
