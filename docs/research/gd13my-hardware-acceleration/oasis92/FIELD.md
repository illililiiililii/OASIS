# OASIS 92 · R14 현장 준비

**PC 시험 전용 / 차량 설치·USB 작성·물리 DSP HOLD**

기준 50904aec. R14 개선형 125개에서 순정 107개 유지, 12개 교체, 6개 추가. 이전 검사기는 A009 또는 A010용이라 정상 R14 개선형도 설치 후 잘못된 판본으로 분류했다. 순정 119개 기준과 새 [18개 변경표](r14-delta.json)를 결합하고 설치본 installed.json의 전체 SHA-256을 확인한다. 복원 후에는 순정만 인정한다. 구형 판본 검사는 그대로다.

## 로그 복사본 분석

Python 3.11 이상에서 `python -B -X utf8 tools/oasis92_visit.py D:\Visit01`. 로컬 고정 디스크의 새 자료 폴더에서만 실행한다. USB 원본 접근·매체 생성·차량 실행 기능은 없다. 각 단계의 서로 다른 재독본을 A와 B에 별도로 둔다. 로그 하나를 복제해 2회 재독인 것처럼 쓰지 않는다.

- install-pre, install-post, return-pre, return-post 아래 각각 A/gate0_probe.log, B/gate0_probe.log. 순정, 개선형, 개선형, 순정 순이다. sheets 아래 각 단계명.json은 기존 oasis86_visit.template의 점검표다.
- SW와 AAC 아래 A·B에 각각 sw_decode_bench.log 또는 aac_decode_bench.log. 실행 파일 동등성은 로그만으로 증명하지 못한다. SW의 단일 짧은 복호·변환과 AA 종단 성능을 구분한다.
- 선택 항목 AA의 두 status.log는 사용자 창의 이벤트 순서만 계산한다. PERF의 두 field.log는 기존 5행 성능 계측 형식일 때만 집계한다. 제품에서 해당 로그 생성이 보장되지는 않는다. 임의 레지스트리 문자열·경로·식별자는 출력하지 않는다.
- 출력은 JSON이며 정상 분석도 종료값 2(HOLD)다. 손상된 단계는 별도로 거부하고 정상적인 다른 로그는 분석한다. 1은 입력 폴더 오류다. 저장공간 차이 0으로 FAT 소유권과 연속성을 입증할 수 없다. QPC 주파수는 CPU 클럭과 별개다. 레지스트리 힌트만으로 SoC나 실제 동작 주파수를 확정하지 않는다.

## 근거

- 시험 47건 통과. test_oasis92_visit, test_oasis86_visit, test_oasis86_bench, test_oasis61_field, test_gd13my_field_log, test_oasis88_field. 합성 4단계, 구판·변조·표식·재독 불일치, 512바이트 복원 차이, 끊긴 AA 세션, 손상된 성능 로그 포함.
- 기존 가상 CE stock86gate는 119개 일치에도 시각·화면 확인 경고 유지. stock86sw와 stock86e는 가상 SW·AAC 입력으로만 사용했다. 실제 단말 수치가 아니다.
- 사용자 관리 환경의 R14 로그에 버전 응답, TLS, 인증, 표시 재개, 첫 영상과 종료 응답이 한 순서로 확인됐다. TMAP 조작은 인계서 기록이다. 현장 구성 단독 인증, 실물 오디오, 재연결, 정상 USB 반환, 지속 FPS는 이 로그만으로 알 수 없다. pictures91은 R14의 첫 영상 판정에 사용하지 않는다. 인증 자료나 원본 로그는 수집하지 않는다.

## 현장 보관본

[종합보고](REPORT.md)와 [BT 리소스 배치 계산](placement.json). PC 고정 폴더 OASIS92_FIELD_PC-HOLD. 추가 진단은 tools/oasis92_collect.py로 단계별 로컬 재독본을 수집하고 tools/oasis92_visit.py의 --brief 또는 JSON으로 확인한다. 설치와 복원 전후의 게이트와 연속 검사에 동일한 입력 스냅숏을 사용한다. 실제 R14의 src/ce/ce_aa_field_diag.c 기기 빌드 분기는 활성화 시 OutputDebugStringW를 사용한다. 설치본의 성능·USB 기본 이벤트명과 상세 수신량·PCM 항목 부재를 재확인했다. USB에 AA 로그가 자동 생성된다고 가정하지 않는다.

추가 회귀를 포함해 총 75건 통과. 최초 6개 모듈에 test_oasis92_timing, test_a011_r14_recheck, test_a011_r14_capture, test_a011_r14_hold, test_a011_r14_close, test_a011_r14_pair 추가. 프로젝트 환경 초기화 후 tests/check_oasis92_bundle.py와 tests/check_oasis92_placement.py로 보관본 및 RAM 모델을 별도 검증한다. 29,932개 고정 순서 크기 모델은 실물 관측이 아니다. 판정 기준을 유지하고 양형의 바이너리와 대응 복원본을 바꾸지 않았다.
