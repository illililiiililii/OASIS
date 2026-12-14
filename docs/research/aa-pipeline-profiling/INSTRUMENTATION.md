# 계측 현황과 설계

현재 코드의 `I30_FIELD_ACCEL_DETAIL`은 `src/ce/ce_aa_field_diag.h`에 집계형 USB 횟수·바이트·대기, TLS, 복사 바이트/시간, 메시지 수신, ACK 전송, BGRA, GDI, DirectDraw 전달, VID 초기화/완료/실패 카운터를 둔다. `GetTickCount`는 게스트 시간이다. `tools/measure_ce_pipeline.py`는 함수 진입·복귀와 `perf_counter_ns`로 Unicorn 호스트 경과를 따로 수집하며 중첩 단계 시간을 제외한다. `analyze.py`는 그 원시 JSON의 실행별 평균·중앙값·nearest-rank P95·최댓값과 단계별 평균을 CSV로 변환한다. 이것은 신규 게스트 프레임 추적기가 아니다.

남은 구현: 고정 크기 메모리 링에 세션/접근단위 순번, 단계, 시작·끝 게스트 tick, 스레드, 바이트, 결과를 기록하고 세션 종료 뒤 덤프한다. 조립 중 USB/TLS 청크와 여러 접근단위의 관계를 별도 이벤트로 표현하고 순번을 작업자 슬롯에 전달해야 한다. `GetTickCount`의 32비트 래핑, 저해상도, 이벤트 유실과 동시 작성 보호를 명시해야 한다. 호스트 단조 시각은 독립 로그로 남기고 공통 마커로만 정렬하며 두 시계를 직접 빼지 않는다. 동기 wait, 초기화, fallback/replay, 복사 횟수 및 프레임 큐와 실제 화면 완료는 현 집계만으로 복원할 수 없다.

계측 OFF, 카운터만, 링 기록+종료 후 덤프의 순서를 교차해 동일 입력을 반복하고 로그 손실·CPU·RAM 및 latency 차이를 기록한다. 현재 로깅 오버헤드는 측정되지 않았다. ACK 정책과 소유권 변경 없이 진단 전용 빌드를 만들어야 한다.

재계산: `python -B analyze.py RAW_LOGS/repeat.json RAW_LOGS/repeat-summary.csv`. 기존 실행 재현은 [기존 ARM fixture 명령](../gd13my-hardware-acceleration/trials.md)을 사용한다.
