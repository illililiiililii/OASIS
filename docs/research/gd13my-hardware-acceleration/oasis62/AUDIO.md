# OASIS 62 · 음악 재생 상태와 실제 수신 경로 분리

## 실폰 및 PC 관찰

2026-12-23 08:37~08:39 KST. 기존 전용 호스트 도구로 삼성폰 USB 일반 모드를 확인했다. 이미 허가된 단말의 Android 오디오 서비스에서 STREAM_MUSIC의 Devices 항목은 speaker, 현재 USAGE_MEDIA started 1개, 미디어 포커스 GAIN 및 loss none 1개였다. AA 세션 전의 표본이다. 전화기 자체 스피커의 가청 출력, 앱 이름, 재생 곡이나 A2DP 전송을 판정하지 않았다.

Windows의 [AudioPlaybackConnection 검사](../../../../tools/oasis60_audio_sources.ps1)에서 열거 1, 활성 1, 활성 및 페어링 동시 충족 0이었다. 이 수치만으로 어느 기기가 실제로 연결됐는지 알 수 없다. 익명 장치를 연결하거나 페어링하지 않았다. 우선 시험폰과 수신기의 연결 확인이 필요하며 별도 장비 구매를 전제하지 않는다.

## 이전 후보 재대조

|원본|광고 및 SETUP|미디어 START|음악 DATA|AAC 복호|비영 WaveOut|
|---|---|---:|---:|---:|---:|
|[60 pauseB](../oasis60/results.json)|4 및 4|1|1246|1246|1258|
|[60 fifoA](../oasis60/results.json)|4 및 4|1|251|120|123|
|[61 dspB·joinedD·backE·traceF·ownerH·coreI](../oasis61/results.json) 각각|4 및 4|0|0|0|0|
|60 guideD·61 guideA 각각|음악 채널 미광고|0|0|0|0|

미기록 누적 계수는 해당 구간의 관측 0으로 표시했다. 61은 처음 네 실행 외에 두 실행에서도 OPEN과 SETUP 이후 음악 START가 관찰되지 않았다. 따라서 이 여섯 실행으로 음악 재생 중 영상 공백이나 AAC 복호 후 재합류를 검증할 수 없다. 60 fifoA는 이미 노출된 권한 철회 구간이 있어 131건 차이를 바로 유실 또는 송신 측 장애로 해석할 수 없다. WaveOut은 혼합된 블록 단위이므로 AAC 프레임 수와 일치할 의무가 없다.

집계기 검증으로 저장된 익명 이벤트에서 마지막 progress58까지를 재생했다. traceF와 ownerH는 각각 wire4=2, AAC=0, pauseB는 wire4=1,251, AAC=1,246, 음악 승인=1,247, 비영 출력=1,258, guideD는 모두 0이었다. 실제 단말 동시 표본과 구분한다.

## 읽기 전용 동시 표본

[수집기](../../../../tools/oasis62_audio.py) · [가상 입력 회귀 시험](../../../../tests/test_oasis62_audio.py). 시험폰이 연결된 PC에서 해당 가상 CE 세션의 인증과 첫 progress58이 기록되고 안정적으로 진행하는 중에 한 번 사용한다. 예시의 실행 폴더는 현재 세션으로 맞춘다.

```powershell
& $py -B tools/oasis62_audio.py --trial "$w/route1/events.jsonl"
& $py -B -m unittest test_oasis62_audio
```

- 기존 56 검사기로 단일 Samsung accessory를 확인하고 ADB 구성 파일 세 개의 해시를 검사한다. 전용 5056 포트가 사용 중이거나 최근 이벤트가 없거나 인증 전·세션 종료 상태면 중단한다. 폰으로 보내는 명령은 제조사 확인과 Android 오디오 덤프 조회로 한정했다. 입력·재생·음량·USB 모드·페어링을 변경하지 않는다. 호스트 서버는 표본 종료 시 해제한다.
- 원본 덤프는 메모리에서 필요한 필드만 집계한다. 단말 식별자, 트랙, UID, 패키지·클라이언트 이름과 원문을 기록하지 않는다. Android의 현재 Devices만 사용하며 볼륨 기록의 Current 목록, 포커스 이벤트 연혁, 백그라운드 중지 플레이어는 제외한다. 해석되지 않은 항목은 null 또는 빈 목록이다. 기종과 OS 버전에 따라 형식이 다르면 미확인으로 둔다.
- before/after의 event_s는 마지막 CE 이벤트의 호스트 경과 시간, progress_s는 해당 누적 계수의 갱신 시각이다. 약 6초 간격 progress58 사이에 두 표본이 잡히면 동일 값일 수 있다. duration_ms는 오디오 조회 소요 시간이다. 진단 트래픽 자체가 같은 USB 연결을 공유하므로 지연 측정 기준선에서 분리한다.
- wire4는 암호화된 음악 채널의 완결 메시지 총수이며 OPEN·SETUP도 포함한다. aac, music_ack, wave, guide, overload는 각각 CE 복호·음악 승인 송신·비영 출력·안내 DATA·혼잡 손실 누적 수다. 영상은 video와 video_ack로 대조한다. 재생 표시는 폰의 active player·포커스와 구분한다. 시스템 음악 경로와 개별 앱의 동적 가상 오디오 캡처가 다를 수 있다. A2DP 실수신, 가청 출력은 수신기에서 다시 확인해야 한다.
- 실차 조작, 실차 설치, 물리 DSP 실행은 수행하지 않았다. 엄격한 인증, ACK 정책, 8초 보호 시간은 그대로 유지한다.
