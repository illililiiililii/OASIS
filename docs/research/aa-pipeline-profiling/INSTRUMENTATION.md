# 계측 현황과 설계

609b07f 병합 후 CE 격리 빌드에는 기존 버퍼 추적 외에 동기 경로의 메시지별 디코드·DD 복사·DD 전달 누적 카운터 차이를 추가했다. 수정은 `tools/terra14_trace_build.py`가 만드는 임시 소스에만 적용된다. `tools/terra14_trace_summary.py`는 이를 기존 조립·push·ACK 경계와 함께 CSV로 바꾸며 첫 메시지 ID 1–3이 조립만 된 경우 이를 강제로 영상 프레임으로 취급하지 않는다. 첫 실행은 처리·ACK 39쌍, 추적 유실 0이며 [원본](RAW_LOGS/terra14trace1-field.log)과 [메시지별 표](RAW_LOGS/terra14trace1-messages.csv)가 있다. 활성·비활성 각 3회 비교는 [WinCE 결과](WINCE_609.md)를 참조한다. 이 번호는 USB 최초 전송이나 실제 LCD scanout과 직접 공유하는 ID가 아니며, 100ms LCD 표본 관측은 별도다.

현재 코드의 `I30_FIELD_ACCEL_DETAIL`은 `src/ce/ce_aa_field_diag.h`에 집계형 USB 횟수·바이트·대기, TLS, 복사 바이트/시간, 메시지 수신, ACK 전송, BGRA, GDI, DirectDraw 전달, VID 초기화/완료/실패 카운터를 둔다. `GetTickCount`는 게스트 시간이다. `tools/measure_ce_pipeline.py`는 함수 진입·복귀와 `perf_counter_ns`로 Unicorn 호스트 경과를 따로 수집하며 중첩 단계 시간을 제외한다. `analyze.py`는 그 원시 JSON의 실행별 평균·중앙값·nearest-rank P95·최댓값과 단계별 평균을 CSV로 변환한다.

`--pipeline-trace --field-accel-detail` 격리 빌드는 1,024개 고정 메모리 이벤트를 종료 후 기록한다. `ce_aa_tls.c`는 인증된 영상 채널 메시지별 첫 헤더 처리 뒤와 조립 완료를 번호와 함께 기록한다. `ce_aa_projection.c`는 처리와 ACK 전후를 기록하며 단일 슬롯 작업자의 시각은 완료 이벤트로 소유자에게 넘긴다. `ce_dsp_video.c`는 VID 초기화, 동기 DECODE 및 폴백 전체의 전후 시각을 기록한다. 작업자는 로그를 직접 쓰지 않는다. 진단 파일 옵션이 없거나 할당에 실패하면 추적은 꺼진다. 로그의 앞 시간은 종료 후 기록 시각이고 마지막 숫자가 캡처된 게스트 tick이다. overflow 수와 allocation failure를 별도로 기록한다. 32비트 시각 차이는 모듈로 계산하며 반 범위 이상은 거절한다. 번호는 접근단위에 대응하는 영상 메시지 식별자이며 모든 메시지가 표시 프레임이라는 뜻이 아니다. 로그 회전 또는 비정상 종료는 누락을 일으킬 수 있다.

첫 USB 헤더를 가져오기 전 대기는 조립 시작에 포함되지 않는다. USB/TLS 청크별 프레임 귀속, 프레임별 디코드·색 변환·복사와 동기화 대기, 표시 완료, 큐 손실, IOCTL 결과·ACK 성공 여부는 아직 이 추적에 없다. 기존 폴백 사유 이벤트는 별도 집계다. 호스트 단조 시각은 독립 로그로 남기고 공통 마커로만 정렬하며 두 시계를 직접 빼지 않는다. `parse_trace.py`는 완료되지 않은 경계를 빈 값으로 보존하고 overflow를 각 행에 기록한다.

계측 켬/끔 ARM 격리 비교 3회는 [벤치마크](BENCHMARK.md)에 있다. 호스트 부하가 흔들려 오버헤드를 신뢰성 있게 분리하지 못했다. 게스트에서 계측 OFF, 카운터만, 버퍼 기록+종료 후 덤프를 교차해 CPU·RAM과 latency 차이를 재측정한다. ACK 정책과 소유권 변경 없이 진단 전용 빌드만 사용한다.

재계산: `python -B analyze.py RAW_LOGS/repeat.json RAW_LOGS/repeat-summary.csv`. 기존 실행 재현은 [기존 ARM fixture 명령](../gd13my-hardware-acceleration/trials.md)을 사용한다.

`tools/profile_aa_fixture.py --control CONTROL --trace TRACE --rom-exports ROM --openssl OPENSSL --output NEW.json`은 진단 플래그와 새 출력 경로, 출력 드라이브 8 GiB 여유를 검사한 뒤 A B B A A B 순서로 실행한다. 기존 WinCE 게스트나 실제 USB에 접근하지 않는다. 실험 fixture와 제어 DLL 경로는 이번 로컬 환경의 `Workspace/pipeline-profiling/` 아래에 있다. 이 도구는 실제 표시 모드 벤치마크를 대체하지 않는다.
