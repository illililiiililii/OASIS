# RC3 연결 DLL의 디코드·색 변환과 VID1 실패 재생

2026-12-13, 기준 소스 3de4ab5. [기존 RC3 기록](GD13MY_RC3_GATE.md)의 색 변환 명령 수 감소가 전체 경로에 얼마나 기여하는지 별도로 확인했다. [측정기](../../tools/verify_ce_rc3_stage_cost.py)는 DLL 해시와 ABI를 검사하고 ARM 함수를 Unicorn으로 실행한다. 실기, WinCE 전체 시스템, USB와 TLS, 그래픽 드라이버는 실행하지 않는다.

## 입력과 재현

```powershell
. ../Ops/Enter-GD13MY.ps1
$env:PYTHONPATH = "$pwd/tools;$pwd/src"
$base = 'C:/Users/Admin/astra27'
& $env:GD13MY_PYTHON -B tools/verify_ce_rc3_stage_cost.py "$base/rc28b/device" "$base/rc3/release" --rom-exports ../Tools/phase1-rom.json --rounds 12 --cpu 2
```

|대상|SHA-256|
|---|---|
|RC2 i30usb.dll|705b7a19607718f7417948f95e6d580c6863f3656f7bd55ad5067b3cb0d4cafa|
|RC3 i30usb.dll|48a51f126a27b0cfef2b45ebfcdec41fbe39a22e897c552432d7516631bb02fa|
|연속 Baseline 800×480 4장, 30 fps 설정, 1,500 kbps 목표|bec898abb65eb361a708c4eca942863b6c6664d99d827a4585adfa874d1cadcf|
|GDI에 전달한 BGRA 4장 연결|084cb47ef1dfb7a4cd5787e7207771292bad0bee094e035b2f280aa453314da8|

두 빌드 모두 S 모드를 열어 i30_video_push에 같은 패킷을 보냈다. 각 프레임의 I420 576,000바이트를 FFmpeg와 대조했다. planar 콜백이 0을 반환해 GDI 경로로 진행한다. StretchDIBits 인수에서 top-down 32비트, 800×480, SRCCOPY, 1,536,000바이트/장, 알파 255, 두 버전의 전체 BGRA 일치를 확인했다. 모의 GDI는 전송 높이를 반환하므로 드라이버 대기와 LCD 표시 시간은 미측정이다. 30 fps로 모두 표시할 때 GDI 입력량만 46.08 MB/s다.

## 측정 결과

i5-1235U 논리 CPU 2에 시험 프로세스만 고정했다. 각 버전을 한 번씩 예열하고 순서를 번갈아 12회 실행했다. h264bsdDecode와 변환 함수 진입·복귀에만 측정 훅을 달았다. 4장별 총 시간을 4로 나눈 값의 중앙값이며 단위는 호스트 ms/장이다.

|범위|RC2 경과 시간|RC3 경과 시간|RC2 스레드 CPU|RC3 스레드 CPU|
|---|---:|---:|---:|---:|
|h264bsdDecode, 패킷별 5·1·1·1회|384.23|352.63|191.41|164.06|
|h264bsdConvertToBGRA → i30_bgra_blocks|37.42|25.02|17.58|15.63|

호스트에서 색 변환 중앙값은 33% 감소했다. 측정 범위가 RC2 19.3–65.4, RC3 17.3–54.1 ms로 겹친다. 고정하지 않은 별도 10회에서는 36.95→37.62 ms였다. 스레드 CPU는 15.625 ms 단위로 양자화된다. 동시 부하, 명령 변환과 스케줄링 영향으로 디코더 자체의 속도 향상이나 실기 FPS를 결론 내릴 수 없다. 두 주요 단계 중 h264bsd가 90% 이상이므로 색 변환만 개선해도 제어 메시지 지연은 남는다. RC3 현장 빌드의 상세 출력 카운터가 꺼져 있어 기존 합산 로그에서 GDI 시간을 역산하지 않았다.

## 중간 실패의 출력 정확성과 자원

[기존 DMB 요청 대조](GD13MY_RC3_DSP.md)를 보완해 RC3 X 모드로 위와 동일한 움직이는 영상의 두 번째 DECODE에서 각각 DeviceIoControl 실패와 상태 오류를 주었다. 실패한 입력에는 새 모의 영상을 쓰지 않았다.

- 첫 장만 모의 VID1의 UYVY 768,000바이트가 FFmpeg 기준과 일치했다. 실패한 두 번째 장과 이후 두 장은 h264bsd가 복구한 I420이 각 기준 프레임과 일치했다. 누락, 중복, 직전 표면 재표시가 없었다.
- 매번 ALLOC 두 번, INIT, DECODE 두 번까지 관측했다. 완료 여부가 불명확하므로 버퍼 2개와 장치·점유권이 격리됐다. 일반 힙 할당은 0개로 돌아왔다. 같은 프로세스에서 재개해도 VID1을 다시 호출하지 않았고 첫 장은 소프트웨어 기준과 일치했다.
- 실제 DSP 연산, 즉시 DMB 재획득, 프로세스 밖 소유권 배제와 후방카메라 선점까지 증명하지 않는다. 격리 상태에서 강제 FREE를 추가하지 않는다. VID1은 실험으로 제한한다.

로컬 C:/Users/Admin/astra27/rc3/ 원시 기록은 stage-cost-affinity.json (12회, 57419a276cb60214c47f58aa468474a76d8b0b633a821aae7cfb235f9a2f6d94), stage-cost-failure.json (실패 재생 추가 후 1회, 24939fcac826e961ca408aff9d2ffe8a0d5a0a988f381445985c960fd0ef4882)이다. 시험용 가상 힙은 32 MiB 연속 할당기여서 초기 12회 시도에서 소진됐다. 현재는 매 회차 정상 종료와 잔여 할당 0 확인 뒤 사용 구간을 초기화해 재사용한다.

## 4세대 비교 후 단일 슬롯 PC 실험

[4세대 영상 큐 분석](../research/standard-gen4-gd/video.md)에서 디코드 대기를 수신 스레드와 분리하는 방식만 참고했다. [빌더](../../tools/build_ce_usb.py)에서 `--video-worker`를 지정하고 런타임 S를 선택할 때만 사용한다. PC 시험 경로 C:/Users/Admin/astra27/rc3/stage-worker/i30usb.dll SHA-256은 `357def919b63a2c630d58f7cefa6a0a281004f3507cf6e5f4f91da1a6995543e`이다. 설치용 APP에는 넣지 않았다. 실기 빌드, 상세 가속 계측, 런타임 모드 누락, 전용 LCD 시험, 설정만 빌드하는 다섯 경우가 거부되는 것을 확인했다.

```powershell
$deps = "$env:LOCALAPPDATA/i30-gd13my/aare-build"
& $env:GD13MY_PYTHON -B tools/build_ce_usb.py "$base/rc3/stage" --compiler $env:GD13MY_HOME_CC --bearssl-source "$deps/bearssl-0.6" --h264-source "$deps/h264bsd" --rom-exports ../Tools/phase1-rom.json --runtime-acceleration --night-sensor --audio-playback --audio-capture --video-worker
& $env:GD13MY_PYTHON -B tools/verify_ce_video_worker.py "$base/rc3/stage-worker" --rom-exports ../Tools/phase1-rom.json --baseline "$base/rc3/release"
```

[검사기](../../tools/verify_ce_video_worker.py)가 같은 ARM 주소 공간에서 TLS 소유자와 작업자 레지스터·스택을 분리하고 전환 지점을 고정했다. 수신 함수, CE 이벤트와 GDI는 대역이다. ARM 세션 함수, H.264 해독·색 변환, ACK 생성은 DLL의 코드다. 마이크와 오디오 재생은 끄고 포커스 요청의 정상 거절 응답(3)을 확인했다. 매 프레임을 포인터로 넘긴 후 수신 버퍼를 덮어써 조기 재사용을 확인했다.

|사례|관측|
|---|---|
|RC3 동기식 대조|표시 → ACK → PONG → 포커스 응답, 4회|
|단일 슬롯 정상|PONG → 포커스 응답 → 표시 → ACK, 4회. 대기 중 receive가 전달받은 poll로 완료를 회수했다.|
|다음 입력 조기 도착|동일 순서와 4장 전체 BGRA 일치. 직전 작업 회수 후 다음 프레임을 전달했다.|
|진행 중 포커스 철회|작업은 종료했고 표시 0, 첫 표시 통지 0, ACK 1이었다.|
|작업 시작 전 GOODBYE|종료를 먼저 인식해 작업자를 회수했다. 표시와 ACK가 없었다.|
|CreateThread 실패 및 두 번째 익명 이벤트 생성 실패|각각 기존 동기식 순서로 복귀하고 4장 전체가 일치했다.|

완전 재생 5건 모두 위 BGRA 해시와 같고 첫 표시 콜백은 세션당 한 번이다. 세션 종료 시 시험 힙 할당과 작업자 전용 핸들이 남지 않았다. 프로세스 수명 RenderPending 이벤트는 별개다. 완료 전에는 프레임 크레딧을 늘리지 않으며 원래 세션 소유자만 응답한다. 이 실험에서는 진단 구조체를 디코더에 연결하지 않아 디코드 세부 수치를 생산하지 않는다.

순서 시험은 실시간 지연 측정이 아니다. 다음 영상이 너무 일찍 도착하면 이전 작업을 기다리는 동안 새 메시지 수신이 일시 중단된다. 종료 때는 디코더와 코드를 사용 중인 작업자가 끝날 때까지 회수하지 않는다. GDI 드라이버 자체가 멈추면 전체 종료 지연 상한이 없다. 실제 USB, WaveOut, 네이티브 창의 카메라 선점, WinCE 스케줄링·실제 지연과 장시간 자원 안정성은 별도 검증 대상이다. 이 실험으로 실기 설치나 DSP 기본값 변경을 승인하지 않는다.
