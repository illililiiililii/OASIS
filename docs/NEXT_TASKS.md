# 다음 작업

R17P 미등록 설치본의 정상 메뉴 설치와 실폰 버전 응답까지 검증 완료. 같은 조건으로 재시도하지 않는다. 단말 보호 저장소와 승인된 등록 경로가 확보돼야 독립 AA를 재검증할 수 있다. 기존 매체는 R17로 유지한다.

OASIS 96 · [R17P](research/gd13my-hardware-acceleration/oasis96/protected.md) 사용자 로컬 호환성 확인, CE 보호 지속성 및 단말 간 격리 검증, 승인된 등록·해제 수단 확보가 필요하다. R17P의 등록 전후 설치·복원 실증과 삼성폰 검증이 남았다. 기존 R17 USB에는 추가 기록 금지.

R17 설치 매체는 쓰지 않았다. Gate 0 원본을 PC에 별도 백업하고 USB 자료를 재대조했다. 실차 단독 AA 등록과 음악 유지, 단말별 독립 복구 확인 전 설치 보류. 기존 PC 보관본을 사용한다. 재검산 명령은 python -m check_oasis95_repeat restore-cold 이다. 예약과 개발을 자동 재개하지 않는다.

두 번째 순정 복원은 R17 재설치 콜드부팅 이력에서 이어간다. 두 번째 복원 표식 소실 후 예상 쓰기 23회. 정상 종료 뒤 python -m check_oasis95_repeat restore-cold 로 전체 13개 저널, 119개 파일, RBMedia와 관리자 교체 구간을 검산한다. 인증 환경 보존, 실차 적용과 USB 작성은 보류한다.

이번 회차 종료 뒤 새 승인 없이 시험을 재개하지 않는다. 기존 사용 창 보존. R17 삼성폰 음악 중 영상 지연과 음향 중단, USB 음악 중 예기치 않은 반환, 실물 등록과 관리자 독립 복구가 남았다. Gate 0 유지. 설치 매체 쓰기·차량 설치·물리 DSP는 보류한다.

python -m check_oasis95_repeat install-prepared 로 재검산한다. 두 번째 저널과 첫 복원 해시를 검증하고 이미 완료된 단계에 한해 install-applied 또는 install-cold를 지정한다. 18개 회귀시험 통과. 이전 보관본과 첫 회차 검산 목록은 그대로 둔다.

python -m unittest test_oasis95_playback 등 87개와 독립 ARM 선점·재연결 시험 19개 통과. ARM 모의 링크에서 4바이트와 2바이트 wchar_t 경고가 있었다. 호스트 단조시각으로 한 세션의 계기와 투영 LCD 시각을 oasis95_playback.playback_windows에 함께 전달하고 출력이 재생 표본 밖에 있으면 분리한다. 제품 음악과 실차 적용은 미통과다.

USB 음악 측정에서 출력 1회는 폰이 이미 멈춘 시점이었다. 다음 곡 뒤에는 표시가 재생으로 바뀌어도 음악 DMA가 늘지 않았다. 지연과 수신기 반환의 개별 원인 미확정. 첫 복원 이후 두 번째 정상 설치는 첫 회차 키트와 별도 기록한다. USB 기록, 실차 적용과 물리 DSP는 보류한다.

R17 전용 PC 진단 통계를 OASIS95_FIELD_COUNTERS=virtual로 선택할 수 있다. 가상 DiskA3에만 빈 진단 표식을 쓰며 일반 실행은 바꾸지 않는다. 새 관측기는 종료 원인과 정리 이벤트를 별도로 분류한다. 제품 변경이나 원인 확정으로 확대하지 않는다.

첫 복원 후방 시험과 두 번째 설치는 별도 확인한다. 실폰 포커스 지연, 독립 복구, 실기 전원 종료 근거 미확보. PC 전용이며 E 드라이브 보호 유지.

실폰 인증은 PC에서 사용자가 제공한 환경이다. 독립 설치는 미증명이며 업데이트 USB는 쓰지 않는다. 복원·반복 작업과 제품 수신기 시각 비교를 계속한다.

정상 종료 응답 뒤에도 PC USB 반환이 잠겼다. R17 PC 창은 같은 기기와 응답으로 정상 종료 및 리스너 정리가 모두 확인돼야 수동 반환한다. 83개 시험 통과. 첫 창 정상 종료 뒤 승인폰 일반 모드 복귀 확인. 두 번째 창에서 실폰 재연결, 음악 중단과 반환 검증, 정상 복원은 별도 실행 중.

해당 설치 이력으로 실폰 및 후방 검증과 별도 정상 메뉴 복원 진행. 실기 독립 복구·등록·후방 안전 미확인 상태에서 업데이트 USB 쓰기 금지.

R17 정상 설치가 끝나면 해당 증거로만 실폰·복원·후방 검증을 진행한다. E는 Gate 0 원본 상태다. PC 검사와 이동식 매체 실측을 구분한다.

첫 정상 메뉴 설치 진행 중. 설치 후 실폰·후방 별도 창과 순정 복원을 확인한다. D 16GiB, RAM 3.5GB 하한 유지. 실차·실물 USB 쓰기·물리 DSP 보류.

**진행 중** — `check_oasis93_cycle install-prepared install-cold r17` 정상 설치와 콜드부팅을 확인한 후에만 R17 실폰 시험을 진행한다. R14 창의 이전 연결은 종료됐다. 후방 부분 합성·독립 복구·정상 복원은 별도 확인할 사항이다.

**정상 메뉴 복원 대기** — 다음 확인은 install-cold 영수증 331f0d77…에서 시작하는 R16 복원이다. 후방 첫 8쌍과 실폰 종료·재연결 및 독립 복구가 확보되기 전 실제 설치·USB·물리 DSP 금지. 사용자 창은 그대로 둔다. 새 지시 없이 개발을 재개하지 않는다.

**R16.1 다음 단계** — 완료 경계는 install-cold다. 원본 설치본과 일치하는 새 가상 설치의 후방 기록 이름은 `MatchedA011R16Enhanced26`이다. `Ram94Persist26`과 분리한다. 정상 메뉴 복원은 아직 실행하지 않았다. 준비 단계의 시간 제한 종료 기록에서 재개하지 않는다.

**범위** — 현장 키트와 실폰 개인 화면은 PC에만 보관한다. R16.1 단독 인증이나 음악 소리, 물리 DSP, 부팅 불능 복구는 확인되지 않았다. 원본·인증 환경·사용자 창을 보존한다.

**재개 경계** — `check_oasis94_scans`는 준비 도중 종료된 가상 기록의 무결성 검사 전용이다. 해당 기록에서 업데이트를 재개할 수 없다. R16.1 정상 메뉴 시험은 준비 영수증이 생성된 경우에만 이어간다.

**검산** — `check_oasis94_offline`은 승인 도구가 아니다. 종료 코드 2가 정상적인 설치 보류 결과다. 실제 복원 완료는 관리자·쓰기 종료·부팅과 데이터·후방 별도 확인이 필요하다.

**분류 주의** — 두 시험 모두 가상 메모리 대조다. 정상 메뉴의 콜드 부팅 기록, 전원 장애 복구 및 최종 설치 승인으로 인용하지 않는다. 장치 제출 없음. PC ARM 복귀 시험은 정상·정리 실패·슬롯 변화·반환 실패·핸들 오류·SW 이력 실패 6종을 분리했다.

**R16.1** — 보관용 식별자는 A011-R16, PC 분석 인수는 --r16이다. 구판 3,000초 제한 기록은 보존했고 수정본 정상 메뉴 시험은 진행 중이다. 물리 작업은 금지한다.

**R16.1** — 47ce7fdb… 내비게이션으로 01을 재구성하고 설치 기록과 RAM 대조를 구분한다. `Ram94Persist26`은 R15 메뉴 설치 위 RAM 전용이며 정상 메뉴 실적으로 계산하지 않는다.

**다음 확인** — `check_oasis94_retention R15 install`은 2회차 콜드 기록 생성 이후에만 실행한다. R16 초기형은 CE 재부팅에서 실험 선호가 유지되지 않았다. 재부팅을 확인하기 전까지 배포 금지.

**R16 recovery.** Check both active PC journals before resuming. R15 cycle2 continues through the prior six journals. R16 cycle1 uses `check_oasis93_cycle install-prepared restore-cold r16` only on an empty destination. Verify full return and actual LCD boundaries before any promotion. No hardware actions.

**OASIS 94** — 별도 COW 재부팅과 설치본 대조 필요. 변경된 GDDNAVI.EXE와 R15·R16 정상 메뉴 복원 결과를 분리한다. PC만 허용하며 설치와 물리 DSP는 보류한다.

**OASIS 94.** Check existing cycle2 journals before any restart. Preserve R15 media placement. Next check the R16 panel, SW-only fallback, actual installed screen transitions and restore. No physical write or DSP submission.

- OASIS 93 종료 후 대기. 후속 지시가 오면 01 R15·03 한 쌍과 복원 콜드 기록을 보존한 채 지도 준비 후 부분 합성, 2회차 정상 메뉴·콜드와 시동 후방, 제품 수신기 실세션 순으로 검토한다. 19회 추정으로 종료·재시도하지 않는다. 명판별 독립 복구 수단과 쓰기 종료 기준 확인 전 차량 설치 금지. 기존 사용자 창, 인증 폴더, 루트 미추적 oasis90_drive.py 보존.

- OASIS 93 · 현장 PC 전용 폴더 00 보고와 색인 검산 후 예약 일시정지. 현 상태에서 사용자 승인 없이 실물 USB·장치 실행 금지.

- OASIS 93 · R15 봉인 전 키트 및 분석기 검산. 설치·복원 마커 소실이나 .up 존재만으로 완료·독립 복구 판단 금지. 2243~2245 보존. 실폰을 건드리지 않고 가상 화면과 실험 조건을 분리해 전달한다.

- OASIS 93 · 2244 음향 경로 조작은 2245와 분리해 검증한다. 2245는 가상 전화 세션이므로 실폰 전환과 실제 RF·스피커 결과로 간주하지 않는다. USB와 실차 계속 보류.

- 개선형 최초 표시를 순정 전경이 완성될 때까지 분리할 수 있는지 후속 검토. 임의 지연·검사 생략 금지. 2245 FM·DMB와 2244 화면은 기존 결과 확인 후 중복 금지.

- R15 개선형 지도→후방 비교 진행 중. 2243 가상 AA 화면은 astra62/mtls89renderFooter174x2243/nav-before.png와 nav-back.png. 실폰 TMAP 화면으로 분류 금지.

- 복원 후 MatchedA011R15EnhancedUndo26 실행 중. 기존 폴더 덮어쓰기·중복 시험 금지. 다음은 AA 후방 2243 및 개선형 후방. 실제 설치 HOLD.

- 실제 복원 뒤 할당량과 권한 재확인. R15 01·03은 다른 버전과 혼합 금지.

- R15 설치본의 AA 모의 후방·미디어 전환은 실폰 경로와 구분. 사용자 창과 인증 폴더 보존.

- restore-applied 직후 check_oasis93_window restore, cold 후 check_oasis93_retention restore. RAM 재배열본을 실제 시험본으로 취급 금지. 후방 및 AA는 현재 고정본만 측정.

- 순정 메뉴 적용 후 R15 설치본 후방·AA 복귀를 우선하고, USB 명령 수 및 마커 이후 쓰기 횟수는 실제 기록으로 판정한다.

- R15 applied 수령 직후 check_oasis93_window로 양방향 위험 구간 산출. 총 명령 수와 마커 삭제 뒤 기록 종료를 구분할 것.

- 실제 CE 관측과 최종 인덱스는 시험 후 봉인. 동일 시각에 완성되어도 부분 표시와 입력 복귀 악화는 별도로 검토한다.

- R15 cold 수령 후 check_oasis93_retention restore 실행. 원본 영역 보호, 7개 선반환, 설정·지도 보존, 실제 최고 사용량과 후방 시각을 별도 판정.

- 설치 준비 중. 126개 원본 해시와 추가 미디어 체인 확인 후 정상 메뉴, 복원 후 후방, 개선형 및 시험 AA를 순차 실행. 04:11 KST 마감과 자료 보존 우선.

- R15 첫 주기 영수증과 진행 중인 프로세스 먼저 확인. 정상 메뉴 6단계, 7개 파일의 두 FAT 반환, 14812부터 연속 152767개 및 실제 후방 표시·AA·편의 기능 확인. 04:11 KST 종료 시 예약 일시정지.

- OASIS 92 현장 보관 후 추가 실행은 새 지시에 따른다. 기기 품번·공식 복구와 정상 종료, 후방 배치 및 실기 계측 가능 여부 확인. USB 미연결로 시험 반복 금지.

- OASIS 92 · 독립 복구, 정상 복원 후 후방 지연과 저장 완료 판정을 우선 확인. 사용자 인증 환경·기동 방식·창 보존. AA 실폰 사용자 세션 기록과 무등록 설치본 단독 결과를 분리한다.

- R14 삼성폰 일반 USB 복귀 확인. 공개 참조 키는 사용하지 않는다. 수신기에 사용이 허가된 기기 등록 자료 확보 후 TLS·TMAP·음향·정상 종료를 다시 확인한다.

- 제조사 또는 수신기 공급사에 기기 등록·시험 자격과 키 보관 조건을 확인한다. 정당한 발급 자료로 새 수신기를 조립하고 동일 바이너리로 실폰 검증. 사용자 창과 PAUSED 보존.

- 사용자 창 보존. 승인된 삼성폰의 재생·통화 종료와 잠금 해제 확인 후에만 표준 USB 복구. 유효한 별도 기기 등록까지 인증 이후 실폰 검증 HOLD. 자동 예약 일시정지.

- R14 정상 관리자에서 복원 두 주기 RBMedia 끝 구간 탐색을 줄이는 방법과 기기에서 허용되는 시험 등록 경로가 필요하다. RAM 대조는 설치 증거에서 제외. 예약 일시정지와 실기 HOLD 유지.

- 검산은 check_a011_r14_rebuild --verify-only. 최초 제작 재실행 금지. 두 번째 복원본의 RAM 전용 읽기 순서 대조는 별도 증거로만 판단.

- R14 동일 수신기 PC 재빌드 재독과 두 번째 복원본의 독립 RAM 배치 대조 진행. 기기별 승인 등록 전 실폰 AA·실차 설치 HOLD.

- R14 HOLD 보존, 자동 재개 금지. 재개 시 CAMERA.md 마지막 배치 조건·D 여유·정상 인증 경로부터 확인. 실물 USB·차량·물리 DSP 보류.

- 등록 및 기존 엄격한 인증을 유지하는 R14 전용 실폰 시험 경로가 확인될 때 실제 AA 재검증. 일반 USB 유지.

- R14 2차 복원 RBMedia 6구간. MatchedA011R14EnhancedUndoRepeat26 기록 후 check_a011_camera, check_a011_repeat_rear --r14.

- 두 번째 복원 준비 PID 38996 종료 및 해시 확인 후 적용·콜드, 13개 저널의 26M 검증. 설치본과 복원본 판정 분리.

- 두 번째 복원 적용·콜드까지 검산. check_a011_user_data A011-R14 restore cycle2 8537d7f479c0d77a4714a88395cdaed90655f2cb28072c7378c35a9b66525a20 및 두 번째 복원 후방 확인.

- 재설치 적용 PID 39888의 verified 결과와 공간을 확인하고 install-cold cycle2. 후방·복구 실기 HOLD.

- 2차 기록을 4928fb1e 첫 복원에만 연결. check_a011_repeat_rear --r14는 두 번째 복원과 26M 검산 뒤 사용. 44건 회귀 통과.

- 정상 메뉴 재설치 및 첫 복원 후 26M 진행. 추가 파일을 기존 6개 전용 반환 검사에 끼워 넣지 않는다.

- astra92/a011-r14-enhanced-install-prepared-c2 및 a011-r14-undo26 완료 확인 후 다음 단계로 진행. 첫 복원 기록은 a011-r14-c1-restore.json. 자동 예약 중지 유지.

- 정상 메뉴 복원 준비 9c6d9430 완료. 개선형 restore-applied PID 29652. 성공 후 restore-cold 및 119파일 재검산, 26M 복원본과 2차 설치로 진행.

- 2237은 FM 수신 후 CE 1353ms·UTC 5000ms 거부. 2238은 자동 시험 동시 실행을 피한 기존 0x00f 조건으로 시간·TLS 변경 없이 비교. 복원·재설치 및 26M 후방 검산 계속.

- check_a011_r14_receipts cycle1 restore 및 cycle2 restore의 검산 JSON을 각각 a011-r14-c1-restore.json, a011-r14-c2-restore.json으로 저장 후 MatchedA011R14EnhancedUndoRepeat26 판정.

- 2236 가상 FM 초기값 미수신으로 AA 전 중단. 2237 독립 기록과 원래 제한으로 재확인. 준비 확인 후 복원 적용·콜드·후방 26M와 재설치. 예약 일시정지 유지.

- 20M은 EarlierR14Enhanced20 별도 확인. 2236 PC 캡처 비교 진행. 2235는 이전 전체 검사 실패 유지.

- 26M 지도 준비 후 후방과 2235 종료 확인. 정상 복원 전후 RBMedia·최종 기록을 비교한다.

- 2233과 Enhanced26을 검산하고 기존 cycle1 저널로 restore-prepared부터 이어간다. 16GiB 여유 유지, 예약 중지 유지.

- 정상 install-cold 검증 후 check_a011_aa_rear --run-r14, check_a011_controls --r14, check_a011_tuner --r14 전용 경로를 사용한다. 승인된 실폰 미감지.

- 정상 메뉴 준비 종료 시 install-prepared.json과 완료 로그를 대조한 뒤 install-applied, install-cold 순서로 진행. 중복 실행 금지.

- 별도 R14 기본형·개선형을 재독하고 정상 메뉴에서 복원과 2회차 콜드 확인. 2232는 R13 기반 가상폰의 AV 메모리 비교.

- 2232 최초 영상 및 전경 일치와 AA 복귀 확인. 설치 시에만 연속인 64,040클러스터 후보로 복원 지연 해결 판정 금지.

- 2231 중첩 기록 보존. R14 패키지 등록 준비 작업은 미완성 로컬 변경이며 2231 수정안을 설치본으로 승격하지 않는다. 예약 자동 재개 금지.

- 2231의 상태·경고문·가이드선·AA 복귀를 함께 검산한다. R13 보관본 유지.

- 2230 반복 금지. .061의 후방 상태가 유효하고 전용 레이어가 준비된 때에만 기존 그리기 경로를 이용하는 대조 시험을 진행한다. 실제 설치·물리 DSP·USB HOLD.

- R14 신규 설치를 허용하기 전에 별도 빌드와 해시 고정을 마친다. 2230 관측 추적 중. R13 2228과 같은 후방 첫 영상 시점의 레이어 수와 표시권을 비교한다.

- 2230 PID 22276, astra92/a011-r14-layers-2230 로그와 health 먼저 확인. 기존 2227·2228은 재실행하지 않는다. R14는 첫 메뉴와 저장 완료, 관리자 반환과 마지막 FAT 해제를 각각 확인해야 한다.

- 자동으로 추가 작업을 진행하지 않는다. 독립 복구, 후방 첫 쌍 및 복원 추가 지연, 실폰 장기 연결 위험을 사용자 판단 전에 완료 처리하지 않는다. 새 지시와 자원 재확인 없이 추가 빌드·시험·USB 작성 금지.

- R13 PC 시험 보관본 작성 중. 먼저 a011-r13-hold-bundle-archive.out 및 err, PID 27500 확인. 진행 중이면 중복 실행 금지. 완성 후 --verify 재독 및 종료 판정만 한다.

- 동결한 PC HOLD 검산은 check_a011_hold_bundle --verify-folder로 한다. 재복사 금지. 독립 작업 종료 시 여유 확인 후 --archive, 별도 --verify를 순서대로 진행한다.

- 2229 재실행 없이 이전 결과 대기와 장치 단일 소유권의 순서를 확인한다. 2224 시각 거부 및 후방 첫 화면 실패 기록 유지.

- 같은 크기 축소 4종의 CE 재시험을 생략한다. 복원 마지막 구간과 AA 첫 전경 누락을 별도 원인으로 추적한다.

- 20M 대조와 가상 AA 2228 종료. 시간 이동이나 그림 선점 없이 2228 전경 유효화 전 창 전환과 표면 복사 중 노출을 각각 검토한다. 09 보관 후 전체 검산은 check_a011_hold_inventory --with-evidence 전용. 추가 16 GiB 초과 여유 약 231 MB. 무변경 대형 시험 및 09 재작성 금지.

- 09 보관 시 check_a011_hold_results의 33개 고정 목록에 2228 거부와 20M 복원 검산을 별도로 더한다. PID 38028와 earlier-undo-20 로그 우선 확인. 01·02·08·최종 압축은 미완료.

- PID 38028, astra92/a011-r13-earlier-undo-20.out 및 err 확인. 종료 후 check_a011_earlier EarlierR13Undo20 검산. 2227·2228 재실행 금지. 20M 표면 복사 겹침과 AA 창 전환 중 전경 부재를 구분하고 원래 첫 8쌍 기준 유지.

- 순정 그림 캐시와 표시권을 함께 보호할 실제 CE 경로가 확인되기 전까지 격리 모델을 제품에 넣지 않는다. 20M 대조와 AA 첫 화면 전경 누락을 분리한다.

- PID 38212와 astra92/a011-r13-earlier-stock-20.out/.err 확인. matched edges recorded 이후 check_a011_earlier EarlierR13Stock20 검산하여 a011-r13-earlier-stock.json 보존. 그 뒤에만 check96_rear EarlierR13Enhanced20 별도 0xf00 단독, 같은 방식으로 검산. 26M 및 2227 반복 금지.

- 기존 20M 입력 시점의 순정 후방 대조 진행. 별도 a011-r13-earlier-stock-20 로그 확인. 보존형은 실제 소비·실패 처리·자원 및 마진 검증 전 제품 반영 금지.

- 설치본 AA 후방 2227은 첫 DMA부터 영상이 있으나 순정 경고·가이드가 비었다. 후방 전경 그림 로딩과 최초 화면 노출 순서를 구분하고 순정 표시권 보존. 단순 성공 재시도 금지. 09 최종 시험 결과에 1·2차 복원 및 2227 실패를 포함한다.

- 07:45 종료한 MatchedA011R13EnhancedUndoRepeat26 및 2227 재실행 금지. 첫 정상 복원 순서 변경만으로는 9,984쌍 모두 예상 89개 FAT 조회를 피하지 못했다. 순정 RBMedia 보존과 기존 개선형 그림 병행 가능성부터 검토.

- PID 21908 및 a011-r13-enhanced-cycle2-rear 로그 확인. 정상 완료 후 check_a011_camera MatchedA011R13EnhancedUndoRepeat26, 순정 및 1차와 같은 입력·674번 요청·검정·첫 8쌍·23,223픽셀·해제 비교. 2227은 별도 0x00f 단독. D 16 GiB 유지, 패키징 예상 잔여 여유가 약 250 MB인 점 유의.

- 2차 복원 콜드 Verified 후 check_a011_directory_growth --r13 cycle2 및 check_a011_user_data A011-R13 restore cycle2 cb87ab439ddb6be14dc1c8af80ff8f32d17ffd7cd0de9060a0ebd797b0ac3d04 검산. 통과 후에만 check96_rear MatchedA011R13EnhancedUndoRepeat26 단독 0xf00. 가상 AA 2227은 별도다.

- 2차 restore-applied Verified 및 선반환 검산 뒤 restore-cold. 적용 영수증 SHA-256으로 check_a011_restored_sectors --repeat 수행. 콜드 뒤 check_a011_directory_growth --r13 cycle2의 normal_menu에 설치 및 복원 완료 검산 포함. 설정·지도와 후방은 별도다.

- PID 33432, a011-r13-enhanced-cycle2-restore-applied.out/.err 및 영수증 확인. 정상 완료 시 check_a011_repeat_apply restore와 check_a011_early_space A011-R13 cycle2 cb87ab439ddb6be14dc1c8af80ff8f32d17ffd7cd0de9060a0ebd797b0ac3d04 후 restore-cold 진행. 콜드·사용자 데이터·후방은 별도다.

- R13 cycle2 restore-prepared PID 39368 정상 종료·Verified 확인 후 check_a011_tail_plan restore. before_apply, 예상 쓰기와 준비 영수증 해시 저장. match_preparation에서 복원 계획 핀 확인도 연결한 후 restore-applied, check_a011_repeat_apply restore, 선반환 검사 및 restore-cold.

- 기존 복원 준비 확인 후에만 잔여 쓰기 계획 고정 및 복원 적용. 최종 보관 직전 D 여유를 다시 확인하고 16 GiB 유지. check_a011_hold_inventory.expected()는 R13 01~07과 안내에 한정한다.

- 두 번째 restore-prepared 검증 우선. 기존 기동 PID 39368 사용. 단독 2227 후방과 복원본 26M 검사는 별도다. attach_failure.inc는 PC에서 조합한 후보로만 유지하고 기존 설치 파일과 혼합하지 않는다.

- restore-prepared PID 39368 검증 완료·종료 확인 후 check_a011_tail_plan restore를 먼저 저장하고 준비 영수증과 예상 FAT 해제 순서를 고정한다. 적용 후 check_a011_repeat_apply restore의 placement_check와 선반환 검산, 이후 복원 콜드. 2회차 체인 변경 시에만 후방 재검증.

- 진행 중인 R13 cycle2 restore-prepared 종료와 Verified 확인 전 CE 중복 금지. 완료 시 check_a011_tail_plan restore로 68개 중간 클러스터를 제외한 기존 관리자와 표식 확인 후 restore-applied 시작.

- 진행 중인 2회차 install-cold 확인. Verified·정상 종료 후 check_a011_completion 및 check_a011_user_data로 마지막 설정 관측과 저장된 저널 해시 일치 확인. 불완전한 최초 저널로 복원 진행 금지.

- 2회차 install-cold 영수증 확인 후 restore-prepared 정상 메뉴 단독 실행. 콜드 이후 check_a011_completion A011-R13 install cycle2 및 check_a011_user_data A011-R13 install cycle2 <콜드 해시>. 복원 준비 뒤 check_a011_tail_plan restore에서 분리된 관리자 선행 체인 대조.

- install-cold 종료 확인 및 관리자 검산 실패 분석 우선. astra92/a011-r13-cycle2-install-apply.err 보존. 최종 EXE의 실제 체인과 해시를 검증하고 복원 시 선행 계획의 연속 가정 재검토.

- 2회차 적용 로그와 프로세스·영수증 확인. 정상 종료 후 install-cold 단독 시작, check_a011_repeat_apply install은 별도 읽기 전용. 콜드 이후 check_a011_completion A011-R13 install cycle2.

- 설치 적용 Verified·영수증·오류와 프로세스 종료 확인 후 R13 cycle2 install-cold 단독 실행. check_a011_completion A011-R13 install cycle2로 사전 예측과 비교한다. 이후 restore-prepared 검증 시 check_a011_tail_plan restore 사용.

- 2회차 설치 적용의 표식 이후 명령 수와 관리자 체인을 대조한다. 두 번째 복원본 RBMedia 위치가 바뀌면 MatchedA011R13EnhancedUndoRepeat26. 별도 AA 후방 2227 대기.

- R13 두 번째 정상 메뉴 시험 우선. START 후보 채택 전 겹친 알림에서 새 연결을 과거 실패로 종료하지 않는지 검증. USB와 인증 보호 유지.

- R13 반복 설치 준비 종료와 영수증 확인 뒤에만 적용 단계 진입. 별도 가상 AA 후방 2227 대기. 최종 패키징 때 실제 폴더·압축본 재읽기 및 공간 재산정.

- R13 개선형 두 번째 install-prepared 정상 완료 확인 전 추가 CE 금지. 이후 install-applied 단독 진행. AA 후방 2227은 별도 실행 대기. 최종 HOLD 기록 시 관리자 교체 도중 위험과 표식 이후 위험을 분리.

- R13 두 번째 메뉴 설치·복원 검증 우선. CE 유휴 시 0x00f 단독 check_a011_aa_rear --run 2227은 astra62/mtls89renderFooter174x2227과 기존 프로세스부터 점검. 재시험은 새 근거 없이 금지.

- 실제 두 번째 정상 메뉴 시험으로 할당 집합 변화 확인. 고정 집합 내 순서 변경 반복 금지. 다음 단계는 기존 준비 시험 종료와 검증 후 한 번만 진행.

- R13 cycle2 install-prepared Verified와 영수증·종료 확인 후에만 check_a011_cycle enhanced install-applied A011-R13 cycle2. 두 번째 콜드 영수증 별도 고정. READY.md에 검산 방법 기록.

- R13 개선형 cycle1 복원 콜드 상태에서 두 번째 정상 메뉴 설치 준비 진행 중. 6단계 계보와 디렉터리 증가, 복원 후 후방 P0를 분리 확인.

- 기록 없는 경우에만 단독 check_a011_tuner --r13 2225 실행. 이후 중복 여부 확인 후 R13 cycle2 preflight. 원본 보존과 실기 HOLD 유지.

- R13 2226은 격리 0x00f에서 check_a011_clock_return --run 한 번. 결과 확보 시 --audit, --screens도 4코어 조건을 유지한다. 2224 시각·TLS 기준 유지. 후방 단순 반복 금지.

- 복원 후방 종료 및 matched edges recorded 128 확인 후 check_a011_camera MatchedA011R13EnhancedUndo26. 지도 준비와 표시 화면 구별. UTC 2226 부하 격리.

- 설치 상태 실제 후방 시험 종료 후 audit 및 복원 상태 MatchedA011R13EnhancedUndo26 확인. 선반환과 파일 일치로 후방 승인 금지.

- 진행 중인 R13 후방 종료 확인 → check_a011_camera MatchedA011R13Enhanced26 → 별도 MatchedA011R13EnhancedUndo26 및 대조. UTC 2226은 완전히 유휴 상태에서만.

- 콜드 후 check_a011_restore_receipt enhanced A011-R13, check_a011_completion A011-R13 restore, check_a011_user_data A011-R13 restore, check_a011_restore_menu --r13. 이후 실제 후방 및 UTC 확인.

- R13 개선형 정상 메뉴 준비→적용→선반환 검증→콜드 이후 check_a011_user_data A011-R13 restore도 실행. 119개·표식·후방·UTC 분리 판정 유지.

- 준비가 정상 종료되면 check_a011_cycle enhanced restore-applied A011-R13 cycle1 → check_a011_early_space A011-R13 → check_a011_cycle enhanced restore-cold A011-R13 cycle1 → check_a011_restore_receipt enhanced A011-R13 및 check_a011_completion A011-R13 restore. 완료 전에 다음 CE나 압축 금지. 후방 및 독립 UTC 2226 후속.

- restore-prepared 실제 완료·프로세스 종료 후 동일 cycle1 restore-applied, restore-cold. 최종 설치 판본 변경 시 보관용 R13 판본 검사 코드와 현장 점검표 혼용 금지.

- 대형 시험 중복 금지. 정상 복원 준비 완료 후 적용→선반환 확인→콜드부팅 및 119개 체인 검사. 별도 CE 2226은 다른 부하가 끝난 뒤 한 번만.

- R13 준비가 Verified이고 오류·다른 가상 CE가 없으면 check_a011_cycle enhanced restore-applied A011-R13 cycle1. 완료 후 check_a011_early_space A011-R13 및 restore-cold. 정상 부팅과 119개, 설정, 후방은 별도 판정.

- 정상 복원 검증 우선. 복원 순서 단순 변경 반복 금지. R13 후방 전경 및 첫 8쌍 판정을 독립 기록한다. 01~03·07~09와 최종 압축본은 아직 미완성이다.

- 복원 3단계 완료 뒤 AA 2226은 별도 격리 실행만 허용한다. 2225 및 후방 시험 동시 실행 금지. 예약의 새 지시대로 PC 전용 최종 검증과 보관 우선.

- 최종 보관에는 최신 양형·개선형 대응 복원·순정 전체 APP 예비본·진단·벤치·안내·무결성·결과를 9개 독립 폴더로 구분한다. 미승인 후보에 설치 가능 표시 금지.

- R13 실제 가상 복원에서 전용 6개 5,724클러스터 반환 여부, 순정 119개와 복원 뒤 후방 지연 확인. PC 판정과 관리자 불능 시 외부 정비를 분리한다.

- R13 개선형 복원 준비 정상 종료 뒤 restore-applied 및 restore-cold. 두 FAT와 관리자 완료, 설정·지도, 순정 119개 검산. 후방과 AA 시각 실패 분리. 실물 USB·신규 기능·극한 거절 최적화 보류.

- 2224 종료 후 1742 전체 대조 판정 보존. check_a011_2184 --r13, check_a011_motion --r13, check_a011_head_signal --r13로 구분 검산한다. 이후 2225와 후방 시험을 순차 진행한다.

- 복원 묶음 순서 변경 보류. R13 실제 콜드 체인과 첫 후방 선점 결과를 기존 R12와 비교한다.

- 실제 R13 가상 CE 적용과 콜드, 이후 2224·2225와 후방 비교를 우선한다. 99회 거절 두 건은 회수 성공과 원음 누락을 구분한다.

- R13 개선형 install-prepared의 Verified와 정상 종료 뒤 install-applied → install-cold 순서. 별도 switch-pressure 결과가 기존 안내·화면 21조건과 같은지 확인하고 수정 후보의 크기·복원 영향 검산. 실폰 재생 중 연결 보호.

- R13 실험 관측기는 독립 코드 핀에 한정한다. 2224·2225를 이전 R12 실행 결과로 대체하지 않는다. 정상 메뉴 설치 준비 완료 후 다음 단계.

- R13 개선형 준비 단계 Verified 및 정상 종료 뒤 check_a011_cycle enhanced install-applied A011-R13 cycle1, 이후 install-cold. R12 시험과 독립.

- 2215 보류. R13은 별도 검증한 Version 이벤트 보호만 적용하고 물리 매체 없이 빌드·검산.

- 2216 복귀 결과와 ACK·PCM 확인. 2회차는 원래 6단계 저널로 재개해 /application 체인과 RBMedia 구간을 대조한다. 다른 대형 CE 동시 실행 금지.

- 기본형 restore-cold Verified 이후 check_a011_restore_receipt base A011-R12 실행. 다른 CE가 없을 때만 2216 check_a011_controls --mix-wave 단독. 2215는 보류.

- astra92/a011-r12-base-restore-applied.out과 .err 확인. 정상 검산 뒤 base restore-cold, 원래 R12 복원 후 2216 단독. 미통합 USB 알림 후보에 497클러스터 판정 재사용 금지.

- version_event 장시간 21조건 시험 결과 확인. 다음 통합 시 498클러스터 해제 검증 필요. 원래 기본형 복원 후 2216 단독 진행.

- check_a011_return_session 및 check_a011_r12_pressure --version-event 결과 확인. 기본형 복원 단계를 먼저 마치고 2216 단독 시험.

- 기본형 복원 및 2216 분리 시험 우선. 새 DSP 계약은 표시 성공 1과 안전한 대체 가능 0만 허용한다. 물리 제출 HOLD.

- 기본형 restore-prepared 정상 검산 뒤 다음 복원 단계. 다른 CE가 없을 때만 2216 check_a011_controls --mix-wave를 4코어 0x00f에서 한 번 실행. check_a011_2184, check_a011_motion, check_a011_head_signal에 같은 옵션 사용.

- 기본형 restore-prepared Verified와 정상 종료 확인 후 restore-applied. 2214 보존, 2215 보류. 별도 기록에서 루프 계측 영향과 첫 키프레임·개별 표면 실패 구분을 우선한다.

- astra92/a011-r12-base-restore-prepared.out 및 .err 확인, Verified 및 정상 종료 뒤 restore-applied. 2214 복귀 후 첫 키프레임과 LCD 개별 불일치 구분 전 후보 보류.

- R12 기본형 후방 감사 후 2214→2215 순으로 단독 실행. 기존 1742와의 전체 화면 비교 기준 유지. 기본형 복원은 원래 R12로 진행.

- MatchedA011R12Base26 종료 뒤 check_a011_camera MatchedA011R12Base26. 기본형 복원은 check_a011_cycle base restore-prepared A011-R12 cycle1부터.

- 기본형 후방 관측 후 원본 로그로 check_a011_camera 검산. 혼합 경로는 APP 1클러스터 증가와 실제 동시 사용 효과를 별도로 검증.

- 동일 ARM 시험 반복 금지. 유휴 실폰 확인 및 R12 기본형 검증 우선. 기존 음악 재시작 변경은 보류. 미채택 입력 옵션을 자동으로 설치본에 섞지 않는다.

- 나머지 16조건은 check_a011_ui_yield --boundary-rest 기존 로그와 a011-r12-boundary.json을 합쳐 r10-retry-input의 원래 21조건과 확인. 기본형은 Verified와 정상 종료 후 install-applied. 승인폰 재생·사용자 창 보존.

- 최종 패키지 복사 전 공간 재계산. 지금은 16GiB 하한 대비 예상 여유 212MiB에 불과하므로 설치본 추가 복사 보류. 기존 보관 복원본은 전체 재읽기 필요.

- 기본형 install-prepared 정상 종료 후 install-applied → install-cold. 재시작과 별도로 최초 안내 구간에서 WaveOut 호출 전 대기를 조사. ARM 조회 사이 영상 작업 확인은 5조건 무효여서 중단.

- 기본형 cycle1 시작 전 단독 2205 종료 및 자원 확인. 복원 리소스 분할과 첫 읽기 전 FAT 재요청을 순정과 대조한다.

- 후방 전체 감사 정상 종료 시 a011-r12-undo-camera.json 저장. R6 undo는 진단 전용이라 표준 결과 없음. 2204 완료 후 check_a011_head_signal --paired, check_a011_motion --media-head를 4코어로 확인. 이후 2205 단독.

- 복원 후방 단독 시험 결과 우선 보존. 과거 R6의 unverified colour run을 통과로 읽지 않는다. 이후 새 음악 경로 2204와 2205를 기존 설치 상태의 RAM에서만 비교한다.

- 후방 복원본 종료 후 check_a011_camera MatchedA011R12EnhancedUndo26. R6 복원본의 기존 판독 실패를 정상 보고서로 대체하지 않는다. 대형 CE 중복 없이 --media-head 2204·2205를 0x00f로 순차 확인.

- 단독 restore-applied 검증·종료 후 restore-cold. 2204·2205 확보 후 check_a011_head_signal --paired 및 --paired-tuner로 첫 유효 DMA, check_a011_motion으로 최장 표시 공백을 별도 비교.

- restore-prepared 검증 및 프로세스 종료 후 restore-applied → restore-cold 순서 유지. 단독 가상 CE에서만 check_a011_controls --media-head (2204) 및 check_a011_tuner --media-head (2205) 비교 예정.

- 진행 중인 restore-prepared와 중복 금지. 종료·Verified와 쓰기 영수증 확인 후 check_a011_cycle enhanced restore-applied A011-R12 cycle1, 완료 후 restore-cold. 가상 CE 동시 실행 없이 R12 후방 복원 대조와 첫 음악 후보 전후 재시작 검증.

- R12 복원 준비 중 중복 실행 금지. 후속 첫 음악 후보의 CE 비교는 설치본과 따로 진행한다. 498클러스터로 R12의 497클러스터 판정 재사용 금지.

- restore-prepared 영수증 검증 뒤 restore-applied, restore-cold 순서. ARM에서 빈 음악 출력의 첫 제출을 앞당기는 후보 대조.

- 2195 종료 후 check_a011_tuner --audit --r12, check_a011_restart_receipt 2195. 연속 DMA 실패 시 check_a011_stopped로만 별도 분류. 정상 메뉴 복원 준비.

- 2194 종료 시 원래 화면 검사 결과 보존 후 check_a011_restart_receipt 2194, 2195 순차 진행. R12 복원·기본형 표시권 시점과 복사 중 노출을 대조한다.

- a011-r12-enhanced-rear-audit 종료 후 a011-r12-camera.json 저장, check_a011_wait --r12. 이후 check_a011_controls --r12(2194)와 check_a011_restart_receipt 2194, 이어 2195.

- AUDIO.md의 --after-up은 시험 전용이다. 후방 MatchedA011R12Enhanced26 관찰 종료 후 check_a011_camera 및 check_a011_wait --r12 검산. 이후 2194·2195 조작과 정상 복원.

- 최초 손 뗌 이전 호출 순서를 유지하고 다음 누름만 분리할 경우 공백과 지연 재평가. 기존 100ms·3회 기준 보존.

- 후방 종료 후 check_a011_camera MatchedA011R12Enhanced26, check_a011_wait --r12로 평가. 이후 2194·2195와 같은 디스크의 정상 복원, 기본형 순서.

- 후속 터치 후보에서 연속 시간 초과·손 뗌 복구·선점 중 추가 조회 여부 대조. 원본과 같거나 개선된 경로만 채택 검토.

- 설치 적용 후 콜드 부팅·후방을 먼저 검증한다. 신규 합성 경계 검사는 실제 사용자 세션에서 호출하지 않는다.

- R12 정상 메뉴 준비 완료 여부 확인 후 install-applied. 무거절 시 343ms 영상 공백에서 동기 터치 호출이 차지한 시간을 분리 검증.

- 고부하 원본과 집계 대조 후 결과 저장. R12 개선형 메뉴 준비의 기존 단위시험 종료 상태와 설치 단계 검산은 구분한다. 정상 영수증 검증 후에만 install-applied로 진행.

- astra92/a011-r12-guide-matrix.out 및 .err 회수 후 고부하 21조건 판정. R12 설치 시험과 중복 실행 금지.

- R12 합성 재합류 시 WaveOut 제출·CE 믹서·최종 출력의 순서를 대조한다. 무음 제거·강제 증폭 금지.

- R12 메뉴 설치 준비가 끝나면 install-applied, install-cold 순서를 지킨다. 다음 가상 CE를 중복 기동하지 않는다.

- 개선형 R12 가상 메뉴 준비와 독립 AAC 재합류 검증을 이어간다. 실제 삼성폰 정상 세션 보존.

- 최종 설치본 두 폴더 별도 확보 전 용량 재확인. 기존 복원본 재복사 불필요. 가상 CE 실제 복원과 PC 파일 검산은 구분한다.

- R12 개선형 준비 증거가 정상일 때만 install-applied로 진행. 패키지 체크섬 목록 생성, AAC 첫 복호 결과와 44.1kHz 쓰기 대조.

- 재부팅 없이 2185 녹화 오디오와 2184 비교 후 공유 믹서·AAC 첫 출력 경계 점검. 신규 편의 기능 보류. 양쪽 USB 수정 통합과 설치·복원 및 기본형 후방 검증 지속.

- 2185 판독 뒤 AAC 복호 결과와 믹서 입력의 음원 경계를 비교. 2154·2184 재부팅 불필요. 순정 안전 음향과 보호 기한 유지.

- 양쪽 패키지 통합 시 a011-r11-usb-limit.json의 소스와 21d93b8c…를 대조한다. 기존 R11 보존. 다음 차단 요인은 AAC 재개와 동시 출력 정체다.

- 2185 FM·DMB·AA 회수 뒤 화면·음향 분리 검산. 2184 화면 1742 비교 실패 유지. 재합류 직전 드라이버의 0 프레임 유입을 우선 추적한다.

- 2184 종료 후 LCD·최대 공백·복귀·음향 분석. USB 반환 검사와 음향 장치 열기 수정 조합의 인증된 폐쇄형 세션을 확인한 뒤 양쪽 통합 판단.

- R11 기본형·복원 후방, AA 반복 전환 및 음향 재개 확인. MatchedA011R11Enhanced26 재부팅 불필요.

- R11 후방 진행 중 중복 금지. 다음 AA 2184·2185, 순정 전환·복원 우선. 권장 비중 AA 45%, 순정·후방 25%, DSP 15%, 설치·복원 10%, 외장 무선 동글 5%. 35개 완성은 필수 아님.

- MatchedA011R11Enhanced26 완료 후 check_a011_camera MatchedA011R11Enhanced26 출력과 첫 8쌍·23,223픽셀 검산. a011-r11-camera.json 확인 후 check_a011_wait --r11. 다음 2184·2185와 정상 메뉴 복원. 실폰 미감지.

- 가상 CE 중복 금지. R11 첫 부팅 이력으로 후방 26M, 2184·2185, 메뉴 조작 및 복원 순서. 재설치 시 원래 6개 저널 전부 요구. 설치용 USB 변경 금지.

- R11 개선형 첫 콜드부팅 검산 후 MatchedA011R11Enhanced26. 별도 수신기 99f4bbd8…는 추후 홈 AV 보호와 함께 통합 전 고부하·재개 시험 필요.

- R11 개선형 정상 메뉴 준비 완료 영수증과 종료 결과 확인 뒤 적용 단계 진행. 현재 후보의 파일 순서·앱 크기 검증과 실제 FAT 배치를 구분한다.

- R11 준비 영수증과 가상 CE 상태 확인. 다음 개선형은 open92로 화면 열기·곡 이동을 함께 반영하고 b1328138… 636,416 B와 용량·화면 회귀 대조. 이전 열기 단독 해시를 사용하지 않는다.

- R11 영수증과 CE 프로세스 확인이 먼저다. 다음 개선형 AV 통합에서 open92와 SHA-256 6927f516… 대조. 실제 CE와 실폰 중복 실행 금지.

- R11 준비 영수증 확인이 먼저다. 적용·부팅·2184·2185 검증이 끝나면 check_a011_rejoin_gap --r11에서 입력과 DMA 무음 경계를 확인한다.

- R11 개선형 install-prepared 확인 후 성공 영수증이 있을 때만 적용. 최종 보관 시 03-Restore 재읽기, 01·02 여유 재산정, 06 임시본을 최종 승인서로 사용 금지.

- R11 준비 결과와 영수증 우선 확인. 8번 실제 소스·조작 출처 확인 전 음량 적용 금지. 사용자 창·실폰 보호.

- R10 적용 단계 금지. R11 단독 준비 결과를 확인하고 성공 영수증이 있을 때만 install-applied로 진행. 동시 대형 ARM·CE 금지.

- R10 작업 종료 확인 후 완료 시 해당 영수증 보존. R11의 새로운 양형 메뉴 주기와 복원 비교부터 진행한다. 2184/2185는 R11 개선형 콜드부팅 후에만 실행. R10은 별도 기록.

- astra92/a011-r10-retry-regression과 a011-r11-pair의 기존 로그부터 확인. 실기 미승인, R10 설치 준비가 끝나기 전 중복 CE 금지.

- 개선형 R10 정상 설치와 후속 복원 메뉴 시험 진행. 새 후보의 복원 목록 전체가 PC 보관본과 같은지 최종 확인. 미일치 시 R10용 유지.

- 진행 중인 R10 설치 결과와 콜드부팅을 우선 확인한다. 별도 display_retry의 3+4 표시 지연을 영상 도착·ACK·표시 순서로 분리하고 실제 안내와 음악이 겹칠 때도 검증한 뒤 통합 여부 결정.

- 재합류 직전 잔여 PCM과 장치 유휴 전환을 대조해 재감쇠 조건을 확인한다. 순정 이득 변경 금지.

- 미디어·통화 분리 권한이 확인되기 전 전역 B5로 위치를 복원하지 않는다. R10 가상 설치와 고부하 안내 시험 우선.

- astra92/a011-r10-enhanced-install-prepared.out과 cycle1 검산 후 install-applied로 진행. A011-R10의 화면 검사는 --r10, 후방은 MatchedA011R10Enhanced26.

- R10 정상 메뉴 설치 준비 종료와 쓰기 자료 검산 전 동일 시험 또는 다른 CE 중복 금지. 2155의 시각 거부 판정 보존.

- 2156 종료 후 --audit --idle-r8 검산. R10 후방·조작 경로 버전 분리, 개선형 정상 설치 준비. 최종 복사 전 D 운영 여유 확보.

- 고부하 1블록 거절이 기존 33ms 경계까지 지연되는 경로를 분리한다. 검증 기한을 늘리거나 점유 버퍼를 재제출하지 않는다.

- 다른 ARM·컴파일·CE 부하가 모두 끝난 뒤 0~3번 코어 check_a011_tuner --idle-r8, 원본 2155 보존. 적용·복원 후방은 별도 8~11번 코어에서 단독 확인.

- 2155 FM·DMB·AA 종료 후 근거 확인 전 다른 CE 금지. R8 지도 준비 후 후방 및 복원 이력 확인. R9 안내 버퍼 재사용 시 거절 5회 경계 별도 조사.

- 단독 2154 종료 및 검산 전 다른 CE 금지. 0~3번 코어에서 --audit --r8 대조 후 2155, 후방, 복원 순으로 진행. 2154 시험용 USB 수신기와 일반 설치본 분리.

- 다음 개선형 통합 시 radio91=True AV 635,904 B와 기존 핀 대조, FAT·홈·후방 재검증. 원본 R9와 기본형 유지.

- R9 안내 헤더 반환 후 영상 주기에 묶인 재시도 분리 검토. 3번 4회 성공·5회 중단 경계 보존. 원 안내와 새 세션 분리 판정.

- R8 정상 적용 영수증과 실제 쓰기 재검산 후 같은 이력의 install-cold. R9 안내 버퍼 재사용과 거절 동시 조건은 최초 실패와 후속 복구를 구분.

- R8 적용 완료와 저널 확인 후 동일한 이력에서 install-cold. R9 이후 입력 개선은 화면 DLL 1클러스터 증가를 검산하고 다음 통합에만 반영.

- R8 정상 설치 준비 완료 증거 대조 후 동일한 이력의 install-applied. R9 드래그 모의시험과 구형 창 응답 비교 계속.

- R8 준비 완료 시 Verified enhanced install-prepared와 영수증 검산 후 같은 이력의 install-applied. 별도 작업으로 긴 드래그의 두 점 표시 큐와 수신기 연동, 기존 12조건과 비교. 큐 선점·기존 창·거절 시 회귀가 있으면 R9 유지.

- 소스별 음량은 실제 사용자 조작 출처·안전한 적용 경로가 입증되기 전 관찰만 유지. R9 지도 입력과 안내 경합 결과 별도 집계.

- R8 개선형 준비 완료 검산 후 동일한 R8 이력에서만 후속 진행. R9는 독립 이력 필요. 최종 네 벌 실복사 전 D 여유 16GiB 유지 가능 여부 재확인.

- R9 조립 결과 확인 후 별도 재읽기. 기존 R8 개선형 install-prepared 완료 증거 확인 전 다음 단계 금지. 7회 이상 거절 10건은 최초 안내 미수락.

- R8 개선형 단일 설치 준비 이력 보존. --pressure 및 check_a011_resume_input --focus 결과 확인 후 다음 시험 선정. 후석 취침은 출력 분리 확인 전 장치 적용 금지.

- astra92/a011-r8-release-pressure.out, .err에서 후속 수신기 21행 전 필드 대조 확인. R8 설치 준비 완료 여부는 별도 확인. 어느 쪽도 중복 실행하지 않는다.

- R8 개선형 install-prepared 검사와 저널 보존 후 install-applied, install-cold 순서. 다음 통합 전 returned_guide와 기존 21개 출력 부하·선점 조건 비교. 3·12번은 실폰과 실제 출력 확인 전 보류.

- R8 정상 메뉴 준비의 종료·Verified enhanced install-prepared·JSON 확인 후에만 check_a011_cycle enhanced install-applied A011-R8 cycle1. R6 불명 경계를 R8의 통과 근거로 쓰지 않는다.

- 다음 통합 전 완료 표시와 대기 표시가 혼재한 헤더 및 선점 경로 확인. R6 복원 후방의 19번째 부분 합성은 표준 검사 거부를 보존하고 별도 진단만 사용한다.

- R6 복원 후방 검산 뒤 R8 개선형 설치 준비. 마지막 안내 버퍼가 폰의 포커스 반환 패킷 수신 중 완료되는 경우를 별도로 확인한다.

- 17시 48분 · 진행 중인 R6 개선형 복원 후방 시험 중복 금지. 종료·검산 뒤 R8 개선형 가상 CE 정상 설치 시작. 기본형 PC 전용, 실기·USB 보류.

- 17시 45분 · 최종 독립 복사 예상 여유 15.85GiB라 사전 공간 재확인·확보 필요. 원본·증거와 Gate 0 보존. 현재 PC에는 R8 검산 목록까지 준비.

- 17시 40분 · R6 개선형 복원 콜드부팅 영수증과 후방 MatchedA011R6EnhancedUndo26 확인 뒤 최신 R8 개선형부터 정상 메뉴 설치 시작. R7은 이전 대조군으로 보존. 2154·2155는 R8 설치 후만 실행.

- 17시 32분 · 다음 통합은 R7에서 양형 USB와 개선형 BT만 변경. 검사했던 ARM 코드·원본 대조와 전용 검산표 필요.

- 17시 30분 · R7에 남은 BT 소유권 수정은 다음 개선형에만 통합. 기본형 보존. R6 복원 적용 확인 후 같은 쓰기 이력으로 콜드부팅한다.

- R6 준비 중 astra92/a011-r6-enhanced-restore-prepared PID 26132/44012, CE 23128/30764. 종료·Verified와 astra88/A011-R6-enhanced-cycle1/restore-prepared.json 확인 후 같은 이력의 restore-applied → restore-cold → MatchedA011R6EnhancedUndo26 → R7 개선형 신규 설치. R7 설정 2144·튜너 2145는 콜드부팅 검증 후만 허용.

- R6 개선형 정상 메뉴 복원 준비는 16시42분50초부터 단독 CE 실행 중. 종료·Verified·restore-prepared.json 모두 확인해야 다음 단계 진행. 최종 보관 시 최소 9.80GiB 추가 필요.

- R7 독립 보관 해시와 R6 정상 복원 준비 종료 확인. 13번과 16번은 미디어·통화 전용 제어 권한 확인 전 실제 적용 금지.

- R6 개선형 정상 메뉴 복원 준비가 끝나면 영수증과 종료를 확인한다. 이후 R7 메뉴 설치 및 2144·2145는 각 한 번만 실행한다.

- R6 개선형 정상 복원 준비 PID 26132/44012 및 23128/30764 확인 후 같은 이력에서 적용·콜드부팅·후방을 확인한다. 이어서 R7 개선형 신규 메뉴 설치. 기존 폴더 재생성 및 동시 대형 CE 금지.

- R7 양형 생성 및 재읽기 확인. R6 복원 준비는 별도 단일 CE로 유지. 안내 재시도는 동일한 조건의 추가 반복 중지.

- R6 정상 메뉴 restore-prepared → applied → cold에서 강화한 파일별 검사를 유지한다. R7의 추가 할당은 별도 고정 필요.

- 통화 개별 위치 제어는 실제 전용 경로와 안전음 분리 입증 전까지 미노출. 진행 중인 ARM 안내 비교와 R6 개선형 복원 준비부터 확인.

- astra92/a011-r6-audio-limited PID 43016. 기준과 입력 전 재시도 양쪽과 대조. 저부하 화면 회귀를 확인하고 R7 구성 선정. R6 restore-prepared 별도 진행 중.

- 중복 금지. astra92/a011-r6-audio-before(.out/.err) PID 43148 결과를 a011-r6-audio-deadline.json의 before와 대조. astra92/a011-r6-enhanced-restore-prepared 종료·Verified와 astra88/A011-R6-enhanced-cycle1/restore-prepared.json 확인 후 restore-applied → restore-cold → MatchedA011R6EnhancedUndo26.

- 터치 보류와 재시도 두 방식 모두 중지. 4→5회 출력 거절 경계의 시간 소비 위치 확인. R6 개선형 restore-prepared 결과부터 확인.

- astra92/a011-r6-enhanced-restore-prepared PID 26132/44012, astra88/A011-R6-enhanced-cycle1/restore-prepared.json 확인 후 restore-applied → restore-cold. 같은 저널에서 매번 버전 A011-R6 명시. 이후 MatchedA011R6EnhancedUndo26 및 check_a011_wait --r6-undo.

- astra92/a011-r6-enhanced-rear-audit와 a011-r6-audio-post의 출력을 별도로 확인한다. 후방 검산 후 정상 메뉴 복원.

- 준비된 지도 후방과 ARM 기한 시험 진행 중. AAC 블록 합계와 화면 지연을 구분하고 기존 2134·2135를 중복 실행하지 않는다.

- 후방과 안내 지연 결과 확인 후 정상 메뉴 복원. 시동 상한은 실제 ACC·첫 출력 전 개입과 분리 권한 근거 전까지 미노출.

- R6 후방 진행 중. astra92/a011-r6-audio-deadline은 별도 ARM 비교로 보호 시간 250ms 고정, 5~10회 연속 거절과 터치 대기 경합을 확인한다.

- 후방 셸 43796, Python 40108/32092. astra92/a011-r6-enhanced-rear 종료 후 check_a011_camera MatchedA011R6Enhanced26으로 판독. 이후 정상 복원.

- 2134 시계 자료 대조 완료. 2135 진행 확인 후 기존 후방·복원 순서를 유지한다.

- 2135 단일 CE 셸 38856, Python 25160/33696. astra92/a011-r6-enhanced-tuner와 astra62/mtls89renderTuner1372135 확인 후 R6 개선형 후방·정상 복원. 2134 재실행 없이 분 경계와 실제 글자 모양을 저장 자료로 대조한다.

- 신규 ARM 조합은 설치본으로 간주하지 않는다. 2134를 끝낸 뒤 해당 자료로 검사하고 2135와 후방·복원에 단일 CE를 순차 사용한다.

- 단일 CE 2134 셸 38916·Python 15352/25408, astra92/a011-r6-enhanced-controls와 astra62/mtls89renderFooter174x2134 확인. 완료 뒤 2135·후방·정상 복원. 이전 2114는 실패 자료로 보존.

- R6 개선형 적용 125파일·설정 18개, RBMedia 다섯 구간 유지. astra92/a011-r6-enhanced-cold PID 43436과 install-cold.json 확인 후 2134 조작, 2135 튜너, 후방, 복원. 두 점 읽기와 표시권 재검사는 후속 통합 시 R6 전환 기능과 함께 검증한다.

- astra92/a011-r6-enhanced-apply 로그와 install-applied.json 우선 확인. 8번은 사용자 노브 대상·레벨 범위·음원 전용 권한 확인 전 실제 적용 금지.

- astra92/a011-r6-enhanced-prepare-resumed 로그와 astra88/A011-R6-enhanced-cycle1/install-prepared.json 확인 후 적용·콜드·2134·2135·후방·복원. 같은 ARM 시간 제한 시험을 반복하지 말고 동기 IPC 왕복 수를 줄이는 방향 검토.

- 절전으로 제한 시간 초과한 A011-R6-enhanced-cycle1-interrupted-move-1245 보존. 신규 준비 PID 34068·31472·22608·31776의 로그 및 install-prepared.json 확인 전 중복 CE 금지. 표시권 수정은 이후 통합 시 용량·회귀 검증.

- a011-r6-enhanced-prepare-guarded.{out,err} PID 30552/34052/25488/38300 및 R6 install-prepared.json 확인. 단일 CE 완료 전 다른 CE 금지. 설치 적용·콜드부팅 후 2134·2135, 후방, 정상 복원 진행. AA 32회 입력 무거절 시 최대 ACK 간격 406ms가 남아 있다. 15번은 독립 미디어 권한 확인 전까지 비활성.

- R6 개선형 준비 로그 a011-r6-enhanced-prepare-guarded 및 영수증 우선. 16번은 통화 전용 경로가 필요하다. 15번 후진 시 음악만 조절하는 경로를 일반 음향·경고와 구분한다.

- Workspace/astra92/a011-r6-enhanced-prepare-guarded.{out,err}, PID 30552·34052·25488·38300, astra88/A011-R6-enhanced-cycle1/install-prepared.json 확인. 이전 prepare 로그는 게스트 시작 전 차단. 현재 실행 재시도 금지. 종료·검증 후 check_a011_cycle enhanced install-applied A011-R6, install-cold, 2134·2135와 후방, 복원·기본형 및 2주기 진행.

- ARM a011-r4-burst·a011-r6-burst 종료. R4 설정 2114 종료와 실패 자료 보존 확인 뒤 R6 개선형 메뉴로 진행. 별도 R4·R6 동일 영상 AAC 시험 준비 중.

- R4 종료 후 R6 개선형 메뉴 검증. R6 콜드부팅 확인 전 check_a011_controls --r6 및 check_a011_tuner --r6 실행 금지. 별도 ARM 모의 a011-r6-burst 확인.

- R4 설정 시험 2114 PID 10284·36556·셸 24260 및 a011-r4-enhanced-controls 로그 확인. 종료 후 단일 CE에서 check_a011_cycle enhanced install-prepared A011-R6 진행. R5는 같은 전환 누락이 있어 설치 시험 중복 금지.

- R4 설정 2114 결과를 보존한다. 별도 ARM a011-r5-handoff는 종료·기록 완료. 단일 CE 종료 확인 뒤 R5 개선형 정상 메뉴 설치를 시작한다.

- 단일 CE 유지. Workspace/astra92/a011-r4-enhanced-controls.{out,err} 및 셸 PID 24260, 파이썬 10284·36556 확인. mtls89renderFooter174x2114가 있으면 재실행 금지. 완료 후 필요 시 동일 0~3 코어 --audit만. 별도 ARM 모의는 a011-r5-handoff.{out,err} PID 19256·14692. 결과 보존 뒤 최신 R5 개선형 정상 메뉴 check_a011_cycle enhanced install-prepared A011-R5, 이후 적용·부팅·후방·사용·복원 및 기본형과 반복 검증. R4 전용 설정·튜너 경로를 R5로 표시하지 않는다.

- a011-r5-handoff PID 19256과 a011-r4-enhanced-cold PID 36992 확인. 첫 설치·설정 검증 증거를 확보하고 R5 실제 정상 메뉴 주기로 이어간다. R5 검증에 R4 결과를 대입하지 않는다.

- a011-r4-touch-compact 9건 확인, 수신기 크기·실패 안전성·입력 6개 비교. R4 적용 7616 확인 후 USB 없는 부팅.

- R4 install-applied의 Verified·영수증·종료 확인 후 install-cold, 설정 check_a011_controls(2114), 후방 비교, check_a011_tuner(2115) 순차 진행. 설정과 미디어는 각각 0~3번 코어.

- R4 16헤더에서 일부 블록을 수락한 뒤 다음 출력이 막히는 경우를 별도로 대조한다. R4 준비 중 단일 CE 유지.

- R4 첫 준비 진행을 유지한다. 13번은 실기 음향 분리와 앰프 방향 확인이 필요하다. 가상 추가 작업은 12번 설치 화면과 AA 안내 오류 복구 우선.

- R4 개선형 준비 Verified와 영수증을 확인하고 순차 적용한다. 양형별 첫 restore-cold까지 마친 뒤에만 동일 형식 A011-R4 cycle2 실행.

- R4 개선형 준비 PID 41728과 관측 자식, a011-r4-enhanced-prepare.out 및 .err, A011-R4-enhanced-cycle1/install-prepared.json 확인. 실행 중에는 유지. 정상 종료와 Verified 확인 뒤에만 check_a011_cycle enhanced install-applied A011-R4. 다음 USB 없는 install-cold와 check_a011_controls 순서.

- a011-r4-enhanced-prepare PID 41728 확인. 정상 적용과 콜드부팅 후 코어 0~3에서 check_a011_controls 1회. R4 후방과 복원은 별도 순차 실행.

- R4 개선형 install-prepared PID 41728, astra92/a011-r4-enhanced-prepare.out 및 err, astra88/A011-R4-enhanced-cycle1부터 확인. 중복 금지. 성공 시 install-applied와 install-cold 각각 A011-R4 명시.

- a011-r1-enhanced-undo-rear-audit.out에서 첫 8쌍과 전경 시간 판독. 후방 시험 자체는 종료. R4 개선형을 정상 메뉴로 설치해 settings 23단계 확인 예정.

- R1 복원 후방 종료·검산 뒤 다음 대상은 check_a011_cycle enhanced install-prepared A011-R4. R3 통합본을 대신하며 기존 R1~R3 자료는 보존한다.

- R4 빌드 a011-r4-pair 및 회귀 a011-r4-handoff1, R1 복원 후방 a011-r1-enhanced-undo-rear의 종료와 증거 확인 후 다음 가상 CE 진행. 실물 작업 없음.

- astra92/a011-r1-enhanced-undo-rear.out 및 err 종료 후 check_a011_camera MatchedA011R1EnhancedUndo26 검산. 동시에 대형 CE 추가 실행 금지.

- astra92/a011-r1-enhanced-restore-apply.out과 restore-applied.json 및 PID 11768 종료부터 확인. 중복 금지. 성공 시 check_a011_cycle enhanced restore-cold A011-R1 뒤 복원 후방 비교. R3 실폰은 유휴·단독 검증 환경 필요.

- R1 복원 준비가 정상 종료되면 restore-applied → restore-cold. 별도 준비 중인 R3 보관용 목록은 03-Restore의 enhanced와 base를 교차 사용하지 않는다.

- R1 가상 복원 준비의 실제 성공과 프로세스 종료를 확인한 다음 check_a011_cycle enhanced restore-applied A011-R1 실행. release.json과 oem.mmc 모두 보존.

- R1 restore-prepared 진행 및 영수증부터 확인. 12·3번은 R3 설치 후 실제 조작과 실폰 출력 확인 필요. 13번은 미디어 전용 분리와 방향 및 경고음 보존 실증 전까지 출력 제어 금지.

- R1 개선형 복원 준비 영수증과 정상 종료를 확인한 뒤 restore-applied, restore-cold 및 MatchedA011R1EnhancedUndo26으로 진행. 이후 통합 시험은 R3 양형으로 직행. R3는 check_a011_cycle enhanced install-prepared A011-R3 등 버전 필수.

- astra92/a011-r3-pair 출력과 R3 양형 패키지부터 확인해 재검산하고 R1 복원 준비 프로세스와 영수증 확인. 복원 준비 중복 실행 금지.

- R1 개선형 restore-prepared 종료와 정상 영수증을 먼저 확인. 이어 check_a011_cycle enhanced restore-applied A011-R1, 검증 뒤 restore-cold. 복원본의 MatchedA011R1EnhancedUndo26은 별도 단독 CE에서 수행. 최초 설치본 후방 재실행 불필요. R2 및 기본형·조기 후방은 미확인.

- R1 후방 해제·복귀 및 경고 픽셀 확인. R2 실폰 출력과 설치본에서 12번 실제 설정·지도·AA 조작을 연속 검증한다.

- R1 개선형 후방 종료 확인 후 오프라인 감사 및 정상 메뉴 복원 준비. 기존 시험과 독립된 R2는 R1 기록을 사용하지 않는다.

- CE 중복 금지. R1 후방 종료 후 check_a011_camera MatchedA011R1Enhanced26으로 감사. 정상 복원은 check_a011_cycle enhanced restore-prepared A011-R1부터. R2는 별도 버전과 새 경로를 사용한다.

- R1 개선형 콜드부팅 검증과 R2 양형 빌드 분리. 후방은 정상 부팅과 저널을 먼저 확인. 이전 결과 재실행 금지.

- 설치 준비 영수증과 프로세스 종료 확인 후 적용, 콜드부팅, MatchedA011R1Enhanced26 순서. A011 후방 시험 시 기존 check96_rear의 전용 코어 검사 유지.

- 첫 설치 준비 중복 실행 금지. Workspace/astra92/a011-r1-enhanced-prepare.out 및 .err, Workspace/astra88/A011-R1-enhanced-cycle1/install-prepared.json 및 진행 프로세스 확인 후 다음 단계. 최종 설치 가능 판정 전 실물 USB 변경 금지.

- A011-R1 설치 준비 진행부터 확인. install-prepared.json 및 정상 종료를 확인한 경우에만 check_a011_cycle enhanced install-applied. 실폰 새 포커스·BT 자동 재개 및 12번은 CE 단독 사용 가능 시 검증.

- 09시 51분 · A011-R1 정상 설치 준비 프로세스와 영수증을 먼저 확인. 준비 검증 통과 후 동일 폴더에서 check_a011_cycle enhanced install-applied. 장시간 시험 중 12번 실제 출력 표시 및 99회 거절 안전 복구 진행.

- 09시 33분 · 보고서 대조 완료. 기존 205·206 세 실행에서 초기 감쇠와 순정 음량 적용 순서, 최대 영상 ACK 간격을 우선 대조한다. 가상 CE와 실폰 결과 분리, 사용자 세션 보존.

- 09시 27분 · 측정 기준을 유지하고 기존 가상 .061에서 초기 음량 적용과 DMA 제출 순서, 최대 영상 ACK 악화 확인. 통합·실폰 과제는 READY.md 유지.

- 09시 22분 · 205·206의 기존 원본으로 초기 DMA 표식과 영상 ACK 지연 비교. 중복 부팅 금지. 206은 PC 전용으로 유지. 사용자 창·실폰 및 실기 HOLD 유지.

- 09시 08분 · 보고서 작성 완료. 중복 설치·부팅 없이 205 내부 무음 조사부터 재개. 사용자 환경과 E 보존.

- 09시 07분 · 기존 Route205Packet 1 출력과 영상 응답으로 무음 위치를 먼저 대조. 수정 후 동일 인자 재사용 금지. 격리한 새 번호만 사용. 정상 설치·복원·후방과 실폰 전환 대기.

- 205 경로별 출력 버퍼 검증을 이어간다. USB는 4개, BT 음악의 안내는 16개. 동일 화면과 메모리·선점·종료 및 최초 레벨을 구분한다.

- 203 · 외부 음악 전용 안내에만 추가 버퍼를 두고 USB 음악 경로를 보존한다. 204 짧은 PCM 단독 경로의 ARM 회귀와 가상 CE 재검증. 실폰·고부하 35/36 별도.

- 201 이후 첫 4슬롯 뒤 점유 응답 원인 분리부터 재개한다. 독립 CE 중복 실행 금지. 승인폰 1-2 일반 상태만 관측.

- 다음에는 201 관측에 맞춰 4번째 성공 직후 rc 33을 헤더 검사와 실제 WaveOutWrite로 분리한다. 199/200 세 건은 재부팅 없이 check199_pair 1 2 1, check201_tail로 재검증 가능. 이전 140 반복 금지. 실폰이 유휴일 때만 연계한다.

- 200 · 199의 동일 입력 고정/가변 제출과 가상 CE 출력 검증을 이어간다. 후속으로 200의 실제 CE 장치 반환과 다음 안내를 검증. 48ms/99회 거절과 실폰 BT 재개를 별도 관리. PC READY·FIELD READY 및 기존 안전 조건 유지.

- 12/31 08:07 · 196의 .061 출력 검증이 우선. 194의 기존 회귀를 보존하고 104의 외부 음악 모의 상대를 분리 사용.

- 198 · 194의 시각·RAM 검사를 보존하고 196 전용 가상 CE에서 채널 6과 WaveOut·DMA 대조.

- 197 · 1~20ms 전체 패킷 경계 및 실제 .061 출력 검증을 분리한다.

- 196 · 36장 대조 및 지연 반환 별도 확인. .061의 실제 가변 길이와 실폰 A2DP 동시성 검증 전 설치 후보 편입 금지.

- 195 · 고정 길이의 두 실패 시험을 보존하고 새 패킷 길이와 비교.

- 194 음향 · 127·255 미검출 및 AAC 연속성 별도. 스피커 검증 전이다.

- 194 · 출력량 차이는 실제 AA 재생 동일성으로 간주하지 않는다. 193 긴 안내 및 실폰 통합 계속.

- 193 · 분리 경로에서 경계 처리와 지연 누적을 분리하고 전체 PCM으로 비교.

- 192 · BT 선택 연속 안내에서 긴 표본·영상 경합, 출력 거절 후 재합류 및 #12 표시를 먼저 확인. 35/36 고부하와 복원 후 첫 8쌍을 별도 관리. 실폰 상태 보호.

- 191 · STOP 없이 채널 CLOSE가 왔을 때도 마지막 안내 버퍼와 관측 해제 확인. 정상 차량 및 실폰 연결은 보호.

- 190 · 안내 사이 WaveOut 점유, 드라이버 반환이 늦는 상태와 연속 안내를 확인. PC 후보만 사용.

- 189 · USB 음악 모의 검사를 유지하고 BT 선택 시 서비스 협상 및 USB 안내 전용 경로 확인. 인증·출력·마감 조건 유지.

- 187 · PC64 및 178 유지. 순정 전경 복사 중 노출 조건, 정상 메뉴 복원 후 첫 8쌍은 여전히 HOLD.

- 187부터 PC64+기존 media95 안내창 대조로 후방 복사 대기를 분리한다. 1811은 완료, 재사용 금지. 184 새 장치용 합성 경로의 두 복호기 통합·실폰 유휴 확인 병행. 182 이전 핀은 e868cd01로 재현한다.

- 181 후방 기록과 185 통합 회귀 최종 대조. 영상 상태 주입으로 확인한 184를 실폰 BT 자동 재개로 집계하지 않는다.

- 184 · 실제 장치용 안내 사이 공백 처리에서 복사 도중 선점 시 이전 음악 재합류 상태가 사라짐(2017). 원인 수정 후 같은 드라이버 오류와 구분 검증.

- 후방 1811 완료 시 첫 8쌍을 엄격히 대조. 이어서 출력 복사 중 선점부터 새 안내의 PCM까지 외부 음악 연계 경로를 통합 시험한다.

- 181 · 후방 PC64 콜드부팅을 rear1811에서 수집 중. 182는 새 오디오 출력 획득 뒤 남는 이전 선점 표시의 모의 ARM 수정과 양형 빌드 확인.

- 181 · PC64와 불투명 DMB를 적용한 후방 우선 배치의 26M 역방향 입력을 PC52와 비교. AV101의 CE 통합은 별도다.

- 179 · media95를 적용한 PC52의 지도 전후 DMB 2회와 기존 12단계 회귀 확인. 180은 순정 파일 보존용 AV101 압축 후보를 독립 ARM에서 검증.

- 178 · .061 순정과 달리 개선형 DMB 497 모서리 48곳이 투명하다. 다른 리소스와 키를 보존한 채 별도 후보로 첫 진입·복귀 확인.

- 1742 · 통합 SW 및 173 선점 후보 대조, 1722 재시작 뒤 약한 신호·음악 동시성, 후방 P0와 3번 DMB 우선. 실제 연결·USB 보호.

- 176 · 1742의 기준 AAC 및 새 홈 콜드부팅 결과 보존. 음악은 STOP 시 마지막 192개 잔여 프레임 재사용 금지, 새 세션 지연과 실제 SAF 감쇠 분리. E 및 실차 HOLD.

- 175 · 실제 통합 후보의 두 FAT 반환과 정상 메뉴 반복 복원 재검증. 175는 A010 수신기 기준 예산이며 설치 승인 불가.

- 174 · route174b의 verified174 1742 및 footer174.json 검사. 단일 실행으로 전체 해결 판정 금지. 실폰 연결 보존.

- 173 · copy173은 170 대비 별도 프로필. 가상 CE 재시작 비교 종료 뒤 새 프로필과 최종 패키지 적합성을 구분해 검증.

- 172 · 1702 종료 확인 후 동일 조건 1722 및 check172_signal 비교. 두 번째 비교 전 승격 금지. 실폰, 지속 무음, 후방 첫 8쌍 미검증.

- 06:07 · 1662 USB와 1701의 합성 PCM·DMA 구간과 표식 차이 우선 대조. 169의 독립 빌드는 통합본으로 사용 금지. 후방 첫 8쌍과 새 FAT 반환 검증 유지.

- 1701 · 1662 USB와의 PCM 차이를 안내·음악·DMA 구간으로 나누어 확인. 기존 LCD 대조와 폐기 0 기준 유지, 재부팅 반복 불필요.

- 171 · SW170 실제 CE 세션 및 169 양형 구성의 정적 연결 결과를 구분. PC READY와 USB는 계속 대기.

- 169 · 1701 격리 SW에서 정수 복호기와 반환 처리 통합 검증. 실제 복원본의 두 FAT 반환 시점 및 잔여 쓰기는 새 후보마다 확인.

- 1662 · 12번 실제 출력·같은 설치본의 재부팅을 별도 검증. 가상 설정 인계는 완료. 169 메모리 구성 검사 결과 확인.

- 168 · 새 장치 빌드 3파일을 RAM 설치·복원 목록에 대조. 정리 대기 신호를 스피커 출력으로 해석하지 않는다.

- 167 · SW 설치 후보 유지. DSP 전용 격리와 실제 DMA 반환을 구분하고 1662 두 번째 연결의 저장값과 UI를 확인한다.

- 165 · 12번 개선형 설정을 새 가상 CE 세션에 인계해 현재/다음 경로 확인. 실폰·설치본·자동 재개는 별도 검증.

- 164 · 제품 USB 안내 빌드와 개선형 12번 음향 표시 연결을 우선 확인. camera161full 재실행 불필요.

- 다음 예약은 Workspace/astra92/camera161full.err 결과·프로세스부터 확인. 163 유한 장애 뒤 재요청, 162 양형 통합, 후방 배치 및 실폰 유휴 확인 후 실제 출력 검사 순.

- 163 · 99회 한도와 별도로 유한 거절 소진 직후 재요청 검사. 기존 실패는 남긴다. Workspace/astra92/camera161full.err의 최종 Ran·OK/FAIL과 건너뜀 확인.

- 162 · 최종 SW 양형에 158·160·161·162 반영 여부를 재검사한다. 실폰 재합류·BT 자동 재생 별도.

- 161 · 버퍼 복사 도중 선점과 일반 출력 실패의 재합류 차이를 확인하고 전체 회귀 종료 후 오류·건너뜀 점검.

- 160 · 제품 SW 통합본에서 기존 선점·복귀와 후방 첫 8쌍 검증 유지. 기존 버퍼 수명과 늦은 선점은 변경하지 않았다.

- 159 · 동일 실폰의 유휴 상태가 확실할 때만 실제 BT 출력 및 자동 복귀·설정 영속성 확인. 157 이전 실패는 그대로 유지.

- 157 · PC63에서 긴 안내와 실제 설정 조작 경로를 함께 검증하고 원본 화면과 신호 게이트를 유지한다. 삼성폰 1-2는 승인 일치나 유휴 미확인 상태다.

- 158 · 다음 설치 후보에서 제품 드라이버와 연결·재획득 확인 필요. 독립 시험 결과는 AUDIO.md 참조. Lead1은 9,056B 녹음 폐기로 실패를 유지한다.

- 먼저 slice154ce3.out 정상 종료 뒤 check150_audit 3 Slice 및 check156_overlap 3 Slice. 동일 525클러스터에서 긴 패킷 먼저인 역순도 시험한다. 최장 제출 간격과 동시 영상 수 회귀를 함께 추적한다.

- 155 · 최종 개선형 후보 실제 크기와 임시 파일별 점유를 합산한다. 승인 전에는 신규 후보 없이 기존 A010과 복구본 파일을 그대로 보존한다.

- 152 이후 · 긴 패킷의 부분 잔량이 영상 처리와 겹치는 구간을 분리한다. 신규 실험은 안전 검사와 34블록·영상 30장 대조 유지.

- 153 · 최종 통합 때 새 i30aa.exe와 설치 파일 용량을 다시 고정하고 기존 설정 유지·복원과 실폰 경로를 별도 확인한다. 152 장문 안내 시험은 진행 중.

- bound151ce1과 long151pressure1 진행 확인 후 check150_audit 1 Bound. 실차·실폰 출력과 모의 경로 분리.

- burst150ce1의 큰 패킷과 짧은 안내 결합 시험 진행 확인. 2KiB 고부하 거절 주입은 별도 유지.

- Workspace/astra92/look149ce1.out·err와 프로세스 확인 후 정상 종료 시 check144_timing 1 Look. 147·144의 11번 블록 및 영상 간격 비교.

- 148은 긴급 전용 후보로 격리. 일반 138 회귀는 기록과 소스 해시 외 동일. 실기 제출 보류.

- 147의 기한 전 표시에 한해 기존 4ms 폴링 경계를 별도 시험. 전체 검사와 보호 규약 유지.

- 145 저장 화면은 controls142의 동일 PNG 사용. 실제 장치 출력 검증은 기존 정상 세션을 보존한다.

- 실제 후보 저널에서 임시 파일 동시 점유와 회복 경로 확인. 설치 허용에 146 계산만 사용하지 않는다.

- PC63의 10칸 비교는 panel145ce1 진행 여부부터 확인. 기존 세션 보호, 중복 실행 금지.

- 142 · 실폰이 유휴일 때 12번 경로·재연결 대조를 진행한다. 143과 144의 영상 표시 경합 영향을 검증한다.

- 142 PC63 패널 결과와 143 10칸을 확인하고 11번째 안내 제출 전 영상 표시를 분리한다.

- 141 · Workspace/astra92/build141ref1 로그 확인 후 139 기준 523클러스터 유지, 141 전용 524클러스터 및 기존 미디어 연속 배치·장치 재획득을 별도 검증한다.

- 139 · 첫 제출부터 마지막 ACK까지 어느 구간에서 응답이 밀리는지 확인한다. 141 이전 빌드와 이후 빌드를 섞지 않는다.

- 140 · 버퍼 추가 확대를 보류한다. 출력 거절과 수신 루프의 종료·재연결 시 소유권을 검증한다.

- 137 · DMB의 검정 모서리가 최초 표시와 재진입에서 달라지는 원인을 비교한다. 화면 기준은 변경하지 않는다.

- 139 · 영상과 안내 응답의 반복 편차를 비교하고 2KiB 거절 시험과 구분한다.

- 138 · LDNDW는 옵션 유지. SW 설치 조건에 추가하지 않는다. 137 DMB 17픽셀 차이와 139 오디오·영상 검증 지속.

- 136 · 화면에 공개한 메모리 수명 유지. 9칸 평면 복사 통합 대조. 137은 tuner137ce1의 기존 상태부터 확인.

- 135 · check135_edges 1 기록 유지. 영상 작업자의 기존 정렬 복사 코드를 폐쇄 CE에서 대조. 관측과 음성 종료 추정을 구분.

- 134 · queue132ce2와 check134_rejoin 2 완료. 다시 실행하지 말고 wave134-repeat.json에서 이어서 검증. 복귀 응답과 실제 안내 소유권을 구분하고 경고·선점을 보존.

- 134 · 10칸 두 번째 결과 및 포커스 경계 확인 후, 점유 소유권·후방 선점 확인을 유지한 채 영상과 안내 경합 개선.

- 134 · queue132ce2 단독 재시험은 기존 결과 폴더부터 확인. check134_rejoin 2로 기존 엄격 검사와 최종 DMA 대조 후 기록. 미디어 명령·기한·실물 미변경.

- 133 · 최종 두 제품·복원본·한국어 안내서는 해당 빌드의 근거로 별도 검증 필요. 04·05는 기존 위치에서 verify만 사용.

- 129 · 기존 16초 기준 보존. 실세션 3·12 및 DMB 첫 화면 대조는 남음. 128 단독 부하 재측정 중.

- 별도 호스트 부하 없는 직렬 8헤더 후보 재검사. 실기·사용자 환경·USB 보존. 미디어 대역 전환 확인 계속.

- 가상 CE에서 8헤더 직렬 후보와 FM 대역 전환을 대조한다. AV101은 실행 연결과 설치 검증 전까지 PC 분리 유지.

- 선행 슬롯 상태를 구별하는 후보와 127 계측군 비교. 새 FM1·FM2·AM 전환은 별도 PC63 게스트에서 검증.

- 125에서 영상 작업자 완료 후 화면 표시와 안내 재서비스의 경합을 분리한다. 24건 시간 분해는 check126_latency에 보존. 첫 홈·후방 및 최종 설치 검증도 유지한다.

- Prime125의 8~10번째 안내 85~96ms 지연을 기존 stages64와 USB 기록으로 분해한다. 제출 후 ACK 유지. PC READY 잔여 6그룹은 oasis91/READY.md 참고.

- 장치 1의 마지막 20ms 누락 개선을 유지하면서 무음 악화를 줄이고 실제 제출·출력 구간을 함께 재검사한다.

- 온전한 640바이트 단일 안내가 직전 헤더 뒤에 들어갈 수 있는 조건과 기존 점유·취소·만료 보호를 검증한다.

- 동시 안내 12 ACK와 실제 제출 11건 차이를 분리해 확인한다. FM 가상 튜너는 Preset122 전용으로 유지한다.

- 승인된 모의 안내 640바이트 한 블록과 최종 ACK·STOP 순서를 ARM과 CE에서 추적. 프리셋 시험 중복 금지.

- deep121ce1 정상 종료 후 check117_voice compare121 1. 가상 튜너에서 509회 이상 반복된 프리셋 조회를 독립 비교.

- fm118ce2의 fm118.json·clock89.json·화면을 대조. deep121 사전 검사 통과와 CE 미실행 확인 뒤 전용 장치 8헤더 시험.

- refill120ce1 정상 종료 확인 뒤 check117_voice compare120 1 실행. 미결과·무음·ACK·30장 기록 후 PC63 FM1182의 튜너 보고와 홈 수신 경계 확인.

- PC63 FM1181 실패는 유지. PC49 비교 종료. refill120ce1 결과 확인 후 다음은 튜너·홈 양측 계측을 갖춘 check118_fm run 2.

- PC49 FM 대조는 기존 TouchFM2를 보존하고 PC63과 같은 route96 전용 증분 검사를 추가한 새 태그로 진행.

- packed119ce1 종료 확인 및 check116_pending compare119 1. 동시 CE 금지. check98_fm run은 TouchFM2 미존재 시 한 번만.

- 중복 없이 fm118ce1 확인. 순정 안내 장치 경쟁, 수신과 화면 표시 경합 검토. 1-2 삼성폰 재생·통화 상태 미확인, 연결 유지.

- SAFPlayer의 WaveOut 장치 1과 GDdmedia 계열 장치 0을 분리해 검증. 1-2 삼성폰 부모 일치, 상태 변경 없음.

- wait116worker1을 확인해 중복 실행 방지. PC56 WaitPresentWorker1과 WaitPresent1 비교. 이후 순정 SOUND 경로 조사 계속.

- controls114bt2 중복 금지. 외부 음악 경로 검산 후 순정 안내·SPDIF의 CE 출력 구분을 읽기 전용 확인. 신규 GSW 실물 대기는 FIELD에서 관리.

- astra92/controls114bt2.out·err, astra62/mtls89renderExternal104RouteControls2를 우선 확인. check114_external 2 진행 중 중복 실행 금지. check104_signal.audit('2',route108=True,controls114=True) 검산 및 화면 대조 후 별도 보고.

- O110 other와 map clock 이후 fresh entry 미발생. 취소된 지도 갱신의 수명과 표시권을 분리하고 기존 조작 검사를 유지한다.

- 새 설정 버튼과 토글의 실제 CE 표시·동작과 새 지도 창 복귀를 검산한다. 실행 중인 controls111ce1 중복 금지.

- check109_present 1 종료 후 check104_signal.audit('1',waiting=True,present109=True)로 두 종료 이벤트와 IN 회수·출력 확인. 실패 시 astra62/mtls89renderExternal104WaitPresent1 보존. 지도 재생성은 현재 접촉을 폐기한 뒤 새 사용자 동작만 허용하도록 별도 연구.

- route108ce2 이후 단독으로 대기 IN 조건과 PRESENT109를 비교. 두 종료 이벤트 필수. 기존 사용자 전원 끄기와 실기 HOLD 유지.

- check107_wait serial 1로 대조 후 동일 조건 wait worker 1 시험. 실패 후보 제품 제외. PC READY 및 실기 HOLD 유지.

- 실제 영상 30장과 안내 12개를 전부 동시 처리하며 USB 읽기 전 대기 개선. guide104pair 대조군 재실행 불필요.

- astra92/guide104control1.out·err와 astra62/mtls89renderExternal104Control1 확인 후 check104_pair 1. 안내 전송~첫 읽기와 WaveOut~가상 DMA 출력 손실 분리. 실제 사용자 전원 끄기 존중.

- PC57 통합 전 GDI 압박과 후방 선점 재검증. 지도 재생성 자동 복귀는 새 창의 소유권을 확인하기 전까지 거부 유지. 별도 check104_launch 1 실행 중 중복 금지.

- PC57 panel103ce1 종료 뒤 check103_panel audit 1. 후방은 첫 8쌍과 선점 해제 판정 유지. 2차 복원 비교는 CAMERA.md 참조.

- check103_panel run 1은 trace100ce3와 같은 마스크 0x00f, BelowNormal. 정상 종료 시 check103_panel audit 1, 처음과 완성 화면·지도·음향을 대조. 재빌드 불필요.

- rear102second1 종료 후 check102_return audit. PC57은 원래 FAT 길이를 맞춘 독립 합성 대조용이며 사용자 창에는 적용하지 않는다.

- PC56 지도 20회 방문·재생성·종료 확인. 앱 첫 화면은 버튼만으로 조작 준비를 판정하지 않는다. 제품의 첫 표시를 별도 개선하고 후방은 CAMERA.md의 2차 복원 비교로 계속.

- trace100ce3 종료 확인·check100_return 3 검산 후 빈 시험 슬롯에서 check96_rear Matched102A010UndoSecond26 (마스크 0xf00), check102_return audit. 사용자 창 보호.

- PC56 가상 상대의 외부 음악 + USB 안내 전용 경로를 분리해 통합. 기존 USB 음악 66·안내 12·영상 42 검사는 그대로 유지.

- PC56 trace100ce3 종료 확인 후 check100_return 3 및 화면 검산. 두 번째 복원 콜드본의 후방 동일 조건 검증은 기존 대형 CE 종료 후 별도 실행.

- 기존 창 보호. 소유권 반환 후에만 새 창에서 승인된 시험폰으로 BT·USB 안내·자동 재개·AAC·12번·3번 확인. 두 번째 복원 종료 쓰기 개수 차이를 소유권으로 대조.

- 2회차 준비 성공 후 check98_repeat restore-applied와 restore-cold 순차 진행. 적용 영수증은 rear101-restore-applied.json. check101_release second에 해당 oem.mmc 해시 전달. 이후 PC56 run 3. 최신 개선형만 PC READY 후 승인 USB 대상.

- 2회차 restore-prepared.json 확인 전 재실행 금지. 완료 시 restore-applied, restore-cold, 2회차 반환·파일 위치·잔여 쓰기 확인 후 별도 PC56 run 3. 실폰 1-2는 관찰만.

- 기존 2회차 정상 복원 준비 진행 상태와 증거 우선 확인. TI 실제 명령·성능 미판정. SW 기본값 유지.

- AV101은 실제 CE 로딩·화면 소유권과 설치·복원 확인 전 실험용. 초기 ARM 비교는 check101_cost. 기존 2회차 restore-prepared 중복 실행 금지.

- 실제 H.264 처리와 수신 루프에서 안내 종료 후 독립 채널 지속 여부 별도 검증. 기존 연결 보존, 지정 포트 외 유휴 재연결 금지.

- 개선형 AV 별도 자료와 ARM 비용을 선별 구성 예산에서 차감. 선행 해제 검증 없이 설치 허용 금지. 2회차 복원 준비 완료 시 적용과 콜드를 순서대로 진행.

- 복원 준비 영수증 확인 후 가상 restore-applied와 restore-cold 순차 진행. 이후 PC56 run 3. 사용자가 실폰 사용 허용, 포트 1-1인지 읽기 전용 재확인 후 활성 연결 보존.

- 대형 CE 단일 실행. 현재 2회차 복원 준비 검사 후 restore-applied·restore-cold. 다음 별도 지도 진단은 check100_trace run 3, check100_return 3. 기존 창 재지정 금지.

- 지속 거절 후 정상 STOP과 새 포커스·START, 다른 채널의 실제 처리 확인. 자동 재생·허위 ACK 금지. 새 후보는 실폰 사용 전 모의 통합 필요.

- PC-Packages의 04·05는 oasis91_archive verify로만 재확인. 최신 개선형·기본형·대응 복원·안내서에 각각 독립 파일별 검증 자료 필요. 현재 실행 중인 trace100ce2 종료 전 대형 시험 금지.

- 물리 DSP 제출 HOLD. SW 기본 경로 유지. 기존 O89 identity 로그와 상세 이유를 모두 남기는 PC56 교정본 검증 후 2회차 정상 복원 진행.

- 2회차 정상 복원 준비→적용→콜드 순차 실행 후 1회차 복원 27구간과 비교. 실제 후방 첫 8쌍 기준 별도 유지.

- PC55 첫 홈 기준 실패와 지도 복귀 유지. 2회차 설치 적용 정상 검산 후 install-cold 진행. 기존 35개 및 SOUND 근거는 FEATURES.md, AUDIO.md. 최종 종료 조건은 READY.md.

- SOUND의 통화·경고 분리와 사용자 설정 보존을 별도 확인한다. 12번 지도 창 동일성 실패는 기존 소유권 검사 유지. 유효한 install-applied.json 없이 재부팅 시험 금지.

- 진행 중인 install-applied 성공·영수증 발급과 저널 검산 뒤에만 check98_repeat install-cold를 1회 실행. 다른 CE와 동시에 시작하지 않는다.

- PC55 종료·closed89.json 확인 후 check99_route audit 1과 nav-visit11-media.png, nav-visit12-media.png 점검. CE가 비면 check98_repeat install-applied 한 번만 실행. 이후 install-cold와 정상 메뉴 복원 순서. #3 check98_fm은 별도 시간대.

- 시험 프로세스·폴더 중복 확인 후 CE가 비면 check99_route run 1 및 audit 1. 2회차 설치는 install-prepared.json 검증 후 install-applied.

- 새 그림 후보의 첫 동의·후방 추가 복호 비용 및 실제 설치 중 동시 점유를 확인한다. 사용자 창 live18 보존. 기존 2회차 준비와 FM 시험을 동시 실행하지 않는다.

- 가상 CE 중복 금지. 새 선점 경로는 세대 검사 증가와 TI 대상 성능·소유권 검증 후에만 통합. 2회차 install-prepared.json 확인 전 적용 금지.

- 진행 중인 설치·복원과 사용자 창 보존. 준비 성공 및 install-prepared.json 확인 뒤에만 check98_repeat install-applied. 가상 CE가 비면 check98_fm run 및 audit 별도 진행.

- 단계별 동시 점유 축소를 우선한다. 반복 설치와 PC49 FM 대조는 별도 실행. 미등 관측은 모의 경로, DATC·외기온·실차 확인은 보류 유지.

- CE 한 개만 사용. 준비 단계의 시작 약 630초 후 별도 시험 프로세스만 성능 코어에 배정, 우선순위 BelowNormal 유지. repeat98-affinity.log 참조. 다음 단계와 FM 시험 중복 금지.

- 가상 준비 결과 및 전체 회귀 확인. 기존 미디어를 유지한 설치 대조와 3번 연결 중 전환, DATC 표시의 수신 근거·유효성 확인을 이어간다.

- 두 번째 설치·복원 순서와 화면별 배치 검산은 oasis91/CAMERA.md 및 MEDIA.md 참조. 각 단계 결과 JSON이 있어야 다음 단계 진행.

- 완전한 첫 홈 판정과 3번 FM·AA 전환 경로 분리 검증. 같은 기준의 미디어 카드와 지도 복귀 확인.

- 실제 표시 전 핸들·선점 검증과 화면별 배치 비교 필요. 2회차 가상 설치는 기존 저널에서 한 단계씩 진행.

- PC54 run 3 정상 종료 시 check97_route_session audit 3 및 실제 LCD 확인. AV89를 순정 ARM 로더와 연결해 검산하고 반복 복원·저용량과 화면별 지연을 확인. 편의 기능 중 실기 대기 조건은 분리.

- PC54 run 2가 정상 종료하면 check97_route_session audit 2 및 실제 LCD 확인. P0는 기존 atlas89와 원본 미디어 보존 경로를 우선 검토.

- 복원 저널의 단일 배치 부팅과 검산을 마치고 순정 미디어 위치 유지 방식을 검토. RAM 대조를 실제 이동·설치 작업에 쓰지 않는다.

- 후방 단일 배치 결과가 기록되면 check96_matched, check96_copy_window 및 check97_rear_io --restored로 검산. 다른 대형 시험 없이 check97_route_session run 2 후 성공 시 audit 2.

- PC54 20개 조작 audit 1과 실제 라벨 확인 후 check96_rear Matched97A010UndoLinear26 → check96_matched 동일 키 → 결과 보관 및 check96_copy_window. 첫 8쌍은 변경하지 않는다.

- check97_route_session audit 1 후 변경된 PC54 라벨 육안 확인. 같은 복원본의 미디어 연속 배치를 별도 RAM에서 비교하고 실기 설치는 계속 보류한다.

- 개선형 정상 메뉴 복원본은 초기 DMA 124개가 검정이다. 끝까지 원본 시점의 전체 전경 및 복귀를 검사한 후 check97_route_session run 1을 별도 진행한다.

- astra92/rear96matcheda010undoenhanced1.out 완료 후 기존 check96_matched와 check96_copy_window, check97_restore_link enhanced를 수행한다. CE가 비면 check97_route_session run 1을 별도 시작한다.

- 개선형 복원 완료 시 check96_matched Matched96A010UndoEnhanced26 → 결과를 rear96Matched96A010UndoEnhanced26.json으로 보관 → check96_copy_window 및 check97_restore_link enhanced. 이어 비어 있는 CE에서 check97_route_session run 1, audit 1과 화면 확인. 중복 금지.

- 두 A010 정상 메뉴 복원본 비교 뒤 mtls89renderCard96manualPref971의 기존 실행 여부를 확인하고 새 조작 시험을 진행한다.

- 99회 거절의 무한 재시도 및 허위 ACK 금지. 정상 메뉴 복원 두 프로필 뒤 12번 USB 연결 중 Bluetooth 선호 변경과 복구 경로를 분리 시험한다.

- Matched96A010UndoBase26 완료 시 check96_matched와 check96_copy_window로 검산하고 Matched96A010UndoEnhanced26을 단독 실행. 신규 배치 적용 설치·복원은 별도다.

- 후방 Matched96A010Media26 완료 로그와 timing96.json을 판독하고 정상 메뉴 복원본으로 이어간다.

- 기존 후방 단일 변수 시험 우선. 조명 상태를 방향지시등으로 해석하지 말고 실측 근거가 없는 차량 정보는 표시하지 않는다.

- rear91 재배치와 기존 A010의 동일 입력 가상 CE 응답·경고·가이드 전체를 대조하고 복원본을 순차 검증한다.

- 개선형 미디어 단일 변수와 복원본 대조를 우선한다. 차량 정보는 읽기 전용이며 실기·물리 DSP·차량 원격·USB 제작 HOLD.

- Workspace/astra92/card96manual1 정상 종료와 check96_route_report card 1 검산 및 nav-menu-contact.png 육안 확인 후 Matched96A010Media26, Matched96A010UndoBase26, Matched96A010UndoEnhanced26 순서로 독립 실행한다.

- PC54 전용 별도 CE가 Workspace/astra92/card96manual1.out에서 진행된다. 종료 후 check96_route_report card 1을 먼저 수행한다. A010 개선형 미디어 내부 순서 단독 비교 및 두 정상 메뉴 복원본을 이어간다.

- 출력 직전 최종 권한 확인과 화면 소유자 일치 검사를 연결하고 DMA·참조·표시 종료 증거를 계속 분리한다.

- 개선형과 두 복원본의 첫 DMA 및 전경 복사 구간을 check96_copy_window로 구분해 확인한다.

- 후방 시험과 겹치지 않게 check96_route_session card 1 및 check96_route_report card 1로 홈 이번 연결 행을 확인한다. 기존 사용자 창과 원본 PC53은 유지한다.

- Workspace/astra92/rear96matcheda010enhanced1 종료 시 check96_matched Matched96A010Enhanced26. 이후 Matched96A010UndoBase26 및 Matched96A010UndoEnhanced26을 순서대로 검증한다.

- 감독 코드 연결 전 DSP 로컬 세대의 수명, 최종 표시 권한과 디코더·EDMA·DSS 반환을 별도로 검증한다.

- Workspace/astra92/rear96matcheda010base1.out 및 .err 종료 확인 후 check96_matched Matched96A010Base26. 다음은 Matched96A010Enhanced26, Matched96A010UndoBase26, Matched96A010UndoEnhanced26 순으로 가상 CE를 한 번에 한 개만 실행한다.

- 잔여 48ms 출력 거절에서 상태·ACK·버퍼 소유권을 보존하며 복구 경로를 검토한다. 전체 ARM 회귀 로그는 Workspace/astra92/guide96direct1.err에 있다.

- 기존 수동 관측 자료에서 실제 점멸 및 해제가 검증될 때까지 방향음 적용과 차량 조회·제어는 보류한다.

- 실폰을 점유하지 않는 분리 시험에서 활성 BT 경로 표시와 상태 변화를 검증한다.

- 표시 방식 변경 회귀에서 check96_gdi와 전체 색상 비교를 함께 유지한다.

- 91 · 16비트 표시→거절→BGRA 복귀와 실제 설치 빌드 크기 영향은 별도 확인한다. 현재 PC53 대기 독립 재검산 route96study2 진행 중.

- 91 · check96_route_ui audit 2로 독립 실행 화면을 대조하고 BT 음악 및 USB 안내 동시 표시와 실제 출력 분리를 확인한다. 9/35 유지.

- 91 · 모의 WaveOut 이후 차량 믹서와 좌우 출력은 실기 승인 전까지 미검증으로 둔다. 순정 경고와 사용자 밸런스를 유지한다.

- 91 · 방향지시등은 좌우·비상등 상태의 실제 수신과 출력 분리 근거가 생길 때까지 보류한다. 새 차량 정보 조사는 읽기 전용으로 유지한다.

- 91 · 실폰 USB 안내음·AAC 및 BT 재개 문제는 직접 PCM과 분리해서 검증한다. 물리 장치와 설치 자료는 보존한다.

- 91 · 디코더의 평면 유효 범위와 참조 반납 조건을 확인한 뒤 어댑터에 연결한다. 캐시 확인만으로 DMA·표시 완료를 선언하지 않는다.

- 91 · routeStudy96-1의 화면과 터치, PC53 모의 USB 세션 상태와 복귀를 따로 검사한다. 실제 Bluetooth 재개와 실기 출력은 판정 보류.

- 91 · #12 실제 가상 CE 설정 화면에서 음악 선택과 현재 연결 방식을 분리해 표시하고 복귀를 확인한다. 기존 시작 동작과 기본형 보존.

- 91 · 물리 DSP 실행 없이 C64x+ 대상 빌드 가능 여부, 캐시·소유권, ARM 제품 경로와의 동등성을 확인한다. 음향 제품 회귀와 12번 사용자 경로도 유지한다.

- 91 · wave96productb.err 종료 결과 확인. 별도 PC용 drain96의 중복 시도와 제품 공통 출력 검사를 혼동하지 않는다.

- 91 · QEMU 이식, Unicorn 대규모 최적화, PC GPU, 실시간 배속과 에뮬레이터 전용 기능 보류. 12번을 3번보다 먼저 마무리하고 9/35 기존 완료를 보존한다. 실기·물리 DSP·실물 USB·차량 원격 실행 HOLD.

- 91 · 26M 두 배치의 DMA·응답 대조 완료. 다음은 미디어 배치 초기 검정 3회와 20M 부분 합성이다. panel34의 예외 및 7장 전체 일치 여부부터 확인한다.

- 91 · 기존 배치가 끝나면 check96_rear_report Desktop93Base26으로 26M 검산. rear96base26a 중복 실행 금지.

- 91 · SP804와 GIC의 주소·주파수·IRQ 차이를 고려하고 보드 동작을 통째로 대체하지 않는다.

- 91 · 가상 CE 26M 후방 재검증 진행 중. 실폰 시험은 같은 장치의 유휴 연결이 가능할 때만 시작한다.

- 91 · 첫 DMB 48픽셀의 배경 차이를 확인했다. 투명 키, 원본과 기존 비교를 유지하고 지도 이후 전환 시점 및 AA 연결 복귀를 확인한다.

- 91 · PC 가상 DSP의 신규 매핑 경로에서 정상·거절·중단 48묶음과 장기 자원 회수 확인.

- 91 · 엔진 비교는 절전과 부하 편차가 적은 교차 실행을 우선한다. 번역 목록 확인 이외에 반복 실행 자체와 장치 경계를 검토한다.

- 91 · 실폰 복귀 시 12번의 경로 전환과 재합류를 실제 Windows 출력으로 검증한다. 기존 창과 사용자 음량 유지.

- 91 · 첫 DMA에서 전경 통지까지 송수신과 창 대기 비용을 분리한다. 원래 DMA와 응답에서 순정 23,223픽셀, 영상 번호, 후진 해제 후 복귀 검증을 유지한다.

- 91 · 실제 출력 불일치와 재연결 시 12번의 경로별 보호 안내를 확인한다. 기존 음량·음소거는 변경하지 않는다.

- 91 · 실폰이 돌아오면 현재 점유·통화·재생 상태부터 확인. USB 연결이 없는 동안 독립 PC52 returned96 부팅과 이동 중 안전한 시험 종료를 검증한다.

- 91 · panel29 기준과 후속 후보에서 같은 7장과 시간·자원 비교를 유지한다. 접점과 시각 조정을 금지한다.

- 91 · 실폰 미인식 시 연결 시험만 보류. 가상 ARM의 안내음 거절과 독립 CE 메모리 쓰기 검사를 진행한다.

- 91 · 기존 사용자 창을 유지하고 새 실행이 가능한 시점에만 bt-planes96의 실제 USB 안내와 영상 결과를 대조한다.

- 91 · 기존과 변경 배치 모두 지도 준비를 마친 PC52의 요청 전 탐색 비용과 전경 합성을 분리한다. 20M은 지도 준비 상태가 서로 다르다.

- 91 · Desktop93Base20 대조와 최초 DMA 이전 지연 및 부분 합성 구간을 분리한다.

- 91 · ARM의 IRQ·예외 처리와 쓰기 경로 비용을 분리한다. 키·화면·타이머 정확도 검사를 보존하고 계측 DLL은 독립 실행에만 쓴다.

- 91 · 다음 음향 경로 패널에서 실폰 무음 안내와 실제 종료·재연결을 확인한다. 기존 창은 유지한다.

- 91 · 31개 DMA 버퍼마다 덧붙은 무음과 느린 공급을 분리한다. 12번에서 마지막 BT 부분 구간과 안내 뒤 무음 표시를 확인한다.

- 91 · 새 PC 전송 후보를 별도 시험으로만 사용한다. 가상 ARM 전체 경과와 메모리 복사, 색상 변환을 추가 비교한다.

- 91 · 실폰 연결이 유지되는 동안 기존 창을 유지한다. 후속 비교 시 PC52 bt-ahead96의 첫 안내 출력과 재합류, 연결 유지 여부를 확인한다.

- 91 · RealView에서 단독 타이머·IRQ와 장치 전달 비용을 비교하고 기존 Unicorn에서 실제 쓰기 처리 비용을 분리한다.

- 91 · 소프트웨어 TLB의 쓰기 태그를 유지하고 네이티브 CPU 분포와 조회 비용을 분리한다. 실폰 live18과 별도 PC50 시험을 사용한다.

- 91 재개 · live18 사용 중. 새 안내음 후보는 별도 환경에서만 검증한다. 엔진 쓰기 대조, 음향 경로 표시, DSP와 후방 시험을 이어간다.

- 12월 30일 09시 55분 KST · 일시 중지. 사용자가 재개를 요청하면 live17과 동일 기기 상태부터 확인한다. 재생과 통화, 활성 AA 연결을 유지한다. 안내 후 자동 재개 및 bt-ring95 실폰 시험, panel21 라디오 2픽셀 확인이 남았다.

- astra92/region95shadow21은 check95_region 21 1로 원래 조회 결과를 유지하며 비교 중이다. 종료 후 check95_tlb_report.verify('21',region_mode=1)에서 불일치와 일곱 화면을 확인한다. 실폰 계측과 새 가상 CE 부하는 겹치지 않게 한다.

- astra92/tlb95base19는 전화가 없는 주소 변환 계측 기준 시험이다. panel19 종료와 결과 검산 후 같은 PC50으로 최소 1,024칸 구성을 비교한다. 사용자 창을 제어하지 않는다.

- 09시 24분 시작한 astra92/arm95ringFull.err 전체 결과를 확인한다. 자연 종료와 유휴 확인 후 새 PC 실폰 후보 bt-ring95를 사용한다. 외부 안내 시 room-header와 room-blocked, 자동 재생 복귀, 영상·기본 출력 실측을 구분한다. E와 실기 HOLD.

- 실폰 사용 중인 창은 유지. 다음 정상 전환 시 bt-combined95에서 설정과 현재 신호, 수신 종료 시 만료, 안내 종료 후 음악 포커스와 출력·영상 동시 회복을 대조한다. E 및 실기 HOLD.

- 실폰 기존 연결 유지 중에는 PC 후보를 별도 검증한다. check95_navi로 정시 실측을 검산한다. bt-combined95와 prime95는 별도 후보로 유지하고 음향 경로 표시의 연결 만료를 보강한다.

- 실폰에서 room-blocked와 room-depth를 구별해 다음 수정 방향을 정한다. USB 인증 및 보호 조건, 실기·E 보류 유지.

- 실폰의 정시 안내에서 포커스와 USB 수신, 동시 출력과 재개를 확인한다. 끊어진 유휴 연결만 소프트웨어로 복구한다. 08시 49분 자료는 check95_resume과 check95_path outputs18로 검산한다.

- check95_hot 및 check95_together는 수집된 파일로 검산한다. heavy boot와 실폰 측정을 분리하고, 승인된 동일한 삼성폰의 재생과 정시 안내를 확인한다.

- 실폰 투사가 자연 종료된 경우 진행 중인 작업이 없음을 확인하고, 별도 후보의 scan95 완료·대기·오류와 기존 재연결을 비교한다. 연결을 강제로 끊지 않는다.

- 실폰 AA 안내 중 Windows 음향 경로에서 현재 순서와 출력 누락을 관찰한다. 실기·E 쓰기 보류.

- 후방 P0는 3프레임 검정이 남는다. 지도 준비 상태를 맞춰 첫 DMA 이전 시간과 전경 준비를 분리한다. 기존 20M 결과는 check95_early로 재검산할 수 있다.

- live17의 자연스러운 안내 전환과 Windows 실제 신호, 재생 복귀, USB 재시도 상태를 대조한다. 실폰 연결이 끝나고 유휴일 때만 검증한 별도 후보를 적용한다.

- live17의 투사를 끊지 않는다. 안내 중 busy와 수신 대기열 압력이 겹칠 때의 ARM 검증을 보완하고 다음 자연 안내에서 실폰 확인. 종료 후 유휴 상태일 때에만 USB 반환·복구·폰 연결 확인. 모의 성공과 실폰 결과를 구분한다.

- 번역 비용이 1% 미만이므로 ARM 실행과 장치 경계 비용을 우선한다. 후방 복귀 후 DMB 모서리 색 차이를 원본 그래픽·영상·최종 합성 순서로 구분한다. 실폰이 계속 투사 중이면 창과 USB 연결을 유지한다.

- 가상 CE의 집중 시험은 겹치지 않게 한다. 작업 중인 panel17 계측 뒤 별도 check95_layers 8로 DMB 재진입 시 원본과 PC 전체 합성 결과를 대조한다. 방송·실차 시험으로 확대하지 않는다.

- 실폰 BT가 저절로 닫혔을 때만 동일 기기와 유휴 상태를 다시 확인하고 새 조회 경로의 재생 요청부터 첫 출력까지 측정한다. 정상 AA를 끊지 않는다. 음악 신호 확인에 USB 안내 통과를 부여하지 않는다.

- av95f는 bt-media95의 실제 준비 경로와 분리된 CE를 사용한다. 종료 후 check95_operator audit 6 f로 검사한다. 후방 3장 검정은 DMA 전 할당과 직후 전경 복사로 구분해 조사한다.

- Desktop95Media26은 PC52 Desktop93Base26과 같은 동의 입력 시각·동작을 유지한다. 최초 영상과 전경 완성, 23223픽셀, 지도 복귀를 점검한 뒤 사용자용 RAM 배치로 재검증한다.

- 다음 유휴 교체 때 bt-navi95의 요청 종류, 안내 DMA와 CE·Windows 출력 종료, BT와 앱 포커스 복귀를 같은 세션에서 확인한다. 인증과 통화·화면 전환 보호를 유지한다.

- 실폰 live16 유지. 포커스 요청 2와 3을 구별하고 안내 뒤 재개 실패 경로를 시험한다. 임의 자동 키 입력은 금지한다.

- bt-scan95 실폰 시험 때 scan95 armed만으로 판정하지 않는다. 정상·대기·실패 수와 기존 인증, 영상 및 오디오 출력을 대조한다.

- 실폰 안내 시험과 부하가 겹치지 않을 때 check95_seek 5 media를 한 번만 실행하고 av95d와 비교한다. 처음부터 준비된 자료를 다시 만들지 않는다.

- bt-scan95와 bt-queue95는 목록 읽기 병렬화 차이다. 첫 실폰 안내 중단 시 기존 창이 해제되고 유휴임을 확인한 뒤에만 새 창을 시험한다.

- astra92/av95c 시험의 DMB 단독 대기 중 LCD·송신·카드 읽기와 전환 이벤트를 비교한다. 사용자용 튜너 설정은 유지한다.

- 06시 33분 KST · av95a에서 DMB 요청 후 AM이 최소 36.01초 정체. av95b는 튜너 연결을 유지한 무신호 시험. 결과와 주파수 및 실제 화면 대조 후 채택 판단.

- 06시 22분 KST · live16 유지. 별도 av95a에서 PC52 ready95 미디어 전환 중. 표시 통계의 마지막 미종료 구간과 Tk 이벤트 처리 시간도 확인할 것.

- 06시 17분 KST · 새 대기열 후보는 포화 시 7개 원인 중 하나를 기록. 실폰 분리나 강제 재부팅 없이 검증할 기회를 기다리고, Tk 이벤트 장기 정체 분리.

- 06시 KST · PC52 live16 retry94의 재생과 갱신 비교, 안내 큐 포화 때 대기 시작 전 장치 거절 및 다음 주기까지의 복사 지연 분리. 실폰 해제 전 교체 금지.

- 16번 IRQ 고정 기준을 바꾸지 않는다. live15 사용자 창, 음향 창 동시 관찰 중. 원본·새 창과 관찰기 출력 구분.

- 실폰 USB 안내 실신호 대기. outputs11은 숫자만 읽는 최대 900초 관측. IRQ 재빌드 shadow 16은 FM 상단 2픽셀 차이로 단독 시험 보류. 정밀 기준 유지.

- live15에서 실제 안내와 PC 출력 동시 확인. 창과 폰이 사용 중이면 교체하지 않는다. 새 창이 필요할 때만 bt-retry94로 정상 교체 후 실측. 재빌드한 IRQ 모듈은 별도 비교 중.

- 이전 창이 실제로 미사용이고 실폰이 해제된 뒤에만 bt-present로 교체 가능. present94와 stalls94를 LCD·실제 재생과 대조한다.

- 기존 사용자 창과 폰 점유를 그대로 두고 별도 Tk 전달 방식을 검증한다. IRQ 대조 뒤 시간·화면 비교. USB 안내 실신호 별도 확인.

- live15 사용 중 교체 금지. PC52 안내음과 화면 구간 검산. 분리 시험은 check94_gate 원본 대조 먼저.

- 같은 1024단위 IRQ 판정과 타이머 상태를 보존한 네이티브 비교 시험 준비. 인증·실시간 기준 유지.

- PC52의 후방 674번 조기 배치와 carry93을 같은 대기 모드에서 검사. 첫 3프레임과 고정 동의 실패 별도 추적.

- 실폰 점유 중 재시작 금지. 자연 종료 후 유휴 확인 시 PC52 새 창에서 USB 복구 → 폰 연결 → AA → 영상·소리 재검증.

- PC52 후방 첫 120프레임 검정. 동일 배치 대조 후 첫 8프레임 판정과 전체 전경을 별도 기록.

- 04:33 KST · camBaseDesktop1 순정 동의 통과. 같은 26M camEarlyDesktop1과 대조. PC52 음향 계기와 실제 출력 불일치 표기 진행.

- 04:31 KST · camBaseDesktop1 고정 PC52 시점 대조 확인 후 camEarlyDesktop1. 별도 가상 CE 검사 중 일반 실행 기준을 겹쳐 돌리지 않는다. 실폰 live14 그대로 유지.

- 04:19 KST · eventsTrial1과 PC52 실폰 분리 유지. PC52 후방 배치 비교, 안내음 정체 및 첫 음악 무음 시간의 원인 분리. 실폰 창 live14는 사용자 조작용.

- 04:16 KST · outputs7 및 meter14-1 동시 신호, PC52 실폰 AA 설정 유지. eventsTrial1 완료 후 가상 PC52 후방과 carry93 통합 부팅. live14에 자동 입력 금지.

- 04:09 KST · 실폰 live14 사용자 창 보존. 최초 AA 인증과 실제 A2DP 및 carry93 안내 확인. 별도 manualTry1 42장과 첫 IRQ 대조 완료. PC52 후방 비교 준비 중.

- 03:50 KST · mtls89renderStatus931을 덮어쓰지 않는다. 지도 재생성 후 창 식별 실패를 분리하고 기존 NAVI 수동 복귀 경로도 별개로 확인한다. eventsShadow1, 실폰 live12 보존.

- 03:40 KST · Workspace/astra92/statusActive1.out 및 err에서 PC52 가상 AA 진입·복귀 확인 후 PC52와 carry93 통합 부팅 검사. 사용자 live12 USB 중단 금지.

- 03:38 KST · PC52 시스템 상태 실화면과 가상 AA 동시 확인. OASIS 90 live12 사용자 연결과 무관한 독립 시험. 실폰 재생 중단 없이 유지.

- 03:28 KST · statusStudy1과 PC52 시스템 상태 화면 왕복 검산 후 USB 안내음 재현 범위 확대 및 후방 P0 진행. live12 실폰 보존.

- 03:17 KST · 실행 엔진 단일 콜백 최적화 보류. 독립 PC50 지도와 FM 동시 조작을 검증하고 단절 없는 사용자 창을 유지한다. 안내음 거절·부팅 직후 후방 P0와 실제 설정 기능을 계속한다.

- 03:04 KST · 사용 중인 창·폰을 끊지 않는다. 이미 승인된 실폰의 다음 끊긴 유휴 상태에서만 OASIS90.cmd recover 전환 전체를 확인한다. 실제 USB 안내음과 초기 BT 무음 미해결. panel8·9 전체 프로파일 정리 및 구조 개선을 진행한다.

- 12월 30일 02:48 KST · 활성 실폰 창을 건드리지 말고 동일 폰의 끊어진 유휴 세션에 한정한 복귀 절차를 검증한다. bt-guide에서 USB 안내와 BT 동시 출력, panel8 전체 스택 상위 10개 및 구조 개선, 후방 P0와 편의 기능을 이어간다.

- 02:23 KST · Workspace/astra92/promptMenu7 및 panel7/current92.json 확인. PC50 음향·영상 중 IRQ 비용을 분리한다. 실폰·차량은 별도이며 E: 작업·물리 DSP·실차는 계속 보류.

- 02:15 KST · 실폰 창 재연결은 기존 소유 창과 동일 포트 우선. AA 지도와 BT·USB 미디어 복귀 실측 대기. PC용 안내음 처리 분리 시험 중.

- 02:07 KST · 실폰 AA 안내음 종료를 분류하고 별도 PC50에서 미디어 복귀를 검증한다. 최신 실폰 창은 홈으로 돌아왔고 USB 버전 무응답이다. 강제 초기화 금지.

- 01:51 KST · 설치 엔진을 유지하고 동일 1024단위 시계와 장치 순서에서 IRQ 비용을 분리한다. D 여유 30.41GiB. 별도 시험 중에는 사용자 창과 스마트폰을 조작하지 않는다.

- 01:46 KST · 실폰 창은 끊지 않는다. 새 수동 수신기 재사용은 다음 실행부터 적용하며 실폰 결과 미검증. Workspace/astra92/engineMenu4.out·err와 panel4/results.json을 검산한다.

- 01:42 KST · 원본과 실험용 ARM 엔진의 스케줄·계산·속도를 검산한다. 두 번 발생한 실폰 BT 시간 초과와 신호 복귀를 추적한다. 창 및 폰 연결을 유지하고 E와 실물 작업은 보류한다.

- 01:23 KST · 혼합 뒤 제어기까지 전달되는 시점을 검증한다. 정상 원격 종료 시 오디오 큐와 두 반쪽의 소비를 구분하고 시간·바이트 검사를 유지한다. 실폰은 자동 조작하지 않는다.

- 01:10 KST · 폰과 USB 점유를 바꾸지 않는다. 시험용 가상폰 Sources1과 Sources2의 시간 검사 거부를 유지하며 실제 CPU 실행을 개선한다. E와 실물 작업은 계속 보류한다.

- 01:01 KST · 가상폰 DrainPairRowsCombinedSources2 완료 후 검사한다. 사용자 창의 실폰 연결 유지. 기본 GLES는 개별 등록을 쓴다.

- 00:47 KST · Workspace/astra92/videoPendingDrainPairRowsCombinedSources1.out 및 .err를 확인한다. 시계 검사와 정확도 판정을 유지하고 GLES 전환 비용을 분리한다.

- 00:36 KST · 기존 실폰 연결을 유지한다. 정지 지도와 변화 중의 3초 영상 표식 간격을 구분하고 별도 가상폰으로 ARM·표시 대기를 줄인다.

- 00:26 KST · 사용자 창 점유를 유지하며 A2DP와 CE, Windows 출력 신호를 구분한다. 실폰 전환은 임의로 하지 않는다.

- 00:19 KST · panel2 목표 화면 대조를 확인하고 새 bt-rows 실사용 준비 창을 별도로 검증한다. 기존 장치 점유 유지.

- 00:14 KST · panel2 목표 영역과 UART 관측 중. PC용 행 복사 비교 재현성 및 AA 음악 중 자원 확인 계속.

- 00:08 KST · 가상폰 DrainPairRows1 완료 후 패널 목표 화면·UART 확인을 새 번호에서 진행. 사용자 실폰 창은 유지.

- 23:58 KST · 실폰 유지. 별도 PC50에서 MICOM과 순정 화면 변화 관측 중. 가상폰 음악 39번 블록도 계속 조사.

- 23:53 KST · PC 페이지 변환 비용 대조 및 재합류 뒤 감쇠 추적. 실폰 창은 유지.

- 23:49 KST · live10 유지, 다음 실행부터 5초 보고 기회 보완. DirectPair1 마지막 입력 5504바이트 믹서 진입 누락 확인 중.

- 23:34 KST · live10 폰 대기 상태에서 홈·FM 검증. live8 사용 중이므로 연결 전환 금지. PC 별도 동기 가상폰 DirectPair와 DrainPair2 대조.

- 23:33 KST · 별도 사용자 창 live10 순정 부팅 후 화면과 소유권 확인, DirectPair 대조 및 블록 39 문제 이어서 확인.

- 23:24 KST · PendingDrainPair2 원장 및 5종 증빙 검사, 같은 입력의 DirectPair 대조 필요. 실사용 속도 향상을 위한 PC UYVY 별도 준비.

- 23:19 KST · 실폰 수신기 자연 재시작 이후 첫 음악 신호까지 지연을 확인한다. 별도 PendingDrain2 정상 종료 PCM 검증 중.

- 23:11 KST · live8 유지, 무음 시작 지연 개선. PC 가상폰 PendingSync1과 PendingDirect1에서 정상 종료 직전 마지막 DMA 누락 원인 확인.

- live8의 실제 상태와 포커스 변화를 확인한다. PendingSync1은 종료 직전 신호 소실로 chain 실패. 별도 PendingDirect1과 대조한다.

- PendingSync1과 별도 직접 UYVY 후보에서 전송·LCD·PCM·시계 검증. 사용자 실폰 연결은 유지한다.

- PendingUY1 완료 후 check89 계열 5개와 check92_uy 비교. 기존 손상·지연 검사와 전경 창 안전 조건을 계속 유지한다.

- 정상 표시 경로의 DirectDraw UYVY 전달과 CPU 점유를 검증한다. PendingColor1은 BGRA 변환 적용 검사 실패로 보존한다.

- PC 전용 색 변환 모델에서 I420→BGRA 전 바이트, GDI 표시, 승인·시간과 입력을 대조한다. 순정 안내 및 전경 창 안전 조건 유지.

- 22:18 KST · Workspace/astra62/alone89mapEntry921의 panel89·time90·entry92와 7개 화면을 대조한다. 초기 홈 16초와 스냅샷 허용 조건을 유지하고 O63의 지도 표시 권한 변화 시점을 확인한다.

- 22:14 KST · 다음 bt-ready 실행부터 O92 종료 분류를 확인한다. 정상 작동하는 기존 실폰 창의 연결을 종료하지 않는다. Workspace/astra92/videoPendingEntry1.out 및 같은 태그로 5개 검산 완료 확인.

- 22:10 KST · live7 실폰 창은 유지한다. check92_desktop에서 실폰 수치 검산. 미분류된 CE 정상 외 종료를 다음 기동부터 안전한 상태 코드로 구분하고 PC ARM 후보는 별도 가상 CE로 검증한다.

- 21:56 KST · 대기 창의 CPU·틱을 32초씩 4구간 비교한다. 실제 폰 창과 대기 창은 자동 시험 대상에서 제외한다. USB AAC는 1/2048 증폭이나 무음 연장 없이 일정한 처리 여유를 확보해야 한다.

- 21:54 KST · 새 BT 경로 상태는 실폰 재인계 뒤 실제 표시와 출력 신호를 함께 확인한다. 실폰 창은 보존한다. 대기 타이머 검증은 check92_idle의 별도 COW에서 실행한다.

- 21:48 KST · Workspace/astra92/testRejoin.err와 videoPending4.out 및 동일 태그의 5개 검산을 확인한다. Gap2의 37번 음량 회복을 같은 CPU 배정의 retire와 대조한 뒤 독립 CE의 대기 부하를 측정한다.

- 준비 창의 입력 없는 구간 CPU 사용량을 줄이고, 기존 실폰 창과의 경합 여부를 계속 확인한다.

- 실폰과 준비 창 CPU 경합을 교차 측정한다. 실폰을 넘겨받기 전에는 준비 창에 AA 성공 판정을 내리지 않는다.

- Walk921은 시험 한정. CPU별 병목과 첫 홈 지연을 분리하고 실시간 배속을 검증할 것. 변경 전 실폰 프로세스와 자동 시험 분리 유지.

- PC50 실행 시간을 더 줄이고 Pending3의 버스 재시작 직후 37번 감쇠를 분리한다. 기존 창은 유지하고 새 모드 실폰 검증은 정상 인계 시 수행한다.

- 기존 PC50 실폰 창을 보존한다. BT 복구 조건과 PC 복호를 선택형 실행 경로로 연결하고 정상 전환 시 실폰으로 확인한다.

- 2026-12-29 20:32 KST · mtls89p92video1에서 PC 영상 복호를 따로 검사한다. [기존 SW 대조](research/gd13my-hardware-acceleration/oasis90/FAULT92.md)의 정밀 검사와 42개 화면을 유지한다. 사용 중인 실폰 창과 E 드라이브 유지.

- 2026-12-29 20:16 KST · [BT 소리 복구](research/gd13my-hardware-acceleration/oasis90/SINK92.md) 뒤 17시 창 유지. 별도 PC50에서 ARM 예외 처리 비용과 변환 비용 감소 검토. 포커스·USB AAC, 후방 P0, 복원, 편의 기능 순서로 진행. 실기 HOLD.

## 12월 29일 · OASIS 90 이후

- [실폰 인계](research/gd13my-hardware-acceleration/oasis90/BT91.md)를 먼저 읽는다. 4번 bt-pcm은 PC 수신기와 USB 안내를 사용한다. 사용자가 승인한 실폰 디버깅에서만 수동 조작과 정상 재기동이 가능하다. 후속 두 창에서 폰의 A2DP 재생 중 PC 출력 피크가 0이다. 17시 창은 AA 진입 전부터 재현됐다. 같은 수신기 재개방만으로 해결되지 않았다. 자동 시험은 계속 별도 가상 CE로 분리한다. 창을 닫으면 변경한 설정이 사라진다.
- [서비스 탐색 이후](research/gd13my-hardware-acceleration/oasis90/README.md) 화면 양보 때의 1차 수신 실패와 전면 투사 중의 2차 수신 실패를 구분한다. 유휴 확인은 별도 후보로만 유지한다. 삼성폰의 로컬 음악을 AA 화면에서 재개해 139.663초 A2DP 신호와 지도 조작을 확인했다. AA 진입 전 재생 유지와 USB 음악의 98초 공백, 장기 재연결은 미확인이다. 두 AAC 실험 후보 모두 영상 동시 전송 기준 실패다.
- [정상 복원](research/gd13my-hardware-acceleration/oasis90/CAMERA.md)에서 연속 배치로 FAT 읽기 89 → 0이 됐으나 첫 8쌍에 완전한 번호가 한 개다. 지정 시점 실패와 순정 23,223픽셀을 유지하고 남은 최종 복사 및 첫 표시 지연을 조사한다.
- [같은 세션 비교](research/gd13my-hardware-acceleration/oasis90/SPEED.md)에서 한 실행 스레드에 부하가 집중됐다. 독립 CE 메뉴의 Dispatch는 화면 6장 일치에도 느려져 채택하지 않았다. 초기 홈 시간 실패와 3·12번의 실장치 전환을 먼저 확인한다. 물리 DSP·차량 및 실물 매체 작성은 계속 보류한다.

## 12월 29일 · 89 종료 시점

- [보고서](research/gd13my-hardware-acceleration/oasis89/REPORT.md)와 [후방 대조](research/gd13my-hardware-acceleration/oasis89/restored89-camera.json)부터 확인한다. 가상 복원 2건의 674번 읽기에서 FAT 89개 섹터가 추가된 구간과 표시권 준비를 분리한다. 첫 8쌍과 검정 대기 기준을 유지한다.
- [음악 재합류](research/gd13my-hardware-acceleration/oasis89/STREAM.md) 기본 입력의 재시작 악화와 순정 음량 팝업 중첩이 남았다. 실행 기회 양보는 기본 적용하지 않았다.
- [홈 화면](research/gd13my-hardware-acceleration/oasis89/FEATURES.md)의 내비 준비 후 첫 안정 화면 지연과 음향 장치 점유·실제 출력 경로의 차이를 확인한다. 3번·12번은 부분 구현이다. 초기에 거부된 케이스와 후속 동작 확인을 구분한다.
- [보고서와 사진 검산](research/gd13my-hardware-acceleration/oasis89/unit89.json)은 기존 PC 기록만 사용한다. 실물 설치·복원 매체, 차량 원격 실행, 물리 DSP 실행 보류를 유지한다.

## 이전 경과

- 2026-12-29 06:33 KST · RefFirstUndo·RefUndo의 복원 후 가상 CE 후방 시각을 비교한다. 이어 가상 전화 없는 PC50의 실제 FM 카드와 지도 왕복, PC51의 네 가지 합성 표출, PC 실행 비용을 분리한다. PC48의 지도 홈 복귀는 지정 입력에서 검증했다. 아래의 mtls89map1은 이전 거부 기록이다.

89 재개 · [후방 기본형](research/gd13my-hardware-acceleration/oasis89/CAMERA.md) 첫 검정과 첫 8쌍을 따로 확인한다. mtls89map1은 첫 NAVI 후 지도 홈 표시 거부로 정상 종료하지 못했다. 입력 추가 없이 거부 조건부터 분리한다.

89 · [현황](research/gd13my-hardware-acceleration/oasis89/README.md)에서 조기 R 해제 무응답의 IRQ·예외 경계를 확인한다. PC44 안내 중지와 인증된 AAC/안내 가상 세션, [실차 선행 조건](research/gd13my-hardware-acceleration/oasis89/FIELD.md)을 별도로 관리한다. 정상 복원과 21건 꼬리 쓰기는 새 근거 없이 재시험하지 않는다.

88 이후 · [다음 체크포인트](research/gd13my-hardware-acceleration/oasis88/README.md)에서 복원 대기 상태 모의와 실제 정상 메뉴 연속 시험을 구분한다. 후방 할당 전 지연과 DMA 후 기본면 표시 지연을 별도 대조하고 기본형 순정 외관과 실제 A010 통신·음향을 확인한다. [실차 선행 조건](research/gd13my-hardware-acceleration/oasis88/FIELD.md)이 해소되기 전 장착 보류.

87 이후 · [정비 및 진단](research/gd13my-hardware-acceleration/oasis87/FIELD.md). 명판·셸 정상 종료와 관리자 없이 복구 가능한 정비 절차를 확보하기 전까지 탈거 보류를 권한다. PC는 마이 메뉴 입력 거부, 첫 검정·가이드, 실제 재생 조건의 AAC·USB·소유권을 우선한다. 아래 회차별 기록은 당시 기준이다.

86 이후 · [현장 전제](research/gd13my-hardware-acceleration/oasis86/FIELD.md)와 [PC 검토 절차](research/gd13my-hardware-acceleration/oasis86/OPERATOR.md)를 우선한다. 모비스 서비스 복귀·APP 불능 복구 확인과 실물 진단 USB 재삽입 대조 전 장착을 권하지 않는다. PC에서는 후방 경고 전경 준비 시점, 마지막 스레드의 소유자, setup86 격리 후 수명과 실폰 음악 재합류를 추적한다. 사용자 설정 변경 상태에서의 설치·복원 전체 주기와 A009 인증 자료 처리도 미확인이다. 아래 회차별 기록은 당시 기준이다.

85 이후 · [현장 순서](research/gd13my-hardware-acceleration/oasis85/FIELD.md). USB 물리 재삽입 재검사, 무매체 순정 확인과 별도 승인 우선. PC에서는 실제 음악 중 재합류, 후방 평면 동기화와 빠른 터치 거부를 분리한다. 아래 회차 기록은 당시 기준이다.

84 이후 · [후방](research/gd13my-hardware-acceleration/oasis84/REAR.md) DDI 복사 중 DMA·W1C와 기본면 발행 경계, [안내](research/gd13my-hardware-acceleration/oasis84/GUIDANCE.md) 순정 DOWN 직후 해제 분기 우선. 실폰 재생 확인 후 같은 START 재합류와 홈 직접 복귀. [현장](research/gd13my-hardware-acceleration/oasis84/FIELD.md). 새 USB 기록 금지.

83 이후 · 첫 DMA 구간 실행 주체와 창 메시지 수신자 구분. 음악 START·DATA가 확인된 동일 세션에서 borrow83 대조. AV recheck83과 실세션 빠른 복귀, 활성 안내 중지 검증. [현장](research/gd13my-hardware-acceleration/oasis83/FIELD.md).

82 이후 · 첫 DMA → 관리자 도착과 SetWindowPos 내부 대기 구분. 실제 음악 재생 중 네이티브·가상 CE 대조. 22 실세션과 24 활성 안내 경로. [현장](research/gd13my-hardware-acceleration/oasis82/FIELD.md).

81 이후 · [현장](research/gd13my-hardware-acceleration/oasis81/FIELD.md) 우선. 27 첫 DMA 이후 0x534e0 → 0x53544 → 0x5314c 대기 분리. USB는 AA 연결 후에도 실제 음악 START·DATA가 필요하다. boundary81 FM 관찰, 개선형 28의 홈·NAVI 실세션, 24번 실제 경로 보존과 중지 확인. [진행표](research/gd13my-hardware-acceleration/oasis81/FEATURES.md).

80 이후 · [현장](research/gd13my-hardware-acceleration/oasis80/FIELD.md) 요청 시 무매체 확인과 기존 키트를 우선한다. 후방 21 제외. 순정 0x5314c 이후 TransparentImage의 실제 원본·투명색·클리핑과 초기 전경 보존을 확인한다. 삼성폰 시험은 구성 조회, 실제 재생과 음악 START·DATA 확인 후 USB 읽기 재발행과 대기를 분리한다. 같은 START, A2DP, 재개 후 FM 및 개선형 12·22 실세션을 확인한다. 24번은 실제 경로가 있을 때 순정 중지·재개와 목적지 보존을 확인한다. [80 결과](research/gd13my-hardware-acceleration/oasis80/README.md).

79 이후 · 현장 요청 시 [시작 절차](research/gd13my-hardware-acceleration/oasis78/START.md)로 전환. 후방 674번과 DDI 복사 주소 대조는 [79 기록](research/gd13my-hardware-acceleration/oasis79/REAR.md)을 참조한다. 최초 검정은 기존 계측 유지, 다음 단계에서 실기 승인 범위 안의 순정 화면 관찰과 비교한다. 실폰 서비스가 있을 때 홈의 12·22번을 검증한다. 19·20 개선형은 현재 비연결 CE 경로이므로 실폰용 검증 프로필을 분리한다. 미연결 대조만으로 재시험하지 않는다. ADB 재생 확인 후 clip79 동일 START·포커스·정상 종료, SW/DSP와 A2DP 비교. 3번은 소스별 준비 근거, 24번은 순정 마이 메뉴에서 안내 중·정지·목적지 없음의 실제 터치 허용 조건을 대조한다. 0x101718 직접 재호출은 안내를 다시 켤 수 있다.

78 이후 · [현장 순서](research/gd13my-hardware-acceleration/oasis78/START.md). 무매체 순정 확인부터 단계별 별도 승인. rear78b의 첫 키 갱신 호출자와 실제 주사 경계를 추적한다. ADB 재생 근거 확보 후 lc78의 AAC 재합류, 실제 A2DP 대조, returns78 세대별 원장, 개선형 12·22 실폰 동시 검증을 우선한다. 24·3과 장시간 CE 자원 회수도 남았다.

77 이후 · [현장 순서](research/gd13my-hardware-acceleration/oasis77/FIELD77.md). 먼저 USB 없이 독립 Explorer와 install.a 부재를 확인한다. 별도 승인 후 Gate 0부터 단계별 수행. 실제 단자·PDCI 역할, 시동 후방 P0, HCD 단축 IN, MMU·캐시·EDMA·비정상 종료 뒤 임대는 실기 과제다. ADB 및 실제 A2DP 재생 근거가 확보되면 SW·DSP 비교, route77과 media77의 AA 음향 점유 및 반환 확인. 22·24·3번과 팝업·GPS·Engineering Mode를 승계한다.

76 이후 · 무음 재시험을 피하고 A2DP 사전 재생 증거가 확보된 경우에만 SW/DSP 음악 비교를 진행한다. 후방 첫 검정 재발 시 키·기본면·원시 프레임·LCD를 정렬한다. 실제 MMU와 EDMA·캐시·커널 임대는 [FIELD](research/gd13my-hardware-acceleration/oasis40/FIELD.md)에 분리했다. 31번 실물 내구성, 22번 홈 직접 복귀와 24·3·12번, 장시간 CE 핸들·GDI, GPS·Engineering Mode·Explorer, BT·USB·AV·전화·공조·일반 팝업을 승계한다.

75 이후 · 같은 guide73에서 재생이 확인된 승인 로컬 음원으로 SW·DSP의 A2DP 출력 비교. 음악 도착 시 같은 START의 98/99/13과 실제 ACK·정리 번호를 oasis66_ledger.py --rejoin으로 검증한다. 후방 첫 검정 순간에는 가시 800픽셀의 키·평면·IRQ를 동시에 확보할 때만 원인 재검토. 시동 초기 후방 문제는 FIELD 별도 유지. 31번 추가 선택 항목, 장시간 CE 자원 및 실물 DMB 공존은 미확인.

74 이후 · 첫 카메라 DMA와 완료 IRQ 사이 영상 ACK를 실폰에서 포착할 때만 신규 P0 분기 재검증. 시동 초기 지연과 구별. A2DP 첫 포커스 요청 전 5.18~5.32초의 실제 플레이어 상태와 호스트 읽기를 동시에 대조한다. 단순 응답 1/6 재시험 금지. AAC가 실제 도착하는 조건에서 동일 START 재합류·안내·슬롯, 장시간 CE 자원과 SW↔DSP 및 DMB 전환을 확인한다. 10번은 첫 표시 직후 입력과 가청 확인을 분리하고 기존 화면·연구 목표를 유지한다.

73 이후 · P0 우선. fm73d의 검정 LCD와 오버레이 1을 geometry73 및 가상 후방 첫 프레임과 대조. 최종 STOP과 GOODBYE 집계 재검증. FM 주파수 배경과 미표시 기본 평면은 [별도 증거](research/gd13my-hardware-acceleration/oasis73/README.md)로 분리했다. 음악 START가 있는 동일 세션에서 AAC 재합류, 안내, 전환 후 정상 종료를 함께 검증한다. DSP와 PC A2DP 경로는 실제 수신 피크와 일시 정지 대조가 필요하다. 10번은 내비 창의 DOWN 라우팅과 팝업 생존 구간을 먼저 추적한다. 시동 후방 P0 및 실기 소유권 조건은 FIELD 유지. 35개 기능·BT/USB/AV/전화/공조·일반 팝업·GPS·Engineering Mode·Explorer와 승인된 이스터에그는 유지한다.

72 이후 · s72c의 123~172행 변경 열 범위와 순정 FM 주파수 그리기 주체 대조. s72b 종료 원장 보정 이후 DSP 정상 GOODBYE와 회수 재검증. 동일 AAC START에서 포커스 복귀 전후 음악 DATA와 허가·폐기 수를 대조한다. s72a 영상 ACK 준비 시간과 미결 없는 공백은 구분한다. 후방 P0·실차 음향은 FIELD 유지. 개선형은 지도 재생성 및 홈 버튼 표시 복원, BT·USB·전화·공조·일반 팝업과 기존 Engineering Mode·Explorer·GPS 항목을 이어간다.

71 이후 · 이전 음원 청취 대기는 종료. 후방·FM의 DSP→평면→LCD 증거를 먼저 분리하고, 동일 세션 재합류와 정상 종료를 재검증한다. 시계는 타이머 등록 및 해제 시점 확인, 10번은 실제 변경과 원상복구 검증.

OASIS 70 이후 · split70 STOP 전 영상 ACK 정산, 동일 음악 세션 포커스 재합류, FM·후방 회수와 순정 지도 시계 전달을 우선한다. 새 그림의 굿바이는 청취 대기.

## OASIS 69 이후

종료 때 81번 IN·OUT과 poll_failure 선후관계 및 AudioFocus 재허가 후 START 없는 DATA를 분리한다. 지도 소유 프로세스에서 실호출 대조점을 확보하고 바로가기 취소 사유를 계측한다. BT·USB·AV 조작, GPS·Engineering Mode 및 후방 P0는 기존 대기 유지.

## OASIS 68

FM 종료 표본 행 비교를 우선 확인한다. 지도 시계 분기와 게스트 소비 지연을 분리한다. 35개 기능, 후방 P0, Engineering Mode·Explorer·GPS, 사용자 음원 제작 및 장기 시험은 계속 관리한다. [결과](research/gd13my-hardware-acceleration/oasis68/README.md)

## OASIS 67

먼저 docs/HANDOFF.md의 67-7을 확인한다. 음악 DATA가 계속되는 FM 왕복에서 영상 헤더 번호·TLS 입력·DSP 구간을 대조한다. 홈과 지도의 분 경계, BT 실화면, 지도 음량 제어 범위도 별도 확인한다.

## OASIS 66 이후

1. [후방 P0](research/gd13my-hardware-acceleration/oasis66/README.md) 재발 시 타이머·지도 대기와 LCD를 동시 수집한다. 첫 시동 순정 P0와 구분한다. b66a 수동 FM에서 미판독 프레임의 출처와 종료를 owner66으로 확인한다.
2. [음악 중 영상](research/gd13my-hardware-acceleration/oasis66/PHONE.md)은 ACK 계약 유지 하에 DSP 호스트 연산 구간과 USB IN, AAC 결과 등록을 같은 축에서 비교한다. 실음악과 안내, 전화·후방 후 재합류, A2DP 대응 장치, 장시간 회수를 독립 판정한다.
3. [화면](research/gd13my-hardware-acceleration/oasis66/UI.md)은 지도와 홈 시계 차이, AV66 적용 전후 실제 BT·USB 및 DMB·공조·전화·일반 알림을 확인한다. 시동음은 저속 환경의 완료 지연부터 확인하고 실제 전원·경고음 확인 전 자동 동작 금지. [35개 기능](research/gd13my-hardware-acceleration/oasis66/FEATURES.md)의 미완 범위를 유지한다.

## OASIS 65 이후

1. [P0 추적](research/gd13my-hardware-acceleration/oasis65/README.md)에서 동일 틱 이벤트와 순정 설정 대기·WM_COPYDATA 반환을 구별한다. 실제 추가 실패 시 타이머 쓰기 링과 LCD·후방 번호·수신 창을 함께 보존한다. 저장 작업 중 선점, AA 전경과 실제 후방은 아직 별도다.
2. [음향 P1](research/gd13my-hardware-acceleration/oasis65/PHONE.md)의 8칸 포화와 STOP 꼬리를 분리한다. TLS 본문을 차용한 상태로 송신하지 않으며 취소 미확인 자원을 재사용하지 않는다. 기본형 FM 종료, 무음·안내 동시 재생, A2DP 및 SW↔DSP 장기 회수도 남았다.
3. [기능표](research/gd13my-hardware-acceleration/oasis65/FEATURES.md)의 19번 → 18번 순서와 설정 구조를 유지한다. 실기 승인 없음.

## OASIS 64 우선순위

1. [설정 종료 후 후방 검은 화면](research/gd13my-hardware-acceleration/oasis64/README.md)을 P0으로 관리한다. 홈 버튼이 없어지는 시점과 순정 완료 정체를 구분하고 LCD와 수신 창, 전경 소유권, 스레드 대기, 순정 후방 ON/OFF를 같은 틱으로 대응한다. 강제 종료·포커스 변경은 금지한다.
2. CE USB OUT 완료 통지와 취소 시 콜백 수명을 확인한다. 음악 수신 중 선발행과 순정 짧은 IN의 확인을 분리하고 8초·USB 기한·ACK·엄격한 TLS를 유지한다. FM 전환 뒤 기본형 GOODBYE, 안내 혼합, A2DP 단말 일치와 장시간 회수 미해결.
3. 19번 승격 판단 이후 화면 복귀로 확장한다. [전체 기능·누락 항목](research/gd13my-hardware-acceleration/oasis64/FEATURES.md)과 기존 실기 조건을 유지한다.

## 63 이후 우선순위

1. [기본형](research/gd13my-hardware-acceleration/oasis63/PHONE.md) FM 뒤 정체에서 게스트 틱과 IN 진행·입력·리스너 종료를 함께 확인한다. 개선형은 지도 음량창 해제 전후 첫 DOWN의 수신 창과 좌표를 기록한다. 첫 탭이 지도를 움직이는 실험은 병합하지 않는다.
2. plus63b에서 음악 완료 직후 다음 IN까지 935구간이 43.860초를 차지했다. 같은 메시지 번호로 MUSB 요청·짧은 완료·TLS·음향 ACK·다음 수신 진입 시간을 대응한다. 실제 음향 동시 재생, 안내, 순정 화면 반복 전환과 장시간 자원 회수를 구분한다. A2DP는 시험폰과 일치하는 수신 대상 확보 후 비교한다.
3. [35개 기능](research/gd13my-hardware-acceleration/oasis63/FEATURES.md)과 후속 요청을 함께 관리한다. 미디어 수신 갱신과 장치 기억, 재생 의도, 미등·시동 준비, AV 전체 화면, 일반 알림 확인을 병행한다. 순정 경고음, 복구와 전화 경합이 미확인인 제어는 비활성으로 유지한다.

## 개선형 62.2 이후

- [tabQ와 tabT](research/gd13my-hardware-acceleration/oasis62/integrated/README.md)의 메뉴 전환 차이를 입력 수신 창과 순정 UI 스레드 진행 기록으로 좁힌다. 창 이름만 보고 AA를 닫거나 강제 표시하지 않는다. 음량창 해제 후 홈 버튼 다시 그리기와 자동 실행 옵션 변경 후 소유권도 분리한다.
- 홈 버튼을 누르기 전에 화면에서 실제 표시를 확인한다. 다음 실폰 결합은 음악 DATA가 있을 때와 없을 때를 구분한다. 유효 GPS와 실차 음향·후방은 현장 승인 전 실행하지 않는다.

## OASIS 62 이후

- [실폰 대조](research/gd13my-hardware-acceleration/oasis62/PHONE.md) 기준으로 영상 공백 중 어디까지 음악이 적체되는지 호스트 실측과 분리한다. USB 음악 없는 세션을 음악 동시 재생 성공에 넣지 않는다. 등록된 수신기에서만 A2DP·안내를 대조한다.
- linkD의 두 번째 지도 전환에서 달라진 기본 평면은 독립 지도 대조군과 시각별 소유권 근거를 확보한다. 해시 불일치를 그대로 통과시키지 않는다. 같은 인증 유지, 표시와 터치 해제, 예상된 정리, 장시간 GDI·스레드·핸들 수를 함께 확인한다.
- [기능표](research/gd13my-hardware-acceleration/oasis62/FEATURES.md)의 자동 음악 선호, 시동 준비와 전경 분리, 마지막 소스 및 미디어 선택부터 진행한다. 시동 초기 후방 해제와 단축 IN은 기존 현장 확인 대상으로 유지한다.

[OASIS 61 후속](research/gd13my-hardware-acceleration/oasis61/README.md) · 음악 START 미수신과 실제 음악 DATA 처리 중 영상 공백을 분리한다. 수신기와 단말의 활성 출력부터 확인하고 실제 ch4·ch6가 흐른 세션에서 재합류를 평가한다. 설정 3개·그림 데이터·반환·LCD를 따로 센다. 기본 평면이 달라지면 미확인으로 남긴다. 실제 시동 후방 해제 P0, 순정 전환 유휴 정지, 실연결 NAVI 양방향, 핸들·스레드 장기 회수와 전면 UI 작업은 남아 있다. [기능별 상태](research/gd13my-hardware-acceleration/oasis61/FEATURES.md).

[OASIS 59 이후](research/gd13my-hardware-acceleration/oasis59/README.md) · 순정에서 선택 가능한 미디어와 가상 iPod 강제 선택을 구분한다. 같은 실패가 다시 생기면 [송수신 구간](research/gd13my-hardware-acceleration/oasis59/REVERSE.md)과 실제 LCD를 함께 보존한다. 시동 후방 P0은 별도 실기 항목이다. 음악이 재생되는 동일 조건에서 미완 ch3 앞뒤의 원래 길이·조각별 진행, 다른 채널 간격을 비교하고 실수신기에서 USB 음악 제거 여부를 확인한다. ACK/8초 유지. 실폰 안내 중첩, 무조작 마지막 4장과 정상 종료, 장시간 핸들 반환을 따로 확인한다. 홈과 AA의 상태 전달, BT·USB와 전화·공조 통합이 남았다.

[OASIS 58 · 다음](research/gd13my-hardware-acceleration/oasis58/README.md) · 가상 iPod 대기 중 후방 선점 누락을 먼저 분리한다. 순정 미디어가 확인되지 않은 경우 자동 소스 선택을 추가하지 않는다. 이어서 음악 도중 ch3 최초 조각도 없는 공백과 열린 메시지의 정체를 구분해 대조한다. traceJ에서 발생하지 않은 playF·musicH의 full loss와 전송 예외를 독립적으로 추적한다. ACK와 보호 시간 유지. 무조작 음악 왕복과 정상 GOODBYE, 장시간 반환 후 개선형 연동 확대. [현장 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md) 유지.

[OASIS 57 · 후속](research/gd13my-hardware-acceleration/oasis57/README.md) · 음악 재생 중 입력 이후의 영상 공백을 호스트 완결 메시지·미완성 전송·폰 수신 가능 증거 기준으로 구분한다. CODEC과 STOP 경계를 포함한 tools/oasis57_review.py 사용. ACK·8초 제한은 그대로 둔다. 순정 내비 유휴 정지, AA에서 NAVI로 나가는 경로, 반복 세션 GDI·핸들 회수, 동적 연결 상태와 화면 개선은 남아 있다. 초기 후방 지연은 [현장 P0](research/gd13my-hardware-acceleration/oasis40/FIELD.md)이다. 실물 실행은 별도 승인 전까지 HOLD.

[OASIS 56 · 후속 검증](research/gd13my-hardware-acceleration/oasis56/PHONE.md) · (1) 최초 순정 정차 기준선에서 초기 후방 해제 지연을 분리한다. (2) 실제 종료 직전 늦은 음악 START와 정상 종료 표식의 순서를 대조한다. (3) 동일 동작 입력과 정지 화면을 구분해 영상 진전·음악 배압을 측정한다. (4) AA→순정 내비 전환과 부분 지도 잔류, 명시적 일시정지, 장기 GDI·힙·핸들 회수를 확인한다. (5) [기능별 진행표](research/gd13my-hardware-acceleration/oasis56/FEATURES.md)와 [무료 구성 계획](research/gd13my-hardware-acceleration/oasis56/PACKAGES.md)을 따른다. 신규 OEM 및 배포기 제작 보류.

[OASIS 55 · 순정 설정과 종료 경합](research/gd13my-hardware-acceleration/oasis55/README.md) · 삼성 일반 모드 확인 후 owner54와 추적 후보에서 동일 조건의 음악·NAVI·카메라 및 GOODBYE 분기와 종료 자원 회수를 확인. AOA 상태로 리셋하지 않는다. 시동 후방 지연은 송신 창 1의 실제 수신기 작업·대기 객체를 식별한다. usbA 시동 팝업과 분할 지도 잔류도 구별한다. 순정 동기 호출의 수명·권한 보존. A010·실기·DSP HOLD.

[OASIS 54 · 다음 순서](research/gd13my-hardware-acceleration/oasis54/README.md) · 실폰 물리 재삽입 뒤 owner54로 재개 직후 로컬 GOODBYE의 직접 호출자와 새 DATA·화면 권한을 함께 기록한다. CE 유휴, 기동 중 후방 해제, FM에서 NAVI 전환 시 지난 홈 의도, 음악 정체와 장시간 회수 검증 우선. [기능표](research/gd13my-hardware-acceleration/oasis54/FEATURES.md)의 B·C를 제품 완료로 간주하지 않는다.

[OASIS 53 · 기능 실현성](research/gd13my-hardware-acceleration/oasis53/README.md) · 순정 전환 유휴·종료 시 CE와 USB 소유자를 먼저 확인한다. 첫 12 AU의 WaveOut 슬롯 반환과 실제 OUT 완료를 함께 측정한다. 미등과 후진은 AV 원 소유자에서 세션별 최신 상태만 전달한다. 장기 통화 키는 순정 의미 확인 전 보존, 충돌 시 통화 화면 버튼 검토. [35개 근거](research/gd13my-hardware-acceleration/oasis53/FEATURES.md). A010 동결, 실기·DSP HOLD.

[OASIS 52 · 두 세대 제품 사전 연구](research/gd13my-hardware-acceleration/oasis52/README.md) · 순정 메뉴·내비 전환 유휴와 종료 자원 해제를 앱 목록 종료와 분리한다. 음악 중 DATA→ACK, 실제 OUT 완료, 새 호스트 헤더, 초기 12 AU와 WaveOut 첫 완료를 대조한다. NATIVE 이후 늦게 도착한 영상과 새 START 뒤 표시를 구분한다. 병행 가능한 작업은 상태·오류 안내 기준과 터치 경계 검증이다. 홈·설정·버튼·기본값 확정 전 전체 개편 보류. A010 동결, 실기·DSP HOLD.

[OASIS 51 · USB 대기와 AAC 재개](research/gd13my-hardware-acceleration/oasis51/README.md) 12월 22일. recover51의 기동 초기에 WaveOut 슬롯 4개의 첫 완료, 출력 대기와 음악 수신 시각을 함께 계측한다. 음악 490개 동안 새 영상이 없었던 구간은 USB 영상 헤더 유무부터 구분한다. 포화 없이 음악과 영상을 동시에 유지하고 실제 기기 측정 전에는 후보를 승격하지 않는다. 기존 8초와 ACK, 엄격한 TLS, A010 동결 및 실기·DSP HOLD 유지.

[OASIS 50 · 음향 경로](research/gd13my-hardware-acceleration/oasis50/README.md) 12월 22일. 삼성폰 유선 raw/ADTS 협상, 고정소수점 ADTS 실폰 복호와 가상폰 안내 혼합 확인. PC 전용 join 후보에서 가상 후방·대시보드 복귀 5/5, 각각 재생 터치 후 비무음 출력 재개 5/5. 자동 음악 복귀 미확인. 정체 구간 PCM 28.4~28.5%, Null 31.1%, LC 32.6%. 전송량 감소로도 영상 정체가 남는다. 기본 PCM 유지. 다음은 브리지 요청 간격·CE 유휴와 정상 종료 분리, 활성 A2DP 수신기에서 안내와 미디어 경로 확인. [현장 기준](research/gd13my-hardware-acceleration/oasis40/FIELD.md) 유지.

[OASIS 49 삼성폰 대조](research/gd13my-hardware-acceleration/oasis49/PAIR.md) 12월 22일. 동일 재생 시계에서 pc4는 음악 없이 가상 후방 5회 복귀했다. 자동 음악 중 pc4와 trial2는 영상 정체, 최장 535·507개 연속 음악 DATA와 후방 복귀 실패를 재현했다. pc4에서 새 프레임 대기 만료를 확인했다. 다음은 선점 전 영상 정체가 시작되는 구간의 폰 송신과 게스트 수신 경계 분리다. 입력·ACK 순서와 8초 제한 유지. 앱 종료, 첫 안내와 실제 가청 출력은 미확인이다. A009 보존, A010 동결, [실기·DSP HOLD](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 48](research/gd13my-hardware-acceleration/oasis48/README.md) PC에서는 삼성폰 정상 모드 물리 재삽입 후 pc4를 시험한다. Gate 0 로그 사본은 tools/gates48_review.py로 요약한다. 마커 잔존·불명은 중단한다. 47 키트와 SW46을 유지하며 실물 매체 작성·삽입·본체 실행·설치와 물리 DSP 제출은 별도 승인 전 HOLD. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 47](research/gd13my-hardware-acceleration/oasis47/README.md) 회수된 순정 Gate 0 로그가 있으면 119개와 RBMedia·관리자 해시, 원래 부팅·후방을 확인한다. 매체 작성·삽입, 현장 실행·설치 승인 전 HOLD. PC에서는 삼성폰 물리 재삽입 후 최종 후보·정상 종료 검증이 남았다. SW46과 하드웨어 조회는 별도 단계다. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 46](research/gd13my-hardware-acceleration/oasis46/README.md) 물리 매체 사용 전 독립 진입과 마커 부재 확인 및 별도 승인 필요. Gate 0 이후 SW46만 독립 검토한다. APP-return45는 배치 불합격, 기존 보존형도 원본 RBMedia 무결성·연속성 및 실기 후방 안전 미확인. DSP dry-run 유지. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 45](research/gd13my-hardware-acceleration/oasis45/README.md) 과거 .061 Explorer 실제 절차와 순정 APP 의존성 확인 후 별도 승인된 Gate 0에서 순정 기준을 확보한다. Gate 1A SW는 DSP와 독립. 실기 설치와 USB 작업 HOLD. RAM AA 연구 종료, PCM·PHONE은 실기 이관. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 44](research/gd13my-hardware-acceleration/oasis44/README.md) 승인 전 실물 작업 금지. 독립 Explorer 진입과 복귀, 전원, 진단 전용 USB 분리를 먼저 확인한다. SW와 DSP를 분리하며 3,600장은 실물 이관. 비상 모드에 일반 APP format=0 보장을 적용하지 않는다. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 43](research/gd13my-hardware-acceleration/oasis43/README.md) Gate 0 승인 전 서비스 진입, install.a 부재, 복구 담당자와 전원을 먼저 확인한다. Gate 1A SW는 독립 진행한다. 실제 DSP는 커널 페이지 소유자와 추가 쓰기 종료 증거가 필요하다. 순정 PHONE은 실물 BT 초기화부터 검증한다. 실기·매체 HOLD. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 42](research/gd13my-hardware-acceleration/oasis42/README.md) PCM 405개 수신 구간과 소비 크레딧을 대조한다. 지연 STOP, 포커스 반납·재획득, 순정 믹서 첫 안내, PHONE 표시와 핸들 회수를 별도로 검증한다. 같은 설치 주기와 512 B 원인 재검토는 불필요하다. 실제 DSP 반환·배타 소유와 실물 복구가 확인되기 전에는 설치하지 않는다. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 41](research/gd13my-hardware-acceleration/oasis41/README.md) USB 적체가 큰 상태의 짧은 선점은 8초 복귀 조건과 수신 진행을 함께 관찰한다. 첫 안내 실음 표식, 장시간 재생, 실제 RTC 유지·수동 복구, 경고·전화·카메라 우선권 확인 전 실기 설치를 보류한다. A008 무변경 OEM 주기는 반복하지 않는다. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 40](research/gd13my-hardware-acceleration/oasis40/README.md) PC 시험의 신뢰 정책을 먼저 결정한다. 사전에 보관한 CA와 서비스 신원을 검증하는 방안을 제안했으며 단일 새 리프 등록이나 임의 상대 허용은 적용하지 않았다. 그 뒤 실폰 영상 정체와 첫 안내 손실을 구분한다. 실기 서비스 진입·복구, RTC, DSP 쓰기 완료·소유권 확보는 아직 열려 있다. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 39](research/gd13my-hardware-acceleration/oasis39-stock.md) Keep TV surfaces driver-owned. Verify actual producer retirement and allocator return independently before any device activation. Distinguish early SAF acceptance from the first actual McBSP DMA source read using the same 20 ms sequence at offsets 0 and 8. Keep the timing controls out of firmware. Recheck PC tap generation with Samsung.

[OASIS A007](research/gd13my-hardware-acceleration/oasis35/README.md) PC-ONLY-HOLD. UTC guard in astra35/A007-UTC-PC-ONLY-HOLD, no production identity. Virtual AA ran on an A006 RAM overlay only. Keep A006 as OEM baseline. Device VID pool remains isolated pending real writer, scan, allocator and exclusion providers. Require authorized enrollment, actual RTC, physical audio and recovery evidence before vehicle use.

[OASIS A006](research/gd13my-hardware-acceleration/oasis34/README.md) PC-ONLY-HOLD. Use only astra34/A006-REAR-PC-ONLY-HOLD with --rear journals. OEM install, cold boot, normal restore, Samsung manual USB and automatic Bluetooth preference returned from rear and exchanged GOODBYE. Retain the first virtual duplicate-input failure. Keep device DSP blocked. Verify credentials and UTC, rear priority, warning audibility, stock resource layout, physical replacement media and a service recovery path before any vehicle trial. No vehicle writes.

[OASIS A005](research/gd13my-hardware-acceleration/oasis33/README.md) PC-ONLY-HOLD. Use astra33/A005-PC-ONLY-HOLD with pinned A005 journals. OEM install and ordinary restore passed. Real Samsung manual USB and automatic Bluetooth preferences reached AA, rear and return. Keep VID1 blocked. Next separate the slow 20 ms credit cadence from driver underruns and verify audibility, clean exit, physical media and service recovery. No vehicle writes. Older reports describe earlier builds.

[OASIS 32 · A004](research/gd13my-hardware-acceleration/oasis32/README.md) Prefer A004-AV-PC-ONLY-HOLD by hash. OEM install and ordinary restore passed. Installed virtual AA passed 40/80 ms mixing and stock return. Verify 20 ms audio, physical phone and speaker routing, rear priority and manual recovery. Vehicle HOLD. Earlier entries below describe their own builds.

[OASIS 31](research/gd13my-hardware-acceleration/oasis31/README.md) Require a documented APP-independent entry before any unit action. Keep guidance and DSP gated pending driver and hardware ownership evidence.

첫 실기 시험의 우선순위는 A001의 APP 비의존 순정 복구 진입, FAT 및 전원 중단 안전성, 정확한 대상 본체와 정상 매체 호환성이다. 동일 케이블 AA 재연결과 PC 30 FPS는 A001 설치 조건에서 제외한다. [A001 승인 전 조건과 시험 절차](testing/GD13MY_FIRST_VEHICLE_TRIAL.md)

Sol의 통합 기준은 `integration/oasis-sol-lead`다. 순정 지도 파일 `HM_LE_3d.hafp`의 95,656바이트 read 안에서 연속 FAT 체인 전체 순회를 확인했다. 순회 21.066초 중 호스트 파일 seek/read 합은 약 0.047초였다. 다음 성능 변경은 순정 파일·FAT·IRQ 순서를 유지하며 게스트 ARM 및 장치 경계의 실행 비용을 줄이는 후보를 먼저 평가한다. 보정 RGB·선택 snapshot의 3+3 부팅 범위는 겹쳤고, 자연 보정 정체 원인은 미확정이다. 단독 guest 전 자원을 조율하고 홈을 복원한다. [FAT 순회와 호스트 읽기](research/gd13my-hardware-acceleration/terra-pc-fast-viewer.md#순정-부팅에서-host-backing-파일-시간과-fat-순회-분리) · [부팅 A/B](research/gd13my-hardware-acceleration/terra-pc-fast-viewer.md#현재-소스의-순정-부팅-33-비교).

승인된 삼성폰 벤치에서 AOA 주소가 유지됐고 Windows 핸들 반환은 성공했다. EP0 응답과 OUT 엔드포인트의 HALT=0을 확인한 대조에서도 첫 bulk OUT은 121을 반환했다. 별도의 5초 제한 대조도 121이었다. 다음 비교는 정상 AOA 진입과 실패 후 동일 케이블 상태에서 Android의 accessory 수신 개시 조건을 확인하는 것이다. Android Auto 프로세스 목록만으로 수신 준비를 추정하지 않는다. 정상 종료 후 같은 케이블에서 새 버전 응답과 TLS 성공까지 확인해야 자동 재접속으로 집계한다. [삼성폰 원본과 남은 조건](research/gd13my-hardware-acceleration/oasis29.md).

PC 복구 모형의 독립 해시 입력 검증을 보강했다. 실제 장치별 원본, 독립 신뢰점 및 APP 없는 서비스 진입의 읽기 전용 근거가 필요하다. [재시작 경계](research/gd13my-hardware-acceleration/recovery29.md#pc-재시작--독립-해시-입력-검사).

WinCE의 동시 `GOODBYE` 후보는 실제 USB 호스트가 참여하는 승인된 벤치에서 응답 송신, 기존 Gate 정리, 파이프 반환, 이후 재접속 순서를 대조한다. [ARM 격리 검증](research/gd13my-hardware-acceleration/terra-usb-handoff.md#wince의-동시-종료-요청).

다음 실폰 벤치에서 새 `host_interface`와 `aoa_address`를 첫 OUT 결과 및 `host_close`와 대조한다. 1초 간격의 USB 주소 표본만으로 재열거 여부나 121의 원인을 확정할 수 없다. [계측과 한계](research/gd13my-hardware-acceleration/terra-usb-handoff.md).

## Terra 인수 후 우선 작업

PC 관찰기의 요청 결속과 실패 주입 회귀는 [복구 연구](research/gd13my-hardware-acceleration/recovery29.md)에 기록했다. 다음에는 실제 장치별 원본과 독립 신뢰점 없이 복구 쓰기를 구현하지 말고, USB 121의 종료 후 장치·엔드포인트 상태를 보존된 실폰 기록과 코드에서 분리한다. DSP의 물리 DMA·캐시·자원 반환 계약과 실제 독립 진입은 미확인이다. 실기 HOLD, RC6 보류와 43/100은 유지한다.

PC 변경은 `39a6833`까지 푸시했다. [USB 기록](research/gd13my-hardware-acceleration/terra-usb-handoff.md)의 종료·OUT 진단은 trial과 종료의 동시 예외까지 가짜 링크로 대조했다. 다음은 ① 실제 폰의 승인된 시험 조건·복귀 방법을 확보한 뒤 새 진단으로 121을 분리하되 외부 USB 초기화 성공을 자동 재접속으로 집계하지 않음, ② 기기 식별과 신뢰점이 없는 복구를 거부하는 PC 시험의 장애 경계 추가, ③ emulation 계측은 기존 Terra 결과와 호스트 자원 조건을 유지한 단독 반복이다. 2026-12-17 조회에서 기존 삼성 정상 USB 식별자만 관측했고 연결 상태는 변경하지 않았다. 기존 순정 파일·이미지와 `Workspace` 기록을 덮어쓰지 않는다.

`d1bb761`의 개발 브랜치 reader 3+3 시험에서 후보 1회는 시작 보조 적용 전 idle로 실패했다. 원본을 보존했고 기본 활성화·성능 우위 판정은 보류했다. 다음에는 이미 확보한 성공·실패 serial 및 게스트 시작 경로를 정적 대조해 조건을 좁힌 뒤에만 추가 게스트 실험을 설계한다. 별도의 PC snapshot GUI와 실제 폰, 후방·DSP 전체 동치는 미검증이다. [세부](research/gd13my-hardware-acceleration/terra-pc-fast-viewer.md).

후속 탐색에서 probe의 조기 idle 종료를 제거해도 후보 1회가 두 번째 보정점에서 300초 정체했다. 두 실패는 터치 샘플 70개와 같은 보정 화면을 보였다. 보정점이 큐 등록 시 방문 처리되지만 실제 수락 여부는 기존 로그에 없다. 새로운 probe는 큐 등록점과 장치 소비 수를 기록한다. 다음 실험은 이 관측과 보정 수락·화면 전환을 연결하는 저오버헤드 계측을 준비하고, 중복 입력이나 임의 재시도 없이 기준과 후보의 원인을 분리한다. 실패 회차는 보존한다.

후속 선택 계측 성공 대조 2회는 여섯 점이 35샘플 간격으로 큐에 등록됐다. 유휴 시 방문 집합·실제 보이는 표적·touch pending을 남기는 코드를 준비했지만 그 1회는 실패하지 않아 기존 실패의 방문 집합은 여전히 미확인이다. 무작정 재시도하지 않고 다른 PC P0 분석을 진행한다.

## OASIS 29 · 27C 저장장치 판정 정정 · 실기 HOLD

27C의 두 순정 반환 경로는 파일 119개 및 화면만 일치했다. 양쪽 FAT[0]이 모두 0x000334d4로 손상되어 콜드 부팅 후에도 저장장치 불합격이다. 기존 정상 PC26 여섯 단계는 재대조 통과했으나 전원 중단 후 재시도는 실패한다. 이전 27C 성공 표현보다 이 판정이 우선한다. 미소유 체인 자동 수리, 동일 매체 재시도, 일반 설치·RC6 금지. PC 단계 전후 원본 해시와 소유권 검사 및 적용 중 명령별 사전 차단 구현. APP 없는 가상 WinCE의 수동 검사기 실행과 독립 순정 복원은 별개다. 근거는 docs/research/gd13my-hardware-acceleration/oasis29.md 및 recovery29.md.

## 2026-12-14 · Astra 9 · fe25087 + Terra 9a2fe59 검토 · 실기 HOLD

[최신 점검표](research/gd13my-hardware-acceleration/checklist.md) · [Terra 재현](research/gd13my-hardware-acceleration/lcd9.md) · [재설치](research/gd13my-hardware-acceleration/fat9.md) · [스냅샷](research/gd13my-hardware-acceleration/binding9.md) · [CE](research/gd13my-hardware-acceleration/runtime9.md)

RC5 123개 일치, RBMedia만 연속인 대조군 첫 판독 가능 LCD 2.618초, 설치 원형 184.641초. 순정 복원 후 재설치 13단절로 불합격. RC6 금지. NEON 강제 사용 금지. 4프레임을 검증한 정수 연산 DLL은 실험 전용이다.

Workspace/accel9/{lcd9-run,rb-only-run,re-prepared,re-applied,bt14-worker} 보존. 뷰어는 기존 RC5 통합 홈이며 변경 DLL은 미반영. 중복 실행 금지. 다음 대조는 가상 매체 읽기 오류와 자동선국 도중 실제 LCD 번호, 순정 할당자 회전 조건의 독립 확인이다. 복구 선검사 이후 실기 재개방과 네이티브 디스플레이에서 설정 변경 경쟁을 검사한다. Terra 브랜치는 읽기 전용으로 사용했다. 실기·VendorCo 금지.

## 2026-12-14 · 7831397 / Astra 8 · 실기 HOLD

[요구별 현황](research/gd13my-hardware-acceleration/checklist.md) · [후방 P0](research/gd13my-hardware-acceleration/av8.md) · [ARM AA 통합](research/gd13my-hardware-acceleration/runtime8.md) · [복구](research/gd13my-hardware-acceleration/recovery8.md)

기준은 renew-28-rc5. RC6와 물리 매체 제작 보류. OEM 설치 사본에서 후진 큐→상태 13이 호스트 약 209초, 동일 123개 파일 배치 대조는 1.47–2.47초였다. 대조용 이미지는 설치 금지. 순정 응급 진입도 미확인. 다음 PC 후보는 OEM 검증에 --require-contiguous-av를 추가하고 가상 후진과 DMB 자동선국 전환을 별도 확인한다.

## 2026-12-14 · 168a8bf 이후 · 실기 HOLD

[원문 행별 진행표](research/gd13my-hardware-acceleration/checklist.md) · [ARM 디코더 비교](research/gd13my-hardware-acceleration/arm7.md) · [순정 미디어와 교착](research/gd13my-hardware-acceleration/dispatch7.md) · [DSP](research/gd13my-hardware-acceleration/dsp7.md) · [Bluetooth](research/gd13my-hardware-acceleration/bt7.md) · [독립 복구](research/gd13my-hardware-acceleration/recovery7.md)

7778286의 후방 표시권 재검사와 종료 리스너 대기, f16b14b의 순정 대조, 58f9120 이후 ARM 실험을 구분한다. FFmpeg 실험은 Cortex-A8 ELF와 UYVY 메모리까지 진행했다. RC5는 그대로 보존한다. 카메라와 독립 복구 P0가 열려 있으며 RC6 제작과 물리 설치는 보류한다.

2026-12-14 [RC5 PC 시험과 승인 기록](testing/GD13MY_RC5_GATE.md) · 실기 HOLD 52/100. RC4 대비 동일 입력 ACK 중앙값이 1257→1296 ms로 늘어 속도 개선은 미입증. 다음 비교에서 동일 입력과 작업자 유무만 바꿔 USB 읽기·TLS·AAP·디코드·표시 대기 시간을 분리한다. 실폰의 WaveOut 포화와 STOP 순서, AOA 재접속을 분리한다. 후방 실화면과 독립 복구 진입 근거 확보 전 설치 금지.

2026-12-14 [RC4 종료 기록](testing/GD13MY_RC4_GATE.md) · [4세대 심층 대조](research/standard-gen4-gd/README.md) · [VID1 격리 시험](testing/GD13MY_RC4_DSP.md). 실기·USB HOLD 52/100. 가상 OEM 119→123→119, 가상폰 60분, 삼성폰 30분 및 분리 복귀 확인. RC4 설치 파일 불변.

다음 대조는 실폰의 마이크 요청 필드 존재 여부와 WaveIn 첫 완료를 분리 계수한다. 음성·키는 보존하지 않는다. 가상 전용 직접 요청 ARM 9건 통과와 기존 가상 WinCE 입력 0블록을 구별한다. 음악 지속과 동일 케이블 TLS는 미해결이다. DMB 전환·후진 P0 유지. X는 성공 응답과 이전 프레임을 구별하지 못한다. C:/Users/Admin/astra27/rc4의 종료 기록을 보존하고 기존 뷰어 실행 여부부터 확인한다.

2026-12-13 [RC4 검증과 4세대 비교](testing/GD13MY_RC4_GATE.md) · 실기·USB HOLD. RC3 실폰 30분 및 후방 전환 재검증. RC4 PC 시험 전용. 마이크 열기·음악 지속·동일 케이블 TLS와 독립 복구 미해결.

2026-12-13 18:42 [RC3 중간 정지 및 재개 순서](testing/GD13MY_RC3_GATE.md) · **실기·물리 USB HOLD**. RC3 가상 OEM 설치·일반 복원 및 60분 완료. 실폰 진단 파일 꼬리와 DiskA3 소유권부터 점검. WinCE 종료.

2026-12-13 [renew-28-rc2 검증](testing/GD13MY_RC28_GATE.md) · **HOLD**. 후방 전환 실패의 계측·대기 조건 분리, 독립 복구 진입과 TFAT16 확인, 실폰 포커스·마이크 및 같은 케이블 재협상 검증이 남았다. VendorCo 재검사 금지.

2026-12-12 [역공학 재검증](testing/GD13MY_ASTRA_RECHECK.md) · **설치 HOLD**. 기존 FAT32 설치·복원 합격 취소. 별도 대조군에서 renew-27 적용·복원 후 USB 없는 메뉴 부팅 확인. 응급 복구 시 축소 지속. CE 57개 검사 통과, 독립 진입 미확인. VendorCo 읽기 불일치 재현. 진단본 배포 금지.

2026-12-12 [독립 감사](testing/GD13MY_ASTRA_AUDIT.md) · **실기·매체 기록 HOLD**. renew-27 보존. 기존 VendorCo 재독 불일치, 독립 진입 미확인, DiskA 축소 지속. CE 검사기와 AA 수정본은 시험 전용이다.

`renew-27` 실기 설치는 HOLD다. 해당 본체에서 승인된 독립 복구 입력과 복구 매체, 전원 차단 시 쓰기 내구성, 복원 뒤 콜드 부팅을 확인해야 한다. [장애 재시험과 남은 검증](testing/GD13MY_RENEW27_FAULT_RECHECK.md)

renew-27의 일반 OEM 적용과 순정 복원은 WinCE에서 확인했다. 개인 벤치의 실제 오디오·마이크, 상대폰 신뢰 등록과 물리 USB 승인, 본체 RTC·전원·저장장치·독립 복구 조건을 확인한다. 실제 본체 쓰기는 HOLD다. [최초 벤치 설치 안내](testing/GD13MY_FIRST_BENCH_INSTALL.md)

`renew-26` 실폰 시험에서 음악·안내 음성과 음성 인식을 추가 확인한다. 별도 후방 복귀 DLL은 실폰과 가상 후방 입력에서 검증했다. 이 DLL을 채택할 새 APP은 승인 신뢰 자료와 함께 확정한 뒤 최종 OEM으로 재검증한다. 같은 기존 APP의 60분 가상폰 시험과 FAT32 32KiB OEM 설치·순정 복원은 기존 결과를 재사용한다. 승인된 배포 신뢰 자료를 확인하기 전에는 물리 USB와 본체 쓰기를 보류한다. [실폰 시험 기록](testing/GD13MY_RENEW26_PHYSICAL_PHONE.md)

`renew-23`의 삼성폰 시험은 잠금 해제와 물리 케이블 재연결이 가능한 시점에 AOA·AAP부터 재개한다. 후방 해제 뒤 첫 새 영상, 장시간 영상과 실제 음악·안내·마이크, 수동 재실행을 같은 후보에서 확인한다. 기존 `/Temp` 조회 지점은 선택 글꼴 처리에 속한다. 설치 중 `/Temp`와 RAM 객체 저장소의 최고 점유를 확인하려면 설치 단계의 별도 연속 계측이 필요하다. 실기 설치는 HOLD다. [매체와 실기 승인 조건](testing/GD13MY_FINAL_INSTALL_SAFETY.md#renew-23의-실기-및-usb-준비-조건)

통합 홈에서 실폰 AA·Bluetooth 연결과 오디오 소유권, 실제 USB·iPod 재생 정보, DMB 방송 영상, 경로 안내 중 미리보기의 장시간 갱신을 확인한다. 실기 CPU·GPU·메모리 여유와 승인된 독립 복구는 현재 HOLD의 해제 조건이다. [통합 홈의 검증 범위](testing/GD13MY_NATIVE_HOME_TRIAL.md)

최신 APP의 순정 적용을 더 긴 한도에서 완료했고 두 FAT 뷰의 125개 파일을 대조했다. 적용 사본의 USB 없는 콜드 부팅과 홈을 확인했다. 일반 순정 복원은 공식 APP 쓰기 중 510초에 종료됐다. 다음 PC 검증은 보존한 설치 마커 사본에서 쓰기 진행을 계측하며 1,120초 한도로 복원을 완료하고, 두 FAT의 공식 119개 파일 및 USB 없는 순정 콜드 부팅을 확인한다. 홈 시작 설정의 전원 차단 뒤 유지와 USB의 곡 넘김은 별도 검증 항목이다. [최신 설치와 조작 근거](testing/GD13MY_HOME_CONTROLS.md)

새 후보의 미확인 연결·통화·방송·경로 상태와 게스트 메모리 피크는 [화면별 검증 기록](testing/GD13MY_NATIVE_FACES.md)에 따라 재현한다. 실기 설치는 HOLD다.

공통 네이비 디자인의 최종 해시로 OEM USB 설치·콜드 부팅·일반 순정 복원을 검증한다. [새 후보](testing/GD13MY_NATIVE_NAVY_LAYOUT.md#동의-버튼-계열의-공통-디자인)

볼륨·DMB 후속 후보의 새 해시로 전체 OEM USB 적용·일반 순정 복원을 검증한다. 실제 DMB 방송 잠금과 통화 음량은 실기 검증이 필요하다. [팝업 후속 후보](testing/GD13MY_NATIVE_NAVY_LAYOUT.md#볼륨음소거-팝업과-dmb-검색)

네이비 후속 APP의 전체 OEM 설치·USB 없는 콜드 부팅·일반 순정 복원을 검증한다. 순정 볼륨·음소거 오버레이의 그리기 경로를 확인한다. [후속 후보](testing/GD13MY_NATIVE_NAVY_LAYOUT.md#음향업데이트android-auto-화면-후속)

확정 네이비 APP의 새 해시로 OEM 전체 적용, USB 없는 콜드 부팅 및 일반 순정 복원을 검증한다. [최종 해시](testing/GD13MY_NATIVE_NAVY_LAYOUT.md#확정-디자인의-하위-화면-적용)

네이비 후보의 실기 화면 대비와 주·야간 밝기, 기존 AA 투사와 후방 선점은 승인된 벤치 테스트에서 확인한다. [네이비 후보](testing/GD13MY_NATIVE_NAVY.md)

후속 UI 후보는 실제 삼성폰의 정상 USB 모드에서 AOA 전환부터 새 TLS와 영상까지, 케이블 재연결과 세션 재실행까지 확인해야 한다. DMB 실제 채널·영상, Bluetooth 페어링, USB·AUX 미디어와 순정 음향·볼륨 팝업의 전체 상태 검증을 남긴다. [PC 화면별 검증](testing/GD13MY_REMAINING_UI.md)

실제 본체의 승인된 셸에서 읽기 전용 사전 검사를 실행하고 파티션 프로필·가용 공간, 남은 설치 마커와 UTC를 확인한다. 해당 본체의 PCB 리비전과 독립 서비스 진입을 입증하고, 순정 UI 없이 공식 복원과 USB 없는 콜드 부팅을 확인한다. 배포 APP의 상대폰 CA·핀은 승인된 등록 절차를 통해 별도로 해결한다. [실기 중단 기준](testing/GD13MY_FIELD_INSTALL_PREFLIGHT.md)

실기 설치는 승인된 독립 복구와 순정 콜드 부팅을 해당 본체에서 입증할 때까지 HOLD다. 초기 AA는 자동 시작 OFF와 GDI로 확인한 뒤 전원 전환, 후진 우선권, 순정 안내·AA 소유권과 USB 재열거를 검증한다. 별도 VID1 시험에서 DMA·캐시·DPB·표면 반환과 영상 지연을 계측한다. [우선순위와 검출 방법](safety/GD13MY_PRODUCT_FMEA.md)

실기 복구 검증은 본체 리비전에 맞는 GPIO1 입력 2의 배선과 승인된 TFAT16 서비스 절차부터 확인한다. 최초 AA 실기 시험은 자동 실행 OFF와 GDI로 시작하고, 표시권과 DMA·DPB 반환의 실기 근거를 확보한 뒤 가속을 비교한다. 실행 중 임의 예외를 격리할 별도 프로세스 경계는 순정 창과 입력·영상 소유권을 실기에서 확인해야 한다. [현재 근거와 한계](testing/GD13MY_NATIVE_AA_POLISH.md)

실물에서는 본체 부품 번호와 리비전부터 확인해 전장 회로도 및 하네스를 확정한다. 승인된 읽기 전용 서비스 진입과 복원 가능 범위를 확보할 때까지 설치는 HOLD다. 로더 대기 사본에 대한 PC 독립 복구와 최신 OEM 설치 기록은 [최종 설치 안전성](testing/GD13MY_FINAL_INSTALL_SAFETY.md)에 있다.

배포 우선순위는 같은 제품의 승인된 순정 UI 독립 셸 접근, 복구 매체 검증, USB 없는 순정 메뉴 콜드 부팅이다. 확인 후 VID1 DMA·캐시·DPB, 후방카메라 선점·복귀와 800×480 30 FPS 목표를 실기에서 측정한다. 관련 없는 가상 하드웨어 작업은 보류한다. [현재 배포 게이트](testing/GD13MY_DEPLOYMENT_RECOVERY_AND_VID1.md)

실폰이 연결된 환경에서 USB 재연결 뒤 PCM과 순정 안내의 동시 발생을 검증한다. 순정 외부 DSP의 실제 버튼음 파형은 확보 대기다. [가상폰과 PCM 시험 범위](testing/GD13MY_SECOND_SESSION_AUDIO.md)

순정 외부 오디오 DSP에서 버튼음·경고음의 파형을 확보하고, 실제 스마트폰의 USB 음악과 순정 안내 동시 출력을 확인한다. 순정 Bluetooth 페어링, GPS 위치 fix, DMB 전체 WinCE 채널은 실험 상태다. [최신 회귀 증거](testing/GD13MY_VIEWER_USABILITY_REGRESSION.md)

COM4 기동 뒤 순정 Bluetooth 앱의 완료 이벤트, DMB 튜너와 SPI 데이터 인계, GPS1의 실제 지도 fix를 조사한다. 후방 시험 영상과 가상 VID1의 LCD 출력이 확보됐으며 실폰과 실장치 상태 전환은 별도로 검증한다. [현재 증거](testing/GD13MY_AUTONOMOUS_STABILIZATION.md)

수정 DirectDraw 공급자의 실폰 WinUSB 출력, Trimble의 순정 GPS fix 조건, AA와 순정 안내의 실폰 동시 출력과 순정 버튼음·라디오·미디어를 검증한다. 순정 안내 WAV는 PC에서 확인했다. [이번 계측](testing/GD13MY_EMULATOR_HARDWARE_FIDELITY.md)

DirectDraw 6,900.566초의 USB 여섯 세션과 종료·재실행을 확인했다. 최신 하드웨어 변경을 포함한 10,800초 연속 시험이 남아 있다. [검증 기록](testing/GD13MY_AUTONOMOUS_STABILIZATION.md#통합-시험-실행) · [실행과 중지 조건](testing/GD13MY_FINAL_STABILITY.md#2026-12-09-무인-스트레스-준비)

순정 영상 후속은 승인된 관측 환경에서 실제 카메라 신호와 수신 가능한 DMB 서비스를 확보한 뒤 입력–표시 지연, 갱신 누락 및 선점·복귀를 계측한다. 실제 버튼의 MICOM 접점·해제와 AA 동시 사용도 하드웨어 검증 항목이다. [가상 시험 기준값](testing/GD13MY_NATIVE_VIDEO_INPUT_OBSERVATION.md)

가상 GD13MY의 WinCE 셸에서 USB의 별도 프로필 도구를 명시적으로 실행하고 순정 복구를 완료했다. 실기에서 동일 부품의 셸 진입과 승인된 도구 실행 여부, 옵션 설정 뒤 순정 복구 및 USB 없는 부팅을 서비스 절차로 확인한다. 정상 업데이트는 기존 TFAT16을 유지했고 반복 비상 복구는 한 섹터를 줄였다. [후속 검증](testing/GD13MY_TFAT16_SERVICE_FOLLOWUP.md)

PC에서는 `moviDisk\FATFS`에 `FormatFatVersion=16`을 공급하면 순정 USB 비상 복구와 콜드 부팅이 성립한다. 다음 실기 게이트는 순정 UI 없이 같은 저장소 프로필을 설정할 GD13MY용 승인된 서비스 진입점, 순정 매체 배치, 재부팅 후 로더·메뉴 확인이다. 이 작업에서는 실기 설치를 하지 않았다. [복구 재현과 실기 항목](testing/GD13MY_TFAT16_RECOVERY.md)

일반 APP 복귀는 정상 볼륨에서 공식 파일 확인과 OEM `[del]` 삭제 결과 확인을 각각 수행한다. 가속의 남은 실기 증거는 VID1의 DMA·캐시·DPB 반환과 카메라 선점 계측이다. [일반 OEM 적용과 복귀 시험](testing/GD13MY_OEM_RECOVERY_QUALIFICATION.md)

## 이전 항목

순정 BT에 연결된 실폰에서 음악의 A2DP 출력, HFP 통화, AA 음성 안내와 음성인식 라우팅을 각각 확인한다. 실차 가속 시험은 기존 설치 HOLD가 해결된 뒤 진행한다. [실폰 및 가속 확인 조건](testing/GD13MY_BT_COMPAT_RUNTIME_ACCEL.md)

Windows 뷰어에서 실폰 음악과 TMAP 안내 및 순정 안내를 각각 재생하고 DMA 완료·PCM 블록·Windows 출력 레벨을 비교한다. [오디오 재개 조건](testing/GD13MY_GUEST_AUDIO.md)

복구의 새 근거는 순정 도구가 실제로 생성한 동일 부품의 비상 파티션 배치 또는 승인된 서비스 복원 자료다. 확보되면 일반 루트 쓰기가 4113의 보호 구간과 겹치는지 확인하고 USB를 분리한 콜드 부팅에서 `Application`과 순정 UI를 확인한다. USB 장치 모드는 물리 포트 역할, 호스트 지원 및 승인된 접근을 각각 확인해야 한다. [검증된 쓰기 거부와 서비스 조건](testing/GD13MY_RECOVERY_WRITER_AND_VIDEO.md)

동일 부품의 비상 배치 또는 서비스 복원 수단이 확보되면 실제 Application 루트 경로 복원부터 검증한다. USB 기능 모듈 재고는 확인했으며 물리 진입과 승인된 접근은 미확인이다. [독립 복구 연구](testing/GD13MY_AUTONOMOUS_RECOVERY_RUNTIME.md#독립-복구)

복구는 DiskA 등록 이후의 루트 초기화와 순정 Application 경로 복원에 초점을 맞춘다. [정상 복구 재개 지점](testing/GD13MY_TFAT_LOADER_PATH.md#정상-복구-재개-지점)

새 USB 자체의 완전한 준비·인계 시험에는 기준 실행의 벽시계 소요를 반영한다. 실기 설치 재판정에는 순정 UI 없이 가능한 동일 부품 복원 또는 서비스 근거가 필요하다. [재검토 결과](testing/GD13MY_INDEPENDENT_OEM_FOLLOWUP.md)

복구의 다음 증거는 동일 부품의 실제 비상 배치와 UI 독립 복원·콜드 부팅 또는 모델별 서비스 복원 근거다. [재판정 범위](testing/GD13MY_INDEPENDENT_SAFETY.md)

실폰 시험은 해당 폰의 승인된 CA와 리프 핀이 등록된 뒤 TLS부터 이어간다. 복구는 해당 모델의 순정 비상 MBR 생성 경로를 확보한 뒤 파티션 시작·유형과 첫 마운트를 검증한다. 새 메뉴와 USB 무결성 증거는 최종 PC 후보에 있다. [재개 조건](testing/GD13MY_NATIVE_MENU_TLS_TFAT.md)

최신 USB의 OEM 검증·MICOM 인계, 다음 부팅의 APP 설치, USB 없는 순정 메뉴 진입을 확인했다. `SkipSector1`만으로는 복구 배치와 4113 거부가 바뀌지 않았다. 해당 기종의 공식 비상 매체와 진입 절차 또는 포맷터의 파티션 시작값을 설명할 새 근거가 들어오면 마운트 검증을 잇는다. 원시 근거는 `build/oem-neon-bt-qualification/`에 있다. [재개 지점](testing/GD13MY_OEM_RELEASE_CHECK.md)

단일 에뮬레이터의 1시간 가상폰과 최종 USB 무결성 검증을 마쳤다. 순정 설치기 UI의 재시작 준비, 물리 독립 복구 진입 및 실제 순정 콜드 부팅이 남아 있다. [통합 후보 검증](testing/GD13MY_NEON_BT_FINAL.md)

독립 복구는 기종용 공식 비상 매체와 진입 조건을 확보한 뒤 재생성 결과의 MBR·TFAT 배치 및 보호 구간 일치, 콜드 부팅을 확인한다. 실제 설치는 HOLD다. [복구 판정](testing/GD13MY_RECOVERY_RECHECK.md)

실기 오디오 계측은 순정 A2DP·HFP와 AA 화면의 동시 사용, 안내·음성인식 경로, BT 해제·USB 재연결 순서다. [확인 항목](testing/GD13MY_STOCK_BT_AUDIO.md)

순정 VID1 실험 후보의 실기 계측 범위는 성공 프레임, 타임아웃과 DMA·DPB 반환, WinCE의 캐시·화면 동작이다. 독립 복구가 검증될 때까지 실기 설치 HOLD를 유지한다. [실험 후보와 확인 범위](testing/GD13MY_VID1_EXPERIMENT.md)

DSP는 실제 공급자의 DMA 종료, 출력 CPU 가시성, DPB 참조 반환이 필요하다. 독립 복구는 최초 마운트의 MBR 분류와 루트 4113의 읽기·쓰기 경로를 추적한다. [재개 지점](testing/GD13MY_DSP_OWNERSHIP_TFAT.md)

순정 복구의 TFAT 커밋·마운트와 다음 부팅의 DiskA 이름부터 확인한다. 실기 설치 HOLD를 유지하며, DSP의 DMA 종료·CPU 캐시 가시성 및 실제 카메라 첫 화면은 별도 계측한다. [재개 지점](testing/GD13MY_ACCEL_RECOVERY_RESUME.md)

우선 과제는 해당 .061의 독립 복구 매체·진입 근거와 순정 119개 복원·재부팅의 입증이다. [차단점과 후속 계측](testing/GD13MY_FIRST_UNIT_GATE.md)

2026-12-06 이후에는 [최신 실기 판정 기준](testing/GD13MY_OEM_APP_AUDIO_BENCH.md#첫-실기-판정-기준)에 따라 .061 설치 완료, 쓰기 범위, 무응답 상태에서의 외부 복구, 승인된 일반 실폰 인증을 확인한다. 아래는 이전 작업 기록이다.

2026-12-06 순정 USB 설치 검증은 원래 UComH와 터치 보정이 포함된 OEM 시작 경로에서 재개한다. 이후 동일 버전, 실제 쓰기 범위와 중단 뒤 복구를 확인한다. DSP는 새 하드웨어 근거 확보 시 재개한다. [루트 인계](../AGENT_README.md#2026-12-06-musb-mode-1-rx와-순정-설치기-로드)

**우선 순위 변경(2026-11-29 사용자 지시):** 아래 기존 로드맵(순정 지도 자원, UYVY/DSP)보다 먼저 연결 안정화와 티맵 화면을 다룬다. 완료된 빌드·인증서 연구·오류 16 조사·과거 환경 복원은 반복하지 않는다. [작업 카드](testing/AARE_CONNECT_STABILITY_TASK.md), [검증 기록](testing/AARE_CONNECT_STABILITY_VERIFICATION_20261129.md).

1. **사용자 승인 대기**: 연결 안정화 이미지 `build/connect-stability-20261129/gd13my-connect-stability.img`로 실폰 재연결, 시동 OFF→ON, 앱 목록/터치, 후방카메라 시험을 진행할지 승인을 받는다. 승인 전에는 요청하지 않는다. 기존 성공 이미지와 상태 DB는 그대로 보존한다.
2. **티맵 증상 원인 확정**: 실폰/가상폰 같은 세션에서 discovery 지오메트리, `0x8009`/`0x800A` 트래픽, GD13MY 실제 safe area(픽셀), 터치 좌표 기준을 함께 캡처한다. 측정값이 나온 뒤에만 `--ui-config-content`/`--ui-config-stable` 인셋을 정하고 단일 변수 이미지로 재검증한다. 임의 좌표·DPI·인셋으로 해결을 보고하지 않는다. UiConfig 와이어 경로 자체는 이미 ARM/API와 가상폰에서 검증됐다.

기존 로드맵은 위 두 항목의 승인·측정 이후에 진행한다. 실제 차량 기록은 별도 안전 검증 전 금지한다.

**별도 실험 분기 대기(2026-11-29):** TLS 자격 증명 분리 Phase 1은 완료했고 Phase 2는 시작하지 않았다. `experiment/tls-credential-separation`에서 `tls_creds.h`에 자체 생성 더미 자격 증명을 채우고 로컬 시험 서버·mTLS 연결까지 검증하는 작업은 사용자 지시 후에만 진행한다. [Phase 1 상태와 인계](testing/TLS_CREDENTIAL_REFACTOR_STATUS.md).

1. 순정 WinCE에서 프로세스·스레드 CPU와 힙·핸들 계측을 확보한다. 같은 지도 상태에서 협력적 렌더링 일시 중지 후보를 찾은 뒤 A/B를 비교한다. 지도 종료 C는 독립 투사와 복구 계약이 확보되면 검토한다. [A 기준 및 의존성](testing/AARE_STOCK_RESOURCE_BASELINE.md)
2. HAL이 UYVY를 광고한다. 800×480 표면의 Create·Lock 결과와 Flip 완료, 후방카메라의 점유 반환을 실제 드라이버에서 확인한 뒤 선택형 출력에 연결한다. CE6 호출 계약과 실패 처리는 별도 명세를 따른다. [출력 근거 및 ARM 비교](testing/AARE_STOCK_RESOURCE_BASELINE.md#hal과-arm-성능-대조), [UYVY 구현 명세](android-auto/aare/UYVY_DIRECTDRAW_IMPLEMENTATION_SPEC.md)
3. 순정 H.264의 새 캡처 또는 모델이 확보되면 최종 DMB PTE, ARM 픽셀 가시성 및 타임아웃 뒤 DMA·DPB의 접근 종료를 확인한다. 이 조건이 충족되면 `ce_dsp_frame_lease`에 순정 이벤트를 연결하는 작업을 재개한다. [프레임 완료와 버퍼 반환](hardware/hardware-acceleration/GD13MY_H264_FRAME_CONTRACT.md)
4. 물리 USB에서는 새 폰의 AARE 및 등록 인증서 설정 후 첫 영상·터치·분리·재연결을 확인한다. 기존 AOA 상태로 시동할 때의 최초 타임아웃, 자동 실행 옵션 나머지 조합과 실기 카메라·비정상 종료 복구도 남아 있다. [기존 실폰 결과](testing/AARE_PHYSICAL_USB_RECOVERY.md)
5. 실차 설치 전에는 보드 식별, 쓰기 범위, 원본 백업, 독립 복구, 업데이트 실패를 별도 검증한다. [안전](safety/PHASE6_BRICK_RISK_ASSESSMENT.md)
6. AARE 1.6.0 설치는 완료됐다. 다음은 사용자가 스마트폰에서 앱을 열고 P12 가져오기와 수신기 지문 승인을 수행한 뒤 첫 영상·터치·분리·재연결을 확인하는 것이다. ADB 점유는 이미 해제했다. [설치 기록](android-auto/aare/AARE_APK_INSTALL_ATTEMPT.md)
7. 티맵 분할 화면은 가설만 정리됐다. AARE 1.6.0 기준 `0x8009`는 HU→phone request, `0x800A`는 phone→HU reply임을 확인했고 GD13MY에는 양쪽 경로가 없다. 원인 확정을 위해 discovery의 margin/density/UiConfig, `0x8009`/`0x800A` 트래픽, GD13MY 실제 safe area를 같은 세션에서 캡처한다. 임의 좌표·DPI·인셋 변경으로 해결을 보고하지 않는다. [방향 재확인](android-auto/aare/TMAP_DISPLAY_UPSTREAM_CROSSCHECK.md)

현재 P0는 진단 증거 수집까지 완료했다. AOA 2 후 bulk OUT AAP version request가 `[Errno 5]`로 실패하고 `AUTH_COMPLETE` 전에 멈춘 것은 v2/OAP 공통이다. 과거 수동 성공 이미지도 현재 폰/호스트에서 같은 지점에서 실패했다. 설치 APK filter, Android resolve 이벤트, accessory preference, CE→host USB 오류 경로, 과거 성공 이미지 인증 자료를 정리해 커밋한다. v2/OAP 과거 세션과 03:07 재실행 세션의 앱 소유권·FD 이벤트는 `UNKNOWN`이고, 02:34·02:35 완충 로그를 다른 세션에 확장하지 않는다. manufacturer 후보는 빌드만 하고 보류한다. 상위 수준 판단 전까지 새 firmware/APK 변형, 재연결 요청, 사용자 종료 창 재실행을 하지 않는다. Google AA 강제 종료·비활성화는 최종 흐름에 넣지 않는다. 그 전에는 P1·P2 실폰 캡처를 BLOCKED로 유지한다. [진단 근거](android-auto/aare/USB_OWNERSHIP_DIAGNOSIS_20261129.md#8-과거-성공-이미지를-현재-폰호스트에서-재실행), [자동 연결 작업 상태](android-auto/aare/AARE_AUTO_CONNECT_STATUS.md), [최신 추적](testing/AARE_PHYSICAL_USB_RECOVERY.md#2026-11-29-과거-수동-성공-이미지-재실행)

완료 판단은 재현 가능한 시험과 결과를 기준으로 한다. 미검증 항목은 통과 처리하지 않는다.

P0 실폰 연결 복구는 2026-11-29 11:38 세션에서 VERIFIED다. AAP Version Response, TLS 1.2 상호인증, `AUTH_COMPLETE`, 서비스 탐색, H.264 첫 프레임까지 확인했다. 복구 커밋과 AARE 전용 소스 정리 커밋을 분리해 푸시했다. 다음은 휴대전화 오류 화면 확인(필요 시 한 번), 입력 경로 결정적 로그 필요 여부 판단이다. CE 소스 정리 이후 이미지 재빌드와 실폰 재검증은 별도 승인 사항이다. 초기 cycle의 `native=121` 원인은 아직 UNKNOWN이며 B/C/D 변형을 실행하지 않는다. [바인딩 진단과 수정](testing/USB_WINUSB_INTERFACE_BINDING_FIX_20261129.md), [AARE 전용 정리](android-auto/aare/AARE_ONLY_RECEIVER_CLEANUP_20261129.md), [작업 카드](testing/AARE_REGRESSION_TASK.md).

AARE 전용 `2200e25` 재빌드와 신규 바이너리 기본 검증은 완료했고, 같은 이미지로 실폰 연결·첫 프레임까지 VERIFIED했다. Google AA `통신 오류 16`은 사용자 확인상 표시되지 않았다. 남은 실폰 항목은 사용자 범위 때문에 미확인: 앱 목록 터치, USB 분리→순정 복귀, 재연결, 시동 OFF→ON, 후방 기어 선점. 가상폰 자동 재연결은 PASS, 스트리밍/카메라는 하네스·셸 오류로 자동 판정 미확정이며 문서에 반영했다. [빌드·검증 기록](testing/AARE_ONLY_FIRMWARE_BUILD_VERIFICATION_20261129.md).
