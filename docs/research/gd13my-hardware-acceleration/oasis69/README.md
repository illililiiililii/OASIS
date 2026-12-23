# OASIS 69 · PC 통합 기록

[기능별 상태](FEATURES.md) · [현장 검증](../oasis40/FIELD.md)

## 기본형 b69a · 삼성폰과 가상 CE

68의 고정 DSP admit68 기본형에 PC 전용 --independent69를 추가했다. C64x+ 작업자는 복사한 메모리만 다루고 소유 스레드가 기존 ring, 출력 범위, 표식 검사를 거친다. SW 기본 경로와 CE 바이너리, TLS, ACK, 시간 제한은 그대로다.

- 65회 반환과 LCD 60회 확인, IRQ26 및 응답 71회. C64x+ send 벽시계 합계 69.298초. 그 안에 계측 표식 0개, AAC 복호와 교집합 0ms. 다음 표식은 65회 모두 채널 3 송신 0x8004였다. CE 전체 정지를 뜻하지 않는다. build_ff10의 FUSION58은 ce_aa_projection.c에서 동기 i30_video_push를 사용한다. 기존 start_worker도 SW 전용이며 UYVY와 IDR·소유권 처리가 다르므로 플래그만 바꾸지 않았다.
- 음악 DATA가 있는 최대 영상 헤더 간격 14→15는 호스트 8870.013ms, CE 2205.078ms. **이 구간에는 DSP 작업이 없었다.** IN 312회 147818 B, 음악 DATA 93개, AAC 작업 1659.24ms. 미완성 메시지가 STOP 표식 0.618ms 뒤 이어졌다. 다음 헤더부터 TLS 첫 입력 29.345ms, 본문 285.233ms. 완결 영상 ACK를 기다리는 구간으로 볼 수 없다. 폰 내부 정책과 성능 개선 여부 미확정. 앞부분은 별도 오프라인 CE와 호스트를 공유했다.
- START 두 번, STOP 한 번. 491 DATA 중 146개 복호, 설정 ACK 1개 및 슬롯 ACK 139개. STOP 뒤 2개, 146번째의 제어 18→큐 정리→응답 19 구간에서 5개 반환. 이후 DATA 345개에는 추가 복호 없음. 새 START 없는 재허가 조건은 별도 검증한다. 미결 슬롯 재사용 및 임의 ACK 추가 금지. 가상 McBSP 비영점 28회. 안내음 동시 출력 미확인.
- 종료 아이콘 입력 후 poll_failure, rx_failure, IN 취소 미확인 각 1회, GOODBYE 송신 0. released=True, 호스트 normal. 전체 회수 실패로 관리한다. ACK 이후 CE 가용 RAM 최저 표본 113332224 B. 장시간 시험 아님.
- tools/oasis69_overlap.py에 Workspace/astra61/b69a를 전달한다. stages64.bin은 oasis64_stages.ROW로 읽어 oasis66_ledger.ledger(rows,rejoin=True)에 전달한다. FM 미확인 행은 다음 시험부터 other_bands69에 닫힌 구간으로 기록한다. 기존 실패 기준 유지.

## 개선형 · 지도

clock69a와 b 모두 지도에 9시 08분이 남았다. b의 [지도](map.png)와 [복귀한 홈](home.png)을 비교한다. (778,461) 선택 후 두 번 모두 마이 메뉴 대신 [지도](after.png)가 보였다. quick68b 성공만으로 안정성을 보장할 수 없다. 두 실험 모두 관찰 훅이 있고 b는 관찰 시점과 시험 간격도 바꿨다. tools/oasis69_clock.py는 b 절차다. 대조 주소 0x18ee4도 검출되지 않아 호출 누락으로 판정하지 않는다.

tools/oasis69_arm_clock.py에 원본 .061 GDdNavi를 입력하면 SHA-256 확인 후 ARM 분기 9개를 실행한다. 시간 API만 9시 13분으로 모의하고 GDI 전에 중지한다. 0x8bfe4에서 +70 무효, 전역 +686 비트 해제, +314 점유는 각각 갱신을 막았다. 분이 다르면 두 모드에서 +36ccc, +36cd0 캐시를 기록한다. 시각이 같을 때 +37480과 +37484 불일치는 +174가 0일 때만 다시 그리기 경로에 들어갔다. 실제 타이머 전달과 입력 취소를 다음에 별도로 계측한다.

## 청취용 시안

tools/oasis69_score.py로 직접 작성한 MIDI와 [FluidSynth](https://www.fluidsynth.org/download/), [GeneralUser GS](https://raw.githubusercontent.com/mrbumpy409/GeneralUser-GS/main/documentation/LICENSE.txt)를 사용했다. 음악 제작 허용, 제작자가 일부 샘플의 출처를 완전히 추적하지 못했음을 명시했다. 악기 파일은 배포하지 않는다. Workspace/astra69/audition에 WAV 12종과 listen.wav, 상위에 OASIS69-WAV.zip을 보관한다. 사용자 선택 전 CE 적용 없음.
