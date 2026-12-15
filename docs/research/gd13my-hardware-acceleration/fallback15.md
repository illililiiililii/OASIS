# VID1 실패에서 정수 FF10으로 전환하는 격리 시험

2026-12-15. ARM PE + Unicorn + CE API 대역. WinCE 게스트와 실기 DSP 결과는 이 문서의 시험에 포함되지 않는다. RC5 설치본, 원본 드라이버, 인증 정책, ACK 수 및 순서에는 변경이 없다. 실기 배포 금지.

## 구현과 한계

[빌드 도구](../../../tools/build_ff10.py)의 fallback15, fallback15g는 임시 소스 트리에서만 생성된다. [FF10 접합 코드](../../../tests/ff10_ce.inc)는 I30_DEVICE_BUILD, I30_VIDEO_WORKER 구성을 거부하며 정수 FF10 DLL과 동기 디코딩만 사용한다. 두 빌드 모두 가속 설정 X에서만 VID1을 시도한다. i30_dsp_video_push → fallback → software_fallback → ff10_decode 순서를 유지한다. VID_INIT의 BOOL 또는 별도 상태가 실패하면 기존 드라이버 계약대로 장치·점유 핸들과 불확실한 버퍼를 격리한다. 재사용·강제 해제·가짜 완료 처리를 하지 않는다. 따라서 반환되지 않은 VID 메모리와 핸들, DMB와의 공존은 실기 승인 차단 사유다.

- DSP 설정에서는 기존 코드가 UYVY만 받아서 정수 FF10의 I420 출력이 GDI로 밀릴 수 있었다. 이번 격리 빌드는 FF10 동기 송신자가 자체 평면을 제공하는 경우에만 I420 태그를 추가 허용한다. 기존 복사 메시지 안에서 스트라이드를 검증해 Y, U, V 행을 576000바이트의 연속 패킷으로 합친다. 기존 DD 공급자는 이를 768000바이트 UYVY로 변환한다. ARM에서 CPU 색 변환과 복사가 남는다. DSP에서 DSS로 직접 DMA가 확인된 결과는 없다.
- fallback15는 16KiB 이하의 분리된 파라미터 세트를 첫 AU 앞에 모은다. 기존 DSP 이력은 여러 AU가 붙은 한 덩어리이므로 VCL이 든 이력은 h264bsd로 일괄 재생한다. FF10 첫 그림 이후 참조 연속성을 잃으면 오류 상태를 고정하고 참조 정보 없는 P 슬라이스를 다른 디코더에 넘기지 않는다.
- fallback15g는 [이력 인덱스](../../../tests/replay_fallback15.inc)에 길이 4개와 카운터·일괄 처리 표식 2개를 추가한다. 추가 크기는 24바이트다. 이미 저장 중인 압축 이력을 재사용한다. IDR에서 길이 목록을 새로 만들고 합계와 경계를 검증한 뒤 완료된 AU를 하나씩 숨김 상태로 FF10에 전달한다. 실패한 현재 입력만 표시한다. 5개 이상이거나 경계 보장이 안 되는 경우 기존 h264bsd 일괄 처리로 돌아간다. 4개는 시험 범위 제한이며 지연 허용 기준이 아니다. 동기 재생이 제어 메시지를 막을 수 있어 실기 배포는 보류한다.

## 재현

Repo에서 Ops 환경과 tools, src를 PYTHONPATH에 설정하고 GD13MY_PYTHON으로 실행한다. 빌드 대상 폴더가 비어 있을 때만 tools/build_ff10.py fallback15 또는 tools/build_ff10.py fallback15g를 실행한다. 테스트는 환경 변수 GD13MY_FALLBACK15를 각각 지정하고 tests/verify_fallback15.py를 실행한다. 테스트 인증서는 임시 로컬 인증서다. 바이너리와 키는 저장소에 올리지 않는다.

| Workspace/accel11-usb 하위 isolated-field-diagnostic-batch | i30usb.dll SHA-256 |
|---|---|
|fallback15|89ec230aec5a1a96c16d0cfefa8a68ed41bcfd1cc03cbd597de189b380d77843|
|fallback15g|31cf3722e8bf4d77711be386453aa798d8b7864fe11944c781fc2fddc9776167|

공통 i30nav.dll SHA-256은 bbee8173ddccb2fd0e8605d35ca0f01d466c2e74b522decbcc68656bb847a28e. i30sf9.dll과 i30ddraw.dll은 기존 verify_ff10 / measure_ce_ffmpeg 정적 해시를 확인한다. 기존 컴파일 경고가 남으며 이 빌드는 SDK/코덱 재배포 또는 실기 호환 승인을 포함하지 않는다.

## ARM 결과

[시험 코드](../../../tests/verify_fallback15.py). 아래 표의 각 행은 양쪽 빌드에서 개별 검사했다. VID1 핸들과 메모리, 초기화 및 디코드 응답은 시험 대역에서 제공한다. 실제 ARM USB 처리, 테스트 TLS 인증, 터치, FF10 PE, DD 공급자 PE, 포커스 회수와 종료를 사용한다. 정상 종료 뒤 소프트웨어 힙과 표면 대역 객체를 검사하며 격리한 VID 토큰은 별도다.

| 사례 | ACK | fallback15 | fallback15g |
|---|---:|---|---|
| INIT BOOL 거부 | 12 | FF10 12 | FF10 12 |
| INIT BOOL 참, 상태 1 | 12 | FF10 12 | FF10 12 |
| SPS와 PPS 별도 송신 후 INIT 거부 | 14 | FF10 12 | FF10 12 |
| INIT 거부와 6번째 표면 잠금 중 선점 | 12 | FF10 11 | FF10 11 |
| 3번째 DECODE 실패 | 12 | h264bsd 10 | FF10 10 |
| 5번째 DECODE 실패 | 12 | h264bsd 8 | FF10 8 |
| 6번째 DECODE 실패 | 12 | h264bsd 7 | h264bsd 7 |

- 앞 네 조건은 빌드당 50 ACK, 47개 I420 해시와 변환 후 UYVY 해시가 독립 호스트 디코드 참조와 일치한다. 선점 시 보이는 그림 한 개가 줄며 이전 표면은 변경되지 않았다. 소프트웨어 힙 최고값은 5464648 / 5464672바이트다. 전체 RAM 수치가 아니다.
- 뒤 세 조건의 실패 전 2·4·5장은 ARM이 실제 제출한 압축 바이트를 호스트 FFmpeg로 처리해 가상 출력 버퍼에 쓴 것이다. DECODE 실패 이후 FF10은 동일 스트림의 호스트 I420 및 UYVY 해시, h264bsd는 전체 소프트웨어 대조군의 같은 번호 GDI 해시와 비교했다. 숨김 재생에 따른 추가 ACK·중복 표시가 없었다.
- ce.stress_frames(30,12,motion=True)는 이 PC에서 전부 I 그림이었다. 이 결과로 참조 복원을 주장할 수 없다. 별도 predictive()는 프레임의 강제 타입을 지우고 800×480, 30Hz, Baseline, 첫 IDR 뒤 P 11개를 NAL과 독립 복호 결과 양쪽에서 확인한다. 각 AU의 SHA-256 바이트를 이어 다시 SHA-256을 구하면 초기 시험은 93506649b1a3d0da66cbc145655ad02063d74df7dd5111065a810ed261813034, 참조 복원 시험은 d09005e0cebbbaf434d6a1ff6d8ea9b28c3e4a0963f296b8e253fbebc671c270이다. 30Hz는 입력 설정이며 실측 FPS가 아니다.

추가 시험은 GD13MY_FALLBACK15=fallback15g에서 tests/verify_fallback15.py burst로 실행했다. 게스트와 CPU 경쟁을 피하려고 중지한 첫 실행은 재개 후 Unicorn의 90초 경계에서 중단돼 무효 처리했다. 다른 게스트가 종료된 뒤 새 프로세스에서 예측 스트림 12장을 여섯 번 연속 송신했다. 초기화 거부 후 같은 AA 세션에서 72/72 ACK, 72/72 I420 및 UYVY 해시 일치, 최고 힙 5464672바이트, 종료 후 소프트웨어 할당 잔여 0건을 확인했다. 30Hz 기준 원본 재생 시간은 2.4초에 불과하므로 장시간 안정성 시험으로 계산하지 않는다.
