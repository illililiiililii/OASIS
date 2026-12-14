# Astra 인계

609b07f 기반 실제 WinCE 가상폰 15회 및 상세 진단 후속은 [Astra 지시서](HANDOFF_609B07F.md), [WinCE 비교](WINCE_609.md), [DSP](DSP_609.md), [USB 대기 후방](P0_USB_IDLE_609.md)에 있다. 실기 설치 HOLD를 유지한다.

8058727의 후방 화면 잔여 지연은 [독립 재분석](REAR_8058727_INDEPENDENT.md)에 기록했다. 첫 화면 관찰 구간은 재현됐지만 UART 파일 가시성으로는 실제 표시권 반환이나 USB·TLS·디코더 비용을 분리할 수 없다. 정수 및 연구용 제한 NEON의 격리 변환 실험은 [별도 보고서](../arm-integer-optimization/README.md)에 있다.

`fc13ee7`에서 별도 연구 worktree를 만들고 기존 자료 및 소스 경로를 확인했다. ACK는 작업 완료 후 전송되고, 모의 ARM 시험에서 디코드가 계측 구간 중 가장 컸다. 실제 10~20초 원인은 미확정이다. [ACK](ACK_ANALYSIS.md), [병목](BOTTLENECKS.md), [기준](BASELINE.md)을 먼저 확인한다.

다음 순서: (1) 기존 WinCE 세션 및 USB 소유자와 충돌하지 않는 시간 확보, 동일 fixture 및 모드별 정확한 설정·해시 고정; (2) [현재 계측](INSTRUMENTATION.md)의 누락 경계를 추가하고 게스트에서 OFF/ON 오버헤드 측정; (3) 로컬 디코드, 무출력, YUV 출력, USB/TLS 및 VID IOCTL을 각각 분리; (4) 각 모드 3회 이상 표시·ACK·유실·CPU/RAM 분포와 guest/host 독립 시계를 기록한다. 실제 DSP 사용 여부 및 드라이버 completion을 별도 검증한다.

Max Unacked 2/3은 규약과 버퍼 소유권 검증 후에만 격리 시험한다. 메모리 증가, 유실, ACK 역순, 소유권 오류 시 중단한다. ACK 정책·DSP 소유권·카메라 우선권·복구 정책 변경은 이 연구에서 하지 않았다. OEM/TLS 검증 유지, 실기 설치 HOLD, RC6 및 main 병합 금지. 원본 작업 트리의 미커밋 문서를 보존한다.

미완료: 메시지 조립·처리·ACK의 진단 추적은 구현했지만 USB 첫 호출부터의 완전한 프레임별 단계 계측과 모드별 실행 스크립트는 아직 없다. 로깅 오버헤드의 실제 게스트 측정, 화면 표시 모드 비교와 10~20초 원인 확인도 미완료다. Astra의 WinCE 게스트 실행을 확인해 별도 게스트를 시작하지 않았다. 실기 DSP·드라이버 소유권은 확인되지 않았다. 이 자료는 완료된 전체 성능 보고서가 아니라 후속 계측을 위한 부분 인계다.

2026-12-14 후속: [FFmpeg 독립 반복 및 손상 시험](FFMPEG_INDEPENDENT.md), [FAT 검증](../fat-storage-validation/README.md), [검사기 합성 미탐](../fat-storage-validation/CHECKER.md). FFmpeg 결과의 방향은 Astra와 같으나 호스트 성능이다. AV 읽기와 체인 순회의 상관은 재확인했으며 CE와 에뮬레이터의 지연 분리는 미해결이다. 이 AV 부팅 정체를 AA 가속 모드의 10~20초 원인으로 혼동하지 않는다.

2026-12-14 `43a0f44` 후속: [NEON 커널 검증](../neon-kernel-validation/README.md)은 안전성 미확보로 판정한다. 정수 FFmpeg와 h264bsd의 동일 12 AU 3회 ARM 대역 재실행에서 h264bsd DD의 처리율은 1.40/1.22/1.51, FFmpeg 스칼라 UYVY는 1.16/1.20/3.25, 스칼라 I420은 1.36/1.40/3.75 ACK/s였다. [원본](RAW_LOGS/scalar43-independent.jsonl), [실행별 통계](RAW_LOGS/scalar43-independent.csv). 호스트 부하가 크게 흔들려 이 세션으로 속도 우열을 확정할 수 없다. 모든 세션 12 ACK 및 대역 표면 기준 비교를 통과했다. 실제 화면 FPS, 실기 NEON 속도, USB→LCD 전체 추적과 10~20초 원인은 미확인이다. 추가 WinCE 인스턴스는 Astra의 실행을 확인해 시작하지 않았다.
