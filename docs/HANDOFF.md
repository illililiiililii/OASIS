# 최신 인계 진입점

R17P 순정 메뉴 설치와 가상 USB 없는 콜드부팅 통과. 해당 설치 저널 그대로 열린 WinCE에서 승인된 삼성폰의 버전 응답을 확인한 뒤 단말 인증서 미등록으로 TLS 전에 종료됐다. 현재 사용자 창을 재시작하거나 인증 폴더에 접근하지 않는다. PC 결과는 Workspace/astra96/R17P-menu-phone-result.json에 보관했다.

OASIS 96 · 기존 VendorCo 매체는 R17 개선형 44개 재독 완료 상태로 보존했다. 후속 [R17P](research/gd13my-hardware-acceleration/oasis96/protected.md)는 PC 별도 후보로만 제작했다. 사용자 관리 인증 폴더 접근 금지. 기존 R17의 실폰 이력을 R17P로 전용하지 않는다.

OASIS 96 · R17 두 번째 정상 복원과 USB 없는 콜드부팅을 확인했다. 첫 시도는 순정 메뉴 인식 후 5초 내 설정 검사 미확정으로 거부됐다. 실패 기록은 restore-cold-rejected96에 유지하고 해당 쓰기는 사용하지 않았다. 같은 복원본 재검사에서 메뉴 후 34회 쓰기, 3385회에서 안정화. 진단 출력만 추가했고 시간 한계와 파일·화면 판정은 유지했다. APP 119개 원본 일치, 추가 7개 해제, 지도 914개 무변경, 설정 18개 중 GPS 기록만 차이. RBMedia 위치와 두 FAT 보존, 표식 후 23회 쓰기. 복원 관리자 교체 646~718번째 명령 구간은 독립 복구 미확인. R17 설치 매체는 쓰지 않았다. Gate 0 원본을 PC에 별도 백업하고 USB 자료를 재대조했다. 실차 단독 AA 등록과 음악 유지, 단말별 독립 복구 확인 전 설치 보류. 기존 PC 보관본을 사용한다. 재검산 명령은 python -m check_oasis95_repeat restore-cold 이다. 예약과 개발을 자동 재개하지 않는다.

OASIS 96 · 기존 R17 개선형과 대응 복원본 검산, Gate 0 별도 백업. 장시간 유지된 실폰 AA·TMAP에서 A2DP 재생 상태 약 5.15초 뒤 멈춤, 동시 출력 0. USB 기록 없음. 두 번째 설치 관리자 966+3클러스터 연결과 해시 일치, 관리자 교체 명령 9~91 구간 독립 복구 미확보. 표식 후 19회 기록 확인. 39개 회귀시험 통과. 두 번째 순정 복원은 R17 재설치 콜드부팅 이력에서 이어간다. 두 번째 복원 표식 소실 후 예상 쓰기 23회. 정상 종료 뒤 python -m check_oasis95_repeat restore-cold 로 전체 13개 저널, 119개 파일, RBMedia와 관리자 교체 구간을 검산한다. 인증 환경 보존, 실차 적용과 USB 작성은 보류한다.

OASIS 95 · R17 개선형 재설치 126개, 원본 RBMedia 단일 연속 구간 보존. 두 번째 표식 소실 후 19회 쓰기, 양쪽 FAT 967클러스터씩 회수. 두 번째 설치 후 콜드부팅과 정상 메뉴 재진입까지 통과했다. 메뉴 첫 표시 뒤 기록이 8회 더 있었다. 누적 3137 → 3141 → 3145 → 3145이며 첫 메뉴를 전원 분리 근거로 쓸 수 없다. 지도 914개와 설정 18개 재검산. 재복원은 미실시다. 첫 회차 PC 보관본 222개는 36252074의 receipt.json과 비교한다. 후속 자료는 oasis95/repeat-cold.json이다. 이번 회차 종료 뒤 새 승인 없이 시험을 재개하지 않는다. 기존 사용 창 보존. R17 삼성폰 음악 중 영상 지연과 음향 중단, USB 음악 중 예기치 않은 반환, 실물 등록과 관리자 독립 복구가 남았다. Gate 0 유지. 설치 매체 쓰기·차량 설치·물리 DSP는 보류한다.

OASIS 95 · 첫 정상 복원 6개 기록을 재생하고 순정 복원 후 두 번째 정상 메뉴 설치 준비를 통과했다. 준비 단계 기록 68f0b125b772306bad73d995d3cdcd5e6a639e1ef12b249ac23b03f44f2cd4c6. 지도 파티션 SHA-256과 914개, 설정 18개 중 GPS 기록만 차이, APP 119개와 표식 01 확인. 두 번째 적용과 콜드부팅 판정은 별도다. python -m check_oasis95_repeat install-prepared 로 재검산한다. 두 번째 저널과 첫 복원 해시를 검증하고 이미 완료된 단계에 한해 install-applied 또는 install-cold를 지정한다. 18개 회귀시험 통과. 이전 보관본과 첫 회차 검산 목록은 그대로 둔다.

OASIS 95 · 실폰 계기와 투영 화면 관찰 시간을 대조했다. BT 재생 표본 5.284초 구간 전체에 LCD 변화가 없었고 동시 출력은 3개다. USB의 42.106초 구간은 반대로 LCD 12회 변화, CE 출력 0개였다. 16개 구간은 독립적인 접속 횟수가 아니다. 정적 화면만으로 복호 정지를 단정할 수 없다. PC 분석 도구와 playback.json은 검산된 PC 보관본 밖에 둔다. 제품은 R17 그대로다. python -m unittest test_oasis95_playback 등 87개와 독립 ARM 선점·재연결 시험 19개 통과. ARM 모의 링크에서 4바이트와 2바이트 wchar_t 경고가 있었다. 호스트 단조시각으로 한 세션의 계기와 투영 LCD 시각을 oasis95_playback.playback_windows에 함께 전달하고 출력이 재생 표본 밖에 있으면 분리한다. 제품 음악과 실차 적용은 미통과다.

OASIS 95 · PC 보관본 OASIS95_FIELD_PC-HOLD의 R17 개선형과 전용 복원본 각 44개, R14 기본형 별도 보관. 검산 목록을 제외한 222개 파일을 다시 읽어 일치와 잘못된 목록 거부 확인. oasis95/receipt.json을 별도 대조한다. 마지막 삼성폰 실험도 약 4∼5초 재생 뒤 정지. 다음 곡 터치에 표지가 바뀌고 13.731초 뒤에 포커스 허용 기록이 관찰됐으나 291개 중 동시 출력 0개다. 최종 WinCE 창은 TMAP에 연결한 상태로 자동 입력을 끝냈다. USB 음악 측정에서 출력 1회는 폰이 이미 멈춘 시점이었다. 다음 곡 뒤에는 표시가 재생으로 바뀌어도 음악 DMA가 늘지 않았다. 지연과 수신기 반환의 개별 원인 미확정. 첫 복원 이후 두 번째 정상 설치는 첫 회차 키트와 별도 기록한다. USB 기록, 실차 적용과 물리 DSP는 보류한다.

OASIS 95 · 복원 R17 고정 후방 2.480438초, 검정 6장, 전경 8,005+15,218, 최초 8쌍 및 64쌍 관찰 통과. 순정 대비 한 틱 차이다. 실폰 동일 창에서 AA 종료·USB 반환·USB 복구·일반 1-2 확인·USB 음악 설정·재연결·인증·첫 영상까지 확인했다. 실폰의 짧은 재생 4건에서 포커스 허용 기록은 터치 후 12.557∼25.416초에 나타났다. 곡 변경은 2.668초로 더 빨랐지만 지속 출력은 없었고 TMAP 조작 뒤 의도하지 않은 화면 반환이 발생했다. 실기 적용과 USB 제작은 보류한다. R17 전용 PC 진단 통계를 OASIS95_FIELD_COUNTERS=virtual로 선택할 수 있다. 가상 DiskA3에만 빈 진단 표식을 쓰며 일반 실행은 바꾸지 않는다. 새 관측기는 종료 원인과 정리 이벤트를 별도로 분류한다. 제품 변경이나 원인 확정으로 확대하지 않는다.

OASIS 95 · R17 개선형 정상 메뉴 설치와 복원 1회 완료. 복원 뒤 콜드부팅과 119개 순정 APP 일치, 지도 914개 무변경, 설정 18개 유지와 GPS 기록 차이, RBMedia 원위치·연속성 확인. 설치·복원 양쪽 완료 표식 소실 후 21회 더 기록돼 표식이나 FAT 두 벌 일치만으로 전원을 끌 수 없다. 양쪽 메뉴 진입 뒤 추가 쓰기 0회다. 두 번째 설치는 첫 복원 기록 6종과 콜드부팅 증빙을 고정해 시작했다. 첫 복원 후방 시험과 두 번째 설치는 별도 확인한다. 실폰 포커스 지연, 독립 복구, 실기 전원 종료 근거 미확보. PC 전용이며 E 드라이브 보호 유지.

OASIS 95 · R17 설치 후 같은 승인 삼성폰으로 두 번 부팅해 연결했다. 인증부터 첫 영상까지 합계는 USB 접속 기준 36.748초와 35.042초. 첫 창에서 짧은 재생 4회와 Windows 동시 출력 표본 15회, A2DP를 먼저 연 두 번째 창은 3회 재생 중 동시 출력 0회다. 재생 약 5초 뒤 정지, 화면 지연은 해결되지 않았다. 수신기 종료 후 반환 버튼 활성화와 새 attach가 기존 반환을 차단하는 것도 확인했다. 수신기 통계는 원문 저장 없이 가상 DiskA3 임시 옵션으로만 조사한다. 실폰 인증은 PC에서 사용자가 제공한 환경이다. 독립 설치는 미증명이며 업데이트 USB는 쓰지 않는다. 복원·반복 작업과 제품 수신기 시각 비교를 계속한다.

OASIS 95 · 첫 R17 실폰 창에서 승인 삼성폰 AA 인증과 TMAP 이동, 앱 목록, 오프라인 음악과 A2DP 출력, FM·DMB·후방 복귀, GOODBYE 응답과 메뉴 복귀 확인. 음악이 약 5초 뒤 정지하고 영상 갱신도 느리다. 가상 CE 지도 준비 후 고정 후방 시험은 2.320343초에 23,223픽셀, 첫 8쌍 통과, 64쌍 중 부분 표시 없음. 초기 검정 3장. 정상 종료 응답 뒤에도 PC USB 반환이 잠겼다. R17 PC 창은 같은 기기와 응답으로 정상 종료 및 리스너 정리가 모두 확인돼야 수동 반환한다. 83개 시험 통과. 첫 창 정상 종료 뒤 승인폰 일반 모드 복귀 확인. 두 번째 창에서 실폰 재연결, 음악 중단과 반환 검증, 정상 복원은 별도 실행 중.

OASIS 95 · R17 개선형 가상 CE 첫 정상 메뉴 설치와 콜드부팅 성공. APP 126개, 지도 914개 쓰기 없음, 설정 18개 중 GPS 로그만 차이, 원본 RBMedia 데이터 및 FAT 변경 없음. 설치 표식 이후 쓰기 21개, 양쪽 FAT가 같아도 미완료인 구간 11개를 확인했다. 해당 설치 이력으로 실폰 및 후방 검증과 별도 정상 메뉴 복원 진행. 실기 독립 복구·등록·후방 안전 미확인 상태에서 업데이트 USB 쓰기 금지.

OASIS 95 · R17 전용 읽기 검사에서 개선형 2,632,155,769바이트와 대응 복원본 2,629,130,242바이트를 대조했다. GD13MY는 APP 설치만, GD와 GD14MY는 포맷 및 BSP 활성이다. 혼합 매체, 모델 불명, 독립 복구 미확인 시 중단한다. 현장 절차는 oasis95/FIELD.md에 있다. R17 정상 설치가 끝나면 해당 증거로만 실폰·복원·후방 검증을 진행한다. E는 Gate 0 원본 상태다. PC 검사와 이동식 매체 실측을 구분한다.

OASIS 95 R17 · 정상 설치 후 콜드부팅 기록 3단계와 APP 126개가 모두 맞아야 실폰 창을 연다. 등록 자료는 설치 매체에 없다. 현장 보관본의 개선형·복원 44개씩, 수신기 의존성 178개와 오프라인 21모듈을 확인했다. 가상 로그와 FAT 메모리 모형에서만 119→126→119 두 회 및 원본 리소스 위치를 대조했다. 실제 CE·실차 결과와 구분한다. 첫 정상 메뉴 설치 진행 중. 설치 후 실폰·후방 별도 창과 순정 복원을 확인한다. D 16GiB, RAM 3.5GB 하한 유지. 실차·실물 USB 쓰기·물리 DSP 보류.

**OASIS 95 · A011-R17** — [R16.2 프로필 67 통합](research/gd13my-hardware-acceleration/oasis95/stage.json). 01·03 각각 44개, 재빌드한 내비게이션 a21a3ff6…와 보관 APP가 일치한다. 기존 수신기와 순정 RBMedia를 보존했다. Gate 0 기존 매체는 Check-Gate85의 읽기 전용 장치·내용 대조에 통과했다. 물리 쓰기 없음. **진행 중** — `check_oasis93_cycle install-prepared install-cold r17` 정상 설치와 콜드부팅을 확인한 후에만 R17 실폰 시험을 진행한다. R14 창의 이전 연결은 종료됐다. 후방 부분 합성·독립 복구·정상 복원은 별도 확인할 사항이다.

**OASIS 94 마감 · [R16.1 시험 결과](research/gd13my-hardware-acceleration/oasis94/README.md)** — 개선형 01의 순정 메뉴 가상 설치·콜드부팅 및 전체 재독 검증을 통과했다. 설치본 후방도 약 96ms 부분 표시가 남았다. [후속 R16.2 APP](research/gd13my-hardware-acceleration/oasis94/egg67.json)는 실험 탭에서 이스터에그 노출을 제거했다. 나머지 17개 동일, 완전한 설치 매체로 재검증하지 않았다. **정상 메뉴 복원 대기** — 다음 확인은 install-cold 영수증 331f0d77…에서 시작하는 R16 복원이다. 후방 첫 8쌍과 실폰 종료·재연결 및 독립 복구가 확보되기 전 실제 설치·USB·물리 DSP 금지. 사용자 창은 그대로 둔다. 새 지시 없이 개발을 재개하지 않는다.

**OASIS 94 · 정상 가상 설치 통과** — R16.1 [설치 기록](research/gd13my-hardware-acceleration/oasis94/installed.json) 및 [독립 재검산](research/gd13my-hardware-acceleration/oasis94/install-retained.json). 정상 메뉴로 119→126, 표식 해제 후 21건 포함 APP 명령 5,046개, RBMedia 데이터·체인 변경 0, 지도 914개 유지. 설정 18개 중 GPS 로그만 변경. 콜드부팅 첫 메뉴 후 쓰기 4건까지 확인. 01 파일 목록 8de9b2ac…, 영수증 331f0d77…. **R16.1 다음 단계** — 완료 경계는 install-cold다. 원본 설치본과 일치하는 새 가상 설치의 후방 기록 이름은 `MatchedA011R16Enhanced26`이다. `Ram94Persist26`과 분리한다. 정상 메뉴 복원은 아직 실행하지 않았다. 준비 단계의 시간 제한 종료 기록에서 재개하지 않는다.

**OASIS 94 · R16.1 현장 보관본** — [전체 재독](research/gd13my-hardware-acceleration/oasis94/receipt.json) 220개·7,915,336,410 논리 바이트, 색인 73237070…·오류 지문 거부. [삼성폰](research/gd13my-hardware-acceleration/oasis94/phone.json)은 기존 R14 WinCE 환경에서 동일한 수신기로 인증·첫 화면·TMAP 이동·FM 및 가상 후방 왕복. 이후 release와 순정 메뉴를 확인했다. goodbye와 실패 세부 코드는 관측되지 않아 정상 종료·원인·재연결은 미확인이다. **범위** — 현장 키트와 실폰 개인 화면은 PC에만 보관한다. R16.1 단독 인증이나 음악 소리, 물리 DSP, 부팅 불능 복구는 확인되지 않았다. 원본·인증 환경·사용자 창을 보존한다.

**OASIS 94 · 14시 07분** — [세 번의 제한 종료](research/gd13my-hardware-acceleration/oasis94/scans.json)에서 확인한 APP·지도 쓰기는 각 0섹터다. 순정 119개, 사용자 설정 18개 중 GPS 로그만 변경됐다. R15 두 번째 준비 시험도 3,600초에 한도 도달, 마지막 표본은 182,471,203틱이다. 적용 및 부팅 단계에 진입하지 않았다. [선별 회귀](research/gd13my-hardware-acceleration/oasis94/regression.json) 145건 통과, 시험 링크의 wchar_t 크기 경고는 남았다. **재개 경계** — `check_oasis94_scans`는 준비 도중 종료된 가상 기록의 무결성 검사 전용이다. 해당 기록에서 업데이트를 재개할 수 없다. R16.1 정상 메뉴 시험은 준비 영수증이 생성된 경우에만 이어간다.

**OASIS 94 · 현장용 점검표** — 구판의 6개 부재 문구를 R16의 7개로 고쳤다. [독립 실행](research/gd13my-hardware-acceleration/oasis94/offline.json)은 PC 보관본 07을 개발 모듈 없이 실행했다. 모의 로그의 APP 119→126→126→119 확인, R15 혼입·사본 차이·관리자 누락·7개 중 하나만 남은 복원 모두 정상 판정 거절. **검산** — `check_oasis94_offline`은 승인 도구가 아니다. 종료 코드 2가 정상적인 설치 보류 결과다. 실제 복원 완료는 관리자·쓰기 종료·부팅과 데이터·후방 별도 확인이 필요하다.

**OASIS 94 · R16.1** — [후방](research/gd13my-hardware-acceleration/oasis94/camera.json) RAM 대조 2.200317초 경고, 2.296326초 전경. 네 번째 DMA와 응답은 복사 중이라 경고 8,005·가이드 0, 다섯 번째부터 23,223. 첫 8쌍 미통과다. [반복 모형](research/gd13my-hardware-acceleration/oasis94/roundtrip.json)은 R15 정상 복원 위 두 차례 순정 119개와 원래 RBMedia 체인 일치, 설치 시 APP 319,749클러스터. 두 번째 내비는 3구간이다. **분류 주의** — 두 시험 모두 가상 메모리 대조다. 정상 메뉴의 콜드 부팅 기록, 전원 장애 복구 및 최종 설치 승인으로 인용하지 않는다. 장치 제출 없음. PC ARM 복귀 시험은 정상·정리 실패·슬롯 변화·반환 실패·핸들 오류·SW 이력 실패 6종을 분리했다.

**R16.1 · PC 후보** — 새 01 목록 `8de9b2ac…`, APP 126개 목록 `20d40de3…`·03 복구 `4b034331…`. `check_oasis93_bundle --r16`으로 현장 01·02·03 각 44개, 복구 119개, 178개 의존성과 오프라인 도구 21개를 대조했다. R16 초기형 등록 전용 파일 집합은 이제 현장 분석기가 거부한다. 설치 전후·화면·후방 관련 60건 통과. **R16.1** — 보관용 식별자는 A011-R16, PC 분석 인수는 --r16이다. 구판 3,000초 제한 기록은 보존했고 수정본 정상 메뉴 시험은 진행 중이다. 물리 작업은 금지한다.

**R16.1 · 저장 수정** — 초기형은 콜드 부팅 때 등록값을 잃었다. 프로필 66은 DiskA3 전용 표식을 새로 만들고 검증한 뒤 이름을 바꾼다. 전원 재시작에서 DSP 선호와 250ms 갱신 복원, 자동·1초 원복 및 5개 탭 왕복을 확인했다. `check_oasis94_screens` 첫 17장·재시작 15장과 초기형 재부팅 실패 대조. `ce_projection94.c`는 격리 PC용만 허용하며 실폰용 수신기 핀은 그대로다. **R16.1** — 47ce7fdb… 내비게이션으로 01을 재구성하고 설치 기록과 RAM 대조를 구분한다. `Ram94Persist26`은 R15 메뉴 설치 위 RAM 전용이며 정상 메뉴 실적으로 계산하지 않는다.

**OASIS 94 · 13:10 KST** — R16 초기형 보관 폴더에서 01·02·03 각 44개와 119→126→119, 178개 의존성, 진단 3개·측정 7개·분석기 21개를 대조했다. R15 2차 설치 스캔이 3,000초 제한에 걸려 이전 기록을 보존했다. 준비 단계만 PC의 허용 상한 3,600초로 조정했다. 게스트 시계·음향·후방·설치 기준은 그대로다. **다음 확인** — `check_oasis94_retention R15 install`은 2회차 콜드 기록 생성 이후에만 실행한다. R16 초기형은 CE 재부팅에서 실험 선호가 유지되지 않았다. 재부팅을 확인하기 전까지 배포 금지.

**R16 integration · 2027-01-02 12:45 KST.** The PC candidate from 710bf179 keeps the R15 AV path, stock RBMedia, seven ownership checks, ARM receiver and rollback payload. APP archive `ceb9e941…` with navigation `eb84c33d…`. Both 44-file trees passed independent staging checks. Actual menu runs are in progress. R16 analysis uses `oasis92_visit.py <local copy> --r16 --brief`, retains STOP on either copy and rejects mixed R15 navigation. The estimated free delta differs by two clusters from R15. **R16 recovery.** Check both active PC journals before resuming. R15 cycle2 continues through the prior six journals. R16 cycle1 uses `check_oasis93_cycle install-prepared restore-cold r16` only on an empty destination. Verify full return and actual LCD boundaries before any promotion. No hardware actions.

**OASIS 94 · R16 개선형 PC 시험** — 프로필 65로 6,206,976 B 내비를 빌드했다. `python -m check_oasis94_panel panel 1 first`에서 같은 실행 파일을 별도 COW에 적용해 WinCE 17화면을 관찰했다. 자동·SW·DSP 선호, 1초↔0.25초 경로 갱신, 음향 경로와 시동음 상세 진입 및 재진입을 확인했다. DSP는 미지원이며 현재 고정 SW 수신기의 복호는 바뀌지 않는다. 기존 수신기로 실폰 TMAP, FM과 가상 후방 전환 및 AA 재표시를 확인했다. 실폰 위치 화면은 로컬 보관한다. **OASIS 94** — 별도 COW 재부팅과 설치본 대조 필요. 변경된 GDDNAVI.EXE와 R15·R16 정상 메뉴 복원 결과를 분리한다. PC만 허용하며 설치와 물리 DSP는 보류한다.

**OASIS 94 / 2027-01-02, KST 12:18.** Replayed all six first R15 receipts before the second normal .061 menu run. `python -m check_oasis93_cycle install-prepared restore-cold cycle2` is active on the pinned return, never seed a second run from fresh stock. Samsung 1-2, installed R14 UI + unchanged receiver via the existing local RAM launcher, version/TLS/auth/frame, AA dashboard, apps, TMAP and map movement observed. Keep personal screenshots local. This does not establish standalone provisioning. **OASIS 94.** Check existing cycle2 journals before any restart. Preserve R15 media placement. Next check the R16 panel, SW-only fallback, actual installed screen transitions and restore. No physical write or DSP submission.

- [OASIS 93 최종 PC 확인](research/gd13my-hardware-acceleration/oasis93/README.md) · 2027-01-02 KST. D:\GD13MY-Dev-Interim\OASIS93_FIELD_PC-HOLD 보관. 외부 SHA256.json 해시 a194cb5565240cf816c3e241e1845fdede8f6dc35e75da437d65cd3a75c7e4e2. 272파일 7,919,868,039 논리 바이트, 독립 실행 검산과 잘못된 색인 거부 확인. 01 R15, 02 변경 없는 R14 기본형 PC 전용, 03 R15 전용. 설치·실물 매체 HOLD. 2243~2245와 63개 화면은 가상 CE. 실폰·실기 성공 미주장. 37개 모듈 232건 및 배치 3건 통과. 별도 repeat-model은 다음 설치 꼬리 19회 조건부 예측으로 2회차 증거 아님.

- OASIS 93 · check_oasis93_bundle이 실제 OASIS93_FIELD_PC-HOLD에서 01·02·03 44개씩 재열람. 04의 순정 119개와 복원 결과 및 11개 교체·추가 7개 정리 일치. 01 R15·02 미변경 R14 공통 수신기 254976바이트, .061 의존성 각 178개. 05·06 표적과 07 분석기 21개 대조 완료. 최종 색인은 별개다.

- OASIS 93 · check_oasis93_completion 1회차 마커 뒤 21개 명령의 모든 경계 대조. FAT 일치·미완료 각 11개, .up 삭제·잔여 할당 각 9개. 이전 관리자와 .up의 동일 체인, 13~89·648~727 교체 공백. R15 현장 도구는 두 사본 중 하나의 표식 STOP도 보존하고 .up 본문만 분류한다. 격리 2244 check_a011_controls --r15에서 1742 전체 화면 기준 실패 유지. check_oasis93_controls로 23회 조작·원복 차이 0, 42장, 7개 시계 영역 추가 차이 확인. 2226과 27/30 일치, 나머지 3개 시계. 저장소 없는 현장 도구 재검사 및 관련 회귀 80건 통과.

- OASIS 93 · R15 2245 가상 CE. check_a011_tuner --r15 실행 뒤 check_a011_r14_capture.verify(R15)로 재검산. FM·DMB·FM과 홈 AA로 복귀를 같은 세션에서 확인. 영상 42개 일치, 안내 12, PCM 561452바이트 검산과 대기 0. RF·실폰 제외. 현장 로그 분석기는 중단 후 잔여 영상이 잘못 이어지던 6조건을 재현·수정. 대기·첫 영상·종료 응답 분리. 키트 독립 실행에서 합성 G1~4 119→126→126→119, 중단과 재접속 구분, 중복·불일치 차단.

- OASIS 93 · R15 지도 준비 후 후방 64쌍. 세 번째 W1C에서 검정 1픽셀의 복사 여부를 구분할 수 없어 기존 판독은 ambiguous boundary로 중단. 기준 그대로 8/64 모두 FAIL unverified LCD. 별도 128개 RGB·원본 해시 대조에서 3번째 두 관측은 부분 표시, 4번째부터 전경 완성. 71052→74460틱(2.168335→2.272339초). 약 104ms 부분 합성은 개선형 잔여 P0. check_oasis93_partial은 합격 판정을 내리지 않는다.

- OASIS 93 · R15 정상 복원 후 지도 준비 동일 조건 MatchedA011R15EnhancedUndo26. 영상·경고·가이드 83376틱(2.544434초), 순정 대비 +2098틱, 검정 DMA 7, 부분 0, 첫 8쌍 FAIL, 지도 복귀. R14 2회차 6.392731초 대비 차이와 반복 내구성은 별개다. 격리 AA 2243은 125개 유지·임시 실험 수신기로 첫 8 및 64쌍 후방 통과, 42/42 영상, 77개 비영 PCM 제출, 같은 세션 복귀와 종료. 가상 표시 구간 2.6304fps, 최대 917.542ms, 복귀 후 244.476ms. 실폰·동시 음악·실차 출력 제외. oasis93/aa.json.

- OASIS 93 · R15 첫 설치부터 정상 복원·콜드까지 가상 .061 6단계 통과. APP 119→126→119, 지도 914개 영역 0쓰기, 설정 18개 중 GPS 실행 로그만 변동. 두 적용 명령 합계 10,108건 원본 RB·양 FAT 변경 0, 14812에서 152767 연속. 646번째 명령에서 추가 7개 39222클러스터 반환. 복원 마커 후 21건·첫 메뉴 뒤 18건. 복원 648~727 관리자 양 기준 불일치. 독립 복구 근거 아님. oasis93/restore-retained.json, restore-window.json.

- OASIS 93 · --r15 현장 분석기에 실제 설치 전후 APP 할당량 차 2,673클러스터(1,368,576B) 및 7번째 선삭제 실패 시 용량 위험 표시. 512B 단위와 262,144,000B 이외 추정 금지. 일치 또는 양수도 삭제 확인이나 재시도 허가로 사용 불가. 142건 및 독립 키트 합성 로그 검증.

- OASIS 93 · 13/16번 ARM 정책에서 통화 종료 직후 HFP 원위치 확인 전 미디어 응답이 후석 취침 해제를 먼저 승인했다(수정 전 반환 19). 확인 대기와 동일 시각 재사용을 차단하고 수동 편집·예상 외 위치를 무효화했다. 52B 유지. 모의 사용자 레지스트리 재시작에서 취침은 휘발, 통화 선호만 유지·해제·복원. 4조합 및 개별 4+4조합 통과, wchar_t 링커 경고 기존과 동일. 실물 전송·제품 활성화 없음.

- OASIS 93 · R15 첫 순정 메뉴 설치·콜드 통과. APP 126, 설정 18, 지도 914, 마커 후 21건, 메뉴 후 0건. 설치 5,046명령 원본 RB 0쓰기·FAT 0변경. 명령 13~89에서 관리자 기준 불일치, 137~5023에서 새 AV만 먼저 일치. RAM 재배열은 18개 파일 동일, 의존 순서 7쌍 역전 해소, 예상 여유 4,277클러스터. 실제 적용본은 변경하지 않았다. 복원 선삭제와 독립 복구가 여전히 문제. oasis93/install-retained.json, install-window.json, order.json.

- OASIS 93 · 01 개선형의 APP 분해 결과와 바이트가 같은 ARM AAC DLL에서 합성 ADTS 두 방향 × 9개 중단 위치를 검증했다. 신규·이전 세션 856프레임 PCM 일치, stop 두 번 후 사용량 0, detach 후 예약·커밋 해제. 피크 786,432B. 수신기·스피커·실기 판단과 분리. oasis93/aac.json.

- OASIS 93 · check_oasis93_window install/restore로 .061 적용 명령 경계마다 순정과 R15 관리자·AV·별도 리소스 본문 및 할당/주 디렉터리 항목의 일치 여부를 판독한다. 순정 자료에서 관리자 986개, AV 1,246개 관련 섹터의 변조·회복을 메모리에서 감지. 부모 경로·부팅 가능성 증명이 아니다. 141건 통과.

- OASIS 93 · 현장 측정에서 전체 합성이 같아도 경고문·가이드선·해제·터치·검정·부분 프레임의 악화를 개별 검출한다. OASIS93_FIELD_PC-HOLD에 R15 두 매체 트리와 R14 기본형 원본, 기존 예비·진단·시험 도구를 분리했다. 복사본만으로 합성 A/B 로그 4단계와 AAC 수집·대조 성공. 119/126/126/119는 모의 입력으로 실제 설치 결과와 구분.

- OASIS 93 · R15 첫 순정 메뉴 시험 진행. check_oasis93_retention에서 적용 전 상태부터 모든 MMC 명령을 순서대로 다시 읽고 원본 RBMedia 영역 쓰기 및 양쪽 FAT 항목의 일시적 변경도 거부한다. 두 FAT와 명령 경계 포함 139건 통과. 실측은 두 cold 수령 후 별도 기록.

- R15 ATTACH는 R14 수신기와 동일. `check_a011_aa_rear --run-r15`, `check_a011_tuner --r15` 및 `check_a011_controls --r15` 별도 2243·2245·2244 출력을 검사한다. 실제 실행 전 해당 설치 콜드 영수증 필수. 순정 gFile ARM으로 추가 압축 685개 검산. R15 회귀 136건 통과.

- R15 후보와 R14 공통 기본형의 ARM 참조 각 178건 대조. `tests/check_oasis93_contract.py`와 [결과](research/gd13my-hardware-acceleration/oasis93/contract.json). 가상 준비 단계 진행 중. 설치 관리자가 누락된 Gate 자료는 본문 미확인으로 정지, 자동 재시도 금지.

- OASIS 93 R15 후방 검증 경로와 현장 분석기 추가. 85109 시험 종료 또는 현재 단계 확인 후 진행. `check96_rear MatchedA011R15EnhancedUndo26` 및 `MatchedA011R15Enhanced26`, `check_a011_aa_rear --run-r15`는 해당 정상 메뉴 콜드 영수증 필수. 후방 실측이나 실폰 성공으로 간주하지 않는다.

- OASIS 93 · 2027-01-02 01:11~04:11 KST. A011-R15 개선형/복원11 PC-HOLD 각각 44파일 대조. `tests/check_oasis93_cycle.py`가 astra88/A011-R15-enhanced-cycle1에서 정상 메뉴 시험 중. 중복 기동 금지. R14 보관본·인증 환경 보존, USB·실차·물리 DSP HOLD.

- OASIS 92 · [PC 현장 보관 종합보고](research/gd13my-hardware-acceleration/oasis92/REPORT.md). 75건과 독립 재독, 별도 수집기·후방 비교·검산 완료. PC-HOLD, 실기 미승인. 다음 현장 자료는 보관 폴더 밖에 분리한다.

- OASIS 92 · [현장 준비](research/gd13my-hardware-acceleration/oasis92/FIELD.md). tools/oasis92_visit.py와 tests/test_oasis92_visit.py. 현장 로그만으로 설치 허가·물리 DSP·복구 가능성을 판정하지 않는다.

- R14 실폰 두 번 재확인. 인증 전 오류 중복으로 실패하던 PC 뷰어의 수동 USB 반환을 수정하고 실폰에서 검증했다. 일반 USB 복귀 완료. AUDIO.md 및 a011-r14-handback.json 참조.

- R14 AA 등록 준비. AA_RECEIVER_REGISTRATION.md 참조. 새 공개 인증서 검증과 개선형 APP 조립 경로 구현. 격리 ARM 4세션 영상 48/48 ACK. 실제 발급·등록 및 삼성폰 인증은 미완료.

- R14 개선형 실제 삼성폰 1-2 확인. AOA 2 및 AA 버전 응답 성공 후 설치본 인증서 미등록으로 중단, 돌아가기로 순정 지도 복귀. AUDIO.md 및 a011-r14-handset.json 참조.

- R14 두 번째 복원 RAM 대조 완료. FAT 추가 읽기 252→0, 첫 영상 6.393→2.560초. 정상 메뉴 복원본에는 미반영. CAMERA.md와 a011-r14-tail-ram.json 참조.

- R14 동일 소스 개선형 재빌드와 별도 재독 완료. astra88/A011-R14-enhanced-recheck-PC-HOLD. 시험 신원 유지, 설치본 AA 미등록.

- R14 재개. PC52 bt-navi95와 R13·R14 양형 수신기 5개를 재대조했다. 과거 실폰 성공은 별도 등록 조건이며 설치본 단독은 AuthRequired.

- R14 긴급 점검 PC-HOLD. 개선형 두 주기 순정 APP 119개 복원 성공, 26M 복원 후방 3.873·6.393초 실패. oasis91/a011-r14-hold.json 참조.

- R14 실폰 사전 확인. 일반 USB AOA 2 응답과 설치본만으로 AA 인증이 불가능한 조건을 구분했다.

- R14 개선형 정상 메뉴 설치·복원 두 주기 12단계 완료. 두 번째 순정 복원 콜드 b47c4ba5, APP 119개 일치.

- R14 2회차 정상 설치본 26M 후방 확인. 75508틱, 4번 DMA에 첫 영상과 전경 동시.

- R14 정상 재설치 콜드와 독립 재검산 통과. 두 번째 복원 준비 PID 38996. 재설치 9구간 26M PID 30444.

- R14 PC 전용 설치·대응 복원 4개 트리 176건 재독 및 SHA256SUMS.txt 생성. R13 보관본 그대로.

- R14 첫 복원 26M 3.872528초, 검정 18회로 첫 8쌍 미충족. 순정 대비 +45617틱. 지도 914개와 설정 영역 독립 검산.

- R14 순정 RBMedia 원위치 유지 시 별도 리소스 설치·복원 검산 완료. 기존 6개 반환 범위를 벗어나 기각.

- R14 개선형 첫 정상 메뉴 6단계 재검산 통과. 복원 콜드 4928fb1e. 최초 거부 자료 유지. 재설치 준비 PID 38552 및 복원 후 후방 26M PID 26560 진행.

- R14 2238 단독 가상폰에서 FM·DMB·FM 전환 후 같은 AA 복귀 및 정상 종료, 영상 42장·ACK 일치. 2235~2237 실패 원본 유지.

- R14 설치본 20M 지도 준비 후 첫 영상에 경고·가이드 모두 일치. 73148틱, 검정 3, 부분 0. 정상 메뉴 복원 준비 중.

- R14 재복원 후방 시험용 13개 저널 교차 확인 추가. 1차 복원 준비, 20M 선행 시점과 2237은 별도 실행 중.

- R14 후방 복원 배치 추정에서 두 차례 끝 구간 조건을 만족한 44개 모두 다른 파일의 단편화 증가로 보류. 20M 설치본 PID 35604, 정상 메뉴 복원 준비 PID 30096.

- 26M 정상 설치본 R14 개선형 2.376282초, 검정 3, 부분 0, 첫 8쌍 통과. 정상 메뉴 restore-prepared PID 30096 진행. 2235 오디오 기록 거부 보존.

- R14 설치 콜드 기반 AA 후방 2233 종료. 23556틱에 첫 영상부터 23223픽셀, 8·64쌍 및 동일 세션 AA 복귀 통과. 26M 지도 시험과 FM·DMB 2235 별도 진행.

- R14 개선형 cycle1 설치 3단계와 독립 기록 재검산 통과. AA 후방 2233 PID 28228, MatchedA011R14Enhanced26 PID 31832 별도 시험 중.

- R14 양형 공개 USB 바이너리 검산 및 동등 소스 임시 인증 ARM 4세션 통과. 정상 메뉴 설치 준비 중이며 중복 시작 금지.

- R14 기본형·개선형 PC-HOLD 조립 후 44파일씩 재독 통과. 10:44:25 KST 정상 메뉴 enhanced install-prepared PID 3104. astra92/a011-r14-enhanced-install-prepared 로그 및 astra88/A011-R14-enhanced-cycle1 원본 유지.

- R14 2232에서 AA 후진 첫 DMA부터 전체 23223픽셀, 8·64쌍 모두 일치. 가상폰 동일 세션 복귀. 통합 PC-HOLD 두 형식 조립 진행.

- R14 긴급 수정 재개, 예약은 일시정지 유지. 2232에서 후방 전환 메시지의 중복 합성 경로를 별도 가상 CE로 시험 중.

- 사용자 요청으로 기존 30분 예약 PAUSED 재조회. 2231 종료. R13 보관본 유지. R14 전경 준비만으로는 첫 영상의 부분 노출이 남았다.

- R14 개선형 전경 준비 후보는 선택 빌드만 허용. ARM 132건의 상태 2는 모의 입력이다. 2231 가상 AA 비교 진행 중.

- 2230 단독 종료. AA 첫 DMA가 전환 호출 전이며 flags 2인 비어 있는 전경. 순정 처리 2→3 이후 두 번째 DMA 정상. 8·64쌍 거부를 유지한다.

- R14 가상 적용은 완료 통지 뒤 마지막 명령·관리자 반환·양쪽 FAT 반환을 함께 검사한다. 콜드는 양형 첫 메뉴 후 설정 일관성과 최종 저널·완료 명령 수를 대조한다. R13 최초 거부본 보존.

- 새 요청으로 R14 재개. 30분 기존 예약 ACTIVE·지시문 검증. 734cead6의 R13 보관본 고정. R14 양형 USB 단일 소유권 수신기 통합을 메모리에서 검산했다. 첫 화면 레이어 관측 2230 별도 가상 CE 실행 중.

- 2027-01-01 09:07 KST. A011-R13 PC 시험 후보 보관 종료. astra92/OASIS-A011-PC-HOLD 및 OASIS-A011-R13-PC-HOLD.wim 198개 재독 일치. 관리자 독립 복구 미확보와 후방 P0 등으로 설치 승인 보류. 기존 30분 예약 PAUSED 재조회. 사용자 새 지시까지 중지.

- R13 AOA 복합 콜백 중복 쓰기를 격리 ARM에서 확인했다. 단일 소유권을 이전 결과 대기 앞으로 옮긴 시험본 0/12, 가상 상대 4회 48 ACK 유지. 설치본과 구분한다.

- R13 PC HOLD 01·02 독립 복사 및 08 목록 작성 완료. 03 포함 각 USB 하위 44개, 전체 198개 재독 일치. 실제 USB·설치본은 변경하지 않았다. 압축 보관본 미완료.

- R13 2229 가상 CE 종료. START 시간 초과 통지와 이전 결과 소비 대기 후보를 RAM에서 함께 적용해 정상 연결·음악·안내·동일 세션 복귀·종료 확인. 설치본 불변.

- R13 정상 메뉴 2회차까지 파일 체인 60개를 재현했다. 우선 리소스 위치 보존 무손실 축소 4종은 모두 첫 복원 배치 조건에서 탈락했다. PC 전용 계산이며 R13은 변경하지 않았다.

- 20M 첫 복원본까지 종료. 09_최종시험결과/R13-HOLD 41개 저장 후 분리 재독. check_a011_hold_inventory --with-evidence로 105개 모두 확인. 설치·USB·물리 DSP HOLD, 진행 중인 대형 CE 없음.

- R13 보관용 자료 중 33개 원본과 SHA-256 검산, 09 기록 전. 20M 복원본 PID 38028 단독 진행. 2228 첫 쌍 실패 유지.

- 20M 순정과 개선형 검산 종료. 개선형 4번째 DMA는 전경 복사 중에 도착했다. 가상 AA 2228도 첫 쌍 전경 누락으로 거부. 별도 20M 첫 복원본 PID 38028을 08:23:23 KST에 시작했다.

- R13 순정 미디어 유지 검토. check_a011_atlas_publish에서 최종 CRC 이후 선점 시 표시 거부와 일회 인수 확인. CE 경로는 미연결. EarlierR13Enhanced20 128개 관측 기록 종료, 검산 중.

- 08:02:01 KST EarlierR13Stock20 단독 PID 38212 진행. 20M 고정 접점과 원래 26M 판정 분리. 2227 첫 화면 전경 누락 및 두 복원본 지연은 그대로 HOLD.

- R13 보존형 구조의 메모리 검산. 순정 RBMedia 제외 선별 쌍은 17/11개, R13 그림 675개와 AV101 기존 출력이 모두 일치. CE 소비 경로 미연결 및 여유 제한으로 시험본도 교체하지 않았다. 별도 20M 순정 관측 08:02:01 PID 38212 진행 중.

- 2227은 종료 단언에서 실패한 원본 그대로 보존. check_a011_aa_rear_rejection에서 별도 검산. 첫 쌍 전경 전부 누락, 후속 63쌍 일치. AA 복귀 성공과 후방 실패를 분리한다.

- 2회차 정상 복원 후 26M 가상 후방 재검산. 44회 검정 후 6.416809초에 영상·경고·가이드 도달. 12→6구간이어도 FAT 89→252회. 뒤쪽 체인 재접근 모형 및 설치·복원 순서 변경 한계는 CAMERA.md. 실기 HOLD.

- 07:32:15 R13 개선형 2차 복원 후 콜드 Verified 830b0d76… / c50c443b…. 정상 메뉴 6단계·지도·설정·화면 검산. 07:34:06 MatchedA011R13EnhancedUndoRepeat26 단독 기동 PID 21908, 로그 astra92/a011-r13-enhanced-cycle2-rear.out 및 .err. 중복 금지.

- R13 2차 복원 적용 Verified ee1ae0b2… / 232e4c6d…. 07:24:39 KST restore-cold PID 38000 단독 기동. 07 현장 지침·체크섬과 보관 목록 검산. 실기·USB·DSP HOLD.

- 2차 정상 복원 적용 중. 저널 12개와 순정 119개 파일 체인 비교, 콜드 영수증과 각 완료 관측 대조를 추가했다. 실제 2차 결과는 별도 검산한다.

- 2차 정상 메뉴 복원 준비 Verified 56487d93… 영수증 2a0c89ae… 확인. 07:09:26 KST restore-applied PID 33432 시작. 준비 상태·잔여 쓰기 계획 고정, 실제 결과 대기.

- R13 두 번째 복원 준비 진행. 사전 계획 검사기에 정상 설치 콜드 핀과 DiskA3 양 FAT, 설정, APP 표식 4섹터 제한을 추가했다. 첫 회 정상 준비에서 대조했다. 2회차 통과 판정은 아직 없다.

- R13 보관 준비에서 세 PC 패키지의 원래 0바이트 파일 9개 확인. 검사기에서 9개 모두의 정확한 경로·크기·해시를 요구한다. 03~07 및 보류 안내 재읽기 64개 확인. 2회차 복원 준비는 진행 중.

- R13 2회차 정상 메뉴 복원 준비 중. 격리 ARM 수신기 후보에서 과거 USB 종료 통지보다 새 영상이 앞서지 않도록 대기한다. 공개 바인딩과 별도 임시 상호 인증 결과는 AUDIO.md. 원래 R13 설치·복원 이력 유지.

- 2회차 복원 준비 단독 진행 중. 1회차 복원 후방 FAIL을 유지한다. 실제 3단계 체인에 맞춘 모형으로 2회차 복원 전 RBMedia 6구간을 예측해 저장했다. 후방 실측 결과와 별개다.

- 2회차 USB 없는 정상 콜드부팅 검산 완료 cb87ab43… / c1dc6b84…. 06:24:54 restore-prepared PID 39368 시작. 최초 거부 e79463ab… 제외. 검증된 설치 콜드 영수증 전체 해시는 READY.md 및 check_a011_lineage.SECOND_COLD.

- R13 2회차 최초 콜드 화면은 일치했지만 83바이트 GPS 로그가 가리킨 클러스터 1307이 양 FAT에서 비어 있어 실패. 실패본 별도 보존. 06:17:29 확인된 적용 완료 지점에서만 쓰기 안정 여부를 추가 관측한다.

- 2회차 적용 EXE는 두 FAT에서 28+941클러스터로 분리됐고 전체 해시는 대상과 일치. 검산기의 연속 가정을 수정했다. 사전 예측한 표식 이후 19건 확인. 가상 콜드 진행 중.

- 06:07:50 2회차 설치 적용 Verified eda23d17… 125개·표식 이후 19건, peak 165590528 B. 06:07:55 install-cold PID 41792 단독 시작. 별도 check_a011_repeat_apply install은 line49 최종 EXE 연속 체인 검사 실패. 오류 기록 유지.

- 06:02 KST R13 개선형 2회차 가상 설치 적용 중. 잔여 쓰기 사전 예측 고정. 새 관리자 교체 구간 검산은 check_a011_repeat_apply install, 이후 restore. 실기 HOLD.

- 05:54:41 R13 정상 2회차 준비 완료. d097178d… 영수증과 119개·설정 18개·지도 무변경 확인. 05:54:45 단일 install-applied 시작. 이전 관리자와 표식부터 19건의 정확한 소유·범위를 사전 고정했다.

- R13 개선형 2회차 설치 준비 중. 복원된 이전 관리자 배치상 표식 이후 19명령 예측. READY.md에 적용 전 근거 기록. 두 번째 후방 검사는 실제 복원 체인 변경 시로 제한했다.

- R13 START 전 만료 후보를 ARM 대기 함수와 대조했다. 다음 시도와 알림이 겹치면 MEDIA 뒤에 이전 VERSION_FAILED가 전달되는 모의 반례가 있어 통합 보류. 기존 양형 파일 유지.

- R13 cycle2 install-prepared 계속 진행 중. astra92/a011-r13-enhanced-cycle2-install-prepared.out·err 및 astra88/A011-R13-enhanced-cycle2/install-prepared/progress.jsonl 확인. 기존 시험 52개 로그 압축 검산 완료.

- R13 첫 메뉴 관리자 전환 중 기존 EXE를 검증할 수 없던 구간은 설치 77·복원 82개 명령 경계. 이전 .up 유지, 독립 복구 보장 없음. cycle2 install-prepared 진행 중. astra92/a011-r13-enhanced-cycle2-install-prepared.out 및 .err 확인.

- R13 개선형 cycle2 install-prepared 계속 실행 중. astra92/a011-r13-enhanced-cycle2-install-prepared.out·err와 astra88/A011-R13-enhanced-cycle2/install-prepared/progress.jsonl부터 확인. 가상폰 후방 2227은 실행 전.

- R13 설치부터 복원까지의 배치 조합 검토 완료. 기존 실측 집합에서 복원 미디어 지연 회피 근거 없음. 실제 cycle2 install-prepared 실행 중. astra92/a011-r13-enhanced-cycle2-install-prepared.out·err 확인.

- R13 개선형 두 번째 설치 준비 진행 중. 첫 복원 영수증 498b4dd6… 및 7개 실제 입력 검산. astra92/a011-r13-enhanced-cycle2-install-prepared.out와 .err, astra88/A011-R13-enhanced-cycle2/install-prepared/progress.jsonl 확인. CE 중복 실행 금지.

- R13 2225 가상폰 FM·DMB 전환 후 동일 AA 세션 복귀 확인. 05:15:19 KST 개선형 cycle2 install-prepared 시작. astra92/a011-r13-enhanced-cycle2-install-prepared.out·err와 진행 기록부터 확인. 중복 실행 금지.

- R13 2226 단독 0x00f 가상폰 TLS·42장·동일 세션·종료 확인. 1742 화면 비교 실패 9장 중 7장은 시각 차이, 2194와 30장 일치. 2224·2226 재실행 금지.

- R13 설치·복원 후방 26M 양쪽 완료. 복원 P0 재현. 다음은 부하 분리한 CE 2226. astra92/a011-r13-enhanced-clock2226.out와 .err, 기존 프로세스와 시험 폴더부터 확인. 원본 2224 보존.

- R13 설치 후 26M 후방 첫 8쌍 통과. 04:49:02 KST MatchedA011R13EnhancedUndo26 별도 실행 시작. astra92/a011-r13-enhanced-undo-rear.out 및 .err 먼저 확인.

- R13과 R12 복원 후 119파일 모든 체인과 두 FAT 동일. +512 B는 /application 디렉터리 확장. 진행 중인 MatchedA011R13Enhanced26 시험을 중복 실행하지 않는다.

- R13 개선형 정상 메뉴 복원 및 콜드 1회 완료. 04:37:42 KST check96_rear MatchedA011R13Enhanced26 실행 시작. astra92/a011-r13-enhanced-rear.out 및 .err와 프로세스 먼저 확인.

- R13 enhanced cycle1 restore-applied 검증 후 restore-cold 실행 중. 신규 시험 금지. astra92/a011-r13-enhanced-restore-cold.out 끝 Verified 및 빈 .err와 프로세스 종료 확인.

- R13 개선형 설치 준비·적용·콜드 시점까지 지도 변경 0섹터, 설정 사슬 520개 정상. R12 복원 대조도 일치. R13 restore-prepared 진행 중으로 아직 복원 완료 전.

- R13 개선형 restore-prepared 단일 CE 계속 실행. astra92/a011-r13-enhanced-restore-prepared.out 끝 Verified enhanced restore-prepared + 64자리 해시와 빈 .err, astra88/A011-R13-enhanced-cycle1/restore-prepared.json 및 종료를 모두 확인한다. 03~07 PC 보관. 01·02·08·09 미완료.

- R13 개선형 복원 정상 메뉴 준비 중. PC 03 44개 전부 재읽기 완료. 03~07 보관, 01·02 및 08·09와 압축본은 판정 대기. 03은 check_a011_hold_kits verify-restore만 사용.

- R13 양쪽 패키지의 USB 재진입 ARM 시험 완료. 정상 메뉴 restore-prepared 진행 중. PC와 실폰의 실제 연결·종료와 구별한다.

- R13 개선형 정상 복원 준비 진행 중. astra92/a011-r13-enhanced-restore-prepared.out 검증 완료와 종료 확인 전 동일 CE 재실행 금지. 현장 점검표 07 보관.

- Workspace/astra92/OASIS-A011-PC-HOLD 9폴더 중 04·05·06 독립 보관 완료. check_a011_reserve verify만 재사용. R13 restore-prepared 진행 중, 출력과 종료 상태 확인 후 동일 cycle1 restore-applied 실행.

- R13 개선형 restore-prepared 진행 중. 후속 가상 AA 2226은 2224 현재 기록을 유지하는 독립 대조. check_a011_clock_return --run, --audit, --screens 순서.

- R13 복원 준비 계속 진행 중. PC 후보 네 트리와 03-Restore 이전 독립 복사본 재읽기 완료. astra92/A011-R13-inventory-PC-HOLD는 목록 전용이다.

- R13 restore-prepared 진행 중. 설치 21건 후속 쓰기 검산 완료. R13 restore-cold 후 check_a011_completion A011-R13 restore로 MMC·저널·두 FAT와 파일을 다시 확인한다.

- 2027-01-01 KST 03:38:55 R13 개선형 1차 restore-prepared 시작. astra92/a011-r13-enhanced-restore-prepared.out 및 .err, astra88/A011-R13-enhanced-cycle1 확인. 2224 시각 오류 및 감사 직전 시험은 종료. PC 최종 9폴더와 압축본까지가 새 목표. 실물 USB 작성 금지.

- R13 개선형 첫 설치 콜드까지 Verified. 02:38:52 KST 2224 check_a011_controls --r13 시작. astra92/a011-r13-enhanced-menu.out 및 .err 확인. 별도 유한 시간 출력 거절 시험도 진행 중.

- R13 개선형 install-prepared 검산 후 02:29:37 KST install-applied 시작. astra92/a011-r13-enhanced-install-applied.out의 Verified와 정상 종료 확인 후 install-cold.

- R13 개선형 준비 완료 여부부터 확인. 별도 START 수정 후보 부하 및 패키지 공간 검산 완료, 패키지 교체 없음.

- R13 개선형 install-prepared 및 별도 ARM check_a011_r12_pressure --switch-event 진행 중. Workspace/astra92/a011-r13-enhanced-install-prepared와 a011-r13-switch-pressure의 .out·.err를 확인하고 중복 실행하지 않는다.

- R13 대형 CE는 개선형 install-prepared 한 개. 이후 install-applied와 install-cold 검산 후 메뉴 2224·튜너 2225 및 MatchedA011R13Enhanced26 순차 실행.

- A011-R13 두 판본 PC 빌드·재읽기 통과. 02:02:43 KST 개선형 install-prepared 시작. astra92/a011-r13-enhanced-install-prepared.out과 .err 확인.

- 2216 복귀 12장과 정상 종료 확인. 1742 대조 실패, 2154·2194에는 30장 동일. 루프 관측 효과 단정 금지.

- 기본형 R12 1차 복원 콜드부팅과 6단계 감사 통과. 01:53:43 시작한 2216 단독 메뉴 시험 astra92/a011-r12-mix-controls-2216.out 및 .err 확인.

- R12 기본형 정상 복원 적용 Verified, 순정 119/119. 01:50:17 시작한 base restore-cold는 astra92/a011-r12-base-restore-cold.out 및 .err 확인.

- 기본형 R12 restore-prepared 검산 1f57d631, 설정 18개 중 기존 GPS 로그만 변경. 01:46:48 restore-applied 시작. 버전 알림 후보 고부하 21조건 대조 완료.

- version_event 지연 ARM 인증·음향 4경로 검증. 설치 예산은 수신기 498클러스터로 재산정. R12 실제 설치와 복원은 기존 497 기준 그대로 유지.

- USB Version 알림 지연·취소 후 잘못된 연결 진행 26→0. version_event 단독 ARM 후보, 실제 R12 설치본 유지. 기본형 복원 진행 중.

- DSP 모형의 DirectDraw 거절 반환과 실제 성공 구분 수정. check96_frame_permission 종료 23→0. R12 기본형 복원 진행 및 2216 준비 유지.

- 2214 첫 복귀 ACK 시점의 추가 표시권 양보·재획득을 UART와 대조했다. R12 기본형 복원 진행 중. 대형 CE 동시 실행 금지.

- 01:20:40 원래 A011-R12 기본형 base restore-prepared 실행 중. 2214는 실제 가상 CE 복귀 화면 검사 실패로 중지. 2215 보류, AUDIO.md 마지막 항목 참조.

- R12 기본형 후방 원본 검산 완료. 새 혼합 시험 2214는 check89_navikey 복귀 검사 실패로 격리. 원래 R12 base restore-prepared 01:20:40 시작.

- R12 기본형 후방 시험과 혼합 실험은 분리한다. 2214·2215용 RAM 설치 사전 검산 완료. 시험 전 astra92의 base-rear-pinned 종료와 기존 실행 여부 확인.

- 1월 1일 01:04 R12 기본형 정상 메뉴 설치 3단계 검산 완료. astra92/a011-r12-base-rear-pinned.out 및 .err 확인 후 다음 단계로 진행.

- R12 기본형 가상 설치와 콜드부팅 통과, MatchedA011R12Base26 실행 중. 분리한 전체 블록 혼합은 AUDIO.md 참조.

- 00시 52분 ARM 별도 contact_return 21조건 검산 종료. 기본형 단독 install-prepared 계속 실행 중. astra92/a011-r12-base-install-prepared.out·err와 프로세스 확인 우선.

- 00시 51분 A011-R12 기본형 cycle1 install-prepared 가상 USB 읽기 1,783건 진행 중. 단독 CE 유지. astra92/a011-r12-base-install-prepared 및 독립 ARM a011-r12-boundary-rest의 out·err 먼저 확인. 중복 기동 금지.

- R12 기본형 cycle1 install-prepared 진행 중. astra92/a011-r12-base-install-prepared.out·err 참조. 00시 36분 승인폰 1-2 재생 중이라 유지. ARM 독립 a011-r12-submit-age는 화면 제출 시점 계측 전용.

- 00시 32분 50초 A011-R12 기본형 cycle1 install-prepared 단독 시작. astra92/a011-r12-base-install-prepared.out·err 및 Verified 확인 전 다음 단계 금지. 2204·2205 종료.

- R12 개선형 원상복구 후 119개 및 64쌍 재대조 완료. 2204 종료, 00시 27분 05초 단독 2205 진행 중. astra92/a011-r12-head-tuner-2205.out·err 확인.

- 00시 20분 53초 가상 CE 2204 최초 실행 중. astra92/a011-r12-head-controls-2204.out·err 및 별도 읽기 전용 a011-r12-undo-rear-audit.out·err 확인. 진행 중 중복 실행 금지.

- 00시 15분 복원 직후 메뉴의 음량 응답·처리 순서 확인, R12 화면 전체가 OASIS 46 순정 복원 메뉴 해시와 일치. R12 개선형 복원 후 후방 시험 진행 중.

- 1월 1일 R12 개선형 cycle1 restore-cold 5aff6201… 정상 종료. 00시 11분 16초 MatchedA011R12EnhancedUndo26 단독 시작. astra92/a011-r12-enhanced-undo-rear-pinned.out·err 확인.

- 00시 01분 R12 개선형 restore-prepared Verified d1737132… 및 이전 기록·설정 18개 일치. restore-applied 단독 시작, astra92/a011-r12-enhanced-restore-applied.out·err 확인.

- R12 개선형 restore-prepared 진행 중. 첫 음악 후보 RAM 배치 확인은 check_a011_head_ram 및 AUDIO.md 참조. 기존 R12 설치 기록과 분리.

- 23:50 KST 2194·2195 및 별도 ARM 첫 음악 후보 회귀 종료. 정상 메뉴 A011-R12-enhanced-cycle1/restore-prepared는 23:32부터 계속 진행 중. astra92/a011-r12-enhanced-restore-prepared.out·err 및 astra88 해당 단계 progress.jsonl 확인.

- R12 후속 media_head 선택 빌드. ARM 모의 5조건 최초 제출·회수 및 선점 검증. astra92/a011-r12-drained-pressure.out 21조건과 정상 복원 준비 별도 진행.

- R12 2195 FM·DMB·AA 동일 세션 42장, DMA 연속이나 215.374ms 무음. 가상 CE 정상 메뉴 restore-prepared 시작 23:32 KST.

- R12 2194 메뉴·AA 확인. 1742 시계 차이와 DMA 중단 실패 보존. 2195 가상 FM·DMB 경로 진행 중. astra92/a011-r12-enhanced-tuner-2195.out 확인.

- 23:21 KST R12 후방 검산 종료. 첫 8쌍 FAIL unverified LCD. 별도 가상 CE 2194 진행 중(astra92/a011-r12-enhanced-controls-2194.out·err), 중복 실행 금지.

- R12 개선형 MatchedA011R12Enhanced26 관찰 완료. astra92/a011-r12-enhanced-rear-audit.out·err 검산 중. 복사 75861~77746틱 안에 4번째 DMA와 확인 시점이 겹쳤다. 재부팅 반복 금지.

- R12 후속 모의 ARM 21조건에서 UP 이후에만 재조회 분리. 첫 해제 시각 유지, 다음 접촉 지연으로 미채택. R12 개선형 첫 설치본 후방 관찰 결과를 우선 수집한다.

- 연속 창 시간 초과 검사에서 space_read의 손 뗌 지연 증가 확인. 제품 적용 보류, R12 설치본은 원래 동작이다.

- 23:06 KST R12 개선형 cycle1 설치·콜드 메뉴 확인. astra92/a011-r12-enhanced-rear-pinned.out 및 .err, rear96MatchedA011R12Enhanced26 관찰 중. 중복 금지.

- R12 후속 space_read는 격리 제품 빌드에만 명시 선택. 기존 패키지와 가상 설치본 유지. 21개 조건과 크기 결과는 AUDIO.md 참조.

- R12 합성 2194 및 2195에만 WaveOut 경계 검사를 연결했다. 종료 후 check_a011_restart_receipt에 해당 번호를 전달한다.

- R12 21조건 ARM 음향 회귀 종료. a011-r12-guide-matrix.json 참조. 정상 메뉴 install-prepared은 별도 진행.

- 22:50 KST R12 개선형 install-prepared 진행 중. astra92/a011-r12-revision.out의 Verified와 해당 영수증을 함께 확인. 독립 ARM check_a011_r12_pressure도 실행 중이며 a011-r12-guide-matrix.out·err 회수 전 중복 금지.

- 2185 기존 가상 CE의 home-aa와 granted부터 첫 영상까지 각각 1,096.405ms·246.460ms. 2195 설치 후 동일 기준을 사용한다.

- R12 합성 AAC 첫 제출 960프레임 일치. R11 가상 CE 2184·2185의 첫 패킷은 4개 무음 블록 뒤 관측. AUDIO.md 참조.

- R12 임시 ARM 선점·거부 검사 통과. 설치 후 2194·2195와 후방 대조는 해당 정상 메뉴 영수증 필수.

- A011-R12 두 PC 패키지의 USB 버전 응답 제한·후속 연결 회귀 통과. READY.md와 a011-r12-usb-return.json 참조.

- R12 대응 독립 PC 순정 복원본 양쪽 기존 파일 각각 44개 재검산 완료. 설치 준비는 astra92/a011-r12-revision.out와 별도 영수증 확인.

- A011-R12 양쪽 빌드·재읽기 완료. R12 개선형 cycle1 install-prepared은 astra92/a011-r12-revision.out·err와 astra88/A011-R12-enhanced-cycle1의 영수증을 확인. 같은 실행 재시작 금지.

- 22:20 KST R11 2184·2185 종료. 2185 가상 CE AA→FM→DMB→FM→AA 동일 세션 복귀 통과, 2184 옛 화면 비교 실패는 유지. AUDIO.md, CAMERA.md 확인. test_a011*.py 79건 통과.

- AAC 재시작 2154·2184 무음 블록 대조 완료. 2185 가상 CE 정상 인증 후 미디어 수신 진행 중. astra62/mtls89renderTuner1372185 및 astra92/a011-r11-enhanced-tuner-2185.out·err 확인.

- 버전 기한·열기 관측 조합의 폐쇄형 지연 세션 4건 통과. 통합 패키지는 여전히 R11. 2185 PID 39692 종료 확인 전 다른 CE 실행 금지.

- R11 2184 종료, 정밀 화면 대조 9장 차이로 실패 유지. R8과는 30장 일치, AA 42장 확인. 22:15 KST astra92/a011-r11-enhanced-tuner-2185.out·err 시작, 중복 실행 금지.

- R11 이후 USB 버전 기한 수정 21d93b8c… 별도 ARM 대조 통과. 22:08 KST R11 개선형 가상 CE 2184 시작. astra92/a011-r11-enhanced-controls-2184.out·err 및 astra62/mtls89renderFooter174x2184 확인. 중복 부팅 금지.

- R11 개선형 설치 후 지도 26M 후방 2.2723초, 검정 4회, 첫 8쌍·23,223픽셀·복귀 통과. CAMERA.md 참조. USB 버전 응답 반환 기한 비교는 astra92/a011-r11-usb-limit.out·err.

- 유선 AA 및 순정 기능 공존 최우선. 신규 편의 기능 보류. 예약 원문 갱신·재조회 일치. R11 후방 첫 실행은 새 AV 파일 판독 전 중지. astra92/a011-r11-enhanced-rear-pinned.out·err에서 수정 후 재개 결과 확인.

- 21:42 KST R11 개선형 후방 26M 가상 CE 진행 중. astra92/a011-r11-enhanced-rear.out·err와 rear96MatchedA011R11Enhanced26, PID 34452·14840 확인. 중복 부팅 금지. 음향 경계 검산은 AUDIO.md.

- R11 개선형 cycle1 정상 메뉴 설치·적용·가상 USB 없는 첫 부팅 검산 완료. READY.md와 a011-r11-enhanced-install.json 참조. 음향 고부하 check_a011_retry_route --wave-open 종료 후 MatchedA011R11Enhanced26 1회 예정.

- R11 개선형 정상 메뉴 준비·적용 통과. install-cold PID 40492의 영수증부터 확인한다. 12번 장치 열기 중 미점유 오표시 수정은 AUDIO.md 및 check_a011_route_open. 설치 중인 R11과 분리.

- R11 개선형 install-prepared PID 38128 계속 진행. astra92/a011-r11-enhanced-install-prepared.out·err와 astra88/A011-R11-enhanced-cycle1 확인. 후속 AV 후보의 RAM 비용 검산은 READY.md.

- R11 개선형 준비 PID 38128부터 확인. open92 통합 AV 후보 b1328138…는 6927f516…를 대체한다. 설치 시험용 check_a011_transport.py와 홈 조작용 check_a011_home_transport.py를 구분한다.

- R11 개선형 가상 준비가 진행 중이다. 3번 미디어 열기 중 홈·AA·BT 전환 경합 수정 후보와 ARM 결과는 MEDIA.md. R11 설치본 미교체.

- R11 개선형 가상 CE 준비 중. R8 AAC 재합류 입력과 DMA 무음의 차이를 AUDIO.md에 분리했다. 시험 중복 금지.

- R11 현장 점검 초안 및 PAIRING.json은 astra92/A011-R11-field-PC-HOLD/06-Field-Guide에 분리했다. READY.md 참조. 가상 CE 준비 계속.

- R11 개선형 cycle1 준비가 계속되는 동안 8번 같은 연결의 지연 응답·무효 전원 처리를 수정했다. 독립 ARM 전용이며 설치본 불변. FEATURES.md 참조.

- R10 준비는 time_limit으로 종료, 영수증 없음. R11 개선형 cycle1 install-prepared를 20:49:37에 단독 시작했다. astra92/a011-r11-enhanced-install-prepared.out, .err 및 astra88/A011-R11-enhanced-cycle1부터 확인.

- A011-R11 양형 및 복원 176파일, PC 보관 88파일 일치. R10 개선형 install-prepared PID 12264와 astra92/a011-r10-enhanced-install-prepared.out 먼저 확인. 진행 중 중복 CE 금지. READY.md 참조.

- 재시도 뒤 첫 터치 조회가 시간 초과되면 다음 첫 응답의 좌표까지 처리하고 추가 조회를 다음 poll로 넘긴다. 3+4 표시 나이 p95 185→143ms, 원음 19/21 유지. AUDIO.md. R10 개선형 install-prepared 계속.

- R10 대응 PC-Packages/03-Restore/enhanced 및 base 두 폴더, 서로 독립인 88개 파일을 각각 두 차례 재읽어 일치 확인. check_a011_pc_restore verify로만 재검사. 현재 install-prepared와 구분.

- R10 개선형 install-prepared 20:19 KST 70,756,278틱, 13,829쓰기 진행. 중복 부팅 금지. 별도 display_retry ARM 원음 19/21, 공개 빌드와 모의 소스 일치. AUDIO.md 참조.

- R8 가상 CE 2154/2156의 안내 종료 후 AAC 재합류를 분리했다. 44.1kHz 쓰기 간격 140.411/45.502ms 중 전자에서만 69.138ms 이득 상승 재발. AUDIO.md 참조.

- SOUND 취침·통화 동시 복귀 ARM 비교 완료. 출력 장치 미연결. R10 가상 설치 준비, 독립 안내 거절 비교는 계속 중.

- R10 ARM 4경로 52시점과 후방 선점의 독립 검산 완료. install-prepared는 별개로 실행 중. 2174·2175는 해당 설치 및 콜드부팅 검증 후에만 사용.

- R8 2156 정상 종료와 독립 검산, DMA 비교 완료. 19:56:44부터 R10 개선형 install-prepared 진행. astra92/a011-r10-enhanced-install-prepared.out, .err 및 cycle1 기록 확인.

- R10 양형 빌드·176파일 검산 완료. 19:49:51 R8 2156 단독 시작. astra92/a011-r8-enhanced-tuner-2156.out 및 .err와 실행 상태부터 확인. READY.md 참조.

- R10 조합 PC ARM 안내 순환 7/7, 후방 전환 모의 14/14, 고부하 원 안내 12/21. R9 원본 보존. AUDIO.md 참조.

- R8 2155는 CE 1,353 ms·UTC 8,000 ms 차이로 TLS가 거부했다. 판정 보존. 단독 부하 비교 2156 준비 및 guard 13건 통과. 새 CE 실행 전에 독립 시험과 저장 경로 확인.

- R8 2154 정상 종료. 설정 23단계, 42장 독립 검산, R6과 30장 동일. 기존 1742 화면 검사는 실패 유지. 19시 27분 2155 단독 진행. READY.md 참조.

- R8 개선형 정상 메뉴 적용과 콜드부팅 검산 완료. 19시 16분 53초 2154 가상 CE 단독 시작. READY.md의 각 단계 결과 대조 후 2155. R9 패키지와 실폰 판정으로 옮기지 않는다.

- A011-R9 개선형 3번 FM 대역·패널·저장 주파수 전환 직후 잘못된 탐색/프리셋을 막는 radio91 ARM 후보. 144회 홈 터치로 잘못된 호출 17→0, 새 입력 36/36 유지. MEDIA.md.

- A011-R9 안내 16슬롯 재사용 경계 7건 중 원 안내 6건 완주. 3번 헤더 67 ms 점유 후 5회 거절은 중단. 같은 연결에서 새 안내만 복구. AUDIO.md 참조.

- 19시 05분 · [음향 권한이 불명확한 값의 승인 차단](research/gd13my-hardware-acceleration/oasis91/FEATURES.md). 단일 CE R8 개선형 적용 중. R9 ARM wrap-recovery 별도 확인.

- 19시 00분 · [R8 준비 완료 및 정상 설치 적용 시작](research/gd13my-hardware-acceleration/oasis91/READY.md). [R9 긴 드래그 ARM 비교 12건](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). 별도 check_a011_wrap_pressure 진행, astra92/a011-r9-wrap-pressure.out 및 .err 확인.

- 18시 56분 · [음악 소유권과 시동 설정 재적용 결함 수정](research/gd13my-hardware-acceleration/oasis91/FEATURES.md). R8 단일 CE와 별도 R9 드래그 모의시험 상태를 확인한다.

- 18시 49분 · [R9 드래그·안내 12조건과 독립 ARM 좌표 시험](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). 단일 R8 개선형 install-prepared 계속, 151,755,605틱 28,905쓰기. astra92/a011-r8-enhanced-install-prepared.out·.err과 영수증 먼저 확인. 나머지 ARM 시험 종료.

- 18시 47분 · [8번 이전 소스의 늦은 응답 무시](research/gd13my-hardware-acceleration/oasis91/FEATURES.md). PC R9 빌드 d4500c7c 유지. R8 설치 준비 중.

- 18시 44분 · [A011-R9 양형 파일 재검산](research/gd13my-hardware-acceleration/oasis91/READY.md). R8 기존 단일 CE 설치 준비 유지. 별도 ARM check_a011_swipe 시작, astra92/a011-r9-swipe.out 및 .err 확인.

- 18시 36분 · [R9 안내 재시도와 표시 선점](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). R8 설치 준비 계속. R9 PC 두 형식 별도 조립 시작, astra92/a011-r9-pair.out 및 .err 중복 실행 금지.

- 18시 25분 · [13번 후석 취침 보정 변경 시 저장 위치 무효화](research/gd13my-hardware-acceleration/oasis91/FEATURES.md). R8 설치 준비와 독립 ARM 시험은 계속 진행 중.

- 18시 19분 · [동시 실행 두 건의 체크포인트](research/gd13my-hardware-acceleration/oasis91/READY.md). 단일 CE R8 개선형 설치 준비 및 별도 ARM --pressure. 둘 모두 기존 로그와 프로세스를 확인한 뒤에만 후속 작업.

- 18시 18분 · [R8 개선형 홈→AV→BT·USB 터치 및 안내 종료 수정본 52시점 검증](research/gd13my-hardware-acceleration/oasis91/FEATURES.md). R8 개선형 정상 설치 준비 1건 진행 중. 종료 또는 중복 실행 금지.

- 18시 10분 · [R6 복원 후방 실패 및 불확실한 한 픽셀](research/gd13my-hardware-acceleration/oasis91/CAMERA.md). R8 개선형 cycle1 install-prepared 단독 시작. 로그는 astra92/a011-r8-enhanced-install-prepared.out 및 .err.

- 18시 08분 · [R8 이후 ARM 음향 수정](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). 안내 종료와 포커스 반환 사이의 불필요한 장치 재점유를 독립 빌드에서 수정했다. R8은 불변.

- 18시 01분 · [A011-R8 안내 재시도 중 후방 선점 검증](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). R6 복원 후방 관측은 별도 검산한다.

- 17시 48분 · [R6 개선형 순정 복원 및 콜드부팅 확인](research/gd13my-hardware-acceleration/oasis91/READY.md). MatchedA011R6EnhancedUndo26 단독 실행 중. R8 양형 검산 완료, 설치 전.

- 17시 45분 · [R8 보관 목록과 복원 볼륨 비교](research/gd13my-hardware-acceleration/oasis91/READY.md). R6 콜드부팅 확인 후 R6 개선형 복원 후방 시험. R8 최신.

- 17시 40분 · [A011-R8 통합본 양형과 대응 복원 176파일 재검산](research/gd13my-hardware-acceleration/oasis91/READY.md). R6 개선형 복원 적용 확인, 콜드부팅 중. R7 실측을 대신하지 않는다.

- 17시 32분 · [안내음 출력 기한과 입력 대기 경합](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). 다음 PC 통합 대상은 5회 거절 복구와 홈 BT 소유권 수정.

- 17시 30분 · [개선형 홈 Bluetooth의 음원 전환 후 남는 키 수정](research/gd13my-hardware-acceleration/oasis91/FEATURES.md). R7 원본 대조, R6 개선형 정상 메뉴 복원 적용 중.

- 17시 18분 · [R7 후방·복원 시 이전 버전 기록 혼입 차단](research/gd13my-hardware-acceleration/oasis91/CAMERA.md). 최신 R7은 PC 양형·검산표 완료, R6 개선형 정상 복원 준비 진행 중.

- 17시 17분 · [R7 양형·복원별 검산표 및 역할 대조](research/gd13my-hardware-acceleration/oasis91/READY.md). R6 개선형 가상 복원 준비 중.

- 17시 14분 · [13번 빠른 끄기·켜기의 재선택 손실 수정](research/gd13my-hardware-acceleration/oasis91/FEATURES.md). R7 패키지별 독립 검산 목록 작성 중.

- 17시 13분 · [R7 음향 경로 및 표시 선점 모의 확인](research/gd13my-hardware-acceleration/oasis91/FEATURES.md). 설정·튜너는 R7 정상 설치 이력만 사용.

- 17시 08분 · [A011-R7 양형 176파일 검산](research/gd13my-hardware-acceleration/oasis91/READY.md). R6 정상 메뉴 복원 준비 중. R7 설치시험은 별도 영수증 필요.

- 17시 04분 · [안내 1회 거절 화면 회귀 제거](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). R7은 검증된 입력·표시 변경만 적용하여 양형 제작 중.

- 17시 02분 · [복원 시 총량이 일치해도 파일별 반환량 불일치 거부](research/gd13my-hardware-acceleration/oasis91/READY.md). R6 복원 준비 진행.

- 16시 58분 · [16번 연속 통화에서 이전 위치 복원 오판 수정](research/gd13my-hardware-acceleration/oasis91/FEATURES.md). 별도 ARM 모의시험.

- 16시 56분 · [ARM 원 안내 7→11/21, 일부 화면 지연 악화](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). R6 개선형 복원 준비 중.

- 16시 49분 · [5번째 거절 뒤 21ms 터치로 250ms 소진](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). R6 개선형 복원 준비와 별도 ARM 입력 전 비교 진행 중.

- 16시 47분 · [터치 직후 안내 재시도 기각](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). R6 개선형 정상 복원 준비 중.

- 16시 42분 · [R6 지도 준비 후 후방 2.408295초](research/gd13my-hardware-acceleration/oasis91/CAMERA.md). 개선형 정상 메뉴 restore-prepared 진행 중.

- 16시 39분 · [USB 안내 거절 5~10회 신규 조건](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). 후방 128개 경계 관측 후 검산 중.

- 16시 35분 · [설정·튜너 시험의 영상과 DMA 시점 대조](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). 가상 CE, 실제 휴대전화 미사용.

- 16시 31분 · [시동 상한·음악 무음 ARM 시험](research/gd13my-hardware-acceleration/oasis91/FEATURES.md). R6 후방 및 안내 지연 시험 진행.

- 16시 27분 · [8번 라디오·USB·BT 관측 충돌 처리](research/gd13my-hardware-acceleration/oasis91/FEATURES.md). 2135 이후 후방 단독 진행.

- 16시 23분 · [R6 설치본 FM1·DMB·AA 복귀 통과](research/gd13my-hardware-acceleration/oasis91/MEDIA.md). 후방 MatchedA011R6Enhanced26 단독 시작.

- 2134의 7개 시계 전체가 같은 분의 기존 CE 자료와 각각 일치했다. [대조 위치](research/gd13my-hardware-acceleration/oasis91/READY.md).

- 16시 18분 · [2134 지도 전환·동일 세션 복귀와 화면 차이](research/gd13my-hardware-acceleration/oasis91/READY.md). 2135 튜너 시험 진행.

- [표시·음향 조합 회귀](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). R6 개선형 설치본 조작 시험 2134 단독 진행 중.

- 16시 08분 · [R6 개선형 설치와 콜드부팅 통과](research/gd13my-hardware-acceleration/oasis91/READY.md). 2134 조작 시작. 125개 파일 및 설정 영역 18개 확인, APP 추가 기록 0섹터.

- 16시 03분 · [AA 두 이동 좌표의 동시 읽기](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). 개선형 R6 정상 메뉴 적용 확인, install-cold 진행 중.

- 16시 · [8번 USB·BT 음량 기억 ARM 검증](research/gd13my-hardware-acceleration/oasis91/FEATURES.md). R6 개선형 준비 영수증 확인, 같은 가상 디스크에서 적용 중.

- [연속 입력 시 영상 그리기 지연과 마지막 터치 비교](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). 20ms 제한은 입력 지연 악화로 미채택. 개선형은 단일 가상 CE에서 정상 메뉴 설치 준비 중.

- 15시 27분 · 이동 후 기존 30분 예약 활성 재조회. [HG 연구 대조와 AA 표시권 회귀](research/gd13my-hardware-acceleration/oasis91/VIDEO.md). R6 개선형 준비는 astra92/a011-r6-enhanced-prepare-resumed 로그, 별도 단일 가상 CE 진행 중.

- 12시 38분 · [15번 후진 음악 설정과 PCM 처리 ARM 비교](research/gd13my-hardware-acceleration/oasis91/FEATURES.md). [R6 개선형 메뉴 준비 중](research/gd13my-hardware-acceleration/oasis91/READY.md).

- [16번 통화 선호 읽기 전용 ARM 검증](research/gd13my-hardware-acceleration/oasis91/FEATURES.md). 통화 독립 출력과 안전음 분리 증거 전 실제 제어 보류. 설치 준비는 별도 진행 중.

- 12시 32분 · [R6 메뉴 준비 재개와 R4 전환 실패 증거](research/gd13my-hardware-acceleration/oasis91/READY.md). R6 정상 준비 상위 PID 30552. R4 및 독립 프레임 시험 종료.

- [R4·R6 터치 32개와 안내 부하 비교](research/gd13my-hardware-acceleration/oasis91/AUDIO.md) 완료. 전환 중 이전 접촉 반환 차단도 ARM에서 확인.

- [R6 설치 후 검증용 설정 2134·튜너 2135](research/gd13my-hardware-acceleration/oasis91/FEATURES.md) 준비. 기존 R4 및 단독 자료와 구분했다.

- 12시 20분 · [A011-R6 양형 통합](research/gd13my-hardware-acceleration/oasis91/READY.md). R4 설치본에서 발견한 AA → 지도 전환 처리 누락을 빌드에서 수정. R4 시험 2114의 기존 종료 한도 유지.

- [R5 ARM 통합 회귀](research/gd13my-hardware-acceleration/oasis91/AUDIO.md) 완료. R4 설치본 2114는 별도 시험 중.

- 12시 07분 · [R4 개선형 정상 설치와 USB 없는 부팅 확인](research/gd13my-hardware-acceleration/oasis91/READY.md). 설정 2114 시작. R5 양형 검산 완료.

- 12시 04분 · [A011-R5 양형 통합 및 복원본 재검산](research/gd13my-hardware-acceleration/oasis91/READY.md). [첫 안내 도중 출력 거절 시 터치 처리 분리](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). R4 콜드부팅 PID 36992.

- 12시 00분 · [분리 안내 출력 실패와 터치 경합 재현](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). 4쌍 ARM 재시도 대조 및 설치 R4 소스 고정.

- 11시 55분 · [R4 개선형 정상 메뉴 설치 준비 통과](research/gd13my-hardware-acceleration/oasis91/READY.md). 적용 PID 7616 진행 중. [3번 전용 시험](research/gd13my-hardware-acceleration/oasis91/MEDIA.md) 추가.

- 11시 47분 · [기존 48ms 시험의 99회 거절 후 복구 확인](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). 첫 안내 미완주와 후속 안내 복귀를 분리했다.

- 11시 45분 · [후석 취침 설정 시 과거 음향 위치 오인 수정](research/gd13my-hardware-acceleration/oasis91/FEATURES.md). ARM 모의·설정 회귀 통과.

- 11시 44분 · [A011 두 번째 정상 메뉴 설치 경로](research/gd13my-hardware-acceleration/oasis91/READY.md). R1 복원본으로 6단계 사전 대조 일치. R4 개선형 준비 PID 41728 유지.

- 11시 37분 · [13번 해제와 우선 음향 중 복원 오판 수정](research/gd13my-hardware-acceleration/oasis91/FEATURES.md). 선택·순정 위치 조회 ARM 모의 24조건 및 설정·설치·선점 46건 통과. R4 설치 준비 유지.

- 11시 33분 · [R4 정상 설치 후 ARM 설정 23단계 시험 경로 추가](research/gd13my-hardware-acceleration/oasis91/FEATURES.md). R4 개선형 install-prepared 실행 중, 병렬 CE 금지.

- 11시 32분 · [R1 개선형 복원 후 검정 19장·3.872528초](research/gd13my-hardware-acceleration/oasis91/CAMERA.md). 23,223픽셀과 지도 복귀 확인, 첫 8쌍 실패. R4 개선형 정상 설치 준비 시작.

- R3 및 R4의 같은 H.264 입력 비교에서 ARM RGB565 전체 144회 일치. [AUDIO.md](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). 이전 서로 다른 실행의 CRC열 차이도 보존했다.

- 11시 23분 · [A011-R4 양형 빌드와 네 패키지 재검산](research/gd13my-hardware-acceleration/oasis91/READY.md). 12번 상태 50시점 검사. R1 복원 후방 관측 중.

- 11시 19분 · [포커스 재승인 전 USB 안내로 인한 연결 종료 수정](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). ARM 모의 상대에서 영상 ACK 4→12. 실제 안내 자체는 폐기하며 새 권한·시작이 필요하다.

- 11시 15분 · R1 개선형 순정 복원과 재부팅 119개 전부 일치. [복원 기록](research/gd13my-hardware-acceleration/oasis91/READY.md). 별도 복원 후방 MatchedA011R1EnhancedUndo26 실행 중.

- R3 설치 AAC 대조 모의 ARM 3경로 PCM 10블록 일치, 영상 ACK 36/36. R1 개선형 복원 준비 성공, 적용 진행 중. oasis91/AUDIO.md 및 READY.md 참조.

- 10시 58분 KST · [R3 가상 설치·복원 4종 보관 목록](research/gd13my-hardware-acceleration/oasis91/READY.md). 176개 원본 확인, 목록만 보존. R1 정상 복원 준비 종료 확인 필요.

- 10시 56분 KST · R1 개선형 restore-prepared 진행. 적용 단계에서 [실시간 FAT 반환 기록과 독립 검산 일치 요구](research/gd13my-hardware-acceleration/oasis91/READY.md).

- 10시 54분 KST · [13번 후석 취침 원위치 보존 ARM 검사](research/gd13my-hardware-acceleration/oasis91/FEATURES.md). 차량 신호 송신 없음. R3는 기존 설정 화면만 유지. R1 개선형 복원 준비 계속.

- 10시 51분 KST · [A011-R3 양형 PC 통합 및 대응 복원본 검산](research/gd13my-hardware-acceleration/oasis91/READY.md). R1 가상 복원 준비 유지.

- 10시 48분 KST · [안내 CLOSE 후 음악 재요청 시 불필요한 장치 재점유 수정](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). R1 가상 복원 준비를 유지하고 R3 양형 빌드 작업 진행.

- 10시 37분 KST · [R1 개선형 가상 설치 후 후방](research/gd13my-hardware-acceleration/oasis91/CAMERA.md). 첫 8쌍 통과, 2.376343초와 검정 4장, 지도 복귀. R1 정상 복원 준비 진행 중. Workspace/astra92/a011-r1-enhanced-restore-prepare.out 및 .err, astra88/A011-R1-enhanced-cycle1/restore-prepared.json 확인. 중복 기동 금지.

- 10시 34분 KST · [R2 음향 경로와 장치 표시 52개 ARM 판독](research/gd13my-hardware-acceleration/oasis91/FEATURES.md) 통과. 실폰 출력과 구분. R1 후방 수집 종료부터 확인.

- 10시 32분 KST · R1 개선형 후방 진행 중. A011-R2 설치·복원 후방 입력 4종 분리 및 [대조군 정정](research/gd13my-hardware-acceleration/oasis91/CAMERA.md).

- 10시 27분 KST · [A011-R2 양형 검산과 R1 개선형 메뉴 설치·콜드부팅](research/gd13my-hardware-acceleration/oasis91/READY.md). R1 설치본 후방 MatchedA011R1Enhanced26 실행 중, astra92/a011-r1-enhanced-rear 로그 확인.

- 10시 23분 KST · R1 개선형 정상 메뉴 설치 적용 및 125개 일치, USB 분리 콜드부팅 진행. [R2 Bluetooth 재점유 수정](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). R1과 R2를 구분한다.

- 10시 13분 KST · A011-R1 정상 설치 및 복원본용 후방 검사 연결. CAMERA.md 참조. 설치 준비가 끝나기 전에 적용 또는 CE 중복 실행 금지.

- 12월 31일 10시 08분 KST · [R1 양형 경로 검사](research/gd13my-hardware-acceleration/oasis91/FEATURES.md). 정상 조합 2개와 잘못된 조합 거부 6개, ARM 설정 30건 통과. 사용자 창·실폰·실물 저장장치 유지.

- 12월 31일 10시 05분 KST · [A011-R1 안내음](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). 모의 99회 거절 뒤 새 안내 복구, 순정 가상 믹서의 초기 감쇠를 분리. 개선형 첫 설치 준비 실행 중. 기존 진행 경로와 사용자 창 유지.

- 12월 31일 09시 51분 KST · [A011-R1 양형 PC 설치본](research/gd13my-hardware-acceleration/oasis91/READY.md) 통합·무결성 1/6. 개선형 첫 설치 준비 진행 중. Workspace/astra88/A011-R1-enhanced-cycle1과 astra92/a011-r1-enhanced-prepare 로그 확인. 중복 실행 금지.

- 12월 31일 09시 33분 KST · [90→91 종합 점검 확장판](research/gd13my-hardware-acceleration/oasis91/COMPARE90.md). 로컬 OASIS-90-91-Full.pdf 70쪽, 중간보고 60건과 검색판 73건. 09시 27분 기준 시험 207까지 반영.

- 09시 27분 KST · [207 시작부 감쇠](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). 3회 기존 신호 대조. 첫 8ms DMA/드라이버 RMS 비율 0.058%, 72~80ms 99.91%. 초기 표식은 93/96 유지.

- 12월 31일 09시 22분 KST · [206 안내 재생 간격](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). 205 수정 후 CE 재시험 및 206 두 부팅 완료. 내부 무음 10.104→0.042ms, 영상 최대 ACK는 악화. 시험 종료, PC READY 보류.

- 09시 08분 KST · [90→91 중간 검증 보고](research/gd13my-hardware-acceleration/oasis91/COMPARE90.md). 568083ae~66767f78 비교. 로컬 7쪽 PDF 검수. 다음은 205의 기존 출력 무음 조사.

- 2026년 12월 31일 09시 07분 KST · [205 경로별 출력](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). USB 음악 4개와 분리 안내 16개 ARM 확인. 첫 거절 후 수량 잔류 수정. 수정 전 가상 CE 최종 내부 무음 10.104ms. 50건 통과. 별도 CE 종료. PC READY HOLD.

- 12/31 08:56 KST · 204 단독 안내의 불필요한 혼합 제거. AUDIO.md·borrow204.json·integration204.json·suite204.json 확인. 가상 ARM 통과, 설치 후보 미반영.

- 12/31 08:54 KST · 202~203. .061 분리 음향의 사용 중 22건은 모두 복사 전 반환 대기. 격리 4/8/16 비교는 AUDIO.md 참고. 실폰·실기·설치 후보 변경 없음.

- 12/31 08:38 KST · 201 추가 확인. 마지막 두 조각 사이 무음을 양쪽 채널에서 직접 계수한다. 199/200 검증과 원시 증거 경로는 AUDIO.md 마지막 절에 보존.

- 12/31 08:37 KST · 가상 .061 분리 음향 세 건, 200 후속 6건 및 38개 회귀. 첫 4슬롯 이후 사용 중과 긴 무음이 남았다. AUDIO.md 199~201, READY.md 확인. PC READY HOLD, 승인폰 1-2 일반 모드 및 E 보존.

- 12/31 08:29 KST · OASIS 200. 외부 음악 재요청으로 안내 장치를 세션 끝까지 다시 점유하는 문제를 폐쇄 ARM에서 재현하고 PC_PACKET196 후보에 한해 수정. 원본 100463bd와 비교, AUDIO.md 및 rejoin200-before/after.json. 실제 BT 자동 재생 및 차량 검증 전, PC READY HOLD.

- 12/31 08:07 · 193~198 인계. 가상 CE 1941과 가변 길이 ARM 시험 196~198 구분. oasis91/READY.md, AUDIO.md.

- 198 · 같은 36장 8조건에서 195 고정 길이 4/8→196 가변 길이 8/8. 1~20ms 양방향 시험. oasis91/AUDIO.md.

- 197 · 가변 길이 출력 중 슬롯 지연 반환 및 마지막 STOP 검증. oasis91/lease197.json.

- 196 · PC 격리 ARM 수신기에서 독립 안내 패킷 잔량을 실제 길이로 제출. oasis91/AUDIO.md 및 fragment196.json.

- 195 · 분리 안내 수신기의 온전한 마지막 블록을 WaveOut 수락 후 ACK. oasis91/packet195.json.

- 194 음향 · 가상 CE 두 부팅에서 AAC 검출 지점 각 254/256, DMA 재구성 일치. oasis91/AUDIO.md.

- 194 · 93aeded6 수신기로 가상 CE 부팅, 설정·지도 복귀, 42장 RGB565 독립 복호 일치. oasis91/FEATURES.md.

- 193 · 긴 안내 중간 무음과 끝 16/24ms 누락 재현. oasis91/AUDIO.md 및 long193-before.json.

- 12/31 07:37 · 187~192 인계. PC 격리 SW 경로에서 BT 선택, 짧은 안내 누락 및 STOP·CLOSE 후 WaveOut 반환 수정. 후방 이전 안내창 대조는 부분 합성 실패. oasis91/READY.md 및 AUDIO.md 참조.

- 191 · 분리 안내 연속 2건 중 2번째 PCM 누락과 STOP 이후 장치 점유 수정. 격리 통합 시험과 33건 회귀 통과. oasis91/AUDIO.md.

- 190 · PC 격리 ARM 수신기에서 BT 선택 시 인증 직후 서비스 중단 재현 및 수정. oasis91/AUDIO.md, split190-arm.json 참조.

- 188~189 · A010 두 복호기를 불러오는 격리 ARM 수신기에서 안내·과부하·동일 세션 재합류 확인. oasis91/AUDIO.md 참조.

- 187 · PC64 홈과 이전 DMB 안내창 대조에서 4번째 부분 합성 재현. 첫 8쌍 실패 그대로 보존. oasis91/CAMERA.md 참조.

- 12/31 07:07 · 177~186 체크포인트. 후방 PC64 첫 8쌍·64쌍 통과, 2.232330초, 검정 4장. 안내 선점·공백 재합류 수정과 DMB 비침 수정, 회귀 30건 통과. 상세는 oasis91/READY.md.

- 184 · 장치용 무음 블록 제출 중 후방 선점을 일반 거절과 구분. 재합류 조건과 새 표본 제출까지 격리 ARM 검증.

- 183 · 외부 음악 모의 경로의 안내 복사 중 선점과 STOP·재요청 후 새 PCM 320쌍 검증. 117 계열에서 누락된 선점 분류를 장치용과 일치시켰다.

- 182 · 새 WaveOut을 열고 화면 권한이 유지된 경우 이전 선점 표시 해제. 장치·외부 안내 ARM 회귀 9건 통과, 양형 비설치 빌드 기록 focus182-device.json.

- 179 · PC52 후방 우선 배치, 지도 경유 전후 DMB 무수신 본문 동일. 아래 화면은 달라져도 노출·검정 0픽셀. 12단계 정상 종료.

- 180 · DMB 497 수정본을 순정 미디어 유지용 AV101 메모리 후보에도 적용. 격리 ARM 646개, 72,819,484바이트 및 전체 출력 일치.

- 178 · 개선형 DMB 무수신 안내 모서리 48곳의 원치 않은 투명색을 제거했다. PC63 가상 CE 1781에서 AA→FM→DMB→FM→AA 정상 복귀, features의 notice178.png 참조.

- 177 · PC64+copy173 모의 CE 콜드부팅, 1742 대비 화면 30장·H.264/LCD 42쌍 일치. 후방 동시 주입은 별도 173 ARM 범위.

- 1742 · 기준 AAC와 PC64의 독립 콜드부팅·설정·지도·AA·종료 통과, FEATURES.md. 172~176 기록과 READY.md에서 재개. 1742 재실행 불필요.

- 176 · AUDIO.md 두 번째 AAC 비교 및 변환 단계 분리. 1742 가상 CE는 ../Workspace/astra92/route174b.out 및 .err, 검증 후 footer174.json 확인. 중복 실행 금지.

- 175 · 기본형·개선형 메모리상 설치 묶음 크기와 반환 전후 상한은 CAMERA.md. 1742 진행 상태는 route174b.out 참조.

- 174 · 최초 홈 하단 노출 재현 및 PC64 분할 표시 후보. 가상 CE 1741 통과. 1742는 기준 AAC로 진행 중, ../Workspace/astra92/route174b.out 종료부터 확인. FEATURES.md.

- 173 · copy173 가상 SW에 장치용 PCM 복사 중 후방 선점 구분 반영. AUDIO.md. 1702→1722 실험은 분리 유지.

- 172 · AAC 계수 사전 계산 후보와 폐쇄형 .061 첫 비교는 oasis91/AUDIO.md 및 aac172-{arm,ce}.json. 1702 기준 재측정 중. 중복 실행 금지. 기존 배포 핀·USB 유지.

- 06:07 KST · 164~171 검증, READY.md 갱신. 1662 두 세션 및 1701 종료, 양형 169의 복호기 연결 공백 확인. E·실차 미변경.

- 1701 · .061 SW 수신기에서 장치용 음향 반환과 정수 복호기 결합. 가상 CE 종료·대조 완료, AUDIO.md와 route170-compare.json 참조.

- 171 · 도구에 기존 SW 복호기 2개와 경로·함수명 9개 대조 추가. 가상 CE 1701과 inventory171a 진행 중.

- 169 · 기본형·개선형 APP RAM 검산, CAMERA.md와 inventory169-archive.json 참조. 168은 용량 대조용이며 A010 복호기 연계판과 구분.

- 1662 · PC63 두 부팅 간 DiskA3 설정 인계, BT→다음 USB→새 세션 USB 표시 확인. FEATURES.md, controls166-usb.png 참조.

- 168 · 이전 장치 반환 대기가 다음 AA 연결에서 미점유로 표시될 수 있는 경우를 차단. AUDIO.md, wave168-device.json 참조.

- 167 · DSP 모형에서 최종 DDR 확인 중 캐시 조건 변화 3종을 차단했다. VIDEO.md와 publish167-guard.json 참조. 1662 설정 인계 시험은 별도다.

- 165 · 개선형 ARM USB 수신기에 선택형 현재 경로·장치 점유 게시를 추가했다. FEATURES.md와 route165-device.json 참조. 별도 가상 CE 설정 보존 시험 진행 중.

- 164 · 이전 일괄 회귀 115건 통과. 20·21회 거절은 다음 안내 38, 22회는 39에서만 복구. 첫 안내 실패 유지. AUDIO.md 참조.

- 05:36 KST · READY.md 158~163 갱신. 독립 ARM 회귀 camera161full.err 진행 중. 1-2 삼성폰 일반 모드 보존, 04·05 PC 키트 재검증. USB 미작성.

- 163 · 154의 거절 잔여 94회를 보존한 두 번째 안내도 중단. 영상 모의 응답 5건, 잘못된 새 ACK 0. 05:35:29까지 camera161full.err 66건 통과, 종료 대기. 중복 실행 금지.

- 162 · 제품 USB 음악 복사 중 후방 선점 때 재합류 대기 상태 누락 수정. ARM 40조건 통과. 전체 시험은 camera161full.err에서 이어 확인.

- 161 · 제품 USB 안내·음악 DATA 검사 사이 후방 선점 시 정상 패킷을 거부하는 현상 재현·수정. 32개 ARM 조건 통과. Workspace/astra92/camera161full.err 전체 회귀 진행 중, 중복 금지.

- 160 · 제품 SW 작업자가 화면을 이미 넘겼으면 출력 소비 뒤 변환을 생략한다. VIDEO.md ARM 7조건·USB 26건 통과. 가상 159와 별도다.

- 159 · PC63 680ms 안내·개선형 설정 터치 23단계, 지도 홈 버튼 누락 0, 영상 42장 일치. 모의 출력만 확인. FEATURES.md 참조.

- 157 · 동일 680ms 모의 안내 양 순서 3/4 통과. Lead1은 PC 대기열 9,056B 폐기로 불합격 보존. 158 제품 WaveOut·In 회수 변경은 별도 커밋.

- 158 · 제품 WaveOut·WaveIn 종료 중 재진입 및 LocalFree 실패 처리. 256회 모의 양방향 회수와 제품 옵션 ARM 빌드 비교 완료. 157 Lead2는 별도 가상 CE에서 진행 중이다.

- 05:05:53 KST · 가상 .061 안내 154 Slice2에서 680ms 내부 무음 0 첫 통과. 30장 동일, 영상 간격은 악화. Workspace/astra92/slice154ce3.out부터 확인하고 중복 CE 금지. AUDIO.md 154·156 참조.

- 155 · A010 양형의 설정 EXE 해시 동일. 새 설정을 포함한 개선형 용량 모형에서 최소 225클러스터. 최종본 설치 전이라 승인 근거로 쓸 수 없다. READY.md 참조.

- 151·152 · 가상 CE 마지막 2KiB ACK 시점의 제출 33→34. 내부 무음은 계속 실패한다. AUDIO.md와 guidance151/152 JSON에 순서별 측정 보존. 153 설정 보호는 별도 커밋.

- 153 · 일반 AA 설정의 자동 실행·음향 표식 3개를 보호했다. 제품용 설정 EXE 두 종류에서 ARM 저장·취소·오류 시험 통과. 실제 출력과 설치본은 미판정. FEATURES.md 참조.

- 150~151 · 2KiB 마지막 안내 20ms 누락 ARM 재현·수정. 원래 CE에서 STOP 송신 때 33/34건. AUDIO.md.

- 149 첫 실행 · CE 제출 12건·영상 30장, 내부 무음 0이나 유예 0회로 개선 인과 미확인. AUDIO.md.

- 149 · 04시 36분 42초 KST 독립 CE look149ce1 시작. 진행 중 중복 실행 금지. AUDIO.md와 READY.md 참조.

- 148 · DSP 긴급 세대 검사 간격 3,200→640바이트. 독립 ARM 95사례·잘린 화면 5종 통과. VIDEO.md.

- 147 · CE 11번 안내 기한 4ms 전 화면 처리 진입으로 유예 0회, 내부 무음 8.917ms 재현.

- 145 · PC63의 10칸 모의 실험, 화면 30장과 세 PCM 모두 142와 일치. FEATURES.md.

- 146 · 가상 APP 기존 피크와 130·PC63·141~144 합산 모형. 최저 226~227개 여유. CAMERA.md.

- 143·144 · 장치 1의 10칸과 9칸 표시 조정에서 내부 무음 0. 각각 최대 영상 간격 296.600·317.017ms. AUDIO.md.

- 142 · PC63+141 모의 세션 23단계, 42장, 안내 12개 및 현재·다음 연결 표시 통과. FEATURES.md.

- 141~143 · 장치 보호 524클러스터 분리. 141 장치 1에서 안내 10블록 뒤 내부 무음 8.917ms. AUDIO.md.

- 141 · WaveOut·WaveIn 종료 재진입 방지 후보 6구성과 기본 대조 통과. 139 통합 시 524클러스터로 배치 검사 실패. AUDIO.md.

- 139 반복 · 2차 가상 CE 최대 영상 간격 287.109ms, 안내 ACK 최대 190.369ms. 영상은 짧아졌지만 안내 응답은 늦다. VIDEO.md.

- 140 · 4·9·10칸 장문 안내 108조건과 각 깊이의 반환 검사. 35/36 유지. oasis91/AUDIO.md.

- 137 · 모의 AA에서 DMB를 거쳐 같은 연결로 복귀했다. 본문 48픽셀 차이로 실패 유지. oasis91/MEDIA.md.

- 139 · 9칸과 ARM 정렬 복사 결합, 모의 CE 영상 30장 일치·안내 240ms 무음 0. 최대 ACK 지연 증가. oasis91/VIDEO.md.

- 138 · VIDEO.md. C64x+ 비정렬 창 읽기 후보. ARM 참조 128개 중 126개 요청 감소, 23개 선점 결과 보존. 물리 제출 없음.

- 136 · VIDEO.md. FF16 정렬 복사 결합. 10칸 가상 CE 최대 간격 300.507ms, DMA 240ms 무음 0, 복귀 응답은 마지막 활성 묶음 관측 32.379ms 뒤.

- 135 · AUDIO.md. 마지막 DMA 관측 19.745ms 전인 10칸 응답은 유효 표본 종료 모델 기준 약 13.1ms 뒤다. 모의 9칸도 안내 내부 무음 0, 영상 최대 299.683ms.

- 134 · 10칸 두 번째 독립 CE 변환 후 신호 구간 239.979ms, 내부 최장 무음 0.0ms, 안내 최대 ACK 155.945ms, 최대 영상 간격 313.69ms. 마지막 유효 DMA 관측부터 명시적 포커스 응답까지 -19.226ms로 음수면 응답이 앞선다. 실제 BT 재생은 미검증이다.

- 134 · 두 ReadDMA 실패는 8칸 단독·10칸 첫 시험 모두 안내 전 단계. 안내 DMA와 별개로 기록. READY.md 03:36 점검 참조.

- 132·134 · AUDIO.md. 10칸 비공개 CE 안내 DMA 240.000ms, 내부 무음 0. 복귀 응답이 유효 DMA 마지막 묶음보다 19.745ms 앞서며 영상 최대 간격 증가. 제품 보류.

- 133 · READY.md의 두 해시와 원래 키트를 함께 대조. PC 04·05 열 파일 재확인, 미검증 폴더는 별도 표기. 132 독립 CE 출력 대조 중.

- 129 · MEDIA.md 참조. 휘발성 CE 홈 FM 화면과 패널 선국을 분리해 FM1→FM2→AM→FM1→AA 통과. 42장·ACK 121. 실폰 및 실음 미확인.

- 128 · PC 시간축과 점유 검사를 유지한 직렬 8헤더 후보. 첫 CE 캡처는 초기화에서 9056바이트 폐기로 불합격. 131은 실패 보존 진단만 수행.

- 130 · 기존 미디어 위치 유지형 AV101 병합 후보의 ARM 전체 검증 통과. oasis91/CAMERA.md. 후방 시간 단축으로 환산하지 않는다.

- 127 · CE 안내 8·10번째에서 동기 화면 전달 각 65.887·64.148ms, 9번째 최초 8슬롯 점유와 IN 대기 64.606ms 확인. oasis91/AUDIO.md.

- 126 · CE 안내 24건의 수신과 제출, 대기를 분리했다. ARM 직렬 모형의 8ms 공백은 125에서 0ms. CE 전체 연속성은 미해결. oasis91/AUDIO.md.

- 125 · 가상 CE 장치 1에서 12개 모두 제출, 240ms 연속성은 미달. oasis91/AUDIO.md와 READY.md. 4·8헤더 ARM 소유권 및 고부하 검사 완료.

- 124 · Y 비정렬·UV 정렬 영상 변환 후보. oasis91/VIDEO.md. 물리 제출 없음. 기존 123의 안내 무음 문제 계속.

- 123 · 장치 1의 20ms 안내 블록 12개 중 마지막 누락을 가상 CE와 ARM에서 재현하고 제출 11→12건 확인. 내부 무음 악화로 미승격. oasis91/AUDIO.md.

- 122 · 가상 CE Preset1221에서 AA→지도→홈→FM 4·3번 순정 선국→동일 AA 복귀 확인. oasis91/MEDIA.md와 800×480 두 장 참고. 실폰·첫 홈 누락은 계속 확인한다.

- VoiceRefillDeep1 가상 시험 완료. 안내 12 ACK 중 WaveOut 제출은 11회. 마지막 안내 손실 후보. preset122ce1a 단독 시험 상태 확인.

- FM1182 최신 PC63의 11화면과 121 ACK, 같은 AA 복귀 통과. 최초 실패 기록 유지. deep121ce1 실행 중.

- VoiceRefill1 완료. wave120-output.json과 장치 1 기준의 3단계 PCM 해시 모두 일치. fm118ce2 및 deep121 사전 검사 확인.

- 02:37 KST astra92/refill120ce1.out·err, astra62/mtls89renderExternal104WaitPresentWorkerVoiceRefill1 처리 중. 가상 CE 추가 실행 금지.

- TouchFM3 PC49의 94.5MHz 카드→순정 FM→지도→홈→AA 단일 세션 통과. PC63 미확인. refill120ce1을 중복 시작하지 않는다.

- 가상 CE Packed119 완료. AUDIO.md 참조. PC49 TouchFM2 부팅 전 드라이버 크기 불일치. 실행하지 않음.

- #3 PC63 FM1181 최초 FM1 카드 미표시. MEDIA.md 및 fm118-empty.json. PC49 대조 준비. 별도 가상 CE packed119ce1 진행 중.

- GSW 연계 순정 SAFPlayer 장치 1과 가상 CE 안내 McBSP2 확인. AUDIO.md 및 wave117-output.json. 전용 출력은 격리 후보로 제한. fm118ce1 진행 중.

- 가상 CE PC56 대기 IN+영상 작업자 확인. guide116-pending.json. 변경 전후 30장 일치.

- PC63 외부 음악·안내 가상 CE 23단계 통과. controls114-external.json과 FEATURES.md 참조. 실제 BT 재개는 미검증.

- GSW 표준형 4건 12쪽 대조는 VEHICLE.md 참조. 로컬 전용 보존. 기존 활성 예약 전체 10,002자 재조회 일치. controls114bt2 가상 CE 진행 중.

- 12/31 PC63 · OASIS91.cmd 개선형 설정의 토글·버튼과 지도 홈 복귀 확인. FEATURES.md와 controls113-session.json 참조. 사용자 창 또는 실폰 자동 점유 금지.

- 01시49분 KST. PC60 설정 버튼·토글 새 화면과 원복 확인. controls111ce1은 지도 복귀 불합격, 정상 종료로 집계 금지. 후속 후보로 계속.

- 01시46분 KST. check110_teardown 2 1에서 원본 종료 실패와 PRESENT109 조건부 정상 종료 확인. 사용자 요청으로 편의 기능 설정의 버튼·토글 개발. astra92/controls111ce1 실행 상태 우선 점검.

- 01시35분 KST. astra92/present109ce1.out 및 .err와 check109_present 1 프로세스를 먼저 확인. 실행 중 중복 CE 금지. route108ce2는 FEATURES.md와 route108-session.json 참조. 사용자 창·실폰은 건드리지 않았다.

- 01시32분 KST. wait107serial1은 GOODBYE 후 두 종료 이벤트 미도달로 독립 시험만 중단. 별개 ARM 첫 표시 경합 후보 PRESENT109와 대조군 확인. astra92/route108ce2 실행 상태부터 확인.

- 01시18분 KST. worker105 영상 대기 악화, packed106 동시 표시 실패. 가상 USB 대기 대조 wait107serial1 진행. astra92 로그 먼저 확인.

- check104_pair 1 완료. guide104-pair.json 참조. 1-2 동일 시험폰 일반 모드 목록 확인. live18 전원 끄기 존중.

- 01시02분38초 KST live18 로그 user power off volatile, 사용자 창 프로세스 종료 확인. 임의 재기동·실폰 점유 금지. PC56 외부 음악 모의 시험 guide104ce1은 정상 종료했으나 최종 출력 내부 무음 최대 320.250ms. guide104control1 단독 대조 진행.

- PC57 첫 AA 표시에서 누락 29,671→0픽셀, 전체 표시까지 4.560→4.552초. 20회 설정과 수동 NAVI, 42/42 영상 ACK 확인. 지도 재생성 뒤 홈 버튼 4,104픽셀 누락은 유지. oasis91/home103-pair.json 참조.

- KST 00:52 · 두 번째 개선형 복원 후방 검산 완료. PC57 panel103ce1 단독 진행. rear102second1 재실행 금지.

- PC57 합성 후보와 배경 압축 빌드 검산 완료. rear102second1 종료 후 check102_return audit. 대형 CE 슬롯이 비어 있을 때만 check103_panel run 1.

- PC56 check100_return 3 완료. 20회 설정 방문 후 새 지도 창의 홈 버튼 4,104픽셀 누락 유지. 현재 rear102second1 독립 시험 진행 중.

- PC56 trace100ce3 첫 홈 두 시점 보존. 전체 종료와 check100_return 3 확인 전 통과 판정 금지. 후방 시험은 별도 순서.

- 12/31 KST · 두 번째 복원본 후방 사전 검사 통과. 지금은 PC56 trace100ce3 단독 실행. 종료·증거 검사 전 동시 부팅 금지. CAMERA.md 마지막 절에 후속 명령.

- KST 00:32 · PC56 독립 SW 빌드 2종과 BT·USB 설정별 RAM 검산 완료. 기존 경로 trace100ce3는 계속 실행 중. PC READY HOLD.

- 12/31 00:30 KST · A010 개선형 2회차 복원과 콜드부팅 완료. 119개 일치, GPS 로그만 변경. 별도 PC56 trace100ce3 진행 중. 반복 실행 금지. READY.md 필수 범위와 예상 작업량 갱신.

- 12/31 KST · 사용자용 1-1·1-2 동일 삼성폰 검사와 재연결 보호 추가. 기존 live18 창과 잠금 유지. 2차 복원 콜드부팅 repeat98restorecold1과 별도 release101inspect 확인.

- KST 00:04 · A010 개선형 2회차 정상 복원 준비 진행 중. astra92/repeat98restoreprep1 및 astra88/enhanced98repeat1/restore-prepared.json 확인 후에만 다음 단계. 별도 CE 중복 실행 금지. oasis91/CAMERA.md에 2회차 해제 검사 절차 기록.

- 12월 31일 KST · A010 2회차 정상 복원 준비가 실행 중이다. check101_position에서 개선형 전체 복원 후 순정 파일 일치와 원래 위치 보존을 구분했다. oasis91/CAMERA.md.

- OASIS 91 · DSP 휘도 정렬 후보와 128조합 교차검사 결과는 oasis91/VIDEO.md. 물리 제출 금지 유지.

- OASIS 91 · AV101 직접형 산출물은 astra92/av101-direct.pc에만 있다. ARM 비용과 재현 절차는 oasis91/CAMERA.md. PC READY 보류, 실제 적용 전 검증 필요.

- check101_video 두 ARM 모의 시험 통과. 기존 안내 실패 전후 독립 영상 처리와 실패 전달을 확인. oasis91/AUDIO.md 참조. 사용자 창·휴대폰 연결 보존.

- OASIS 91 · check101_select 메모리 검증과 복원 거절 경계는 oasis91/CAMERA.md. 기존 확인된 A010과 새 구성의 승인 조건 분리. 두 번째 정상 복원 준비 독립 시험 진행 중.

- 2회차 복원 준비 중. astra92/repeat98restoreprep1.out·err 및 astra88/enhanced98repeat1/restore-prepared 확인. 23시35분 실폰 연결 확인, 일반 모드 포트 1-2로 기존 1-1 조건 불일치. live18 사용자 창 유지, 강제 재연결 금지. 최신 개선형만 실제 USB 대상, READY.md 참조.

- 가상 CE PC56 첫 거부는 설정 종료 후 달라진 지도 shot. 교정본 두 번째 실행은 PC55 기준의 불완전한 안내 문구로 AA 시작 전 실패. FEATURES.md의 전체 우측 영역 검산과 다음 시험 참조. 2회차 복원 준비는 astra92/repeat98restoreprep1 확인.

- USB 안내 실패 분리 후보 OASIS_RETIRE100은 PC ARM 단독 시험만 수행했다. AUDIO.md 및 loss100.json. astra92/repeat98restoreprep1이 2회차 복원 준비를 시작했다. 별도 대형 시험 중복 금지.

- 실물 업데이트는 PC READY 최신 개선형만 허용. 기본형은 공통 개선·빌드·검증 후 PC 전용. READY.md의 여섯 폴더 중 04-Gate0 및 05-SW-AAC 재읽기 확인. 기존 실물 기록 백업은 별도다.

- C64x+ 정렬 읽기 후보와 기존 선점 회귀는 VIDEO.md 및 check100_dsp. PC56 지도 진단 1차는 기존 O89 identity 로그 누락, 수동 복귀 합격 불가. 실행 중인 trace100ce1을 보존하고 중복 실행 금지.

- A010 개선형 2회차 가상 설치 적용·콜드 통과. astra88/enhanced98repeat1 저널 유지. 다음 단계는 check98_repeat restore-prepared. 대형 CE 중복 실행 금지. CAMERA.md 및 rear100-layout.json 참조.

- 제품 최종 기준은 docs/research/gd13my-hardware-acceleration/oasis91/READY.md. 2회차 install-applied는 astra92/repeat98apply1.out·err 및 astra88/enhanced98repeat1 확인. 기존 30분 예약 유지, 중복 실행 금지.

- 순정 SOUND 수신 시험 check99_sound 완료. 별도 CE astra92/repeat98apply1.out 및 astra88/enhanced98repeat1/install-applied 진행 확인. 사용자 창과 폰 연결 유지.

- PC55 별도 CE 정상 종료. check99_route audit 1은 첫 홈 실패, check99_route_evidence와 FEATURES.md의 실측 확인. astra92/repeat98apply1.* 및 astra88/enhanced98repeat1/install-applied 진행 중. 사용자 live18 보존.

- OASIS 91 · 2회차 install-prepared 검증 완료. 사용자 live18 창 유지. PC55 check99_route run 1의 astra92/ui99session1.*와 astra62/mtls89renderNext99manual1 먼저 확인. CE 중복 금지.

- OASIS 91 · PC55 사전 검사와 설정 회귀 23/23 통과. astra92/repeat98prepare1.* · astra88/enhanced98repeat1 진행 상태 확인. 사용자 창 live18 유지.

- OASIS 91 · AV99 646개 .061 ARM 대조 통과. CAMERA.md의 11클러스터 한계 확인. astra88/enhanced98repeat1/install-prepared.json 생성 및 원본 검산 전 다음 단계 금지.

- OASIS 91 · DSP 선점 후보 check99_dsp 통과. 2회차 설치 준비는 astra92/repeat98prepare1.out과 astra88/enhanced98repeat1/install-prepared/progress.jsonl 먼저 확인. 사용자 창 그대로 유지.

- OASIS 91 · 야간 센서 수정 후 93/93 통과. 가상 2회차 설치 준비 실행 중. astra92/repeat98prepare1.out 및 astra88/enhanced98repeat1/install-prepared/progress.jsonl 먼저 확인.

- OASIS 91 · 2회차 install-prepared는 astra88/enhanced98repeat1/install-prepared/progress.jsonl과 astra92/repeat98prepare1.out 확인. night98regression1.err도 확인. 사용자 창 live18 유지, 자동 CE 중복 금지.

- OASIS 91 · 가상 두 번째 설치 준비와 ARM 전체 회귀 진행. astra92/repeat98prepare1.out, night98regression1.err에서 완료 상태 먼저 확인. 3번 check98_fm preflight만 완료.

- OASIS 91 · 야간 센서 처리 수정. astra92/night98regression1.err 전체 회귀와 repeat98prepare1.out 가상 재설치 진행 확인. 중복 실행 금지.

- OASIS 91 · check98_repeat install-prepared 가상 CE 진행. astra92/repeat98prepare1.out 및 .err, astra88/enhanced98repeat1/install-prepared/progress.jsonl 확인. 중복 실행 금지.

- OASIS 91 · PC54 run 3은 정상 종료, 첫 홈 차이로 audit 3 실패. check98_route_evidence와 route98-pref.json 참조. 2회차 설치 준비는 repeat98prepare1.out 확인.

- OASIS 91 · check98_loader --all 완료. PC54 run 3 정상 종료, 홈 RGB 불일치로 전체 검사 실패. astra92/repeat98prepare1.out에서 가상 2회차 설치 준비 진행 확인.

- OASIS 91 · astra92/pref98fast3.out, .err의 PC54 run 3 진행 확인. run 2도 시각 검증 실패. check98_atlas 646개 ARM 검산 완료.

- OASIS 91 · 복원본 단일 배치 검산 완료. astra92/pref97manual2.out과 .err에서 PC54 단독 재시도 확인. 중복 실행 금지.

- OASIS 91 · rear97-space.json에서 콜드 상태 9개 조사. Matched97A010UndoLinear26은 astra92/rear97undolinear1.out에서 계속 진행, 사용자 창 보존.

- OASIS 91 · astra92/rear97undolinear1.out에서 Matched97A010UndoLinear26 단독 부팅 중. WaveOut 93건 통과. PC54 pref97manual1은 UTC 차이 2,710ms로 중단, 조작 성공 제외.

- OASIS 91 · Matched97A010UndoLinear26은 사전 검사만 완료. astra92/pref97manual1.out 및 wave97all.err 진행 확인. CE가 비기 전 중복 부팅 금지.

- OASIS 91 · 정상 메뉴 개선형 복원본 119개 일치하나 검정 187개, 전경 20.649963초, FAT 1171섹터, P0 실패. rear97-io.json 참고. astra92/pref97manual1.out에서 PC54 조작 run 1, wave97all.err에서 ARM 시험 진행 중.

- OASIS 91 · CE WaveOut은 재사용 전에 DONE과 INQUEUE를 함께 확인한다. PC54 사설 디스크 검사 125/127파일, 260096바이트 통과. astra92/wave97all.err 전체 회귀와 rear96matcheda010undoenhanced1.out 복원본 관찰 중.

- OASIS 91 · dsp97-window.json에 I420 표시 영역 직접 변환과 기존 3개 회귀 결과 저장. Matched96A010UndoEnhanced26은 별도 CE에서 진행 중이다.

- OASIS 91 · 기본형 정상 메뉴 복원본 2.528473초, 검정 DMA 6개 뒤 전경 완성. Matched96A010UndoEnhanced26은 별도 휘발성 CE에서 진행 중. astra92/rear96matcheda010undoenhanced1.out 및 .err와 프로세스를 먼저 확인한다.

- OASIS 91 · check97_route_session run 1은 PC54 비공개 휘발성 CE 전용이다. 20개 조작 순서와 기준 캡처 검증 완료. 복원 시험 중 실행하지 않는다.

- OASIS 91 · check97_both PC ARM 안내 고부하 35/36, 4회 거절은 정상화, 99회는 중단 유지. both97.json. Matched96A010UndoBase26 로그 확인 필요.

- OASIS 91 · 원래 A010 개선형 26M 대조에서 내부 배치만 바꿔 13.945282→2.304291초. rear97-pair.json과 CAMERA.md 참조. astra92/rear96matcheda010undobase1.out에서 Matched96A010UndoBase26을 진행 중이다. 중복 실행 금지.

- OASIS 91 · ARM DSP 프레임 후보에서 입력 가시성 및 종료 증거 오류값을 거부한다. lease97.json과 VIDEO.md 참고.

- OASIS 91 · VEHICLE.md에 .061 차량 입력 표와 제조사 자료, 35개 외 확장 후보를 추가했다. 차량 신호 송신·실물 확인 없음.

- OASIS 91 · 개선형 rear91 빌드를 RAM 안에서만 조립해 124개 불변 및 RBMedia 역변환을 확인했다. rear97-build.json 참조. 기존 Matched96A010Media26 진행 상태부터 확인한다.

- OASIS 91 · PC54 합성 AA 가상 CE 수동 복귀 성공. 홈 카드와 card96-manual.json 보관. 9db9abcf 기반 Matched96A010Media26 전용 RAM 시험은 astra92/rear96matcheda010media1.out를 먼저 확인하고 중복 실행하지 않는다.

- A010 개선형 내부 순서 단독 대조군 Matched96A010Media26을 사설 RAM에 준비했다. 실행 파일·설정·클러스터 일치, 부팅 전 단계다.

- PC52 미삽입 A010 개선형의 첫 검정 119프레임과 해제 복귀를 검산했다. oasis91/CAMERA.md에 기록했다.

- DSP 프레임 소비자 후보에서 DirectDraw 실패 후 GDI 재시도 직전 권한 재확인을 추가했다. check96_frame_permission 통과.

- A010 기본형 첫 부분 합성은 순정 전경 복사 중 7번째 DMA가 겹친 시점으로 확인했다. oasis91/rear96-copy.json 참조.

- 12번 음향 경로를 개선형 PC54 홈 카드까지 연결했다. 전용 가상 디스크 무결성과 ARM 레이아웃 확인. oasis91/AUDIO.md 참조.

- A010 기본형의 26M 후방 결손을 원본 관측으로 검증했다. oasis91/CAMERA.md 참조. 개선형은 별도 부팅 중이다.

- C64x+ 생산자 후보에 DSP 내부 세대 변경 시 16행 단위 중단을 추가했다. 테스트와 적용 전제는 oasis91/VIDEO.md 참조.

- 후방 P0 순정 26M 대조군과 검산기를 oasis91/CAMERA.md에 기록했다. A010 기본형은 별도 가상 CE에서 시작했다.

- CE 안내 단독 전체 블록의 중간 합산을 제거했다. oasis91/AUDIO.md와 pcm96-view.json 참조.

- 방향지시등 추가 정적 검산과 LibSound·LibCubis 조사 결과를 oasis91/VEHICLE.md에 기록했다. 차량 접근 없음.

- PC53 12번 대기 경로를 독립 가상 CE에서 고정 해시로 재검증했다. oasis91/route96-idle2.json 및 AUDIO.md 참조.

- ARM RGB565 변환 변경 후 16비트 표시 거부와 같은 프레임 32비트 전환을 check96_gdi에서 확인했다. oasis91/VIDEO.md 참조.

- 91 · RGB565 제품 공통 변환에 2×2 색차 계산 공유를 적용했다. 이전 색 처리와 전 조합 일치. ARM 명령 지표와 실제 실기 성능을 구분한다. VIDEO.md 참조.

- 91 · PC53 모의 AA 음향 경로 14단계와 수동 복귀를 확인했다. 일반 뒤로 복귀에서는 기존 홈 버튼 결손 4,104픽셀이 유지된다. route96study2에서 대기 화면 고정 기준 재검증 중이다.

- 91 · CE 입력 버퍼 소유권 보강과 PCM 좌우 독립성 모의시험 통과. CAN 수신·실물 앰프와 구분한다. VEHICLE.md와 AUDIO.md 참조.

- 91 · [순정 차량 정보 및 방향지시등 조사](research/gd13my-hardware-acceleration/oasis91/VEHICLE.md). WinCE의 직접 CAN 접근과 방향지시등 실수신은 미확인이다. 조사 범위는 원본과 기존 메타데이터 읽기 전용이다.

- 91 · 장치 직접 PCM 보관량 최적화와 추가 경계 검사를 반영했다. pcm96regress 음향 93건 전부 통과. PC53 USB 모의 세션 지도 복귀 실패는 수동 경로로 별도 확인 중이다.

- 91 · DSP 변환에 3개 독립 I420 평면과 각 행 간격을 지원한다. VIDEO.md와 dsp96-pitch.json 참조. 연속 입력 해시 유지, 실제 장치 호출 없음.

- 91 · 개선형 음향 경로 관찰 후보를 PC53에 추가했다. CE 화면과 세션은 격리 검사 중이다. [편의 기능 35개](research/gd13my-hardware-acceleration/oasis91/FEATURES.md) 완료 수는 9개를 유지한다.

- 91 · PC용 안내음 대기열 점유 비교 drain96a 36건 종료. 결과와 전제는 AUDIO.md에 저장. 새 에뮬레이터 선택 기능은 만들지 않는다.

- 91 · src/dsp/oasis_i420_band.h에 C64x+ 변환 후보를 추가했다. check96_dsp는 PC 복호 후 명령 의미를 독립 ARM에서 검산한다. 물리 제출 없음.

- 91 · 제품 공통 ce_wave.c의 출력 직전 버퍼 소유권 검사를 추가했다. 3슬롯과 4슬롯 ARM 모의시험을 구분한다. wave96productb 전체 음향 회귀시험 진행 중.

- 91 · 19시 38분 제품 개발로 우선순위를 전환하고 기존 30분 예약에 반영했다. 엔진 연구는 SPEED.md의 panel34·35에서 보류. 사용자 창 유지. ARM 안내음 drain96a 잔여 비교와 제품 DSP, 12번 CE 사용자 경로 순으로 진행한다.

- 91 · 지도 준비가 끝난 PC52 개선형 기존 배치와 미디어 배치의 26M 비교를 마쳤다. CAMERA.md와 rear96acquisition.json에 372개 경계 검산을 남겼다. 별도 PC50 예외 처리 전수 대조 panel34 진행 중.

- 91 · [26M 미디어 배치 확인](research/gd13my-hardware-acceleration/oasis91/CAMERA.md). 4번째 가상 CE 2.272247초에 전경·영상 일치, 앞 세 번 검정. 동일 입력 기존 배치 rear96base26a 진행.

- 91 · [Cortex-A8 타이머 IRQ 대조](research/gd13my-hardware-acceleration/oasis91/SPEED.md) 2보드 128회 상태·복귀 일치. 기존 엔진 유지.

- 91 · [bt-pack96 PC52 별도 옵션과 자원 회수](research/gd13my-hardware-acceleration/oasis91/VIDEO.md). 사용자 창 미교체. 192세션 5,184장, 회귀 492개 통과.

- 91 · [3번 PC52 미디어 전환](research/gd13my-hardware-acceleration/oasis91/MEDIA.md). bt-media96에서 연속 AM 정체 미재현, 8→11/12. 첫 DMB 48픽셀 원본 배경 차이.

- 91 · [PC 가상 DSP 매핑](research/gd13my-hardware-acceleration/oasis91/VIDEO.md)에서 72장 검증 포함 중앙값 4.499→2.617초. 사용자 창에는 미적용.

- 91 · [pages1 대조](research/gd13my-hardware-acceleration/oasis91/SPEED.md) 완료. 절전 전후 실행 순서별로 개선 방향이 달라 사용자 창 적용 보류. PC52 시나리오는 별도 진행 중.

- 2026-12-30 18시 52분 KST · 이동 종료 후 사용자 요청으로 91 개발과 기존 30분 예약 ACTIVE. live18 응답 확인, USB 실폰 미인식. panel32 중단분은 제외하고 panel33 시작. [12번 Windows 경로 변경](research/gd13my-hardware-acceleration/oasis91/AUDIO.md) 확인.

- 2026-12-30 14시 08분 KST · 사용자 “이동” 지시로 91 개발 일시정지. 30분 예약 PAUSED 확인. 다시 진행하라는 지시 전에는 시험과 예약을 재개하지 않는다. 사용자 live18 창 PID 11404 응답 확인, 종료하지 않았다. 절전 복귀 후 창·USB 상태부터 확인. 마지막 푸시 23540ecf.

- 별도 비연결 pages96base32는 절전 전 중단해 전 구간 제외. panel29(기준)·30(후보) 결과는 oasis91/pages96-29.json 및 pages96-30.json에 보관, 마지막 지도 시계 159픽셀 차이로 실패. panel31(후보)은 휘발성 정상 종료, tlb95.json까지 생성, 검산 전. 재개 시 새 번호 check96_pages 33 0으로 기준을 다시 측정하고 check96_pages_report 33 0, 31 2 33 및 check96_order 검산. 중단 전후 실행 환경 차이를 구분한다.

- 미커밋 bt-media96 옵션과 tests/check96_operator.py, check95_av.py, check95_media.py, test_drive90.py, tools/oasis90_drive.py, OASIS90.cmd, check96_order.py 보존. test_drive90 및 test_desktop96 19건 통과. 사용자 창과 분리해 check96_operator 9 returned96 (av95i), 10 media96 (av95j), compare 9 i 10 j 순으로 검증 예정. 실폰, 물리 DSP, E 드라이브, 차량 변경 없음.

- 91 · [후방 네 번째 영상 대조](research/gd13my-hardware-acceleration/oasis91/CAMERA.md). 화면 복사 중 가이드선 0픽셀, 다섯 번째에서 23,223픽셀 확인.

- 91 · [12번 Windows 음량 진단](research/gd13my-hardware-acceleration/oasis91/AUDIO.md) 3경로 9가지 상태, 3장과 초기화 검증. 실폰과 차량 앰프는 별도다.

- 91 · [PC52 USB 안내 반환 후보](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). 48/64ms 재개와 연속 3회 거절을 모의시험에서 회복했다. live18과 실제 연결은 별도다.

- 91 · [ARM 페이지 전수 대조](research/gd13my-hardware-acceleration/oasis91/SPEED.md) panel28, 703,186,156회 불일치 0. 첫 현위치 시계 192픽셀 차이로 전체 화면 비교는 실패.

- 2026-12-30 13시 40분 KST · 사용자 지시로 91과 30분 예약 재개. 이후 사용자가 “이동”을 직접 지시하면 작업과 예약을 일시정지하고 인계 저장 후 PC 절전. 이전 지시 인용이나 조건 설명으로 절전하지 않는다. live18 창 유지, USB 실폰 미인식. 기존 panel27 중단분은 제외하고 28에서 원 경로 검산.

- 2026-12-30 11시 40분 KST · 사용자 이동 요청으로 91 일시정지. 30분 예약 PAUSED. 사용자가 재개할 때까지 시험하지 않는다. 원격 5b75b3f3, live18 유지. 절전 복귀 후 창과 실폰 상태부터 확인하고 연결 중이면 종료하지 않는다. 별도 오프라인 pages96audit27은 절전 직전 중단, 시간 비교 제외. tests/check95_tlb_report.py 및 tests/check96_pages_report.py는 작업 중인 로컬 변경으로 보존. 재개 시 새 번호 panel28부터 check96_pages 28 1로 원 처리 대조 후 0과 2를 별도 번호로 실행한다.

- 91 · [PC52 별도 영상 경로](research/gd13my-hardware-acceleration/oasis91/VIDEO.md) OASIS90.cmd bt-planes96. 실폰 live18 유지. 동일 장치로 추가 실행하지 않는다.

- 91 · [동일한 후진 입력](research/gd13my-hardware-acceleration/oasis91/CAMERA.md)에서 PC52 개선형 기존 배치 30.594482초, Media20 2.240295초. 두 경우 모두 첫 8회 실패.

- 91 · [PC52 재검증](research/gd13my-hardware-acceleration/oasis91/CAMERA.md) Media20. 1~3번째 검정, 4번째 일부, 5번째 전체. 실폰 창과 분리했다.

- 91 · [독립 ARM 실행 스레드](research/gd13my-hardware-acceleration/oasis91/SPEED.md) 63,506회 관측. panel26의 조작 7장 일치.

- 91 · [11시 무음 안내](research/gd13my-hardware-acceleration/oasis91/AUDIO.md)에서 집계 시작 위치 20종을 확인했다. 현재 실폰 연결 유지.

- 91 · [11시 안내음 실폰 관찰](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). live18 유지. 40.543초 자동 재개 실패, 직접 누른 뒤 2.697초에 출력 재감지.

- 91 · [PC 복호 평면 전송 실험](research/gd13my-hardware-acceleration/oasis91/VIDEO.md). 5,184장 일치 및 192세션 자원 반환. PC52 기본 동작 유지.

- 91 · [안내음 후보 실행기](research/gd13my-hardware-acceleration/oasis91/AUDIO.md) 추가. live18은 기존 ring95 유지. 실폰 중복 실행 금지.

- 91 · [QEMU와 Unicorn 독립 ARM 비교](research/gd13my-hardware-acceleration/oasis91/SPEED.md). 연산·메모리·화면 버퍼 출력 일치. 사용자 엔진 유지.

- 91 · [일반 RAM 쓰기 대조](research/gd13my-hardware-acceleration/oasis91/SPEED.md). panel24와 25에서 일반 메모리 후크 없는 NOTDIRTY 적중 7억 회 이상. 첫 FM 2픽셀 불일치, 채택 보류.

- 2026년 12월 30일 10시 12분 KST · 사용자 지시로 OASIS 91 재개. [실폰 복구 및 안내음 시험](research/gd13my-hardware-acceleration/oasis91/AUDIO.md). live18 bt-ring95 연결을 유지한다.

- 2026년 12월 30일 09시 55분 KST · 사용자 요청으로 개발과 예약 일시 중지. live17 실폰 창과 음향 패널 유지. [체크포인트](research/gd13my-hardware-acceleration/oasis90/SINK92.md). 명시적 재개 전까지 추가 실행하지 않는다.

- 09시 47분 KST · 별도 PC50 최소 TLB 확대 대조에서 7장 일치, 메뉴 6회 합계 34.792→36.385초로 악화. 채택 보류. [실험 기록](research/gd13my-hardware-acceleration/oasis90/SPEED.md). live17은 1회 인증 후 계속 연결된 상태다.

- 12월 30일 09시 38분 KST · bt-ring95 ARM 전체 91건 통과. 실폰은 기존 live17 연결 중. 12번 음향 창은 BT와 CE가 차례로 관찰된 뒤 조용할 때 AA 재생 상태 확인을 안내한다. 자동 재생 입력 없음.

- 12월 30일 09시 26분 KST · PC52 bt-ring95는 사용 중인 출력 헤더와 실제 WaveOut 거절을 분리한다. [결과](research/gd13my-hardware-acceleration/oasis90/SINK92.md)와 새 빌드 보관. 현재 live17은 bt-navi95이며 활성 연결을 유지했다.

- 12월 30일 09시 15분 KST · live17의 인증과 TMAP을 유지했다. 새 음향 경로 창은 설정과 관찰을 분리하고 연결이 바뀌면 일시정지 중에도 이전 표시를 지운다. [시험 범위](research/gd13my-hardware-acceleration/oasis90/SINK92.md) 참조.

- 09시 09분 KST · live17 bt-navi95에서 정시 안내 중 USB 유지, 자동 재개 실패 후 수동 재생과 출력 복귀 확인. hour95c.json과 SINK92.md 참조. PC52 bt-combined95는 가상 설치 대조 및 ARM 포커스 검산 단계다. arm95combinedFull 실행 중, 중복 금지. 현재 실폰 연결 유지. 실기·차량·물리 DSP·E 보류.

- 08시 56분 KST · 출력 거절이 USB 수신보다 앞서는 9쌍은 SINK92.md와 prior95.json 참조. 실폰 live17 및 보조 창 유지, 프레임·인증 정상. 09시 정시 안내 측정을 앞두고 별도 부팅은 하지 않는다.

- 08시 54분 KST · live17 bt-navi95 실폰 AA에서 수동 재생, 자동 BT 복구, TMAP 이동과 Windows 신호를 확인했다. 인증 유지. 08시 49분 관찰기 정상 종료. SINK92.md와 resume95.json 참조. 실기·차량·물리 DSP·E 쓰기 보류.

- 08시 51분 KST · 별도 PC50 panel18 실행량 검산 완료. 실폰 live17은 세션 유지, AA 재생과 TMAP 드래그 후 Windows 신호 확인. 08시 49분부터 windowStudy9, outputs18, meter17-1을 기록 중이다. 중복 실행 금지. SPEED.md 참고. 실기·물리 DSP·E 보류.

- 08시 44분 KST · PC52 bt-parallel95에서 조회 작업이 없는 경우에만 같은 창의 USB 반환을 지원한다. 새 창 후보이며 실폰 live17은 bt-navi95 그대로다. SINK92.md 참고. 실기·차량·물리 DSP·E 쓰기 보류.

- 08시 41분 KST · live17의 AA 투사를 유지하고 별도 Windows 음향 경로 창만 정상 교체했다. 12번은 순서·동시·출력 누락 표시까지 확인, 실폰 반복 안내와 통화 검증은 남았다. 독립 PC50 panel18에서 ARM 반복 구간을 측정 중이다.

- 08시 36분 KST · PC52의 부팅 진행 중 같은 시점 후진 요청 2건을 CAMERA.md와 early95.json에 저장했다. 기존 배치는 해제 전에 영상 없음, media95는 2.360초에 원본 23,223픽셀 전체 일치. 개선 배치는 요청 전에 지도 준비가 끝났다. 첫 세 프레임은 검정이다. 실폰 live17 및 실기 보류 유지.

- 12월 30일 08시 35분 KST · live17 bt-navi95 인증과 실폰 투사를 유지한다. 별도 PC52 bt-prime95는 USB 안내 수신 포화 때 출력 가능한 헤더를 먼저 확인한다. SINK92.md와 prime95.json에 14쌍 비교, PC 428개·숨긴 창 20개·ARM 90개 통과를 기록했다. 실폰 적용 전이다. 차량·실기·물리 DSP·E 쓰기 보류.

- 12월 30일 08시 06분 KST · live16 bt-retry94에서 두 번째 정시 안내 중 guide-6으로 AA가 종료됐다. 통화·재생과 입력이 없음을 확인한 뒤 정상 종료했다. 새 사용자 창 live17 bt-navi95에서 승인된 삼성폰을 소프트웨어로 복구하고 TLS·서비스 인증과 TMAP 표시를 확인했다. 새 창과 음향 경로 패널 유지. SINK92.md와 hour95b.json 참조. 동일 창 USB 반환은 가상 대역으로만 검증했다. 실기·차량·물리 DSP·E 드라이브 작업 보류 유지.

- 12월 30일 07시 49분 · 실폰 live16 AA 연결과 BT 수신 창 유지 중. ac56c851의 후방 중 입력 보호와 대기 입력 취소는 PC 조작판에만 적용했다. SPEED.md와 cost95-panel17.json에 ARM 번역 시간을 기록했다. PC50 분리 계측용 DLL은 기본 엔진에 설치하지 않는다. 실기·물리 DSP·E 드라이브 작업 보류 유지.

- 계측을 뺀 bt-media95의 AM·DMB·지도·FM 동작은 미장착 12/12, 무신호 11/12다. 같은 AA 세션 live16은 계속 유지했다. DMB 알림 모서리 48개는 불일치로 남겼다.

- 07시 19분 live16에서 USB 유지, 연결이 끊긴 BT만 수동으로 다시 열었다. 실폰 음악 재생·일시정지·재개와 TMAP 이동 중 출력 확인. Windows 무음 복구의 세션 조회 경로를 공유하고 기본 장치 전후 대조를 추가했다.

- PC52 bt-media95에서만 미디어·부팅·후방 리소스를 RAM에 함께 배치한다. Desktop95Media26 첫 영상과 전체 전경 4번 2.29633초. 첫 8쌍 통과, 3장 검정으로 P0 유지.

- PC52 가상 CE에서만 RBMedia 첫 86개 배치를 바꿔 av95d의 AM → DMB 36초 이상 정체를 av95e에서 해소했다. 간격·버튼·본문 비교 기준은 그대로다. Desktop95Media26 후방 시험 진행 중.

- PC52 bt-navi95는 외부 음악 중 안내 요청을 구분하는 시험판이다. 현재 live16은 bt-retry94로 연결을 유지한다. 실폰 소프트웨어 복구는 같은 폰과 포트의 유휴·해제 확인 뒤에만 한다.

- 07시 KST · [PC52 retry94 실폰 BT→USB 안내→수동 재생](research/gd13my-hardware-acceleration/oasis90/SINK92.md). live16 연결 유지. AA 음악 중 TMAP 수동 이동. av95e 독립 CE 실행 중.

- 06시 56분 KST · [PC52 병렬 조회 계수](research/gd13my-hardware-acceleration/oasis90/SPEED.md). 연결 성공과 병렬 조회 시작을 구별한다.

- 06시 55분 KST · [PC52 DMB 무응답 원인 대조](research/gd13my-hardware-acceleration/oasis90/FEATURES.md). av95d 종료 시 카드 읽기와 로더 한 건이 진행 중이었다. 별도 RAM 배치 준비.

- 06시 49분 KST · [실폰 창 성능 순위와 병렬 장치 확인](research/gd13my-hardware-acceleration/oasis90/SPEED.md) 별도 bt-scan95 준비. live16은 기존 retry94 연결 중. av95d는 별도 DMB 리소스 대조다.

- 06시 40분 KST · [PC52 미디어 전환](research/gd13my-hardware-acceleration/oasis90/FEATURES.md). FM2 복귀 정상, DMB 선택 뒤 36초 정체. av95c에서 추가 입력을 늦추고 관찰 중.

- 06시 33분 KST · [PC 영상 장치 수명](research/gd13my-hardware-acceleration/oasis90/VIDEO92.md) 4건 수정. 192세션 검증 완료. 진행 중인 av95b와 실폰 live16 분리 유지.

- 06시 22분 KST · [live16 표시 정체](research/gd13my-hardware-acceleration/oasis90/SPEED.md) 실폰 재생 종료 후 217.35초간 Tk 표시 0, 수신 565. PC52 bt-queue95에만 Win32 주기 메시지 적용.

- 06시 17분 KST · [수신 직전 거절 처리](research/gd13my-hardware-acceleration/oasis90/SINK92.md). 실폰은 live16 retry94 유지, 미점유 상태에서만 PC52 bt-queue95 시험 가능.

- 06시 KST · [실폰 안내 전환과 해제](research/gd13my-hardware-acceleration/oasis90/SINK92.md). live15 정상 종료 후 PC52 bt-retry94 live16 수동 소프트웨어 재연결, 첫 영상 10.021초. 사용 중 창 보존.

- 05:51 KST · [네이티브 IRQ 비교](research/gd13my-hardware-acceleration/oasis90/SPEED.md) 초기 단독 14번과 빌드 중 원본 15번은 서로 7장 일치. 새 DLL은 재현되지만 16번 고정 기준 미통과.

- 05:49 KST · [PC 음향 경로 30구간](research/gd13my-hardware-acceleration/oasis90/SINK92.md) 적용. live15와 오른쪽 신호 창 둘 다 유지. 사용 중 교체 금지.

- 05:33 KST · [USB 안내 대기 중 일시 거절](research/gd13my-hardware-acceleration/oasis90/SINK92.md) PC 전용 bt-retry94 준비. live15는 기존 bt-flow 실폰 연결을 유지한다.

- 05:23 KST · [화면 응답 시험](research/gd13my-hardware-acceleration/oasis90/SPEED.md) OASIS90.cmd bt-present 추가. 현재 live15는 bt-flow로 연결 유지.

- 05:20 KST · [PC52 실폰 수동 복구](research/gd13my-hardware-acceleration/oasis90/SINK92.md) 후 인증·투영·실제 Windows 신호와 TMAP 조작 확인. 30번은 PC 수동 복구 범위에서 완료. 연결 중인 live15 유지.

- 05:08 KST · [PC52 실폰 교체](research/gd13my-hardware-acceleration/oasis90/SINK92.md) live14 guide-6 재현. 새 bt-flow 창 live15는 USB 복구, 실폰 AA, BT 음악과 TMAP 조작 확인. 안내 종료까지 유지 미검증.

- 04:54 KST · [실폰 사용 중 별도 CE 부하](research/gd13my-hardware-acceleration/oasis90/SPEED.md) 120초씩 0.36139배와 0.43042배. 저우선순위 단일 가상 시험 유지.

- 04:51 KST · [PC52 가상 후방](research/gd13my-hardware-acceleration/oasis90/CAMERA.md) 같은 FAT에서 674번 이동 후 첫 전경 121→4번, 첫 8쌍 통과. 3프레임 검정과 기존 동의 실패 유지.

- 04:45 KST · [대기 창 USB 복구](research/gd13my-hardware-acceleration/oasis90/SINK92.md) 및 활성 CE 세션의 USB 버튼 보호. 창 14개와 단위 110개 통과. 실폰 live14는 기존 창에서 유지 중.

- 04:40 KST · PC52 [음향 경로](research/gd13my-hardware-acceleration/oasis90/SINK92.md) 실측 355/356 동시, 정지 뒤 140회 무신호. 실폰 창 유지. 후방 비교는 별도 가상 CE 진행 중.

- 04:33 KST · [안내 과부하 실험](research/gd13my-hardware-acceleration/oasis90/SINK92.md) PC 분리 빌드. 40개 수락해도 마지막 안내가 최대 1498ms 밀려 사용자 창 미적용. 7개 ARM 회귀 통과.

- 04:31 KST · [IRQ 이벤트 경계 비교](research/gd13my-hardware-acceleration/oasis90/SPEED.md) 7장 대조 0픽셀 차이, 299.377초 준비. PC52 실폰에 미적용. live14 활성.

- 04:19 KST · [실폰 재연결과 BT 재생](research/gd13my-hardware-acceleration/oasis90/SINK92.md). PC52 live14, 인증 9.016초, 첫 영상 10.016초. 211초 0.38267배와 LCD 497회 변경. PC52 사용자 창 유지.

- 04:16 KST · [34번 상태 화면과 수동 AA 복귀](research/gd13my-hardware-acceleration/oasis90/STATUS92.md) 20장 원본 및 이전 실패 재검산. PC52 live14 실폰 안심주행 유지. 04:16 별도 eventsTrial1 비교 시작.

- 04:09 KST · [실폰 안내 버퍼 포화 및 복구](research/gd13my-hardware-acceleration/oasis90/SINK92.md). live12 guide-6 → end-D. 케이블 없이 일반 모드 복구. PC52 live14에서 Windows BT 수신기 열림. 기존 창은 유휴 확인 후 정상 종료.

- 03:50 KST · [PC52 가상 AA 동시 상태](research/gd13my-hardware-acceleration/oasis90/STATUS92.md). 새 지도 생성 뒤 O89 identity와 홈 버튼 소실을 확인했다. 기존 실패 원장 유지. 실폰 live12 응답 중. eventsShadow1은 별도 CE.

- 03:40 KST · [PC52 시스템 상태](research/gd13my-hardware-acceleration/oasis90/STATUS92.md) 20단계 및 91+13개 시험 통과. OASIS90.cmd bt-status는 새 안내음 후보를 포함한다. 실폰 live12 유지. 독립 가상 AA statusActive1 진행 중.

- 03:38 KST · [USB 안내음](research/gd13my-hardware-acceleration/oasis90/SINK92.md) 불규칙 처리 시험 통과 3/8→8/8. 실폰 live12와 Windows 계기 유지. PC52·가상 AA의 독립 statusActive1 진행 중.

- 03:28 KST · [지도와 FM 터치·패널](research/gd13my-hardware-acceleration/oasis90/FEATURES.md) 8장 검산. 실폰 live12와 Windows 계기 유지. 새 PC52 상태창은 독립 statusStudy1 실행 중.

- 03:17 KST · [전체 프로파일 상위 10개 및 실행 구조](research/gd13my-hardware-acceleration/oasis90/SPEED.md). panel10 새 ARM 엔진은 메뉴 개선이 없어 실험 전용. 가상 PC DSP 슬라이스 병렬 복호 검산 완료. 25번은 독립 split1에서 실제 터치와 FM을 시험 중. 실폰 live12·음향 계기 보존.

- 03:04 KST · [실폰 재연결과 음향](research/gd13my-hardware-acceleration/oasis90/SINK92.md). 실폰 BT 로컬 곡과 TMAP 이동, 정지·재개 및 안심주행을 직접 확인. live12 TMAP과 새 음향 계기 유지. 활성 소유 중 OASIS90.cmd recover는 안전하게 거부한다.

- 02:48 KST · [실폰 복구](research/gd13my-hardware-acceleration/oasis90/SINK92.md). 이전 유휴 창 정상 종료, 새 bt-guide에서 같은 폰을 소프트웨어로 일반 USB 모드에 복귀시킨 뒤 AA 인증·영상 표시 확인. live12 사용자 창과 Windows 계기 유지. 별개 panel8 전체 프로파일 실행 중.

- 02:23 KST · [안내음 처리](research/gd13my-hardware-acceleration/oasis90/SINK92.md). 실폰 end-D 뒤 재시작 버전 무응답, 같은 포트 재연결 안내. 합성 ARM 14개 후 거절→40개 전부 처리. bt-guide PC 시험판 준비, 격리 panel7 실행 중. 기존 창·폰 유지.

- 02:15 KST · [현재 미디어](research/gd13my-hardware-acceleration/oasis90/SPEED.md) 지도→FM1 복귀 2.750초, 가상 iPod 강제 선택 제거는 새 창부터 적용. 기존 실폰 창은 USB 버전 무응답 뒤 홈 유지.

- 02:07 KST · [ARM 읽기 비교](research/gd13my-hardware-acceleration/oasis90/SPEED.md) panel5 7장 일치, 체감 개선 미확인으로 보류. live10 AA는 안내음 end-D 후 홈, 버전 응답 없음. 케이블 재연결 요청. 사용자 창 둘과 levels 유지.

- 01:51 KST · [원본과 수정 ARM 엔진](research/gd13my-hardware-acceleration/oasis90/SPEED.md)과 PC50 panel4 완료. 사용자용 엔진은 변경하지 않았다. 실폰 live10·대기 live11·levels2 열림. E 및 실기 작업 보류.

- 01:46 KST · [A2DP 닫힘과 복귀](research/gd13my-hardware-acceleration/oasis90/SINK92.md). 실폰 재연결 후 AA 1회 유지. 기존 창 미교체. 분리 PC50 panel4는 새 엔진으로 기동 중이다.

- 01:42 KST · [음악 끝부분 대조](research/gd13my-hardware-acceleration/oasis90/TAIL92.md) FastBus1 성공, 다른 배정이라 인과 검증은 보류. 01:26 실제 수신기 재연결 후 A2DP 확인. 실폰·USB·두 창 및 levels 유지.

- 12/30 01:23 KST · 실폰 live10 BT와 live11 대기 창, levels2 유지. 가상폰 선택형 성능 코어 비교는 SPEED.md, 종료 직전 미관측 288프레임은 TAIL92.md 참조. E 및 실물 작업 보류.

- 01:10 KST · [실폰 재연결과 음향 경로](research/gd13my-hardware-acceleration/oasis90/SINK92.md) 오른쪽 live10과 왼쪽 live11, 오른쪽 아래 출력 계기를 열어 뒀다. 사용자 창과 폰을 유지한다.

- 01:01 KST · [GLES 범위 대조](research/gd13my-hardware-acceleration/oasis90/SPEED.md) panel3 검증 완료. 미승격. 00:58부터 가상폰 Sources2에서 프로세스의 기존 CPU 배정으로 비교 중이다.

- 00:47 KST · [장치 IRQ](research/gd13my-hardware-acceleration/oasis90/FAULT92.md) 가상폰 DrainPairRowsCombined1은 시계 검사 실패. 장치 읽기 개선 후보 DrainPairRowsCombinedSources1은 00:44에 별도로 시작했다. 중복 실행 금지.

- 00:36 KST · [실폰 출력](research/gd13my-hardware-acceleration/oasis90/SINK92.md) 지도와 일시정지·재개 직접 확인. 원래 TMAP 메뉴와 두 창 유지. 휴대폰과 USB를 점유한 live10을 보존한다.

- 00:26 KST · [사용자 창 2개](research/gd13my-hardware-acceleration/oasis90/VIDEO92.md) live11은 왼쪽 bt-rows 대기 홈, live10은 오른쪽 실폰 AA 유지. 둘 다 사용자용이다.

- 00:19 KST · [bt-rows](research/gd13my-hardware-acceleration/oasis90/VIDEO92.md) PC50 별도 대기 실행 추가. Tk 종료 타이머와 참조 정리. 실폰 live10 유지.

- 12월 30일 00:14 KST · [화면 복사](research/gd13my-hardware-acceleration/oasis90/COLOR92.md) 가상 CE 42장 일치. 음악 38번째 USB 첫 읽기 87.31→17.70ms, 추가 감쇠 미발생 1회. 실폰은 기존 live10 유지.

- 12월 30일 00:08 KST · [FM에서 메뉴 전환](research/gd13my-hardware-acceleration/oasis90/SPEED.md) 첫 관측은 9초 뒤에도 FM. 2픽셀 변화를 메뉴로 인정하지 않는다. 실폰 live10과 별도 실행.

- 23:58 KST · [페이지 조회 대조](research/gd13my-hardware-acceleration/oasis90/FAULT92.md) 가상 CE 출력 42장, 믹서 198건 일치. 최장 ACK와 전체 시간이 늘어 사용자 창에는 미적용.

- 23:53 KST · [종료 대조](research/gd13my-hardware-acceleration/oasis90/TAIL92.md) DirectPair1에서 입력 1,376프레임과 믹서 출력 2,080프레임 유실 확인. DrainPair2에서는 둘 다 0. 가상폰 시험 한정.

- 23:49 KST · [live10](research/gd13my-hardware-acceleration/oasis90/VIDEO92.md) PC 색상 변환 창에서 실폰 AA와 TMAP, 음악 일시정지와 재개 확인. 기존 live8은 정상 종료됨. 현재 창 유지.

- 23:34 KST · [PC 색상 변환](research/gd13my-hardware-acceleration/oasis90/VIDEO92.md) 오른쪽 live10은 OASIS90.cmd bt-uyvy, 왼쪽 live8은 bt-ready 실폰 AA. 두 창 유지, 자동 입력 금지.

- 23:33 KST · [DrainPair2](research/gd13my-hardware-acceleration/oasis90/TAIL92.md) 버스 192/192 호출과 두 음악 구간 동시성 검증. 블록 39 감쇠 남음. live8은 실폰, live10은 별도 PC 색상 변환 대기 창.

- 23:24 KST · [가상폰 정상 종료 오디오 누락](research/gd13my-hardware-acceleration/oasis90/TAIL92.md). Sync1·Direct1 출력 실패, Drain2 동시 전송 실패. 별도 DrainPair2 확인 중, live8 유지.

- 23:19 KST · [무음 검사 병행](research/gd13my-hardware-acceleration/oasis90/VIDEO92.md) 준비 완료. 다음 bt-ready 수신기에서 실제 첫 음성 확인 필요. live8 연결 유지.

- 23:11 KST · [live8 실폰 검산](research/gd13my-hardware-acceleration/oasis90/VIDEO92.md) 복구 이후 154/154 동시 신호, 지도 이동 첫 변화 120·138ms. 사용 창 유지. 가상폰 두 동기 모드 종료 시 오디오 꼬리 검증 실패 조사 중.

- 23:04 KST · live7 AA 3385.595초 후 종료. 이전 창 정상 종료 확인 후 live8 PC50 bt-ready 준비. [최근 상태와 관측](research/gd13my-hardware-acceleration/oasis90/VIDEO92.md). 기존 사용자 창 중복 실행 금지.

- 22:52 KST · [PendingUY1 결과](research/gd13my-hardware-acceleration/oasis90/COLOR92.md). 42/66/12 종료와 화면 대조 통과. 다음 비교는 실폰의 동기 영상 처리 순서에 맞춘 가상폰 PendingSync1이다. live7 보존.

- 22:48 KST · [PC 색상 변환 비교](research/gd13my-hardware-acceleration/oasis90/COLOR92.md). BGRA 연산 대조 통과, 가상 CE에서 PendingColor1 적용 검사 실패. PendingUY1은 별도 합성 CE 시험 중이다. live7 및 원본 유지.

- 22:43 KST · [실폰 장시간 대기 뒤 BT 재생](research/gd13my-hardware-acceleration/oasis90/VIDEO92.md) TMAP 두 번, 중지·재개 후 동시 출력 113/113. 6.00초 표본 1회로 연속 기록 검사 실패. 실폰 AA 연결은 유지한다.

- 22:28 KST · [PC50 초기 지연](research/gd13my-hardware-acceleration/oasis90/FAULT92.md) 가상 30.715초 실패, Fast 기준 7장 일치. [I420 복사](research/gd13my-hardware-acceleration/oasis90/VIDEO92.md)는 이득 미확인. live7 실폰 창 유지.

- 22:18 KST · [PC ARM 예외 진입](research/gd13my-hardware-acceleration/oasis90/FAULT92.md). PendingEntry1 42/66/12 및 종단 검산 통과. alone89mapEntry921에서 기존 홈·FM·지도 시간 제한과 PNG 확인 중. 실폰은 live7 유지.

- 22:14 KST · [다음 bt-ready 창 종료 사유](research/gd13my-hardware-acceleration/oasis90/VIDEO92.md). PC 전용 why92 분류 13개와 별도 COW 검증. 현재 실폰 창은 이전 external91이므로 재기동 없이 유지한다.

- 22:10 KST · [실폰 AA PC 인계 완료](research/gd13my-hardware-acceleration/oasis90/VIDEO92.md). 이전 실폰 창은 투사 비정상 해제 확인 뒤 정상 종료했고 현재 21:15 기동한 bt-ready 하나만 실폰을 점유한다. live7.out, meter7-1.out, sig8.out, sig9.out. 사용자 창 유지.

- 21:56 KST · [같은 CPU 대조](research/gd13my-hardware-acceleration/oasis90/REJOIN92.md). Pending4의 37번 피크 32329. 기존 코드도 추가 급락이 없어 Gap2 승격 보류. Workspace/astra92/idle1.out에서 단독 COW 대기 시험 진행 중.

- 21:54 KST · [12번 BT 출력 상태](research/gd13my-hardware-acceleration/oasis90/SINK92.md) 새 창은 연결과 최근 신호를 구분한다. 기존 실폰과 대기 창을 종료하지 않았다. AAC 회귀 86건, 뷰어·음향 31건과 별도 Tk 시험 통과.

- 21:48 KST · [AAC 재합류 후보](research/gd13my-hardware-acceleration/oasis90/REJOIN92.md). 가상 CE Gap2에서 37번 출력 피크 15→26756. 0·35 표식은 여전히 불검출. testRejoin 회귀 후 4개 코어 대조 Pending4 자동 대기 중. 기존 폰 연결·두 창을 유지한다.

- 21:29 KST · [두 창 동시 측정](research/gd13my-hardware-acceleration/oasis90/SPEED.md). 대기 창만 효율 코어로 분리하면 실폰 정지 TMAP 평균 0.283→0.415배속. 현재 양쪽 창 유지.

- 21:20 KST · [bt-ready와 실제 PC50 홈](research/gd13my-hardware-acceleration/oasis90/VIDEO92.md). 왼쪽 실폰 투사, 오른쪽 준비 창. 기존 USB 잠금 거절을 직접 확인했다. 실폰 정상 인계 전까지 기존 연결을 유지한다.

- 21:06 KST · [PC50 ARM 관측](research/gd13my-hardware-acceleration/oasis90/FAULT92.md) Walk921은 내비 253.432초. Python 7장 일치, Fast 대비 FM 2픽셀 차이, 최초 홈 지연 실패 유지. 실폰 창 유지.

- OASIS 90 · PC 전용 선택 경로 [bt-fast](research/gd13my-hardware-acceleration/oasis90/VIDEO92.md). 기존 PC50 실폰 창 유지, 정상 전환 전까지 중복 실행 금지. CE 합성 42장 일치, UTC 거절 1건, AAC 버스 후속 필요.

- OASIS 90 · 12월 29일 20:54 KST. 실폰 AA 유지 상태에서 BT 재연결 2회, 수동·조건부 복구 후 각각 95/95, 112/112 출력 동시 확인. [재검산과 범위](research/gd13my-hardware-acceleration/oasis90/SINK92.md). 기존 실폰 창과 E: 유지.

- 2026-12-29 20:34 KST · [AA 재시도 안내](research/gd13my-hardware-acceleration/oasis90/SINK92.md). USB 부착 후 응답 지연과 명시적 버전 실패를 구분한다. 기존 사용자 창은 유지했다. 54건 회귀 통과.

- 2026-12-29 20:32 KST · [ARM 예외 처리 시험](research/gd13my-hardware-acceleration/oasis90/FAULT92.md). Fault921 초기 표시 실패 유지. mtls89p92fault1 5종 검사 통과. 별도 PC 전용 코덱 mtls89p92video1 시험은 Workspace/astra92/video1.out과 p92video1.err 확인. 실폰 PID 35000 유지.

- 2026-12-29 20:16 KST · [Windows BT 소리 복구](research/gd13my-hardware-acceleration/oasis90/SINK92.md). 17시 PC50 PID 35000 창과 수신기 유지. 같은 창에서 AA 재연결 후 무음이던 일치 세션의 출력 복구. 두 번 일시정지·재개, 이후 136.257초 114/114 출력과 TMAP 조작 확인. 현재 창은 재생 중 `OASIS90.cmd sound`, 다음 4번 창은 소리 복구. 별도 PC50 Sample921은 최초 지연으로 실패. E·차량·물리 DSP HOLD. 사용자 종료 지시 전 계속.

- 2026-12-29 17:14 KST · [실폰 후속 결과](research/gd13my-hardware-acceleration/oasis90/BT91.md) · [측정](research/gd13my-hardware-acceleration/oasis90/verify91.json). 16시 창 두 개는 정상 종료했고 17시 02분 사용자 창 PID 35000, live6.out, 4번 bt-pcm 유지. USB 1-1과 실폰 자동 시험 분리. 106개 재생 표본에서 폰 재생자·포커스 활성, Windows 피크 0. AA 연결을 유지한 BT 수신기 재연결 성공, 무음은 남음. 약 131초 동안 영상 140장, CE 0.314배. Tk 재사용 적용. 별도 Dispatch는 첫 홈 시간 실패로 연구에만 유지한다. E 드라이브의 Gate 0 보존. 실기·설치용 매체 보류.

- 2026-12-29 16:31 KST · [실폰 A2DP 재생과 TMAP 동시 조작](research/gd13my-hardware-acceleration/oasis90/BT91.md). 사용자 승인 후 15시 창 정상 종료. PC50 bt-pcm 창 16:19 기동, 4번 기본. AA 재생 버튼에서 실제 출력 139.663초 확인. 이번 디버깅에 필요한 경우만 정상 재기동 허용, 마지막 창 유지. E:는 실기 가능 상태 전에는 초기화 및 설치 매체 작성 보류.

- 2026-12-29 15:54 KST · [OASIS 90 결과](research/gd13my-hardware-acceleration/oasis90/REPORT.md) · [35개](research/gd13my-hardware-acceleration/oasis90/FEATURES.md) · [다음 과제](NEXT_TASKS.md). 9f3ff50c에서 재개했다. **사용 중인 4번 순정 BT 실폰 창은 입력·종료·재기동 및 USB 재점유 금지**. 15시 17분 기동 PID 9892의 3번째 투사가 21분 이상 유지됐다. 실행 중인 실폰 창은 휘발성이며 최신 표시·로그 변경은 다음 실행부터 적용한다. 별도 CE 관측은 종료했다. 자원 표본 수집기는 1,200회 후 자체 종료한다. D 30.59 GiB. 원본과 차량 HOLD 유지.

- 2026-12-29 15:18 KST · [OASIS 90 실폰 창](research/gd13my-hardware-acceleration/oasis90/README.md). 이전 창 종료 승인 후 4번 순정 BT로 재기동했다. 실폰은 자동 시험과 분리한다. 원본, 복구 자료 및 차량 HOLD 유지.

- 2026-12-29 · [OASIS 90 직접 조작 창과 저장소](research/gd13my-hardware-acceleration/oasis90/README.md). 사용자 전용 PC50 창에 입력·종료 금지. 시험은 별도 COW. 89 원본과 차량 HOLD 유지.

- 2026-12-29 07:57 KST · [OASIS 89 최종 결과](research/gd13my-hardware-acceleration/oasis89/REPORT.md) · [35개 진행표](research/gd13my-hardware-acceleration/oasis89/FEATURES.md) · [다음 과제](NEXT_TASKS.md). 03:46 재개 후 가상 시험과 원장 대조를 마쳤다. A009·A010 PC 보관본 각 44개 파일과 순정 APP 쌍 일치, D 14.13GiB. 진행 중인 시험 없음. 로컬 보관본은 유지하며 차량, 실물 USB와 물리 DSP는 HOLD. 현재 브랜치의 최신 HEAD와 이 문서를 기준으로 이어간다.

- 07:54 KST · [검증 결과](research/gd13my-hardware-acceleration/oasis89/REPORT.md) 최종 단위·회귀 118+103건 통과. 종료된 PC 관측과 보고서 검산 완료. CE 시간 실패, 실폰과 차량 적용 보류를 유지했다.

- 07:51 KST · [역순 비교](research/gd13my-hardware-acceleration/oasis89/growth20.json) 전체 조합 464.422→352.891 CPU초, 491.379→376.977 경과초. 첫 조합 재검산 22.44%·21.78% 감소. 07:41 시작한 마지막 가상 시험은 07:49 종료했다. 새 부팅 없이 증거 대조 완료.

- 07:42 KST · [레지스터 비용 분리](research/gd13my-hardware-acceleration/oasis89/cells20.json) CPU 7.45%, 경과 7.28% 감소. 마지막 RepeatPlain은 07:41:13 KST에 시작했다. 현재 관찰 뒤 신규 긴 시험 없이 검산 및 인계한다.

- 07:34 KST · [직렬 대조](research/gd13my-hardware-acceleration/oasis89/suffix20.json) CPU 360.203→352.891초, 화면·입력 불일치 0건. CacheOnly 후 RepeatPlain 예정. [개발 결과](research/gd13my-hardware-acceleration/oasis89/REPORT.md)와 번호 35개 대조 완료.

- 07:27 KST · [Tail 전체 검산](research/gd13my-hardware-acceleration/oasis89/historical20.json) 이전 PublishFast 대비 화면·IRQ·입력·직렬 불일치 0건. 새 실행의 CPU가 이전보다 커 동시간대 역순 비교 필요. RepeatFast 진행 중.

- 07:19 KST · [PC50 FM 왕복](research/gd13my-hardware-acceleration/oasis89/alone89mapStation5.json) 홈 3회·지도 2회 각각 PNG 동일, 설정 일치. 첫 카드 31.227초로 전체 실패. 설정·음향 ARM 103건 통과. Tail → RepeatFast → CacheOnly → RepeatPlain PC 대조 진행 중.

- 07:16 KST · 89 관련 114개 단위 시험 통과. 흰 사각형을 AA 복귀로 간주하던 시험을 바로잡고 실제 CE 버튼과 1비트 손상 검사를 추가했다. PC50과 전체 ARM 회귀 진행 중.

- 07:14 KST · [PC51 표출 4장](research/gd13my-hardware-acceleration/oasis89/FEATURES.md) 한글·기호·긴 제목·USB 오류와 설정 전체 일치 확인. 초기 28.003초로 시간 판정 실패. Station5와 ARM 회귀 중.

- 07:08 KST · [Station4](research/gd13my-hardware-acceleration/oasis89/alone89mapStation4.json) 설정 두 바이트 차이, Samples1 내비 미진입. 독립 지도 시험과 같은 모드 2 실행 보조로 PC51 Samples2와 PC50 Station5 진행 중. 다음은 PC 성능 역순 비교.

- 06:55 KST · PC50 Station4는 초기 비활성 LCD로 시간 초과. 추가 수집은 진단용. 별도 PC51부터는 순정 내비 응답 기준으로 관찰하며 설정 8,118 B 직접 비교와 16초 한계 유지.

- 06:50 KST · [PC ARM 128회 재개방](research/gd13my-hardware-acceleration/oasis89/reopen89.json) 256장 비교, 버퍼 224/224 반납. SW 최초 사용 후 4MiB 고정, DLL 분리 후 0건. 독립 FM 시험 계속.

- 06:46 KST · [여섯 경로 검산](research/gd13my-hardware-acceleration/oasis89/restored89-camera.json) 정상 복원 두 건 모두 674번 읽기 중 FAT 89개 섹터, #19·21 첫 8쌍 실패. 세 장의 순정 PNG 해시 일치. Station1은 시험 이벤트 이름 충돌로 부팅 전 중단. 분리한 Station2에서 PC50 부팅 중.

- 06:40 KST · [가상 정상 복원 후](research/gd13my-hardware-acceleration/oasis89/compare89syncRefFirstUndo.json) 최초 완성 #19, 3.785초, FAT 89개 섹터. 순정 PNG 일치와 안전 판정 분리. 같은 입력의 RefUndo 진행 중.

- 06:33 KST · 현재 RefFirstUndo 진행 중. RefUndo 완료 후 Workspace/astra89/watch89-home.ps1에 -Profiles @("Station1","Samples1")로 독립 가상 화면을 수집한다. 별도 성능 프로필은 Tail, RepeatFast, CacheOnly, RepeatPlain 순서다. 07:45 이후 신규 장시간 시험 금지.

- 06:32 KST · [직렬 처리](research/gd13my-hardware-acceleration/oasis89/tailpreview89.json) 256개 길이×6회, 반환값 일치. 712.61→31.46ms는 PC 직렬 처리만 해당. 20M 전체 CE 검증은 별도 예정.

- 06:30 KST · PC51 표출 전용 빌드 해시·PC44 대조 완료. RefUndo 후에 가상 전화 없는 PC50 Station1 및 PC51 Samples1이 남음. PC50에는 예시나 추가 타이머 무효화 없음.

- 06:30 KST · [RefFirst](research/gd13my-hardware-acceleration/oasis89/CAMERA.md) #4에서 첫 8쌍은 통과했으나 RefSelect보다 전체 완성이 72.0ms 늦음. 복원 후 같은 조건으로 RefFirstUndo 관찰 중.

- 06:25 KST · [PC50 미디어 카드](research/gd13my-hardware-acceleration/oasis89/FEATURES.md) ARM 12개 입력 검증. 재현 파일 player89.pc. 순정 FM과 지도 왕복, 별도 표시 표본은 아직 검증 전.

- 06:21 KST · [FM1+AA 시각 오류](research/gd13my-hardware-acceleration/oasis89/fm89-clock.json) 발생 즉시 종료. 홈의 FM1 카드는 일치. RefFirst → RefFirstUndo → RefUndo 20M 가상 후방 대조 중.

- 06:15 KST · [AAC 양보 실험](research/gd13my-hardware-acceleration/oasis89/response89-yield.json) p16·17 각 42/42 및 종료, 같은 세션 최대 표식 간격 172.2→139.32ms. 기본 입력의 영상·재개 악화로 최종 적용 보류. mtls89renderTouchFM1 실제 CE 소스 전환 진행.

- 06:04 KST · [p14·15 작업자 시각](research/gd13my-hardware-acceleration/oasis89/response89-edges.json) 계측·입력·표식 및 DMA 대조 완료. 앱 갱신 뒤 증거 보존. 성공한 AAC 전달 한 번에만 양보하는 p16 기본 입력 시험 중. D 여유 14.18 GiB.

- 05:51 KST · [PC49 설정·장치 카드](research/gd13my-hardware-acceleration/oasis89/sound89.json) 홈 진입 후 마지막 STOP 전후 AA 미점유. 순정 NAVI VOLUME 10 첫 프레임 중첩을 5회 전체 해시로 확인. #12 부분 유지. mtls89p14·15 합성 AAC 기상 구간 분리 중.

- 05:43 KST · [PC ARM 회귀](research/gd13my-hardware-acceleration/oasis89/arena89-regression.json) 제출 12, 반납 16, 전체 스트림 검사 통과. PC49 첫 표식 실패 사진은 순정 NAVI VOLUME 10 중첩. 홈에서 오디오 출력 반납 전후를 보는 mtls89renderTouchAudioLive1 진행.

- 05:37 KST · [24번 PC44 홈 경유](research/gd13my-hardware-acceleration/oasis89/FEATURES.md) 순정 슬롯의 중지·재개 실화면과 하위 입력 직접 검증. 다른 경로와의 픽셀 수·PC7 로그 대조는 불일치로 보존. 지정 PC 범위 7개. PC49 가상 홈 음향 장치 표시 시험 중.

- 05:27 KST · [22번 키·터치 검증](research/gd13my-hardware-acceleration/oasis89/sessions89.json) PC48 stages 2건 통과, pending 2건 첫 표식 불합격. 35개 중 지정 PC 범위 6개. 24번 홈→마이 메뉴 실제 조작은 ready85menupaint87quick89a 진행 중.

- 05:13 KST · PC48 [첫 키 왕복](research/gd13my-hardware-acceleration/oasis89/mtls89renderKeysSession1-rejected.json)은 지도와 홈 단추 복원 및 세션 재개·종료 관측. 첫 ACK 표식으로 전체 불합격. mtls89renderTouchSession1 별도 시험 중. D 여유 14.22 GiB.

- 05:07 KST · [Publish와 PublishFast](research/gd13my-hardware-acceleration/oasis89/publish20.json) 전 관측 일치, 한 쌍의 CPU 300.031→225.750초. 후진 첫 완성 #4 +74,720틱 불변. PC48 세션 기록과 29건 ARM·호스트 검사 후 실제 CE 키 전환 중.

- 04:56 KST · [22번 PC46](research/gd13my-hardware-acceleration/oasis89/FEATURES.md) 실제 178회 거부가 좌표 검사 이전에 발생. 세션 생성 시점의 소유자 기록과 대조 필요. PC47 ARM 경계만 확인. Publish 비교 부팅 중.

- 04:52 KST · [Cadence 대조](research/gd13my-hardware-acceleration/oasis89/CAMERA.md) 2,466회 중 직전 화면 1회 잔류로 불일치. 후진 검정 유지. Publish 쌍의 파일 교체 검사 준비. PC46 첫 NAVI 지도에 홈 단추 누락, mtls89renderSplit1에서 검사 지점 별도 계수 중. 원본·차량 HOLD 유지.

- 04:33 KST · Serial/SerialCells 전체 비교는 numbers=60/54로 실패. 다음은 check89_sync Cadence 및 CadenceFast, check89_invariance cadence로 화면 발행 순서도 대조한다.

- 04:28 KST · [PC46](research/gd13my-hardware-acceleration/oasis89/FEATURES.md) ARM 및 메모리 사전 검사 통과. mtls89map2의 창 불일치 177개와 첫 영상 표식 실패 보존. 다음은 check89_renderer mtls89renderKeys1 pending 및 check89_return. 정상 키 복귀와 홈 터치는 별도 검증한다.

- 04:16 KST · Grouped/Tables/Scalars 전체 동등성 불일치 보존. [표](research/gd13my-hardware-acceleration/oasis89/CAMERA.md). Serial 및 SerialCells는 별도 부팅. 기존 뷰어는 mtls89map2를 따라간다.

- 04:09 KST · Reference/Grouped 입력 시점과 IRQ·LCD 불일치. [Serial 대조 설계](research/gd13my-hardware-acceleration/oasis89/CAMERA.md). 기존 시험 보존, UART와 준비 틱을 포함해 별도 비교한다.

- 04:04 KST · PC Writes 및 Registers 후보, IRQ·입력 16건 통과. Reference부터 단독 부팅·출력 동등성 시험을 진행 중이다. 기존 판정과 별도로 check89_invariance에서 전체 일치 확인 전 기본값 변경 금지.

- 04:01 KST · [mtls89map1](research/gd13my-hardware-acceleration/oasis89/mtls89map1-route.json) 전경 지도·안전·투사 창 각 177회인데 질의 응답 0. 다음은 새 이름으로 check89_display mtls89map2 pending, check89_map_report mtls89map2 순서. 동일 세션·완성 지도·종료 기준 유지.

- 03:58 KST · lease89arena 오류 응답 13건 ARM 검증. [근거](research/gd13my-hardware-acceleration/oasis89/DSP.md). 기존 반환·제출·전체 스트림은 후보 이름을 명시해 별도 검증한다.

- 03:56 KST · [89 재개](research/gd13my-hardware-acceleration/oasis89/README.md). first89 정상 복원 검산 119개, #3642 중단은 FAT 959/969 불일치 잔존. RefBasic #7 첫 8쌍 통과, 첫 검정 P0 유지. 별도 CPU 대조는 Reference → Grouped → Tables → Scalars 순서다.

## OASIS 89 · 실제 순정 메뉴 연속 복원 및 후방 대조

- 02:19 KST · factory89 #3641 가상 부팅에서 119개·두 FAT 일치에도 496,128 B 미연결. PC 단계 대조 41건 통과, Gate 0 USB 미변경.

- 02:16 KST · RefStock 기준선, 10건 ARM 읽기·복귀 검사 저장. Reference, Grouped, Tables, Scalars는 동일 입력·IRQ·화면과 함께 성능 대조할 것.

- 02:10 KST · first89 설치 적용 및 대조 완료. 정상 복원 원장과 후방 검증은 별도로 진행. #13·14 위험 존속.

- 02:10 KST · 후진 26M 기준·직접 복사 모두 최초 8쌍 실패. pair26 R 오차 10틱 및 camera.png 불일치로 20M 결과 확장 금지.

- 02:00 KST · 주소 변환은 Tables, 예외 그룹은 Grouped, 원본은 Reference로 분리. 기존 불일치 음성 대조 유지.

- 01:57 KST · alone89map1 홈→지도→홈→지도 동작 확인. base-map 57픽셀 차이는 보존했다. 다음은 활성 세션 관측 mtls89map1 pending.

- 01:56 KST · lease89submit으로 조립 충돌 시험과 기존 ARM 스트림 회귀 완료. DMB 동시 접근은 PC에서 거부를 모의했다.

- 01:54 KST · PaintControl/Direct 실입력 3개 동일. 첫 DMA→완성 13,108 → 9,962틱. 다른 전환 위상에서 안전성 대조 필요.

- 01:53 KST · lease89submit ARM 12건 모두 충돌 증거·두 매핑 보존, 정수 SW 재개방 일치. 물리 제출 차단 유지.

- 01:51 KST · nav1는 정상 종료로 집계 금지. 미연결 전체 지도와 PC44 활성 세션의 표시 허용 분기를 별도로 검증한다.

- 01:43 KST · 이벤트 경계 관측은 retire edge / heldedge 전용. CE 부팅 도중 다른 고부하 시험과 인증 중첩 금지. nav1의 최종 계측 검증 실패는 별도 기록한다.

- 01:39 KST · PaintControl/Direct 가상 시험 전용 동일 배치. mtls89nav1 정상 제한 종료 후 순서대로 실행한다. 설치 후보 불변.

- 01:35 KST · mtls89nav1 첫 번째 전환은 도달, 지도 아이콘 불일치로 2차 키 미발행. 다음 진단은 check89_display 전용.

- 01:31 KST · RefSelect #4의 미완성 합성은 기본면 복사 중임을 확인. 신규 직접 복사 후보는 가상 CE 한정.

- 01:21 KST · syncSelect 조기 입력 미성립. RefStock·RefSelect 등 순정 기준 조작과 DMA 비교 준비, 기존 판정 유지.

- 01:20 KST · p12·13 양쪽 정상 종료. 가상 IN 조건에 따른 영상·음향 지연과 DMA 출력 기록. 실폰 판정 보류.

- 01:19 KST · ARM 예외 읽기 호출을 PC 전용으로 분리했다. 전체 CE 대조는 별도 진행한다.

- 01:12 KST · select89 정상 메뉴 두 번과 콜드 부팅, 보존 107개 무접촉 확인. restore #117~198은 미완료. 물리 승인 보류.

- 01:07 KST · syncHold/Path 첫 3개 입력 동일. 4번째 99,195키만 반영, 원인 분리 계속. 5,586개 호스트 표본으로 호출 비용 조사.

- 01:02 KST · 관리자 백업 단독 + 일반 APP 진입 때 유일 사본 삭제 가능성을 ARM 분기로 확인. 운영 도구 소스 경고 강화. 절전·장치 장애의 일반화 금지.

- 00:56 KST · syncHold 동의 6,748,686틱. 기존 게스트 타이머는 원본 유지. Host observer는 선택한 PC 시험에만 사용. 카메라 판정은 종료 기록 대조 전 보류.

- 00:54 KST · hold20과 path20 동등성 실패 보존. 뷰어 폴링과 실제 사용자 입력을 분리한 별도 대조 필요. 소유자+메시지 4일 때만 창 이동 시간 귀속.

- 00:44 KST · first89 PC 대조 준비. 기존 select89 복원 종료 후 별도 환경에서 --priority. 물리 매체 작성 금지.

- 00:41 KST · 개선형 설치 완료, restore-prepared 진행 중. 관리자 공백 77개 경계 확인. 동일 18개 중 앞 두 파일 순서를 바꾼 대조 후보를 별도로 준비.

- 00:36 KST · 13·14번 중단 시험은 FAULT에서 정지. 14번의 자동 관리자 이름 회복을 확인했지만 정상 기동 불가. 반복 금지. 개선형 적용 후 107개 체인 보존 확인.

- 00:30 KST · 정상 관리자 교체 구간 분석 완료. 두 FAT 미완성은 표식 삭제 후 21건과 별개다. 개선형 18개 설치 준비 검증 후 적용 중.

- 00:26 KST · PC 수신 소유권 검증과 125개 회귀 확인. 실폰 성능은 미판정. 개선형 1,988번째 READ10 통과, 매체와 파일 검증은 별도 진행.

- 00:20 KST · NAVI 왕복용 check89_navikey mtls89nav1은 입력기 검사 완료, 새 CE 시험 대기. 기존 동작 등급 유지.

- 00:16 KST · PC 전용 VID_CLEANUP 도중 늦은 기록 2건 모두 두 버퍼 보존, SW 재개방. 정상·기존 주입 14건 동일. 개선형 설치 준비 계속.

- 00:13 KST · 선택형 개선 후보 단독 실행 중. 완료 후 PC 가상 mTLS stages/pending 비교와 ARM 시각 교차 확인. p11은 인증 전 중단해 제외.

- 00:09 KST · 기본형 12/6 연속 콜드 검증 완료. 물리 적용 HOLD. enhanced89selectW 단독 진행 중, 기존 A 및 기본형 보존. 후방 추적은 재부팅 자료에서 별도 확인.

- 00:06 KST · 기본형 순정 관리자 복원 적용 119, 보존 113개 쓰기·체인 변경 없음. 표식 변조 42건 거부. 콜드 부팅 확인 중.

- 00:02 KST · 가상 준비 단계 시간 검산 추가. 창 전송 준비 완료 후 python -m check89_progress select 및 slim을 각 보고서에 적용한다.

- 12/29 00:00 KST · 12월 29일. 기본형 가상 복원 준비 중. 신규 후방 시험에서는 check89_live의 trace 및 path를 사용하고 기존 상태와 첫 8쌍을 독립 대조한다.

- 23:53 KST · PC STREAM23에서 복사 중 완료 순번 변경 2건 수정, 12건 격리·SW 재개방, 정상 2건 반환. 물리 펜스 아님. 기본형 복원 진행 중.

- 23:47 KST · 개선형 준비 2건 호스트 한계. 새 selectW와 slimW는 순차 실행, 원본 A와 기본형 순정 메뉴 복원 보존.

- 23:43 KST · p11 가상 CE UTC 오류. 서비스 검색 전 실패로 IN 보류 효과 미판정. 호스트 부하를 줄이고 동일 시각 관측을 넣은 별도 대조 필요.

- 23:41 KST · 전체 기본면 및 영상 번호로 최초 완성 판정. hold20 기존 보조 집계 4→5번으로 정정, 원본 보존. 후방 P0 진행 중.

- 23:34 KST · selectA 준비 3,000초 한도에서 실패. 동일 이미지와 한도, 가상 USB 응답만 참조 방식으로 변경한 selectW는 동시 실행 수를 낮춘 뒤 check89_factory_cycle --enhanced로 실행.

- 23:29 KST · 기본형 복원 입력은 base89factoryUI를 사용. 기존 base89factoryA의 restore-prepared는 내비 설정에 들어간 실패 증거로 격리. 전체 복원 미판정.

- 23:27 KST · 가상 복원 감시기 VFAT 이름 짝·삭제 범위 강화. 정상 2건 각 113명령·5,687클러스터 유지. .061 원본 미변경.

- 23:23 KST · mtls89p10 가상 CE 계측 9,013건, 빈 IN 1,248건. pending 모드 단위 3건 통과. 동일 게스트에서 별도 대조 예정.

- 23:12 KST · retire 후보 ARM 이전 슬롯 재발행 2→0, 가상 CE 정상 종료. IN 뒤 114,940틱의 분해를 mtls89p10에서 별도 수집 중.

- 23:08 KST · 부팅 순서 실험 26M 조건 통과, 20M 조건에서 420→423행 부분 합성. 설치형 기본형도 #8이라 실패. 세 경우 각 128개 시점 원 보존.

- 22:58 KST · slim89cycle(압축형), select89cycle(개선형) 설치 준비와 factory89restore(기본형) 복원 준비, gc89factory 및 gc89hold20 관측 진행. 중복 기동 금지.

- 22:53 KST · 부팅 순서 대조 완료. GC 원본·복원·후방 우선·부팅 순 4건 저장. factory89 설치 후 후방 실험과 두 순정 메뉴 시험 진행 중.

- 22:52 KST · factory89safe의 PNG 인코딩 차이 해결. factory89restore가 기존 검증 저널에서 이어서 실행 중이며 113개 중간 변경 0건, 마커 뒤 21건 확인.

- 22:42 KST · 기본형 12/6과 개선형 18/12 각각 가상 설치 중. factory89safe와 select89cycle 재실행 금지. 기존 후보·실물 매체 보존.

- 22:38 KST · 가상 CE gFile 관측기와 원본/압축 대조 저장. 72장 중 61장은 더 느려 카메라 우선 및 부팅 접근 순서 실험을 분리.

- 22:30 KST · 14/118 가상 CE 완주, 119개 복원·설정 유지·표식 없음. pipeline-fat-validation의 해시 일치·비공유·미사용 중복 두 개만 정리해 514 MiB 확보.

- 22:26 KST · PC DSP 작업자 오류가 ARM 인수 도중 정상 완료로 바뀌던 결함 수정. 4건 격리 및 20개 결과 일치. 물리 제출 HOLD.

- 22:22 KST · 순정 gFile + zlib ARM에서 AV 646개 일치. 압축형 최고 임시 메모리 및 GDI NULL 성공 반환 문제로 PC 격리 유지.

- 22:13 KST · AV 646개 차분 2,547,485 B. ARM 해제·할당 검증 통과. 설치용 파일과 기존 후보 변경 없음.

- 22:12 KST · 가상 CE p7·p8의 종료 및 SAF→DMA 검증 완료. IRQ 묶음 최적화는 기본 경로에 채택하지 않음.

- 22:02 KST · 첫 7건에서 별도 취약 구간 확인. 설치·복원 네 실행의 메모리 재생 완료. 현장 수동 복구 금지 유지.

- 21:56 KST · gain89sync·plane 종료, 미결 호출 0. 동기 감쇠 7개를 순정 재시작 경로로 연결. factory89safe 설치와 delta89continue 복원 진행 중.

- 21:54 KST · factory89safe 준비 시작. factory89cycle 미기동 보존. delta89continue는 독립 기존 14/118 복원 중. gain89sync 완료, gain89plane 진행.

- 21:46 KST · factoryB 실제 기본형 LCD와 AA 진입 성공. factoryA 예약 터치·GDI 폴백 실패 보존. 다음은 12/6 PC 전용 축소 쌍.

- 21:43 KST · SAF ARM 검증 완료. delta89continue는 복원 준비, fac89ceB는 LCD 시그니처 검증 중.

- 21:35 KST · bus89sync·bus89plane 종료. 관측 8/68 대 0/68. .061 SAF 상태 전이 검증 필요. 음악 ACK와 영상 ACK 상충 유지.

- 21:31 KST · factory89arm 첫 실패는 시험기 중복 가져오기 처리. factory89slots 재검증 통과, CE 메뉴 입력·AA 개시 확인은 별도.

- 21:31 KST · deltaFirst26 가상 후방 관측 완료. delta89runB는 순정 메뉴 참조가 잘못 지정된 첫 부팅 시험. 종료 확인 후 check89_minimal --from-applied를 새 작업 폴더에서만 실행.

- 21:16 KST · delta89runB 적용 완료. delta89keep 111개 보호 및 끝 21명령 고정. 부팅·복원은 원 프로세스로 계속 추적.

- 21:15 KST · mtls89p1/p2 종료·표식 검사 완료. 누락 위치 127·255 및 동기 DMA 손실 원인 분리 필요. delta89runB 설치 적용 중.

- 21:10 KST · cursor89B 첫 전체 34번. 호출 진입 차이 94,649틱, 호출 구간은 오히려 28틱 짧다. pilot89sync 및 delta89runB 실행 중.

- 21:05 KST · wire / lead / plane의 인증 가상 세션과 ARM 등 19개 검증. 단말 미사용. 다음은 고유 AAC 구간과 실제 표시를 대조한다. delta89runB·cursor89B 계속. NumPy 2.5.5를 Workspace/astra89/numeric89에만 설치.

- 21:02 KST · cursor89A 첫 8쌍 통과, 앞선 동일 설치판 실패는 유지. cursor89B·trace89plane·delta89runB 진행. lead는 읽기 중첩 확인, 음악 ACK 악화로 기본 전환 보류.

- 20:54 KST · trace89wire 정상 종료. 121개 전수 대조. cursor89A는 신규 DDI 복사 커서 추적, delta89runB 동시 진행 중. 중복 시작 금지.

- 20:50 KST · 기존 IRQ 조회/독립 임시 공간 ARM 8,192쌍 통과. 가상 CE 두 실행은 모두 정상 종료, 동일 길이 입력에서 PCM 구간별 검산 완료. USB 경계 추가 관측 중.

- 20:49 KST · 기존 기본형 111개 중 체인 110개 이동 확인. delta89runB 실제 설치 준비 중, 새로 시작 금지. mix89cell 종료, trace89wire 분리 계측 시작.

- 20:44 KST · ring89와 transfer89 대조 완료. 비동기·표면·IRQ 82건 통과. delta89runB 진행, mix89phase 4구간 reset별 정확히 326,006프레임, mix89cell 실행 중.

- 20:38 KST · delta89build 종료. 첫 사전 용량식의 전 파일 이중 합산 거부 후 88 순차 교체+관리자 967 추가, FAT 안전선 동일. delta89runB(-m check89_minimal) 가동. 기존 폴더 재시작 금지. mix89b 초기 ASC 누락은 1장 후 1,250초 시간 초과, 재시도 금지.

- 20:34 KST · dump89obs/guard 종료. 두 부팅 모두 실패 보존. 425,585틱 덤프 동안 W1C 0건. 독립 대조로 해제 뒤 1,972,043틱이 남아 별도 조사한다. 기존 후방 판정과 순정 파일 불변.

- 20:33 KST · mtls89e exact 완료. DMA 환산의 두 프레임 차이는 reset별 구간 분석이 남는다. dump89guard 종료 후 check89_overlap으로 실제 IST/해제 지연 비교 중.

- 20:28 KST · check89_guest mtls89c reference 및 mtls89d packed 종료, check89_closed 재검사. PC용 파일 전용 exact와 BT 예외 계측 대조 진행. 기존 생산 바이너리·인증·물리 장치는 미변경.

- 20:21 KST · check89_irqgap으로 조기 R의 INTC·카메라 IST 분리. 덤프와의 중첩을 추적하는 dump89obs 및 scratch의 mix89b(첫 구성 누락 음성 대조), mix89c 확인. 입력·타이머·카메라 기준 불변. 새 dump89 실험은 가설 판별 전용이다.

- 20:18 KST · check89_menu로 PC43·44 대조 및 0x2744, 0x2735 교차 조건 확인. 24번은 부분 유지. mix89b에서 시험 송신기의 ASC 누락으로 첫 DATA가 거부됐다. 최초 START에 11 90과 단일 ACK를 반영한 mix89c를 확인한다. ist89a는 부팅 실패의 대기 구간 원장으로만 사용한다.

- 20:14 KST · 별도 SW88 임시 시험 프로필의 빌드와 음성 조건 검증 4건 통과. Workspace/astra89/mix89b, cause89b, ist89a 확인 후 진행한다. 첫 mix89a의 RAM 파일 자르기 오류는 같은 크기 덮어쓰기로 수정했다. 물리 장치나 배포 후보에는 변경이 없다.

- 20:04 KST · [정상 복원 34번 완성 및 조기 R 실패](research/gd13my-hardware-acceleration/oasis89/CAMERA.md). early20은 129개 W1C 공백으로 실패. stall89a는 새 INTC/CPU 관측 전용이며 실패 시에도 Workspace/astra62/compare89stallA/stall89.json에서 IRQ 마스크와 CPU를 분리한다. cause89a는 PC44 입력 관찰 중. 재실행 전 두 작업의 out·err와 프로세스 확인.

- 19:54 KST · 새 설치판 실제 순정 복원 119개 및 7개 저널 확인. check89_cycle의 별칭 처리 수정. shift20은 236개 모두 일치, 전체 완성 43번. 다음은 compare89normalR26, compare89early20의 check89_camera, check89_seek, check89_phase. normalR26은 check89_panel도 실행한다. 중복 기동 금지.

- 19:24 KST · normalB26과 normalE26의 두 합성기 검산 및 기본형 DISPC 패널 레지스터 수집 완료. 진행 중인 Workspace/astra89/shift20 (compare89shift20) 종료 후 PYTHONPATH=tools;tests;src로 python -m check89_camera compare89shift20 → check89_seek compare89shift20 → check89_extent → check89_phase compare89shift20. 236섹터 가설, 실측 전. install89는 19:24에 restore-prepared 159M/206M, 이 단계 뒤 적용과 콜드까지 자동 진행한다. 마지막 verified restore-cold 119 뒤 check89_cycle rear89. 활성 시험 중복 금지. 순정 NAVI 24번의 두 재등록 LR은 0xa0c00, 0xa0bfc에서 0x119cf4 직접 호출. 다음은 호출자 분석, 기존 btn43.log와 실제 분기를 대조한다.

- 19:20 KST · normalE26 정상 메뉴 복원 대조 34번 +108,281틱, FAT 172 확인. 추가 검증은 26단절을 유지하고 아홉 번째 구간을 4 MiB 줄인 shift89로 논리 후반의 FAT 236섹터 예상과 비교한다. 기본형 normalB26 종료 뒤 panel89.json 및 camera/seek 대조. 새 설치판 복원 install89는 단계별 진행을 확인할 것.

- 19:17 KST · 758개 관측 시점의 두 합성기 RGB와 기록 해시 일치. 설치판 부분 합성은 기존 합성기에서도 동일하게 재현된다. normalE26 부팅·입력 완료, normalEcheck 분석 중. normalB26은 별도 수동 관측 panel 옵션 추가, 완료 후 check89_panel compare89normalB26 실행. install89 메뉴 복원 중이며 두 가상 부팅을 중복 기동하지 않는다.

- 19:12 KST · stock26·fast26 호스트 대조 및 기본형 메모리 동의 화면의 순정 일치 확인. oasis89/FEATURES.md와 CAMERA.md 참조. 최적화 조건은 첫 8쌍 판정 실패로 격리 유지. normalE26과 install89 진행 중. normalE26 종료 시 normalB26 단독 추가 및 check89_camera → check89_seek 순서로 대조한다.

- 19:04 KST · 정상 메뉴 기본형 복원 및 콜드 119개, normal-base.json까지 완료. compare89pack26은 실제 설치판에서 전경 122→4번째지만 3번째 복사 중 부분 합성 실패. astra89/install89(개선형 새 후보 실제 복원), fast26(순정 최적화 대조), basic26(기본형 순정 동의 UI 대조) 진행 중, 중복 실행 금지. 다음은 완료 후 check89_cycle rear89, check89_camera 및 check89_seek, normalbase 및 normalenhanced의 26M 입력 대조.

- 19:02 KST · DSP PC 토큰 모델의 물리 이관 제약은 oasis89/DSP.md 및 lease.json 참조. 설치판 26M 대조에서 4번째 프레임에 전경이 완성되지만 3번째 부분 합성으로 첫 8쌍 판정 실패. 계속 HOLD.

- 18:55 KST · 신규 후보 설치 및 콜드 125개 통과, 기존 개선형과 동일한 파일 할당. Workspace/astra89/pack26은 시험 중이며 설치 후보의 메뉴 복원과 기본형 복원도 별도 진행 중. 다음은 check89_camera와 check89_seek로 compare89pack26 대조, check89_live stock original 26 fast compare89fast26, base basic 26 trace compare89basic26. 순정 meter 기준은 compare89stock26. 3147483에서 PC DSP 복사 누락·손상 5종 수정. 14개 독립 송신/소비 조건 비교는 STREAM.md 참조. 삼성 상태 재시도 보류.

- 18:37 KST · [신규 PC 설치](research/gd13my-hardware-acceleration/oasis89/README.md) 로그 Workspace/astra89/install89.out, restoreB.out 확인. 88의 4개 원본 프로필과 별개다. 새 후보 install-cold 후 check89_live rear89 original 26 trace compare89pack26, 마지막 restore-cold 후 check89_cycle rear89. restoreB 완료 시 check89_cycle base. 실제 복원 대조 프로필은 normalbase, normalenhanced, normalrear89. 동일 태그는 중복 실행 금지. 실물 발급 금지.

- 18:34 KST · [후방 대조](research/gd13my-hardware-acceleration/oasis89/CAMERA.md)에서 복원 34번 지연을 파일 체인만으로 재현했다. 개선형 674번을 178 뒤에 둔 COW는 122 → 4번, 원본 유지. 기본형은 8번째에 한 쌍뿐이다. restoreB는 계속 관찰한다. 다음은 동등한 시간의 순정·실제 복원본·패키지 연속 시험과 PC 합성기 속도 대조다.

- 18:25 KST · 개선형 7단계 저널과 순정 메뉴 복원·콜드, 119개 전수 통과. D 17.57 GiB. 개선형 후방 122번째 완성 이전 FAT 757회 조회. Workspace/astra89 안의 restoreB는 정상 경로 기본형, cuts는 26단절, base26은 기본형, hot26은 674번 파일 내부 위치 실험이다. 실행 중인 태그를 재시작하지 않는다. 새 결과는 tests/check89_camera.py와 check89_seek.py에 compare89태그, 기본형 완료 후에는 check89_cycle.py base. A010 원본과 실물 USB를 건드리지 않는다.

[체크포인트 및 재개](research/gd13my-hardware-acceleration/oasis89/README.md) · 12월 29일 07:45 KST부터 정리, 08:00 종료. 실물 발급과 장착 보류. 같은 폴더에 시험을 재시작하지 않는다.

## OASIS 88 · PC A010

- 88 최종 · 개선형 정상 경로의 복원 준비 44개 검증과 5개 저널 재독까지 통과했다. 08시 50분 종료에 맞춰 enhanced88a/restore-applied 폴더를 예약했고 FileExistsError는 다음 가상 실행을 시작하지 않기 위한 중단이다. 해당 폴더에는 결과가 없다. [88 재개 명령](research/gd13my-hardware-acceleration/oasis88/README.md)으로 개선형은 from-prepared, 기본형은 from-cold부터 새 경로에 실행한다. 별도 복원 분기에서만 양쪽 119개와 순정 화면 7장씩 일치했다. P0 유지. 장착·실물 발급 보류.

- 88-10 · SW 빌드 도구의 import 시 자동 빌드를 제거하고 작업 폴더·기존 산출물·인증 프로필 경로를 검사한다. 컴파일 실패 시 다른 빌드의 출력 경로가 복구됨을 모의 시험했다. 현장 38건과 별도 재개·빌드 2건 통과. 네 구성의 누락 요청 84건, 후방 첫 8쌍 실패 8건, 7개 종료 관측 및 로컬 링크를 교차 검수했다.

[88 통합 결과](research/gd13my-hardware-acceleration/oasis88/README.md) · [현장 절차](research/gd13my-hardware-acceleration/oasis88/FIELD.md) · [35개 기능](research/gd13my-hardware-acceleration/oasis88/FEATURES.md) · [카메라](research/gd13my-hardware-acceleration/oasis88/CAMERA.md) · [실행 화면](research/gd13my-hardware-acceleration/oasis88/PRODUCT.md)

- 88-9 · 실물 I/R 작성과 장착 보류. 기본형 base-paired·개선형 enhanced-compact만 선택하고 각자 retain118·full119를 쓴다. 폐기 후보 base-compact 제외. PC 88의 설치 직후 별도 복원 분기와 실사용 상태부터의 연속 메뉴 복원을 혼동하지 않는다. 새 세션에서는 완료된 설치·콜드 저널의 검증부터 시작한다.

- 88-8 · 양쪽 콜드 저널의 공통 PE 6개 일치. ARM sat84 33+33 AU 최대 오차 0 LSB, 잔여 0 B. 별도 PC DSP 24회 864장, 55,296전송, 65초 유휴 끝 핸들 230. 복원 대기 단계가 중단되면 check88_cycle의 from-cold로 재검증된 설치 콜드 상태부터 별도 새 디렉터리에서 재개 가능. 두 콜드 검증과 손상된 증빙 거부 확인. 실기 절차는 [88 현장표](research/gd13my-hardware-acceleration/oasis88/FIELD.md).

- 88-7 · PC44 설치본 실제 입력 22개 지점, 87 station 8화면 일치. 두 복원본은 순정 7장씩 일치. 후방 P0는 별도 실패로 유지. 개선형 초기 R 해제 이후에도 312회 추가 캡처 후 PCR OFF. 순정 복원 후 두 자료의 첫 DMA→전경 완성은 23,074·108,283틱. [후방](research/gd13my-hardware-acceleration/oasis88/CAMERA.md)과 [실행 화면](research/gd13my-hardware-acceleration/oasis88/PRODUCT.md) 참고.

- 88-6 · 두 구성의 적용과 USB 없는 메뉴 부팅, 별도 준비 표식 사본의 순정 복원과 재부팅을 원 저널로 다시 검증. Type 2 8,118 B 유지, 설정 파티션 변경 파일은 GPS 로그뿐. 디스크 APP 최소 여유 기본형 96,143,872 B, 개선형 96,553,984 B. RBMedia 끊김은 기본형 0→0, 개선형 16→26. 현장 도구 38건 통과. 향후 절차에 가상 결과와 미해결 P0 경고를 분리해 표시했다. 실물 발급 금지.

- 88-5 · A010 외부 PC45에서 USB 플레이어가 완전한 경로를 제공하면 파일명과 직전 폴더를 두 줄로 표시. ARM 단위 시험과 PC44 3개 해시 재현 통과, PC45 NAVI만 512 B 증가. 실제 경로 공급과 CE 재생은 미검증. A010은 PC44 유지.

- 88-4 · 순정 119개 해시 복원 두 분기 통과. 설치 직후 사본에 복원 대기 상태를 재현한 별도 시험이며 실사용 연속 복원은 미확인. 두 복원에도 마지막 21건 누락 위험. 88gear에서 R은 지도 준비와 독립적으로 전달됐지만 첫 완전한 안내 표시는 10번째, 해제 후 검사 실패. 상시 P0 유지. Explorer 종료 호출 ARM 대조와 OEM 문서는 SERVICE.md 참고.

- 88-3 · PC DSP의 ARM IRQ 및 출력 반환 중 shadow 소유자 교체 3건 재현 후 fail-closed 수정. test_oasis79_mail, test_oasis_surface, test_oasis_async, test_ce_audio_preemption, test_open87, test_resume61 총 174건 통과. 기존 wchar_t 링크 경고 유지. 순정 ARM .061 두 설치에서 표식 삭제 후 각각 21건 잔류. 하나씩 누락 시 FAT 사본 불일치 20, 체인 불량 1. 실물 HOLD.

- 88-2 · 기본형 1차 순정 BG + A009 상단 버튼 조합에서 비활성 동의 버튼이 중복 표시돼 CE 고정 시점 검증 실패. base-compact 폐기, base-paired로 분리. 개선형 125개 및 USB 없는 메뉴 검증 통과. 두 설치본·두 복원본 44개씩 검수, 125/119 기대 목록은 profiles.json 31b3428b… . 복원 메뉴 경로와 독립적인 PC 준비 상태 모의 분기는 구분. 현장 도구 -A010 base/enhanced 로컬 판독 등 36건 통과. 실물 전체 HOLD.

- 88-1 · 6949c51에서 PC 가상 시험용 A010 동결 해제. tools/build_sw88.py의 SW 전용 open87·fence87과 sat84, FFmpeg 정수 DLL, PC44, 정상 복원 118·119 구성 생성. 첫 비압축 중복본은 보수적 327,678클러스터 예산 초과로 제외. [순정 ARM 색인 전수 대조](research/gd13my-hardware-acceleration/oasis88/index.json) 통과. base88a·enhanced88a는 순정 Type 2 준비 저널부터 실제 가상 적용 진행 중. 실물 발급·설치·DSP·차량 원격 실행 보류.

[87 최종 요약](research/gd13my-hardware-acceleration/oasis87/README.md) · [현장 절차](research/gd13my-hardware-acceleration/oasis87/FIELD.md) · [35개 기능](research/gd13my-hardware-acceleration/oasis87/FEATURES.md). 아래 87 회차 기록은 진행 순서다. PC 실험을 마쳤으며 실제 장착·설치·물리 DSP·차량 원격 실행은 보류다.

## OASIS 87 · b8688b8 이후

- 87-1 · [순정 종료와 화면](research/gd13my-hardware-acceleration/oasis87/ENTRY.md). File → Close 뒤 FM·현위치 무복귀, E0/0C 관측. EpsonRtc를 연결하니 2026년이지만 bias +540. 순정 ARM에서 800×480 조회 뒤 1600폭 기본면으로 변경, 가상 LCD 800×480. 실기 시간·정상 복귀·무부팅 복구 미확인. 변경된 Type 2 전체 주기와 ACC 통지 대조 중.

- 87-2 · 창 닫기 저널의 [새 부팅](research/gd13my-hardware-acceleration/oasis87/ENTRY.md)에서 지도·FM·메뉴·S/W .061 확인. 일반 화면에서만 가상 ACC OFF 보고에 관리자 종료 응답. 워치독·실제 전원 및 독립 복구 미확인으로 분해 보류. [2013년 내수 설명서](research/gd13my-hardware-acceleration/oasis87/SOURCES.md) PDF 296~297에서 800×480과 AV111A5DG 확인. astra87의 cycle87a 가상 설치 및 long87 PC DSP 관측은 진행 중.

- 87-3 · [D·I·R 현장 운영](research/gd13my-hardware-acceleration/oasis87/FIELD.md). Repo의 tools/Start-OASIS87.ps1 -SelfCheck로 86 구성 48개와 기존 세 진단 원본 대조. G1→SW→AAC→G2→G3→G4 가상 순차 교체와 중단·무결성 포함 C·D 임시 폴더 40개 통과. 실제 신규 진단용 D·재마운트·서비스 복귀 미검증. 보존 USB 쓰기, I/R 작성, 자동 설치 없음. cycle87a A009 적용 123개 일치, 마커 제거 확인. 콜드·복귀 후 추가 검사 대기.

- 87-4 · PC DSP Surface의 최초 토큰·입력 읽기 중 재진입, 세대·명령·짝 토큰 교체를 재현했다. 획득 중 재시작·재제출을 막고 읽기 전후 소유권이 같을 때만 전환한다. surface, IRQ84·86, soak84~86 단위 45건 통과. 하드웨어 캐시나 실제 전송 완료를 의미하지 않는다. 장시간 대조 실행 및 설치·복원 실험은 별도 진행 중.

- 87-5 · check86_outage all87 out87full. A009의 관리자 포함 APP EXE 15개 동시 기동 실패를 RAM에서만 시험했다. 현위치·메뉴 전후 3장 바탕화면 일치, AV 등록/설치 실행 0회. 공식 복구 경로는 미확보다. [기록](research/gd13my-hardware-acceleration/oasis87/ENTRY.md).

- 87-6 · fence87. 이벤트를 격리한 뒤 재시도하면 같은 연결이 폴링으로 돌아가는 경로를 ARM에서 재현하고 차단했다. 82건 통과. PC 사전 검사 pre87abase·pre87ahome63에서 sat84 + PC VID1 대조. 실제 통신 시험 전용 승격이나 설치 변경 없음. [빌드·한계](research/gd13my-hardware-acceleration/oasis87/USB.md).

- 87-7 · 설치 전 G1 성능 중단을 7번 종합이 놓치는 현상을 86 CE 로그로 재현하고 수정했다. USB BPB·예비 부트·FSInfo 확인 및 교체 검사를 추가했다. 44건 통과. 기본 Windows PowerShell 정책 오류는 7 동일 호스트를 사용해 해결했다. Workspace/astra87 현장 바로가기 01·02 생성, USB 없는 01 점검 통과. 보존 USB 미접근. [현장 절차](research/gd13my-hardware-acceleration/oasis87/FIELD.md).

- 87-8 · [DSP 회수 대조](research/gd13my-hardware-acceleration/oasis87/DSP.md). 64+48주기 총 4,032장. 회수 후 65초 두 프로세스 모두 230핸들·추가 스레드 0. 110,592 전송의 정상 TCC와 물리 쓰기 완료 조건 분리. 힙 점유 +8620/+7900 B, 장기·실기 누수 미판정.

- 87-9 · [PC40 순정 설정](research/gd13my-hardware-acceleration/oasis87/PRODUCT.md). 최근 라디오 주파수와 AA 선호·현재 장치 구분, FM1 94.5 MHz 전체 CE 및 갱신·왕복 일치. 후방 해제 후 홈을 잃고 부분 지도 → 전체 지도로 남는 별도 현상 추적 중.

- 87-10 · [Type 2 설치와 복원](research/gd13my-hardware-acceleration/oasis87/CYCLE.md). 가상 119→123→119, 저장된 설정 8,118 B와 6개 화면 재일치. 양쪽 모두 마커 소멸 뒤 21회 더 기록한다. 현장 판정은 임시 관리자 잔존도 중단한다. 복원 뒤 FM→메뉴 늦은 ACK는 단일 입력으로 확인. 첫 후방 부분 합성은 실패 유지. PC41 전경 확인 실험은 자동 홈 복귀 미해결.

- 87-11 · 현장 도구는 UTC와 CE 타이머의 경과 모순 및 잘못된 시간대 ID를 거부한다. UTC 미설정이어도 파일 대조 결과를 보존해 출력한다. 타이머 래핑·초 해상도·시계 정지 포함 48건 통과. [제한](research/gd13my-hardware-acceleration/oasis87/FIELD.md).

- 87-12 · [오프라인 콘솔](research/gd13my-hardware-acceleration/oasis87/FIELD.md) 10번 점검표와 11번 진행 상태 추가. 86 한국어 항목 재사용. 미확인·이상 보존, 중복·중단 시 덮어쓰기 없음. 진단·미디어 회귀 50건 통과.

- 87-13 · [UTC 분리](research/gd13my-hardware-acceleration/oasis87/CLOCK.md). DrFish의 RTC→현지 시각, LibClock의 +540 적용, GDdNavi -540 요청의 전환일 오류 반환 0을 구분했다. 가상 RAM 전환 필드만 정리하면 1과 -540, KST RTC를 함께 공급한 별도 가상 분기에서 시작 오차 -386 ms. 실차 자동 보정과 인증 예외 없음.

- 87-14 · 개선형 PC42는 후방 해제 후 지도가 지운 홈 자식 버튼 노출 검사를 다시 요청한다. [PC41 및 PC42 전면 비교](research/gd13my-hardware-acceleration/oasis87/PRODUCT.md). 5회 RGB 비교에서 버튼 영역만 변화, 동일 위치 탭 후 홈 전체 일치. 자동 복귀와 최초 검정은 미해결. A009 대비 UI 5개 해시 기록.

- 87-15 · [가상 MMC 중간 상태에서 재부팅](research/gd13my-hardware-acceleration/oasis87/CYCLE.md). 마커 삭제 직후 21건을 제외한 두 경우 모두 지도가 정상 완료본과 같아도 이전 .up 파일이 남는다. 공식 [미국 MD 및 AVN 4.0 정비공문](research/gd13my-hardware-acceleration/oasis87/SOURCES.md)은 국내 GD의 관리자 부재 복구 근거가 아니다.

- 87-16 · PC42 안내 중지·재개 및 USB/BT 출력 설정 가상 CE 검증. 개선형과 fence87 합본 오프라인 검사 통과. 안내 중지 뒤에도 지도 홈 자식이 지워지는 독립 결함을 화면에서 포착했다. [PRODUCT](research/gd13my-hardware-acceleration/oasis87/PRODUCT.md)

- 87-17 · AAC 열기 도중 시각·소유자가 바뀌면 재합류 기회를 잃는 경쟁을 PC open87에서 수정했다. 기존 4건 실패, 새 9가지 주입과 두 ARM DLL의 PCM 대조, 별도 선점 83건과 두 구성 사전 검사 통과. [AAC](research/gd13my-hardware-acceleration/oasis87/AAC.md)

- 87-18 · 01 자체검사와 진단콘솔 12번에서 모비스 설명서와 3개 후보 전체를 오프라인 재검증한다. 진단용 D 전환 도중, EXE 직전 장치·키트 재검사를 추가했다. 55건·현장 바로가기와 같은 PS7 자체검사 통과. [현장 절차](research/gd13my-hardware-acceleration/oasis87/FIELD.md)

- 87-19 · 동일성 대조가 가능한 UART 10개에서 3개 예외의 모듈·복귀·접근 주소와 순서가 일치했다. Explorer 두 시험 모두 셸 생성 전에 이미 발생했다. 신규 복귀 고장으로 특정하지 않으며 실제 BT와 물리 워치독은 미검증. [종료 대조](research/gd13my-hardware-acceleration/oasis87/ENTRY.md)

- 87-20 · 순정 전경을 경고 8,005·가이드 15,218픽셀로 분리해 10회 × 16개 경계의 실제 합성을 재검증했다. 경고만 완성되고 가이드는 없는 구간 확인. 첫 검정·부분 합성 P0 유지. [카메라](research/gd13my-hardware-acceleration/oasis87/DSP.md)

- 87-21 · [PC44](research/gd13my-hardware-acceleration/oasis87/PRODUCT.md) 안내 중지·재개 시 지도 홈 아이콘 누락 수정. 가상 CE의 5/5장, 바뀐 네 장은 해당 버튼에 국한. 동일 순정 제한이 재설정돼 입력 거부되는 별도 경우는 24번에 유지. PC44와 open87 합본은 오프라인 재독 통과.

- 87-22 · 35개 상태와 [A4 현장표](research/gd13my-hardware-acceleration/oasis87/visit.html)를 갱신했다. 개발 PC Workspace/astra87에서 00-현장-진행표.pdf 1면을 인쇄하고 01 자체검사부터 사용한다. 02 콘솔의 매체 작업과 차량 실행은 보류다.

- 87-23 · [전체 지도 → 후방 → 지도 → 수동 홈](research/gd13my-hardware-acceleration/oasis87/fullmap.json) PC43·44 양쪽 가상 CE 확인. 첫 완전 전경 5번, 최초 검정 P0는 유지. PC39 대비 PC44 UI는 내비 EXE만 1,024 B 증가. 설정·소유권·터치 ARM 27건 통과.

## OASIS 86 · af5d87c 이후

- 86-1 · [Explorer](research/gd13my-hardware-acceleration/oasis86/ENTRY.md) 순정 관리자의 전면 키 경로 발견. ARM 4조건, stock86a 정상 지도에서 전면 키 11회 → CE 탐색기·DiskA 목록 확인. 부팅 보조가 있었고 관리자 종료 경로다. 복귀·물리 사용 승인 아님. 무보조 부팅과 가상 진단 및 복귀 검증 중. 기존 실물 USB 미접촉.

- 86-2 · [Explorer와 콜드 복귀](research/gd13my-hardware-acceleration/oasis86/ENTRY.md) 및 [독립 AAC](research/gd13my-hardware-acceleration/oasis86/AAC.md). d 원본 Gate0 72개 부분 기록은 중단. 같은 저널 r 콜드 부팅으로 순정 지도·메뉴·터치 확인. e Explorer에서 AAC 192개 PCM 일치 및 해제. 새 AAC는 PC 보관만. 실차 진입·정상 복귀 미확인, 설치 HOLD. 다음은 다른 CPU 모델의 진단 완료 여부, 현장 통합 판정, DSP 장기 계측.

- 86-3 · [APP 비교·손상](research/gd13my-hardware-acceleration/oasis86/RECOVERY.md). 매체별 44개 고정·GD13MY 122/118/119개 전수 확인. 가상 저널의 마커 잔존과 마커 없는 7개 손상 구분. tools/oasis86_visit.py가 설치·복원 전후 인벤토리와 별도 기능 복원 대조. 무보조 지연 입력도 동의 비활성, 독립 복구 미확인. 실물 설치 불가.

- 86-4 · [현장 절차](research/gd13my-hardware-acceleration/oasis86/FIELD.md) 및 [PC 사용법](research/gd13my-hardware-acceleration/oasis86/OPERATOR.md). Workspace/astra86/Field86 로컬 자료 554,950 B. 전체 보존본 재대조 출력 일치, SW·AAC 로그 exit 0, Gate 실험 부분 기록 exit 3. 실물은 미접촉. 순정 정상 복귀와 APP 독립 지원, 후방 P0 미확인으로 재장착 보류 권고.

- 86-5 · [DSP](research/gd13my-hardware-acceleration/oasis86/DSP.md) 최종 메모리 읽기 중 소유권 변경 재검사. 주입 4조건과 단위 33건, PC C64x+ 288프레임 회수 통과. 수정 전부터 별도로 실행한 장기 64주기는 종료 후 분석. 부팅 보조 없는 AV 모형에서 전면 라디오·동의로 FM 진입, 진단은 별도 가상 CPU에서 읽기 진행.

- 86-6 · [부팅 보조 없는 순정 Explorer](research/gd13my-hardware-acceleration/oasis86/ENTRY.md). stock86fm은 보정된 저널의 가상 MICOM 이전 소스 FM1로 원본 앱 E0/04를 확인. 레지스터 보조 없이 전면 키 → 지도·셸 → My Device 확인. stock86h는 보조 부팅 후 별도 CPU 모형에서 Gate 0 전체 119개 일치. 가상 FAT 최종 저널을 2회 재마운트해 UTC·화면 사유로 STOP. 실차 서비스·복귀와 설치 승인은 미확보. 다음은 같은 저장 상태의 무보조 SW46 실행 및 복귀.

- 86-7 · [폴링 수신 수명](research/gd13my-hardware-acceleration/oasis86/USB.md) borrow85에서 종료 후 스택 덮어쓰기를 ARM 실패 주입으로 재현. 별도 poll86에서 전용 512 B 및 불확실한 버퍼 격리, 후속 읽기 차단. sat84·DSP 기본형 및 개선형38 사전 검증 통과. 실폰·실기 검증 제외. 다음은 순정 후방 콜드 복귀 및 보강 회귀.

- 86-8 · [64주기와 Windows 힙](research/gd13my-hardware-acceleration/oasis86/DSP.md). 2,304개 반환, 448개 추적 객체 회수. 61·64주기 host private 급등, 다섯 힙 할당량 동일. 후속 --ranges86은 종료 후 큰 예약별 커밋만 익명 집계한다. CE/실물 회수는 별도.

- 86-9 · [순정 SW 종료 뒤 복귀와 후방 실패](research/gd13my-hardware-acceleration/oasis86/ENTRY.md). 부팅 보조 없이 Explorer에서 SW46 24장·96 변환·로그 재마운트 2회, 재기동 후 지도·FM·메뉴. 후방 최초 8쌍 실패 2/2, 번호만 맞는 7번째 부분 합성까지 검출. PC 게스트와 실차를 구분하고 장착은 계속 보류한다.

- 86-10 · 오프라인 [점검 화면](research/gd13my-hardware-acceleration/oasis86/worksheet.png)과 [판독 절차](research/gd13my-hardware-acceleration/oasis86/OPERATOR.md). 로컬 Chrome 오프라인 4단계 66항목 변경·단계 격리·저장·파일 파싱과 화면 폭 340~1200 확인. A/B 동시 교체 중단 회귀. 실제 승인 기능 없음.

- 86-11 · [stock86gate](research/gd13my-hardware-acceleration/oasis86/ENTRY.md) 순정 전면 키에서 Gate 0 실행·분리와 가상 FAT 재독까지. 보존 교정·FM1 장치 응답, 기동 보조 없음, CPU 모형만 해시 전 96M으로 전환. 119개 일치, UTC·화면 조건으로 STOP. 실물 Gate 0 무변경.

- 86-12 · 현장 기록 대조. OASIS43 티켓은 1회만 사용한다. 현장 재작성 없이 G1~4·SW·AAC·I·R 8개, 119 예비 추가 시 9개다. 기존 Gate 매체 불변. [절차](research/gd13my-hardware-acceleration/oasis86/OPERATOR.md) chain은 PC에서 네 시점의 A/B와 시각·사양·정확한 목록 대조만 수행한다. 정상 이력도 설치 HOLD. test_oasis86_visit 8건 통과. APP 손상 콜드 부팅과 PC39 회귀 진행 중.

- 86-13 · [순정 ISP](research/gd13my-hardware-acceleration/oasis86/DSP.md)에서 해제 요청 후 6회 추가 DMA, 최종 IRQ 뒤 PCR off 및 반환 3회. 모든 245쌍 RAW 확인. 초기 64쌍은 가려짐으로 실패. 257/256 이전 기록 원인 미확정, W1C 합침 및 마지막 미처리 모형 모두 거부. 실기 P0와 물리 DSP HOLD 유지.

- 86-14 · PC SW·AAC 검토기에 A/B/OASIS43 전체 사본 입력 추가. PC 원본과 실행 파일·동봉물 대조, 양쪽 로그와 벤치 시간 검증. 실제 가상 CE SW·AAC 결과를 두 형식으로 대조, 변경·과다·미사용 티켓 거부 등 로컬 시험 12건. 원본 USB와 Gate85 수집기 불변.

- 86-15 · [PC39](research/gd13my-hardware-acceleration/oasis86/PRODUCT.md)에서 동기식 NAVI 숨김 뒤 창/소유자 확인. ARM 9조건 및 실제 가상 CE 지도 안내 중지·재개와 설정 USB↔Bluetooth 원복 성공. 새 poll86·sat84와 PC39 읽기 조합 검사 통과. 실폰 미확인. A009 설치로 이 변경이 반영되지는 않는다.

- 86-16 · PC DSP 요청의 부분 입력 및 완료 뒤 반환 시 소유자 교체를 재현하고 차단. 77건 통과. 전용 예약 영역 통계 검사 4건 통과. 기존 heaps86 후속 arenas86(48회, 발행 검사 변경 포함)와 fence86(12회, 반환 변경 포함)는 서로 다른 PC 프로세스다. 종료 후 별도 판독할 것.

- 86-17 · [A009 장애 대조](research/gd13my-hardware-acceleration/oasis86/RECOVERY.md) 6부팅. 내비 단독 기동 실패에도 가상 동의 접촉·전면 키·작업표시줄로 Explorer 3볼륨 확인. 관리자 기동 실패 가상 CE도 별도 터치 경로 확인. 실물 실행·파일 복구 증거가 아니다. 실제 관리자 불능 시 독립 복구 지원 미확보. 정상 종료·워치독 확인 전 장착 보류.

- 86-18 · 현장 PC Review-OASIS86.ps1 -Brief로 한국어 요약 지원. 두 형식의 SW, AAC, Gate0 실측 가상 로그를 다시 읽어 코드 0/0/3 및 중단 사유 확인. 14건 통과. 설치 평가는 항상 HOLD.

- 86-19 · [전경·반납·메모리](research/gd13my-hardware-acceleration/oasis86/DSP.md). 순정 FM→후방→FM 재부팅 2회 모두 첫 8쌍 실패. 화면 144관측 합성 해시 일치, 전체 순정 경고는 확장 관측에서 9번째부터. 48×36 PC 복호 최대 단계 증가분의 98%는 큰 예약 범위 커밋, 해당 시점 힙 할당 증가 0. 최종 소유자 검사 후 별도 12×36. 장기 누수 미확정. 기존 실제 매체 변경 없음.

- 86-20 · [현장 검토](research/gd13my-hardware-acceleration/oasis86/OPERATOR.md). 점검표 초안 66항목을 76항목으로 보강. 설치·복원 후 내비 설정·등록지·프리셋·페어링·화면을 개별 확인한다. chain -Sheet는 한 단계라도 불일치하면 중단한다. PC 복사본과 표준 문서·스크립트·점검표 4개를 개발 원본과 대조한다. 회귀 15건과 폴더 위변조 2건 통과. 실제 매체 작업 없음.

- 86-21 · [순정 설정](research/gd13my-hardware-acceleration/oasis86/RECOVERY.md). 과거 APP 설치·복원 저널 9개에서 Type 1 보존. 실제 순정 UI로 변경한 Type 2가 별도 가상 부팅 A009·보존형·재기록형에서 세 번 모두 화면과 파일 일치, 시계 외 지도 원복. 메뉴 위치가 달라 A009 첫 대조는 메뉴까지만 진행했다. 실제 개인 설정 상태로 설치기를 실행한 결과와 구분한다.

- 86-22 · [PC setup86](research/gd13my-hardware-acceleration/oasis86/USB.md). 제어 요청의 완료 미확인·닫기 성공 후 호출자 버퍼 변경 재현. 전용 제어 및 버전 전송 메모리와 격리 적용. ARM·기본형·PC39 사전 판독 통과. 기존 poll86 보존. 실물은 원래 85 검사기 읽기 대조만 통과, 재삽입 미수행. 선별 334개 중 330 통과, 임시 폴더가 D인 회귀에서 제외된 네 건도 C/D 분리로 통과.

- 86-23 · D:\GD13MY-Dev-Interim\Workspace\astra86\Field86ready\00-CHECK.html 최종 PC 폴더. 48개 파일 대조. 브라우저 오프라인 15+24+15+22, JSON 4개 직접 판독. 종합 사전 검토에서 SW·AAC 실행본 누락, Gate와 QPC 주파수 불일치, 물리 RAM 초과를 중단. 원본 매체의 현 상태 검사와 실기 승인·재삽입은 구분한다.

- 86-24 · [종합 결과](research/gd13my-hardware-acceleration/oasis86/README.md)와 [35개 기능](research/gd13my-hardware-acceleration/oasis86/FEATURES.md). 최종 회귀 325+10 통과. Windows 종합 판정 임시 입력 3건에서 검토 2, BT 복원 실패와 잘못된 단계 각각 중단 3. 실차 설치 승인 없음. 다음은 공식 정상 복귀·독립 복구 확인, 실물 진단 USB 재삽입 확인, 후방 P0와 격리 자원 추적. 올인원 탈거 보류 권고.

- 86-25 · [정비 상담 인쇄본](research/gd13my-hardware-acceleration/oasis86/service.html) 및 Workspace/astra86/Service86.pdf. 한글·표·체크칸 A4 한 페이지 출력 확인. 현장 작업 자료 48개 외부에 별도 보관. 서비스 답변과 예약은 미확인. 실제 차량 설치와 기존 실물 진단 USB 구성 변경 없음.

## OASIS 85 · dce0599 이후

- 85-1 · USB 2 재식별. 포맷 전 실측 시작점 32섹터로 84 오판 정정. 승인된 단일 매체 FAT32 포맷 후 검증 진행. 실기 HOLD.

- 85-2 · PC 장기 DSP 세션과 ARM AAC의 가상 메모리 분리 계측. 기본 캐시와 8회 STOP마다 정리하는 대조 실행 중. 미완주를 성공으로 집계하지 않는 원장 회귀 7건 통과.

- 85-3 · 개선형 34 전용. USB 조회 중 분리 후 열기 및 곡 제목 버퍼 교체 2건 재현 후 수정. BT 통합 ARM에서 최종 조회 분리·iPod 포함 4건 통과. 33 해시 불변. 가상 CE 부팅 검증 중.

- 85-4 · 독립 PC DSP에서 정상 6개 매핑 뒤 슬롯 덮기 및 실행 중 추가 LDTLB를 차단했다. test_oasis79_mail 12건, .061 C64x+ 3세션 108장 반환·재매핑 거부 324회·리셋 거부 648회. 메모리 관측용 --trim85는 독립 프로세스에서만 사용 중.

- 85-5 · 84의 미확인 LCD 두 장은 전경 55·56행까지만 반영된 합성으로 정확히 재현. 가상 3회 48개 에지의 영상과 합성 해시 일치. 초기 검정 및 부분 화면 P0 유지. oasis85/REAR.md 참조.

- 85-6 · USB 15711698944 B 전량 쓰기 후 정방향·논리 재마운트 역방향 각각 3746개 해시 일치. FAT 불량·고아 0. 자동 정책이 검사 파일 삭제를 막아 현재 0 B 여유. 물리 재삽입과 빈 매체 검증 전 현장 투입 보류.

- 85-7 · 개선형 PC 35에서 BT 제목·가수의 현대 한글 자모를 각 필드 제한 전에 조합한다. 수정 전 ARM 실패 8, 이후 분해·부분 조합·경계·기존 2모드 통과. 지도·AV는 34와 동일. 실제 수신기 미확인.

- 85-8 · batch만 할당되고 IN 이벤트 없는 경우 선요청 후 4 B 읽기 실패 재현·수정. borrow85 기본형·개선형 35 sat84 PC DSP 이미지 재독, 선별 253건 통과. 실폰 속도·정체 미판정. oasis85/USB.md.

- 85-9 · ARM AAC 장기 비교에서 109세션 첫 입력의 PC 접근 위반 재현. STOP 8회 간격 카운터 대조 125세션 통과. 연속 비교기도 양쪽 PCM 확인 후 번역 캐시만 회수, 73731개 일치와 detach 확인. oasis85/AUDIO.md.

- 85-10 · PC 큐 주소 치환 두 음성 대조에서 이전엔 잘못된 주소 접근. 이제 명령 읽기 전과 결과 공개 직전 소유자 재확인, 실패 세션 격리. ARM 경계·비동기·집계 53건과 C64x+ 6세션 216장 검증. 기본 힙 할당/커밋 분리 계측 추가.

- 85-11 · PC Independent의 미소비 RX 상태에서 다음 복호 제출을 DMA 전에 차단. 수정 전 실패, 수정 후 비동기 37건과 순정 receive 포함 14세션 280장, IRQ 448쌍 통과(rx.json). 별도 이전 코드 100×36장 장기 기록은 mem.json.

- 85-12 · 개선형 36 미디어에서 기존 AA 음악 설정 열기. 가상 CE 24쌍 및 USB→BT→USB 화면 복원, 실제 출력은 미확인. [근거](research/gd13my-hardware-acceleration/oasis85/ROUTE.md).

- 85-13 · 아침 현장 요청 이후 승인된 단일 USB에 32 KiB FAT32 Gate0만 준비. [검사](research/gd13my-hardware-acceleration/oasis85/MEDIA.md) 원본 3건·시스템 메타데이터 2건 일치. 실물 재연결과 본체 상태 확인 전 사용 금지. A009·118·119 각 44건 일치, 설치 HOLD.

- 85-14 · 24번 순정 차단 중 DOWN 누락 재현. 준비 후 한 번씩 중지·재개 3건과 재부팅 슬롯 보존 확인. 개선형 37에서 22번 복귀 직전 후방 진입 차단, ARM 및 오프라인 CE 회귀. [계측](research/gd13my-hardware-acceleration/oasis85/GUIDANCE.md).

- 85-15 · 최종 32 KiB USB 파티션 두 번 전체 SHA 일치, 논리 재인식 및 파일 대조 통과. [아침 절차](research/gd13my-hardware-acceleration/oasis85/FIELD.md). 2회 독립 판독·PC 저장 도구 9건 통과. 물리 재삽입·차량 미확인.

- 85-16 · 현재 Gate47의 119개 전수 목록을 재사용해 구형 Shared 중복 수집 방지. 45의 DiskA·DiskA3 하한과 고정 목록 검증을 2회 판독에 연계. 10건 통과, 보관 probe3 불완전 로그 보류 확인.

- 85-17 · PC38에서 37의 미디어·BT·복귀 보호와 27의 후방 경로 결합. 첫 번호 8→5, 부분 복사 실패와 통과 각 1회. 설정 8회 복원·46쌍, ARM 불일치 26건, offline --join85 재독 통과. 실제 설치 금지. [관측](research/gd13my-hardware-acceleration/oasis85/REAR.md).

- 85-18 · 최종 PC DSP 90세션 3240장, 미반환 추적 객체 없음. 전용 +7.68 MiB 중 기본 힙 실제 할당 +12,586 B, 나머지 원인 완전 귀속 미완. PC38 순정 재부팅 슬롯·타이머 통과. [장기 결과](research/gd13my-hardware-acceleration/oasis85/DSP.md).

- 85-19 · [인계 요약](research/gd13my-hardware-acceleration/oasis85/README.md) · [아침 절차](research/gd13my-hardware-acceleration/oasis85/FIELD.md). 선별 297건 통과, 별도 후방 P0 미종결. 오전 7시 진단 전용 USB 재검사 통과, 물리 재삽입 필요. 설치 NO-GO.

## OASIS 84 · efd074a 이후

- 84-1 · PC DSP 100회 재시작 자원 표본 검사기 추가. 2건 통과. astra84/soak.jsonl 누적 중. 후방 dispatch84a와 새 15.73GB 외장 매체 캐시 우회 판독 진행. 실기 HOLD.

- 84-2 · tests/ce_stream84.c. PC ARM prefix81·borrow83 각각 4096회 혼합 읽기, 1781건 제출·종료, 719309B 일치. 절대 제한 시험 20ms 모의 시간에서 380건 후 정상 차단. 3건 통과. 실폰 별도.

- 84-3 · dispatch84a 다섯 번째 후방 DMA/W1C에서 영상 번호 4 정상, 기본면 키 35995·36795, LCD 판정 실패 유지. 후속 16번 전경은 일치. profile84 추가 계측 준비.

- 84-4 · sat84 정수 AAC 8회 각각 ARM 실행량 9217 감소. ADTS·raw 각 33회 PCM 일치, 32회 종료 후 0. oasis84/AUDIO.md. 전용 PC 후보에 한함.

- 84-5 · PC 매핑 원장 재진입 4종 및 32비트 VA 범위 오류 3종을 재현해 차단. 중단 시 격리 후 예외 재전달. MMU·풀 15건, 순정 ARM Bridge 10·VID 12 통과. 물리 반환 권한 없음.

- 84-6 · 미디어 설정과 장치 점유 분리. 31 실제 가상 CE 설정 원복, 32 가상 이벤트 11장 일치. pre84base와 pre84home63 A8 + PC DSP 이미지 재독. oasis84/MEDIA.md.

- 84-7 · PC QDMA 완료 관측에서 이전 pending 재사용·무효 clear·소거 후 재귀속 차단. 변경 전 4건 실패, 변경 후 8건 통과. irq84 .061 14장 회수, 896건 전송과 고유 상태 읽기 일치. 물리 EDMA 완료 추론 금지.

- 84-8 · 새 외장 매체 파일 185개 세 번, 볼륨 두 번 해시 일치. BPB hidden 불일치, 쓰기 신뢰성 및 CE 호환 미검증. MEDIA-USB.md. 사용자 자료 유지, 차량 사용 보류.

- 84-9 · A8와 sat84 ARM 49155 AU 일치. 384k 합성 39번 1566 B 한도 초과로 정상 대조 중단, 별도 실제 ARM 거부·출력 보호·재시작 일치. AUDIO.md 참조.

- 84-10 · PC DSP 표시·반환 경계에서 위조된 관측 객체, 짧은 읽기, 재진입, 지연 쓰기, 표식 미기록 6건 재현 후 수정. 관련 68건 통과. 별도 mail84 긴 GOP 및 ARM W1C 검증 중. 물리 권한 변경 없음.

- 84-11 · exact84a 문자 출력 1116쌍 59187단위. 표본 기반 192003 과대 귀속 제외. IME 3건 83806단위. 두 가상 CE 기본면 32건 해시 통과, 기존 실패 재검출 유지. REAR.md 참조.

- 84-12 · 24번 guide84b 순정 7.4km 경로에서 22·24회차 터치로 두 안내 채널 중지·재개 및 4847픽셀 복귀. 초기 터치 미전달 별도, 전체 완료 보류. GUIDANCE.md.

- 84-13 · 이전 관측기 DSP 100주기 3600장 회수, 6039.449초. 초반·후반 중앙값 핸들 229, 스레드 1, private +8091648 B. 누수 해소 미판정. 별도 ARM IRQ 포함 검증은 회차별 불일치 검출.

- 84-14 · guard84 개선형 33 분리. AV에서 주행 상태 조회 중 iPod 분리 뒤 남는 탐색과 열기를 재현·차단하고 USB 제목 조회 중 일시정지를 확인. ARM 포함 234건 통과. 가상 CE 통합 실행 중.

- 84-15 · 개선형 33 guard84a 가상 CE 설정 12쌍과 저장 원복 통과. AV +512 B. 35개 진행표와 현장 조건 갱신. 실물 USB 쓰기 미승인.

- 84-16 · --lifetimes84 31주기, 496장 회수. 약한 참조로 ARM·출력·작업자·섀도·원장·입력·실행기 총 217개 소멸 확인. 네이티브 메모리 해제 증거와 구분.

- 84-17 · 109번째 ARM 기준 DLL 실행 중 Unicorn 호스트 예외. 세션별 번역 캐시를 비운 대조에서는 120세션 62601개 PCM·가드·분리 일치. 캐시 원인 미확정, 제품 경로 변경 없음.

- 84-18 · guide84c 순정 .061 버튼·경로 헤더 확인 후 안내 시작과 중지·재개. 17번 DOWN/UP 도착 이후 슬롯 미실행 확인, 처리 함수 직접 호출 금지. 두 지도 LCD 검증 유지.

- 84-19 · PC ARM 4KiB·7680B 혼합 수신, prefix81 및 borrow83 각각 372 요청. 단축 응답 38·35회와 ZLP 포함 390779·511611B 순서·경계·종료 일치. 기존 제한 포함 3건 통과.

- 84-20 · guide84c 17번은 0xab8dc 순정 복귀까지 정상. DOWN→UP 1468틱, 성공한 두 입력은 DOWN 뒤 16973·17340틱에 슬롯 처리. 로그 결손 5종 거부. 후속은 순정 누름 해제 분기.

- 84-21 · PC DSP 리셋 4종 재현·차단, 6회 408장 2448회 거부와 26112건 전송 대조. 240건 통과. 별도 17회 2244장. oasis84/DSP.md.

- 84-22 · 유휴 MMU 리셋 뒤 이전 작업자 큐 접근 재현·차단. 순정 Bridge로 이미지·큐·TLB 오류 거부 및 모델 재시작. 최종 선별 회귀 242건 통과.

- 84-23 · [OASIS 84 종합](research/gd13my-hardware-acceleration/oasis84/README.md). 최종 변경 뒤 C64x+ 2회 24장, 리셋 거부 144회. 35개 진행표 및 링크 58개 확인. 후방 최초 검정 P0, 24번 입력 누락, Unicorn 호스트 예외, 실폰 재합류 미해결. 새 USB 읽기만 통과. 차량 사용·쓰기 보류.

## OASIS 83 · 22d0914 이후

- 83-1 · borrow83 완료 IN 잔여 복사 제거 후보. ARM 재제출 16회와 prefix81 대조, A8+PC DSP pre83b 이미지 통과. 실폰 음악 미재생. oasis83/USB.md.

- 83-2 · 재사용된 가변 MMU 스냅샷 및 인접 64 KiB 기술자 누락 두 건 재현 후 PC 해제 전 격리. 단위 12건, Bridge 10·VID 12 통과. oasis83/POOL.md.

- 83-3 · 빠른 복귀 시 조회 도중 취소 및 스레드 종료 통지 지연 재현 후 ARM 16회 차단·정상 전환 검증. 강화한 개선형 28+USB+A8+PC DSP pre83d 이미지 재독 통과. 실폰 미판정. oasis83/RETURN.md.

- 83-4 · USB·iPod 재생 상태 변경 시 과거 토글 거부. 개선형 30 + 강화한 22 + borrow83 + A8 pre83e 통과. 회귀 203건 통과. 35개 기능표 갱신. oasis83/RETURN.md.

- 83-5 · 후방 3회 합성·전경 통과, 최초 검정 잔존. 창 배치 중 coredll IME 내보내기 3회, 비교 2414회 분리. 순정 IME·대기 유지. oasis83/REAR.md.

- 83-6 · 512B 분할 ARM 대조 8종. 앞 4B 요청은 실행량 약 17% 감소, 511B 요청은 약 1% 증가. 과거 실폰 요청의 미지 소비량을 구분. oasis83/USB.md.

- 83-7 · PC DSP 콜백 재진입·종료 오류 세 가지 수정. 비동기 단위 33건과 모의 128건 통과. 순정 ARM+C64x+ 6회 84/84 반환. oasis83/POOL.md.

- 83-8 · 개선형 28·30 가상 CE 설정 복원과 LCD 19장 일치. 제목 조회 중 일시정지 경합을 추가 재현해 별도 recheck83에서 차단. AV ARM 19건 통과. oasis83/RETURN.md.

- 83-9 · PC DSP 완료 후 메모리 교체 및 종료 중 큐 변경 재현 후 발행·재시작 차단. 순정 ARM/C64x+ 반환 28/28 및 회귀 211건 통과. 현장 조건은 oasis83/FIELD.md.

- 83-10 · [결과](research/gd13my-hardware-acceleration/oasis83/README.md) 및 [35개 기능](research/gd13my-hardware-acceleration/oasis83/FEATURES.md). 다음은 첫 DMA 실행 주체, 음악 송신 확인 후 실세션 대조, 22·24 및 별도 AV 후보 검증. 실기 HOLD.

## OASIS 82 · 25b8cc7 이후

- 82-1 · 정수 AAC 두 후보 ARM PCM 및 32주기 회수 확인. A8 지원 라이브러리 재배치 실패 수정. pre82a 이미지 확인. 실폰 재생 미확인.

- 82-2 · owner82a와 child82a 전경 일치. SetWindowPos 2624틱 관측, 최초 검정 미해결. MUSB 꼬리 처리·GO 경계 포함 197건과 ISP 시작 ARM 4건 통과. oasis82/REAR.md.

- 82-3 · route82a 개선형 29의 가상 음향 점유와 DSP·SW 표시 11장 통과. 실제 음악 미재생. 최초 검정, 22 실세션, 24 활성 안내는 계속 추적. oasis82/README.md.

## OASIS 81 · f92f71f 이후

- 81-1 · planes81 PC 선택 빌드, ARM 8장 장당 4,579 감소, 66장 PCM 일치 및 32주기 회수. 실시간 개선 미판정. oasis81/AUDIO.md.

- 81-2 · oasis81/IN.md. s70a 98.32초 중 선제 반환 후 69.24초. prefix81 내부 중복 복사 제거, ARM 경계 및 PC DSP 이미지 검사 통과. 실폰 후보 비교는 대기.

- 81-3 · [삼성폰 기록](research/gd13my-hardware-acceleration/oasis81/PHONE.md). 연결 전 재생, AA 음악 0. 후방 복귀, FM ACK88은 순정 기본면과 일치하나 대상 해제 증거가 없어 실패 유지. 정상 GOODBYE 미확인.

- 81-4 · FM·DMB·후방 전환의 대상 미지정과 도중 상실 카운터 분리. 판정 변경 없음. 회귀 187건 + 신규 계측 1건 통과.

- 81-5 · [가상 후방 합성](research/gd13my-hardware-acceleration/oasis81/REAR.md) 27 앱에서 실제 순정 복사 892틱, 전경 23,223 일치, 506쌍. 첫 4회 검정 P0 잔존. [미디어](research/gd13my-hardware-acceleration/oasis81/MEDIA.md) 25·26 설정 및 이벤트, 28은 창만 남은 새 실행 방지 ARM. 회귀 189건 통과.

- 81-6 · [종합 결과](research/gd13my-hardware-acceleration/oasis81/README.md) · [현장](research/gd13my-hardware-acceleration/oasis81/FIELD.md) · [35개 상태](research/gd13my-hardware-acceleration/oasis81/FEATURES.md). 첫 DMA→0x5314c 8,324틱 잔여. A009·키트 보존, A010 동결, 물리 실행 HOLD.

## OASIS 80 · 9631264 이후

- 80-1 · 기존 Gate 0 3개·SW 4개 검사 통과. 차량·삼성 미검출. [TI 5개 항목과 순정 DSP](research/gd13my-hardware-acceleration/oasis80/DSP.md) Q1 트리거 900회, DSP 메일박스 해제 후 같은 레지스터 읽기 미관측. PC 14장씩 2회, 59건. 실기 HOLD.

- 80-2 · [PC 네이티브 수신기](research/gd13my-hardware-acceleration/oasis80/NATIVE.md) 상호 TLS 8회. 30% 전체 수신 제한에서 시간 내 영상 19/63, 음악만 제한 시 63/63. 최종 ACK·PCM 동일. 삼성·CE 성능 판정 보류.

- 80-3 · [현장](research/gd13my-hardware-acceleration/oasis80/FIELD.md) 순정 USB 기능·FTDI·AOA를 구분하는 tools/oasis80_link.ps1 추가. COM 열기·모드 변경 없음. 후보 0개. 실기 회수 로그 없음. 기존 키트와 정상 후보 보존.

- 80-4 · [후방 P0](research/gd13my-hardware-acceleration/oasis80/REAR.md) CE 시간축 일치 후에도 첫 7쌍 검정. 21번은 순정 전경 유실로 기각. 22번은 20의 AV 유지, 12번 발행자 종료와 22번 소유자 교체·서비스 소실 ARM 재현 및 수정. 이전 분기 포함 166건 통과. 실세션·실차는 별도.

- 80-5 · [채널 교차](research/gd13my-hardware-acceleration/oasis80/NATIVE.md) PC TLS 두 세션에서 영상 첫 조각 전·조립 중 동일 AAC START에서 포커스 재획득 각각 3회. 영상 최종 바이트 전 조기 ACK 없음. CE 실폰과 분리.

- 80-6 · [결과와 실제 가상 CE 화면](research/gd13my-hardware-acceleration/oasis80/README.md). route80a USB→BT→USB 설정 복원과 12쌍 일치. menu80b 순정 안내중지/재개 등록 및 목적지 없는 터치 거부. 활성 경로 중지·재개 미검증. [35개](research/gd13my-hardware-acceleration/oasis80/FEATURES.md) 중 범위 한정 완료 5개, 부분 구현 15개. 다음은 현장 순정 기준 확인 우선.

- 80-7 · 79 절전 이후 결과 유지. [서비스 USB 추가 조사](research/gd13my-hardware-acceleration/oasis80/LINK.md). 순정 하이브 27개 키. USBHID·USBMSC 호스트, RNDIS 기능 분리. USB_TEST와 musb_sessreq는 읽기 전용 대상 제외. 기존 8경로 일치.

- 80-8 · [SPRZ278F 표 1·2](research/gd13my-hardware-acceleration/oasis80/DSP.md)와 온칩 버전 지표를 대조했다. r1p3은 3.0·3.1을 구분하지 못한다. 5개 항목과 TLB·캐시·DMA·IRQ 조건은 실기 별도. Gate 0 MMIO 접근 추가 없음.

- 80-9 · [삼성 clip79](research/gd13my-hardware-acceleration/oasis80/PHONE.md). ADB 점유 해소 후 같은 CE 세션에서 인증. 영상 ACK 153, DSP 반환 155, 후방 번호 12, 인증 종료. 음악 SETUP만 수신. 정상 USB와 ADB 복원. 구성 조회 사전 검사 및 후방 뒤 FM 시험기 상태 수정, 수정 후 실폰 FM은 미확인.

- 80-10 · [PC 수신기와 ARM AAC](research/gd13my-hardware-acceleration/oasis80/CLIP.md). 소비율 5단계 × 제한 위치 2 × DLL 2. 공통 30% 기한 내 영상 19/63, 음악만 63/63. 추가 4세션 같은 START 재개 12회. clip79 속도 향상·실폰 원인은 미확정.

- 80-11 · [영상 공백](research/gd13my-hardware-acceleration/oasis80/INTERVALS.md) 삼성 기존 11개 기록의 776개 헤더. 음악 동반 1초 이상·USB 예외 미기록 47구간 모두 직전 조각 최종 TLS 입력 이후가 과반. 신규 35, 조립 중 12. 전송 정책 귀속과 ACK 변경 보류.

- 80-12 · [후방 상위 호출 추적](research/gd13my-hardware-acceleration/oasis80/PRODUCER.md). 순정 ARM 6개 분기와 가상 CE 2회. 노드 활성화 및 COREDLL 906 TransparentImage 경과 11,767틱 확인. 두 번 모두 첫 번호 순번 8로 P0 실패 유지. 21 제외. 전경과 DMA 반환 기준 유지.

- 80-13 · [12번 장치 표시](research/gd13my-hardware-acceleration/oasis80/REFRESH.md). 23에서 USB·Bluetooth·USB 복원, 24의 분리된 모의 발행자로 수동 페이지 갱신 없이 4상태 두 주기. 가상 CE 두 후보 정상 종료. 17·22 해시 유지. ARM·호스트 184건 통과. 다음은 [현장 절차](research/gd13my-hardware-acceleration/oasis80/FIELD.md) 우선, 미연결 시 후방 초기 합성과 실제 재생 중 읽기 대기 분리. 실기 설치·물리 DSP·차량 원격 실행 보류.

## OASIS 79 · e997ce6 이후

- 79-1 · [DSP](research/gd13my-hardware-acceleration/oasis79/DSP.md). 같은 PC 게스트의 두 번째 워커 및 비정상 재시작 차단. 47건과 수정 전후 14장씩 반환. 순정 Bridge의 무효화 요청 소실 대조 포함 15건. 실기 페이지 재사용 근거 없음. 삼성 상태 조회 시간 초과, 강제 재연결 보류.

- 79-2 · 별도 pack79 가상 DSP 사전 검사. 두 ARM PE 정렬별 비교와 ADTS/raw 66건 일치, 정렬된 표본만 프레임당 블록 합/4 2817 감소. ADB 응답 시간 초과로 실폰 보류. [근거](research/gd13my-hardware-acceleration/oasis79/AUDIO.md).

- 79-3 · 22번 빠른 복귀에서 서비스 확인 직후 창이 바뀌는 경우 ARM 실패 1024 재현. 별도 map65=19 후보에서 QUERY와 RESUME에 DOWN 당시 HWND 적용. ARM 재시험 3건 통과, 18 재빌드 해시 동일. 같은 HWND 재사용·실폰 복귀는 미확인.

- 79-4 · 가상 DSP의 동일 내용 타 큐, 제출 세대 교체, IRQ 직전 세대 교체 3건 수정. 65건 통과. epoch.json에서 .061 AA→DMB→AA 14장 반환, 각 장의 시간 계측 외 동일.

- 79-5 · key79a에서 DDI 검정 채우기 후 VID2, 기본면 키 복사 순서를 확인했다. 해제 요청 뒤 10회 추가 쓰기, 최종 IRQ와 중지 뒤 3표면 반환. 첫 8쌍 미통과 및 마지막 종료 입력 전 호스트 한도. 12번 미연결 화면은 전후 3회 동일. [기록](research/gd13my-hardware-acceleration/oasis79/REAR.md).

- 79-6 · clip79 별도 AAC PE 등록 및 PC VID1 사전검사. 같은 4개 정렬 입력에서 ARM 블록 합/4 4.17% 감소, PE/힙 크기 동일. ADTS·raw 66건 일치. 기존·후보 각 32주기 후 예약과 커밋 0. 실시간 재합류 여부와 구분.

- 79-7 · [통합 상태](research/gd13my-hardware-acceleration/oasis79/README.md)와 35개 기능 갱신. 회귀 130건 통과. 신규 전체 완료 기능은 없다. 현장 전환 요청 시 기존 77 키트와 78 START 절차만 사용하고 별도 승인 전 매체·차량 작업 금지.

- 79-8 · #3 ARM 대조에서 홈 열기 후 iPod가 분리돼도 화면 전환 3 호출을 재현했다. 분리 시 권한 회수 및 명령 시점 재검사, DMB 무신호 튜너 유지. AV ARM 17건 통과, map65=20 세 파일 검증. src79a의 홈 19 가상 CE 실행과 별도다.

- 79-9 · PC DSP 생성기·스레드 풀 초기화 실패 시 20 MiB 참조 잔류 수정. 신규 실패 시험 2건과 반복 세션 4회 56/56 반환. [측정값](research/gd13my-hardware-acceleration/oasis79/DSP.md).

- 79-10 · src79a 비연결 CE 설정 저장·종료 및 12번 화면 4장 일치. 후방 쓰기·IRQ 553쌍과 반환 확인, 첫 8쌍 LCD 검정 P0 실패. 22번 수신 창 ARM 16회 왕복. 통합 151건과 카메라 기록 손상 대조 11건 통과. [판정](research/gd13my-hardware-acceleration/oasis79/REAR.md).

- 79-11 · 사용자 이동으로 절전 직전 체크포인트. 21ab6cd까지 통합 151건·카메라 손상 대조 11건 확인. tools/oasis79_copy.py는 로드 확인, 개선형 20 copy79a 가상 CE 부팅 중. 복귀 시 Workspace/astra79/copy.log·copy.err 및 Workspace/astra62/copy79a/gfx79.jsonl, ddi76.jsonl, camera78.jsonl 점검. 절전 구간은 시간 측정에서 제외하고 정상 종료·키 원본 일치 여부를 사전 판정하지 않는다. 24번 .061 GDdNavi 0x101f4c 항목 10 → 0x2f410 비트 0x4000 변경 및 0x1027dc 문구 선택은 정적 확인만 했다. 활성 조건·중복 토글 검증 전 직접 실행 금지. 실기 HOLD 유지.

- 79-12 · 절전으로 copy79a 설정 재생 중단, 계측 전 종료. 별도 copy79b 사용. [24번 ARM](research/gd13my-hardware-acceleration/oasis79/GUIDANCE.md) 3건 통과. 순정 상태·문구·두 저장 위치와 직접 2회 호출 시 재개 확인. 실제 경로 안내 중 입력 검증은 미완료.

- 79-13 · 독립 DSP 응답 읽기와 W1C 사이 제어 명령 침범, 조기 해제, 큐 이동 오류 3건 재현·수정. IRQ 5건 및 통합 159건 통과. [MMIO 재생](research/gd13my-hardware-acceleration/oasis79/DSP.md) 26/26, 14장 해시 일치·반환. 물리 IRQ·EDMA 별도.

- 79-14 · [후방](research/gd13my-hardware-acceleration/oasis79/REAR.md) 20번 AV 가상 CE 두 부팅. 674번 전경 23223픽셀 일치. copy79b 6번째부터 번호 확인, paint79a 6번째 부분 합성 실패. 183/196회 쓰기·IRQ 대조. 강제 화면 전환·키·타이머 변경 없음. [기능표](research/gd13my-hardware-acceleration/oasis79/FEATURES.md).

- 79-15 · [화면 관리자부터 복사까지](research/gd13my-hardware-acceleration/oasis79/REAR.md). 20번 media79b는 5번째 후 첫 그리기 진입, 8~9번째 부분 합성, 10번째 번호. 최초 8쌍 실패 유지. 가상 DMA·IRQ 405/405 후 반환. 통합 160건과 오프라인 4부팅 해시·화면 대조. 실폰 미검출, 다음은 실제 서비스·음악 확인 후 12·22와 AAC·A2DP. [현장](research/gd13my-hardware-acceleration/oasis40/FIELD.md) 요청 시 77 키트 보존 상태에서 전환.

## OASIS 78 · e19915d 이후

- 78-1 · [격리 시험](research/gd13my-hardware-acceleration/oasis78/DSP.md) 순정 ARM Bridge 10·VID 12, 단위 14건 통과. 이웃 보존 후 표 4건 복귀. 실물 페이지 반환 0. 삼성 일반 USB에서 ADB 상태 조회 실패로 실폰 비교 보류. 다음은 가상 CE 장치 점유와 마지막 IRQ 이후 쓰기 검사.

- 78-2 · [음향 경로](research/gd13my-hardware-acceleration/oasis78/ROUTE.md) 장치 대기 오류 및 갱신 경쟁 처리. 비모의 16과 이벤트 대역 17 분리. media78a 전체 CE 29단계 정상 종료, 네 상태 두 주기. 실폰과 앰프 검증 대기. 다음은 반환 후 쓰기 및 실기 판독 점검.

- 78-3 · [현장 시작 순서](research/gd13my-hardware-acceleration/oasis78/START.md). 출고 hive에서 USBFNS1 기본 및 대체 두 프로필 분리. PC 후보 0. 진단 3·SW 4 파일과 ZIP, 지도 9개 링크 검증. 가상 USB 쓰기 가능 핸들 거부. 관련 47건 통과. 실제 매체 미작성.

- 78-4 · IRQ 뒤 마지막 쓰기 위반을 반환과 종료에서 검출. [PC AA·DMB 30회](research/gd13my-hardware-acceleration/oasis78/DSP.md) 600/600 반환, 종료 private +2859008 B. 전체 CE 내구와 물리 정지 증거는 별도. 후속 실폰은 returns78.json 세대별 대조를 적용한다.

- 78-5 · [음악 전송 분석](research/gd13my-hardware-acceleration/oasis78/AUDIO.md). s70a 94.668초 중 AAC 구간 43.724%, DSP 중첩 0. lc78 재개 직전 소유·길이 검사와 job 입력 축소. 12건과 기본형 COW 사전 대조 통과. 실폰 재합류는 대기.

- 78-6 · PC DSP 완료 거부·예외 뒤 유휴 오판 4조건 재현 및 수정. 격리된 객체 재사용과 재시작 금지. 관련 회귀 56건, 변경 후 AA/DMB 짧은 GOP 2회 24/24 반환. 물리 RAM 회수는 허용하지 않는다.

- 78-7 · 개선형 map65=18 홈 터치의 첫 창과 서비스 상태를 보존하고 재개 전 재검사한다. ARM 10가지 거절과 정상 복귀 확인. [진행표](research/gd13my-hardware-acceleration/oasis78/FEATURES.md)에서 실제 폰 왕복은 분리. 가상 LCD 첫 8쌍 검정은 미해결.

- 78-8 · [가상 CE 후방](research/gd13my-hardware-acceleration/oasis78/REAR.md) 원본 25쌍 정상, 첫 20쌍 키 0, 다음 3쌍 번호 미확인, 24쌍째 표시. 최초 8쌍과 확장 검사 모두 실패 유지. 기타 탭 재진입 4쌍 화면 대조와 판독 회귀 28건 통과. 다음은 키 쓰기 호출과 실제 화면 동기 경계 구분.

- 78-9 · #12 닫기 완료 전 미점유 표시 문제 수정. ARM에서 기존 실패 확인 후 128회 수명 대조, 최종 기본형 lc78 별도 COW 이미지 검증. 후방 25장 합성 대조 통과가 CE 초기 표시 실패 판정을 변경하지 않는다.

- 78-10 · [종합 인계](research/gd13my-hardware-acceleration/oasis78/README.md) 및 [현장 절차](research/gd13my-hardware-acceleration/oasis78/START.md). 키트와 지도 9경로 시험 종료 후 재확인. 실제 USB 작성·차량 연결 미실시. 후방 첫 검정과 가상 CE 장시간 자원 회수, 실폰 재생·음향 점유·NAVI 복귀는 별도 대기.

## OASIS 77 · ac5b336 이후

- 77-1 · [현장 순서](research/gd13my-hardware-acceleration/oasis77/FIELD77.md). Field77 PC 폴더에 Gate0·SW 분리, 이전 A009·APP-return45 각 44개 전수 일치. 18건 통과. 실물 미작성, 직접 연결·실기 설치 HOLD. 다음은 CE 미디어 화면과 Bridge 잔류 PTE다.

- 77-2 · [Bridge와 VID](research/gd13my-hardware-acceleration/oasis77/DSP.md) ARM 22+12, 독립 검사 6건 통과. 잔류 6쪽과 VA 해제 실패 후 동일 PA 재사용을 확인했다. 물리 제출 금지. 개선형 첫 실행의 새 화면 번호 충돌을 분리해 media77b 대조 중.

- 77-3 · .061 가상 CE에서 UFN1/PDCI와 MUSBOTG/HCD를 구별했다. 로컬 진단 로그에 PDCI 판독 및 SW 두 사본 검증 추가. 현장 검사 20건 통과. PC는 연결 대상을 열지 않고 후보 개수만 확인한다. 다음은 음악 전송 시간축과 개선형 미디어 재검증.

- 77-4 · [시간축 분석](research/gd13my-hardware-acceleration/oasis77/TIMING.md). ACK 출력 168개, STOP 전용 7개, 합계만 59개. s70a 4초창 속도·음악 DATA r=0.9941. 현재 ADB 0대, 새 비교 미실시. 보존형 118개를 포함한 PC 3구성 132개 및 현장 폴더 ARM 18조건 확인. 다음은 media77d 화면 검증이다.

- 77-5 · [결과](research/gd13my-hardware-acceleration/oasis77/README.md) · [35개 진행표](research/gd13my-hardware-acceleration/oasis77/FEATURES.md). 개선형 media77d에서 USB→Bluetooth→USB 원상 복원, 터치 24쌍과 LCD 대조 통과. route77 PC ARM 128주기, 회귀 171건. 기존 76 해시 유지. 구형 조사 폴더 지도 복제본만 읽기 전용 통합, 수정 시 별도 복사 필수. D 20.73→25.43 GiB. 실기 설치·물리 DSP·원격 실행 HOLD. 다음은 사용자 승인된 Gate 0와 실폰 음향 검증이다.

## OASIS 76 · 20d47ff 이후

- 76-1 가상 CE 전용 --ddi76을 추가했다. .061 DDI의 두 할당 경로 PA 기록 직후와 반환 진입, camera.dll의 BA0 취득 및 4개 슬롯 구성 지점을 읽는다. 최초 DMA와 IRQ 해제 때 별도 UYVY 번호, 기본면, 키, 전체 LCD를 대조한다. 이전 카메라 회귀 9건 통과. ddi76a 진행 중. 실기 HOLD.

- 76-2 · 삼성폰 등록 포트 1-2 명시 선택과 사전 대조 추가. 잘못된 포트와 미등록 장치 거부 포함 17건 통과. ddi76a/b는 USB 읽기 0으로 비교 제외. ddi76c 실폰 DSP 인증, FM 복귀와 후방 2회에서 AA 768000×3 해제 후 CAM 829440×3 재할당 관측. .061 ARM 할당기 분할·병합 시험 추가. 4번째 주소의 소비 여부는 별도 추적.

- 76-3 · #31 개선형 map65=14. usb76x 가상 CE에서 미리보기 유지·같은 값 비활성, 연결·시동·출력과 후진/통화 및 홈 하단 6값 변경 후 순차 복원. 800×480 영역 11개와 전체 비교 6개 일치, 재백업 동일, FAT 4블록·CRC 정상. 13 해시 유지. 시작 화면과 감쇠량 개별 변동은 다음 시험.

- 76-4 · ddi76d에서 해제 요청 뒤 1·2장 더 기록. 176회 쓰기 및 IRQ 확인 전부 첫 CAM 임대 내부, 캡처 중지 이후 DDI 반환 진입. 버퍼 3개와 주소 산술 4개 구분. .061 Bridge 고정·자동 ARM 8건에서 길이 원본 전달과 실패 시 부분 PTE 잔류 확인. P0의 기존 검정은 기본면 키 대조로 재현 가능한 합성 경로만 확인. 171건 회귀 통과. 물리 실행 HOLD.

- 76-5 · 순정 VID 14·6 MiB와 DDI 8 MiB의 0x44 요청 형상으로 Bridge 합성 표 28개 섹션 생성 확인. 하위 화면 단위 해제 거절에도 주소 관리 함수가 호출되므로 임대 반환과 풀 해제는 분리. 실제 전원·캐시·버스 완료 미확인. ARM 15건 및 VIDEO PFN 188개 단일 오류 검사 통과.

- 76-6 · USB 정상 모드의 A2DP 재생 사전 증거 분류 추가. 현재 미재생은 비교 제외. ddi76c/d 모두 DSP 인증 종료 후 normal 복귀, 수신기 해제. s70a에서 압력 해소 및 영상 ACK 표식 뒤 94667.958 ms 동안 USB 읽기 성공 3825, 음악 허가 1281. 다음 헤더가 FIRST이므로 이 구간은 미완성 영상 본문 대기가 아니다. 기존 ACK·보호 시간 유지.

- 76-7 · usb76y에서 v2 8개 값 변경 및 선택 복원 후 재백업 동일. cycle76a 98단계 중 재읽기·이동 10회 및 61개 전체 LCD 검사 통과, 같은 탭의 시작과 10회 복귀 시 CE 가용 RAM 모두 115093504 B. 실물 USB와 ACC는 미검증. 원본·A009·복구·설치 패키지 변경 없음.

- 76-8 · [결과와 재현](research/gd13my-hardware-acceleration/oasis76/README.md) · [DSP](research/gd13my-hardware-acceleration/oasis76/DSP.md) · [35개 기능](research/gd13my-hardware-acceleration/oasis76/FEATURES.md) · [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md). 최종 회귀 174건, ARM 15건. 다음은 허가된 로컬 재생을 확인한 SW·DSP 대조, 개선형 22번 직접 복귀, DMB·후방 종료 증거 분리다. 실기 설치·물리 DSP·차량 원격 실행 HOLD.

## OASIS 75 · 91ae822 이후

- 75-1 PC ISP IRQ24의 쓰기 완료와 W1C를 AAP 수신과 독립적으로 기록한다. 첫 8장 이내 합성 화면 번호·VID2·알파·키를 함께 보존하며 기존 74 판정과 시간 제한은 유지한다. test_oasis75_camera 및 test_oasis74_camera 7건 통과. rear75a에서 FM 후 첫 후방 진입 확인 중. 실기 HOLD.

- 75-2 rear75a 실폰 DSP. FM 후 첫 후방 18192612 DMA0·18192613 IRQ 해제 모두 검정, 18192881에 번호 1, 이어 2. 두 번째 진입 번호 0부터 일치. 각 12개 번호 및 AA 복귀. 인증 종료 96/96 반환, 114/114 IRQ, USB normal, 음악 DATA 0. 74의 중단 시점을 재현했고 실기 판정은 별개다. 다음은 동일 guide73 DLL SW·DSP 대조와 Android 현재 상태 계측.

- 75-3 동일 guide73에서 sw75b 76장, dsp75c 95장. 모두 인증 종료 및 USB normal. A2DP를 선택했지만 Android 재생 0, Windows 피크 0. DSP IRQ 133/133 및 작업 119/119. dsp75c의 첫 DMA 번호 0·1 일치, 키 수는 미측정이라 패딩을 제외한 검사를 추가했다. 74의 4개 초회 포커스 카운터상 호스트 IN 호출 합계 11.167~58.337ms, 마지막 37B 반환~CE 요청 인식 4.002~54.755ms. 폰 내부 지연은 확정 불가. 음향·카메라 단위 시험 12건 통과. 다음은 swap75e, usb75d, burn75.

- 75-4 PC DSP 교대 슬롯 오염을 완료 전/IRQ 전 양쪽 슬롯에 주입해 수정 전 4건 모두 잘못된 완료 표시를 재현. Surface가 두 시점 모두 동료 슬롯 공백을 확인한다. 게시 후 정상적인 다음 요청까지 금지하지 않는다. surface·async 35건 통과. 이미 기동한 실폰과 burn75는 수정 전 프로세스이므로 별도 회귀로 구분한다.

- 75-5 개선형 13번 usb75f에서 재백업 동일·충돌·선택 복원을 검증했다. 800×480 화면 6개 대조 및 가상 USB v2·CRC 확인. usb75d 중복 탭 실수는 13번째 화면 불일치로 검출됐다. 12번 기존 해시와 실행 파일 크기 유지. tools/oasis75_backup.py 새태그, 기능표와 화면은 oasis75. 31번의 재백업 및 하단 복원 범위 완료.

- 75-6 PC 단일 DMA의 길이와 32비트 범위를 쓰기 전에 검사한다. 네이티브 쓰기 지도 주소·길이 회귀 포함 surface와 async 36건 통과. burn75 8회 224건, 별도 SDRAM 큐와 LICFG 초기화 queue75 3회 42건 모두 반환. 전체 CE와 물리 DSP 수명은 분리한다.

- 75-7 swap75e 미확인 1건의 분기 순서를 바로잡았다. swap75g 53장, 최종 swap75h에서 같은 세션 SW 13 → 후방 번호 8개 → DSP 6 → 순정 DMB → SW 52. 8번은 동일 tick의 기본면과 LCD 일치 후 NAVI에서 순정 무신호와 평면 해제를 확인했다. IRQ 19/19, 작업 13/13, 인증 종료, USB normal. 149건 회귀 통과. 실차 HOLD와 시동 초기 P0 분리 유지.

- 75-8 음악 DATA 중 복호 미제출과 STOP 정리, 동일 START 재개 작업 및 실제 ACK를 분리했다. capture에 13/4를 유지한다. tools/oasis66_ledger.py --rejoin <stages64.bin>. 과거 7개 로그 재집계, 167건 회귀와 별도 ARM 15건 통과. DSP+A2DP 실출력·동일 START AAC·안내 통화·CE 장기 자원은 미확인. [기록](research/gd13my-hardware-acceleration/oasis75/README.md) 및 [기능표](research/gd13my-hardware-acceleration/oasis75/FEATURES.md). 모든 시험 종료, 삼성폰 일반 모드. A009·보호 정책 유지, A010 동결, 실기 설치·물리 DSP·차량 원격 실행 HOLD.

## OASIS 74 · 4982ab0 이후

- 74-1 신규 후방 P0. PC late71 수동 후방 요청과 해제, 실패 시 가상 ADV7180 잠금·CCDC 클럭/쓰기·PCR·주소·stride·발행/거부·IRQ 및 평면을 기록한다. IRQ37은 카운터만 조회한다. 기존 P0 제한과 카메라 번호 기준 유지. 관련 회귀 18건 통과. rear74a 비교와 v74a 순정 터치 분기 추적 시작.

- 74-2 · `oasis_async_replay.py --count 6 --gop 2 --ownership --neutral-control --repeat74 6` 동일 프로세스에서 AA → 순정 DMB 요청 → AA 여섯 번. 96/96 반환, 각 회차 16개 UYVY 해시열 일치. 214.343초, Python 스레드 매회 1, private 77,713,408 → 74,207,232 B, 끝 세 회차 OS 핸들 229. PC 재생기 표본이며 CE 장시간 무누수 판정은 유보한다. 원본 Workspace/astra74/burn74.json. 다음은 실폰 후방과 종료 경계 대조.

- 74-3 · 실폰 rear74a의 FM 13번은 주파수 전 순정 기본면과 LCD 전체 해시 일치, VID2에는 해당 DSP 출력이 남아 기존 판정 실패. rear74b 후방 단독은 720×480 준비 후 536 tick 뒤 같은 주소의 700×476 캡처, 14번호, AA 25+31장, STOP 둘 포함 74/74 반환, IRQ 84/84, 인증 종료와 USB normal. 음악 DATA 없음. PC 관측기는 카메라 준비를 미결로 묶고 실제 동일 주소 캡처·IRQ 및 번호 검증을 요구한다. FM도 정확한 순정 LCD와 직후 FM 완성·평면 해제가 모두 필요하다. 115건 회귀 통과. fm73d 원인 소급 확정 불가. cycle74c에서 FM 결합 재검증 중.

- 74-4 · 10번 v74a는 117,95의 양쪽 메시지가 0xab8dc에 도착했지만 11 미표시. v74b는 LCD 표시와 순정 GetMessage 재진입을 각각 확인해 터치. 0xab8dc에서 같은 대상에 (238,438)·(117,95)·(117,307) DOWN과 UP 각 1쌍, 10→11→10 일치, 최초·복원 PNG 동일. 가상 CE 조작 완료. 별도 음량 제어나 제품 패치 없음. 실차 안내·경고음은 별개. cycle74c FM 주파수 중간 2장 미확인, 정상 기한에 시험 종료. 원인 분리 중.

- 74-5 · 비동기 C64x+ 단일 작업자에서 ARM 소유자 외 스레드가 DMA 중 close해도 통과하는 문제를 새 시험으로 재현했다. 소유자 검사 후에는 비소유자의 종료가 resume·해제 전에 거부되고 소유자가 join한다. test_oasis_async 21건 통과. OASIS 73의 계측 누락과 별개다. bt74d는 이 변경 이전에 시작했다.

- 74-6 · cycle74c 번호 14·15는 오버레이 0, 기본면=LCD, 최종보다 본문 355행 일치, 주파수 (300,123)~(502,172)만 차이. 이 시험은 실패 유지. stock73b 독립 대조를 통해 순정 중간 본문 해시를 고정하고 시각·상태 75행은 같은 전환의 완성 화면과 일치해야 하는 미결 검증을 추가했다. 117건 통과. 다음 실폰 FM·후방 결합 확인 필요.

- 74-7 · fm74g는 실폰 FM 14번째 중간 LCD 해시 120b5e39…로 cycle74c 두 장과 동일. 새 시험에서 순정 405행 본문, 동일한 상단 75행, 마지막 평면 해제와 AA 복귀 확인. 후방은 VID2 720×480 → 같은 주소 700×476, 첫 쓰기 1회, 완료 IRQ 0, 검정에서 시험 실패. 준비 증거에 최초 쓰기 직후와 직전 전체 평면의 동일 주소를 추가하고, IRQ·번호 없는 과거 로그는 여전히 미통과임을 확인. 기존 rear74b 정상 원장 보존. 다음은 gain74h 대조 시험.

- 74-8 · bt74d guide73에서 A2DP가 선택됐으나 3회 재생 요청 뒤 Audiosrv 피크 0. 계측한 DSP 화면 186장, IRQ 199/199, 반환 193/193, 인증 종료와 USB normal. 재생 입력마다 제어 요청 10회에 응답 6이 반복돼 guide73 전용 PC 대조 후보 gain74를 분리했다. 기존 빌드는 변경하지 않았다. 117건 회귀 통과. gain74h 실폰 대조 중.

- 74-9 · [시험·결함 기록](research/gd13my-hardware-acceleration/oasis74/README.md) · [35개 기능](research/gd13my-hardware-acceleration/oasis74/FEATURES.md). gain74h FM 및 후방 2회(번호 13/12), AA 90장, STOP 4, 126/126 반환, IRQ 144/144, 인증 종료와 USB normal, PC BT 해제. 음악 포커스 1과 6 모두 10회 응답, 피크 0. 입력 UP→첫 요청 관측 5.181~5.319초, 요청→응답 최대 37.794ms. PC 전용 대조만 유지. 132건 통과. 종료 수정 후 GOP5 4회 96/96 반환. 신규 후방 P0 첫 쓰기 경계는 모의 검증까지, 실폰 재포착 미완. Gate 0 준비만 유지. 차기 작업은 NEXT_TASKS.md.

## OASIS 73 · 4c28a57 이후

- 73-1 PC 전용 Independent.close에서 마지막 poll 전 실패한 Future가 누락되는 회귀를 재현. 직렬 종료 명령 뒤 오류를 확인하고 executor join 이후에만 shadow와 원본 참조를 정리. test_oasis_async 20건 통과. bt73a는 변경 전 프로세스. 물리 DMA 종료 근거로 사용하지 않는다.

- 73-2 bt73a 실폰. --guide73은 late71과 independent69에서 음악만 미광고. Android A2DP 활성 미디어 1→0, Windows 수신 Opened지만 Audiosrv 피크 0이라 가청 미확인. ch4 0, 화면 221, IRQ 235/235, 반환 229, GOODBYE 응답 1. 마지막 STOP 뒤 START 없는 종료라 observed 228로 실패. 새 코드는 인증된 종료에도 STOP 증거를 요구하며 ACK·표시 수 불변. fm73a부터 적용. 호스트 복귀는 pwsh에서 직접 return_oasis56_phone.ps1 -ReturnToMtp로 normal.

- 73-3 Surface.submit은 미반환 출력의 새 요청을 거부한다. QDMA 행 복사 전 부호 있는 stride 전체 범위를 검사한다. 38개 단위 시험 통과. oasis_async_replay --count 4 --gop 2 --ownership --dmb GDDTDMB.exe --neutral-control, 실제 .061 C64x+ 출력 AA→DMB 요청→AA 5+2+5개 반환, 12개 중간 DMA 관찰. DMB 방송·실물 캐시·버스 완료 보증 아님.

- 73-4 PC 응답→IRQ 사이 입력/출력 끝 바이트와 범위 위반 플래그 변경 3종에서 잘못된 완료 게시 재현. IRQ 시점에 재검사 후 67건 통과. 변경 전후 AA→DMB→AA 12개 출력 해시 동일, 12개 반환. 추가 검사는 실폰 세 시험 뒤 적용했으며 물리 캐시 완료 보장은 아니다.

- 73-5 bt73b DSP 78개 반환, IRQ 84/84. FM 75번째 50행을 순정 세로 프리셋 배경과 가로 FM 기준으로 분리. 203×50 주파수·단위 미표시 구간만 대체한 전체 SHA-256이 s72c 및 bt73b와 정확히 일치. 새 시험기는 독립 표본·무오버레이·AA 대상 없음과 마감 시 완성 본문을 요구한다. 106개 회귀 통과. 기존 두 실패는 유지. fm73b에서 실폰 재검증 중.

- 73-6 fm73b에서 새 IRQ 재검사 적용, DSP 18개 반환 및 IRQ 24/24. 13번째는 주파수 전이 아닌 405행 전부 이전 기본 평면. 일반 전환 분기가 기존 trace_primary61의 같은 세션 무출력 검사를 가로챘다. 수동 FM에만 해당 검사를 먼저 호출하고 마지막 FM 본문을 요구한다. 108건 회귀 통과. 10번 v73b는 GDdNavi 0x89430 UP만 관측. 10→11→10 미확인.

- 73-7 fm73c FM 주파수 중간 화면→완성 본문→AA→후방 12개 번호→AA 확인. 정상 GOODBYE 1, IRQ 102/102, 88개 반환, 최종 시험기 증거 87개로 실패. ACK 전송과 UART 사이 제출 경쟁을 합성 시험으로 재현·수정. STOP 기록은 실제 순번·시각 기준으로 별도 집계하며 기존 실패는 유지. 단위 회귀 110건 통과.

- 73-8 [결과](research/gd13my-hardware-acceleration/oasis73/README.md) · fm73d FM 복귀 후 후방 P0. 검정 LCD, 오버레이 1, 카메라 발행 0에서 시험 중단. IRQ 47/47, 반환 37, 폰 normal. 시동 P0와 별도. 추가한 geometry73은 모의 검증만 완료. 111개 회귀 통과. 다음은 평면 출처, 최초 카메라 발행 및 최종 STOP 집계 재검증. 설치·물리 DSP·차량 원격 실행 HOLD.

## OASIS 72 · 6a09341 이후

- 72-1 bt72a. USB 시험폰과 일치하는 Windows AudioPlaybackConnection 1개. 성공 직후 Closed라도 기존 기한까지 수신기를 유지하고 상태 변화를 기록한다. guide60 SW 실폰에서 음악 재생→목록→정지→종료. Android a2dp 미디어 1→0, PC Audiosrv 25개 중 25개 신호→0, USB 음악 0. 영상 DATA 90 ACK 91 검증 84, GOODBYE 응답·해제·normal. 차량 스피커 및 동시 안내 미확인. 개인 식별 자료 보존 없이 수치만 인계.

- 72-2 c72a .061 지도 인스턴스의 0x2710 해제 3회, 지도 범위 재등록 없음. c72b는 실제 12번 화면에서 얻은 컨트롤 번호와 현재 앱·창 동일성 및 전경·후방 검사를 거쳐 분 경계에 순정 0x19208 재사용. 홈과 지도 9:10 → 지도 9:11. c71a와 두 지도 화면 차이는 x233~262 y21~44뿐. PC 전용 map65=11. RTC·캐시 강제 쓰기 없음.

- 72-3 수동 후방 입력도 기존 번호 검사와 같은 상태로 연결. s72a 후방 13번호 후 STOP 미결 1건으로 dirty START. s72b는 별도 반환 원장으로 2회 복귀, 각 11번호. 종료 중 37번 제출 tick 18383602가 65번 송신 성공 18383569 뒤이면서 UART 폴링 18383613 전. 종료 실패 유지, 이후 송신 시각과 반환 증거가 일치할 때만 경계 교정. ARM 이스터에그 설정 저장·재독 64값, 잘못된 값과 소유권 상실 거부 확인. 실제 하이브 영속성은 별도.

- 72-4 s72c FM seq16. DSP 회신·IRQ·반환 후 표시 대상과 오버레이가 없고 기본 평면과 LCD 해시 동일. FM 본문 405행 중 355행 일치, 123~172행 50개 미확인. b66a/backE/b68b에서 같은 전체 해시 확인. 실패 유지. 다음 시험용 해당 띠의 RGB 차이 좌표 기록 추가, 최대 480000 B PC 임시 저장. 행·소유권 9개 시험 통과.

- 72-5 s72a 첫 영상 STOP까지 15,798행. USB 호출 밖 15224.639ms, read 200.908ms, write 44.730ms. 최대 호출 사이 1248.790ms 중 ch3 DATA 완료→ACK 직렬화 시작 약 1073ms. 영상 미결 0인 나머지 구간과 구분한다. 호스트 측 관찰이며 송신자 정책은 미확인. 32개 회귀 통과.

- 72-6 ARM 지도 시계 자정·중첩·소유권 변경과 USB ACK 이후 구간 분리 포함 34개 통과. 마지막 영상 ACK 성공 후 음악 STOP까지 11594.309ms, 이 구간 최장 USB 호출 사이 98.278ms, 음악 DATA 151개. STOP 이후 340ms에 영상 헤더가 왔으나 사이에 음악 START도 있어 음악 정지 단독 효과로 판정하지 않는다.

- 72-7 개선형 PC map65=12로 승인 이스터에그와 지도 분 갱신 결합. v72c 설정→홈→확장 터치→순정 패널 10→11 확인. v72d/e/f 즉시 + 입력 자동 왕복 실패. v72f 26768093 tick 같은 시각에 패널과 입력. 반복 부팅보다 입력 소유 창·DOWN/UP 확인 우선. [결과와 화면](research/gd13my-hardware-acceleration/oasis72/README.md) 및 [기능표](research/gd13my-hardware-acceleration/oasis72/FEATURES.md). 실기 HOLD 유지.

## OASIS 71 · 1c9405b 이후

- 71-1 map65=8은 승인 grid 4개를 오프라인 개선형 숨김 메뉴에 연결했다. 6번 기존 이미지 해시 유지. p71a 두 미리 듣기 완료, 미반환 0, 설정 닫기·재진입 before25/33 일치. 4곡×4음량 ARM 검증. 전원 이벤트·지연 실행은 실기 확인 전 비활성.

- 71-2 late71은 split70의 작업 분리를 유지한다. 선행 START·허가 전 AAC DATA가 유효 화면까지 지우던 ARM 실패를 재현하고 보존 조건 수정 후 실제 ARM AAC 출력 일치. 포커스·PONG·3초·유효한 화면·세션 일치 조건 유지. 46건 통과. 채널별 START/STOP 원장은 송신 요청과 성공을 분리한다. 원장 2건 추가 통과.

- 71-3 [BMW 비교](research/gd13my-hardware-acceleration/oasis71/BMW.md)와 채널별 미결 구간 산출. test_oasis71_credit 3건 통과. s70a 98.320초 중 95.563초는 완결 영상 ACK 대기 0이면서 음악 미결. 폰 수신 시점은 미상. s71b/c 기존 후방 실패 직후 평면과 발행 번호를 보존하도록 계측. 판정 변경 없음.

- 71-4 s71a~d 후방 3회, FM 1회 모두 화면 검증 실패로 중단. 브리지 회수·일반 USB 복귀 확인. s71b 카메라 #2 발행 당시 #1 표시, s71c 최초 발행 전 실패. s71d 기본 평면과 합성 결과 일치. 기존 failure71.overlays는 슬롯 수였으므로 ack.lcd.overlays로 교차 확인. 이후 DSP→평면, 평면→LCD를 분리하고 결합 조건 유지. 합성 시험과 원장 4건 통과. 실폰 재합류·정상 종료 미확인.

- 71-5 [통합 기록](research/gd13my-hardware-acceleration/oasis71/README.md) 및 [35개 기능](research/gd13my-hardware-acceleration/oasis71/FEATURES.md). 지도 갱신은 있으나 0x8bfe4·0x19208은 6회 이후 정지. 수신자 미확인 보정 제외. map65=9 관찰과 8 음원 후보 재빌드 해시 일치. 다음은 화면 실패 경계와 순정 타이머 등록 추적, 10번 안내 설정 복원 확인.

## OASIS 70 · 832ae15 이후

- 70-1 3cd8597 이후 승인 검토용 음원 변경까지 832ae15에서 승계. PC 전용 map65=6은 pairs90 현대03·제네시스02 WAV 4개 해시 고정 후 모노 48k PCM16으로 변환. p70a 가상 CE O66 done 2회, 미확인 반환 0. 사용자가 새 굿바이 G4 E4 D4 C4 G3 C4를 요청하여 Workspace/astra70/six에 새 PC 청취본 저장. MIDI 음높이·박자·해제 및 ZIP 8개 대조 완료. 새 굿바이 선택 대기이며 p70a와 구분. 시동 이벤트와 물리 출력 미연동.

- 70-2 peer70 PC 후보. 같은 음악 세션과 영상 소유권·포커스 반환 응답을 확인해 AAC 재합류를 허용한다. USB 중첩 송신 실패 시 콜백·완료·CloseTransfer 확인 전에는 소유권을 유지한다. ARM 포함 37건 통과. 새 굿바이 G4 E4 D4 C4 G3 C4는 Workspace/astra70/six 청취본에만 반영. 시동·종료 연동 보류.

- 70-3 b70b 기본형 실폰 569초 인증 종료, GOODBYE 왕복 및 normal 확인. AAC 197/197 복호, 180 슬롯 ACK, STOP 뒤 17 폐기. DSP 64구간에 AAC 중첩 없음. 새 사용자 그림에 따라 grid에만 90 BPM 굿바이 두 곡 갱신. 7음 뒤 한 칸씩 쉬고 G3+D4, C4+G4. 웰컴 바이트 보존, MIDI 11개 음표 및 ZIP 검증. six 보존.

- 70-4 r70c에서 마이 메뉴 회귀 의심 해소. 전체 지도만 남는 마지막 화면으로는 판정할 수 없다. 홈 (778,461)과 해시가 일치하는 순정 지도 (53,32)에서 모두 마이 메뉴 2adf90c93b52를 거쳐 지도 91d5ae52a35e로 자동 복귀했다. tools/oasis70_route.py는 두 경로 모두 팝업과 복귀를 확인한다. 시계 불일치는 별도 미해결.

- 70-5 split70 기본형 s70a 삼성폰 + 가상 CE 361.71초. 별도 복호 스레드, CPU 스냅샷 768024 B, 표시는 기존 소유자. 실폰 AAC 1302개 중 15개 621.796ms가 PC DSP 작업과 겹쳤고 이 구간들에서 USB 완료 821회. STOP 뒤 2슬롯 폐기, GOODBYE 왕복·USB normal 확인. 98.320초 영상 공백 중 DSP 2.042초, 마지막 영상 ACK 이후 95.563초. 39건 통과, 재빌드 해시 동일. 새 헤더가 STOP 수신 표식보다 0.823ms 빨랐다. 실제 폰 내부 송신 및 장시간 FM·후방 회수 미확인.

- 70-6 [결과·시험 조건](research/gd13my-hardware-acceleration/oasis70/README.md)과 [35개 진행표](research/gd13my-hardware-acceleration/oasis70/FEATURES.md), FIELD 갱신. grid는 최신 청취본, p70a는 이전 음원으로 메뉴 검증. 별도 승인 전 자동 전원 이벤트와 종료 지연 실행 금지. 다음은 마지막 영상 크레딧, 동일 START 포커스 재합류 및 순정 시계 타이머 대조.

## OASIS 69 · b732c8a 이후

- 69-1 기준 b732c8a 확인. Workspace/astra69에 FluidSynth v2.6.4 ZIP SHA 및 GeneralUser GS v2.0.3 Git blob 대조. tools/oasis69_score.py가 직접 작성한 두 계열 각 세 쌍의 MIDI를 렌더링하고 기존 oasis68_listen 재사용. audition/listen.wav 52.5초, OASIS69-WAV.zip. 12개 각각 3.73~3.99초, 스테레오 48 kHz PCM16, -5 dBFS. 통합본 구간별 바이트·ZIP 대조 통과. 제작자 음악 사용 허용, 외부 샘플 출처 일부 미확정. 악기 파일 배포·CE 적용 없음. 다음은 시계와 FM·USB 분석.

- 69-2 PC 전용 admit68 고정 DSP 후보에 --independent69 추가. 기존 shadow 작업자와 소유권 검사를 재사용하고 worker69.json의 C64x+ 실행 구간을 AAC 78/79 및 IN 완료와 교차한다. 포화·역순·동기 기록 혼입은 거부. 사전 이미지 검사 및 test_oasis69_overlap/test_oasis_async 20개 통과. b69a 실폰 결과와 clock69a 시계 호출 추적은 별도 기록 예정.

- 69-3 b69a 실폰에서 고정 DSP 65회 반환, LCD 60회 확인, 71회 IRQ 처리. ACK/보호 정책 유지. 491 DATA에서 146 복호, 슬롯 ACK 139, STOP 뒤 2개와 포커스 처리 중 5개 회수. C64x+ 69.298초 구간 AAC 교집합 0, IN 반환 0. 8.870초 간격 뒤 기존 조각 계속. 종료 시 poll_failure와 IN 취소 미확인 1회, 정상 GOODBYE 실패, 호스트 normal 복귀. ledger(rejoin=True)는 중단·반환 확인 후에만 재시작 수용. 관련 27개 시험 통과.

- 69-4 영상 14→15 헤더 간 8870ms에 DSP 작업 0ms. 65회 작업 직후 모두 영상 ACK 송신 진입. FM 미확인 행 구간 기록 추가. 가상 CE clock69a·b 시계 잔류와 마이 메뉴 회귀 의심. 순정 ARM 시계 분기 9개, PC 단위 시험 32개 통과. 다음은 종료 중 81번 콜백 불확실성과 지도 입력 취소 분리. [기록과 캡처](research/gd13my-hardware-acceleration/oasis69/README.md).

- 69-5 사용자 격자 모티프 93 BPM. tools/oasis69_motif.py로 기존 FluidSynth와 검증한 GS 뱅크를 재사용했다. Workspace/astra69/motif93에 4초 12종과 listen.wav 53.5초, OASIS69-Motif93.zip 보관. 8분음표 단위로 해석한 웰컴 A3 D4 F4 B4 C5 F5 쉼 A3+F4 쉼 D4+B4를 기준으로 조옮김 및 하행 편곡. 실제 MIDI 12개 음정·타이밍·노트 해제와 PCM 48k 스테레오 16bit 피크 -5dBFS·통합본·ZIP 일치 확인. 기존 시안 보존, 사용자 선택 전 적용 없음. 69-4 안정성 및 UI 후속 작업 유지.

- 69-6 새 굿바이 격자 F4 B4 C5 E5 C5 쉼 B3+G4 쉼 D4+B4, 90 BPM. tools/oasis69_motif.py에 순서대로 astra69, 새 출력 경로, 기존 motif93 경로를 넘긴다. Workspace/astra69/goodbye90에 6개 새 굿바이와 기존 웰컴 6개, goodbye.wav 26.5초, listen.wav 53.5초 및 ZIP 보관. 웰컴 원본과 바이트 일치, MIDI 음정·발음·해제 및 WAV·ZIP 검증. 선택 전 펌웨어 적용 없음.

- 69-7 tools/oasis69_rubato.py로 굿바이 6종의 반음, 경과음, 화성 및 연주 시점 재편곡. Workspace/astra69/rubato에 신곡 6종과 기존 웰컴, goodbye.wav, listen.wav, OASIS69-Rubato.zip 및 별도 compare.wav(번호별 이전→신규). MIDI 음정·타이밍·해제, 48k PCM16 스테레오 4초 피크 -5dBFS, WAV·ZIP 대조 통과. 사용자 선택 전 CE 적용 없음.

- 69-8 웰컴 원본 93 BPM 유지. 굿바이 90 BPM 원래 7개 발음 위치와 두 쉼을 전 악기에서 확인. 웰컴의 끝 화음·베이스·악기를 재사용했다. 각 계열 02만 첫 음을 솔로 조정. tools/oasis69_motif.py astra69 astra69/pairs90 astra69/motif93 --paired (Workspace 기준, 출력 폴더 신규). MIDI, WAV, ZIP 및 6개 pair.wav 구간 대조 통과. 선택 전 펌웨어 적용 없음.

## OASIS 68 · b279cdf 이후

- 68-1 기준 b279cdf, 작업 트리 정상. tools/oasis58_live.py의 PC probe60+stage64에서 영상 헤더 번호·길이·조각 표시만 95번으로 기록. tools/oasis68_join.py에서 68번 BearSSL 입력의 남은 바이트 및 순서 대조. 병합·누락·겹침 등 6건 통과. 실폰 b68a 기본형 ringbase66 DSP 진행 중. 중단 시 Workspace/astra68/b68a.log, normal68.log 먼저 확인. 이미 종료 시 호스트 복귀 예약, 중복 금지. 다음은 음악 재생 중 FM 왕복, astra61/b68a/stages64.bin 분석, 시계 및 연계 조작. 기존 보호 정책과 두 후방 P0 유지.

- 68-2 b68a 실폰 음악 재생 확인. 헤더 107개 길이 대조. 전체 최장 공백 20.747초는 음악 없음. 음악 포함 최장 81→82 신규 메시지 12.196초, 음악 DATA 140개, USB IN 반환 445회·예외 0, 다음 헤더→TLS 7.86ms. AAC 구간 1.778초, PC DSP 0.809초, 전체 중첩 0. 폰 내부 정책·물리 DSP 성능은 판정 불가. FM 69번은 기존 기본 평면과 동일, 70번 미확인, 71·72 FM. 보호 조건대로 NAVI 요청 전 시험 실패, 정상 GOODBYE 아님. 호스트 normal 복귀. 음악 구간 필터 포함 7건 통과. 다음은 clock68a CE 지도·홈 시계 대조, 전환 평면 근거 확보.

- 68-3 PC 오프라인 한정 map65=5. 17~19에서 사용한 홈→순정 바로가기의 합성 입력이 실제 입력보다 늦게 도착하는 경합 보완. GDdNavi에서 대기 중 새 누름·캡처 변경·취소가 오면 취소하고 짝 없는 UP도 차단한다. 기존 1초·지도 소유권·후방 검사 유지. tests/test_quick68.py ARM 12건 통과, NAVI 4666368 B. 이전 후보 유지. 다음은 clock68a(기존 4)와 신규 5의 마이 메뉴 실동작·분 경계 대조.

- 68-4 b68a 81→82간 게스트 3307.59ms, 호스트 12195.60ms. 82번은 영상 ACK 성공 표식 10699.58ms 뒤, CE 음악 STOP 처리 표식 0.244ms 전 호스트에 도착. 원장 141 복호·138 DATA ACK·STOP 정리 3. 음원은 Sound 도구 미연결로 생성 전이다. tools/oasis68_listen.py가 3~4초 PCM16 48 kHz 12개를 -5 dBFS로 변환·신규 저장·재독하고 중복 거부. 합성 시험 데이터로만 검증, 펌웨어 불변. 분석·WAV 7건 통과. 다음은 quick68b 확인.

- 68-5 [가상 CE 화면·실폰 분석](research/gd13my-hardware-acceleration/oasis68/README.md) 및 기능표·FIELD 갱신. clock68a 지도 9시 08분 고정 재현. quick68a 추적 중 불완전 종료, quick68b 실제 하단 가장자리로 순정 마이 메뉴 진입 성공. 신규 FM 행 비교 포함 15건 통과. b68b 진행 중. astra68/b68b.log 및 normal68b.log 확인, 호스트 복귀 중복 금지.

- 68-6 b68b 기본형 실폰 FM 유보. 미확인 40번 본문 405행 중 355행이 FM, 이전 단독 일치 0행, 미분류 50행. 헤더 65→66 음악 310건·STOP 없이 재개. ACK 뒤 15.282초. 324번째 복호 결과 직후 원장 2개와 실제 pending 1개 불일치. 호스트 normal. A2DP USB폰 대응 0/0. 별도 PC admit68에서만 화면 선점 시 큐에 넣지 못한 PCM을 96번으로 구분, 기존 기록 판정 유지. 빌드 262144 B 및 preflight 통과. 원장·ARM 관련 8건 통과. b68c 진행 중, Workspace/astra68/b68c.log 및 normal68c.log 우선, 재연결 중복 금지.

- 68-7 b68c 종료·호스트 normal. 신규 96번 표식 실폰 확인. 복호 384 = DATA ACK 382 + 큐 정리 1 + 등록 전 선점 1. 헤더 공백 24.818초, 선점 2화면 미확인으로 중단. b68a와 동일한 기본 평면 해시 순서 재현. 최종 FM 표본에서 행 비교하도록 보완, 관련 회귀 18건 통과. [68 결과와 다음 작업](research/gd13my-hardware-acceleration/oasis68/README.md). 시계·후방·장기 시험과 음원 미해결. A009·A010·Gate 0·실기 HOLD 유지.

## OASIS 67 · 4413d79 이후 · 중단 대비 기록

- 시작. experiment/native-navy 기준 해시와 깨끗한 트리 확인. 66의 [35개 상태](research/gd13my-hardware-acceleration/oasis66/FEATURES.md)와 [실폰 기준](research/gd13my-hardware-acceleration/oasis66/PHONE.md)을 승계한다. 다음은 영상 공백의 호스트 구간 분리와 FM 전환, AV66 가상 CE 연결, 홈·지도 시계, 17~19 연계 조작, 화음과 WAV 검토다. 후방 P0 두 건·Engineering Mode·GPS는 열어 둔다. A009 보존, A010 동결, Gate 0 준비, 엄격 TLS·ACK·보호 시간 유지, PC DSP만 활성, 설치·물리 DSP·원격 실행 HOLD.

- 67-1 전송·FM. tools/oasis67_gap.py에 ../Workspace/astra62/r66c와 ../Workspace/astra61/b66a를 전달했다. 최장 완결 영상 공백 118.545/70.473초 안에도 IN 반환 4394/3579회, 음악 DATA 1445/1146회. AAC 실행 구간 53.211/30.902초, WaveOut 구간 2.352/1.451초는 중첩 가능한 벽시계로 단독 원인은 미확정. 기존 기록의 DSP 시간은 미상. oasis_guest_core 및 oasis58_live의 ring66/ringbase66에 동기 0x803 전후 92/93, 실패 94 표식을 추가했다. oasis49_live의 fm-cycle은 수동 radio와 달리 oasis57_guest의 기존 FM 판독·복귀를 사용하며 미판독 시 중단한다. unittest test_oasis67 test_oasis66 6건 통과. 다음은 음악 중 실폰 fm-cycle과 종료, 신규 92/93 측정이다. 이전 b66a 실패와 두 P0 미해결.

- 67-2 선택 음원. chime67.h는 map65=4 전용, 기존 66은 3으로 유지. 두 화음과 네 음 선율, 600 ms·48 kHz·스테레오·기존 버퍼 유지. tools/oasis66_tones.py 새폴더 --score67 로 ARM 4종 생성·재독, 50% 피크 절댓값 최대 2235, 양쪽 동일·양끝 0. 로컬 Workspace/astra67/score67/listen.wav는 음량 보정 비교본. GDdNavi 4666368 B, SHA256 74fb85965951a5dd952610d497182e74ec10ea79220f340715a1004a471166b4. 다음은 가상 CE 연결·미리 듣기와 사용자 WAV 입력 검증. 자동 재생·종료 지연은 하드웨어에 연결하지 않는다.

- 67-3 tools/oasis67_preview.py view67a 실행 중. Workspace/astra67/view67a.log 및 Workspace/astra62/view67a/before*.png부터 확인. 기존 오프라인 격리 분기에만 map65=4 허용. BT 실제 파일 해시가 66 캡슐과 달라 전체 이식 없이 GUID 일치 8개 픽셀 영역만 이식. oasis67_ui에서 BT 7384 및 AV 5394개 512 B 구간의 COW 변경과 체인·재독 해시 통과. 시험기 시작 후 음원 프로필 선택 기준을 조작 번호에서 첫 미리 듣기 명령으로 정리함. 관련 6개 회귀 통과. 다음은 FM·DMB·지도 캡처, 7회 입력과 음원 결과 확인, BT 실연결 및 실제 볼륨은 별도.

- 67-4 tools/oasis67_wav.py 입력.wav 새출력.wav 50. PC 전용 사용자 음원 검사와 미리 듣기 파일 생성. 표준 44바이트 헤더, 48 kHz PCM16 모노/스테레오 최대 600 ms, 고음량 억제, 무음 패딩 및 신규 파일 재독. test_oasis67_wav 2건 통과, score67/theme1-welcome.wav로 portable.wav 생성 확인. 메타데이터 청크·기타 형식 미지원. CE에서 외부 파일 자동 재생이나 개인 음원 내장은 하지 않는다. 다음은 view67a 진행 확인.

- 67-5 view67a 종료. [FM](research/gd13my-hardware-acceleration/oasis67/ce02.png) → DMB(ce03) → 지도(ce04) 모두 9시 09분. 짧은 구간이라 장기 시계 오차 판정은 보류. 7회 입력 후 [숨은 메뉴](research/gd13my-hardware-acceleration/oasis67/ce22.png) 웰컴·굿바이 64M 시험 프로필에서 완료 2회, 취소·격리·시간 초과 0. 종료 전 가용 RAM 114094080 B. 실제 스피커·BT 화면 미확인. 다음은 실폰 기본형 b67a의 FM 왕복·종료와 DSP 계측 확인. 중단 시 astra67/b67a.log와 normal67.log 우선 확인, 호스트 복귀 중복 실행 금지.

- 67-6 기본형 b67a 종료 및 호스트 normal 복귀 완료. ringbase66 + PC DSP, 제어 fm-cycle 1회 → FM 본체 확인 → 131877틱 후 NAVI(unresolved 0) → AA 대시보드 → 앱 목록 종료. GOODBYE 송수신 각 1, released True, 수신·취소 실패 0. 98장 중 LCD 86, FM 전환 4, 표시 대상 없음 6, primary61 2. DSP 92/93 각 98, 실패 94 없음. 최대 완결 DATA 공백 4036.37 ms 중 DSP 212.14 ms, 음악 없음. 최소 가용 RAM 표본 111329280 B. 회귀 23건 및 ARM 4건 통과. 다음은 음악 DATA 확인 후 같은 조건 재측정. b66a 원인은 미확정이며 시험기 조작 개선과 제품 수정 구별. 원본은 astra61/b67a, astra67/b67a.log. [기록](research/gd13my-hardware-acceleration/oasis67/README.md).

- 67-7 oasis67_gap.py 영상 TLS 입력 공백을 분리했다. r66c 첫 표식 전 117.776초에 음악 1445개, b66a 표식 사이 67.404초에 1136개. gap63은 각각 신규·후속 조각. 표식 경계와 헤더를 시간만으로 결합하지 않는다. test_oasis67 3건 통과. 다음은 공통 헤더 번호로 연결, 음악 중 FM·DSP 시험, 분 경계 시계와 BT 실화면·10번 지도 음량 범위 검증이다. 후방 P0 계측 보존. D 여유 약 21.26 GiB.

## OASIS 66 · de91c88 이후

[후방 P0와 순정 ARM](research/gd13my-hardware-acceleration/oasis66/README.md) · [삼성폰 6회](research/gd13my-hardware-acceleration/oasis66/PHONE.md) · [화면·시동음](research/gd13my-hardware-acceleration/oasis66/UI.md) · [35개 기능](research/gd13my-hardware-acceleration/oasis66/FEATURES.md) · [현장](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

- 원본 tab64f 조작을 64 앱과 65 PC 타이머로 재생한 origin66a는 해제 검정 후 복귀했다. TMAR 동값 쓰기가 관측되지 않았고 원본 당시 해당 기록이 없어 P0를 닫지 않는다. 순정 시동 초기 지연은 별개다.
- PC r66c/b66a에서 AAC 1457/1148개 복호. 각각 마지막 2개는 STOP 정리, 소비 ACK와 구분. 영상 공백·수동 FM 이탈과 기본형 후방 전환 미판독은 남는다. b66c에서 음악 없는 SW 왕복과 정상 종료 확인. AAC·안내·DSP 동시 성공으로 해석하지 않는다.
- 별도 개선형 chime66e에서 17~19번 홈 하단·지도 범위 검증. 7회 터치와 대체음, 설정 재진입 확인. 부팅 환경 미리 듣기 2회 시간 초과, AA 속도 별도 시험 2회 완료. 자동 재생·종료 지연은 정책 시험만 했다. AV66은 메모리 변환만 확인했다.
- 원본·A009 보존, A010 동결, Gate 0 준비, 엄격한 TLS·기존 보호 시간 유지. NEON 종료, 실기 설치·물리 DSP·차량 원격 실행 HOLD.

## OASIS 65 · e1b4b23 이후

- [후방 P0와 CE 비교](research/gd13my-hardware-acceleration/oasis65/README.md) · [실폰과 USB](research/gd13my-hardware-acceleration/oasis65/PHONE.md) · [35개 기능](research/gd13my-hardware-acceleration/oasis65/FEATURES.md) · [현장](research/gd13my-hardware-acceleration/oasis40/FIELD.md).
- PC 타이머가 현재 카운터와 같은 TMAR 쓰기를 놓치던 문제 수정. x65h의 후방 3차 실패와 x65i의 3회 복귀를 구분한다. 원본 tab64f는 해당 레지스터 기록이 없어 P0 유지. 19번 하단 선택과 18번 동일 지도 복귀는 개선형 한정 부분 구현이다. 표시와 터치 대상 분리, 선점 뒤 이어진 UP 차단. 홈 설정·연결 관리 버튼 추가 없음.
- 65 실폰은 타이머 수정 전 별도 PC 후보. IN·OUT 통지 및 AAC 작업자 1개, 기존 ACK·보호 시간 유지. 기본형 base65a, 개선형 duo65c만 전체 단계 짝 검사를 통과했다. 영상 정체 P1 유지. 포화한 pump 및 STOP 대기 3개가 있는 edge는 승격 금지. 마커 손실 duo65a도 처리율에서 제외. 강제 분리와 늦은 통지의 실제 자원 회수 미검증.
- 무료 기본형과 개선형, 원본·A009 보존, A010 동결, Gate 0 준비, 엄격 TLS, NEON 종료. 실기 설치·물리 DSP·차량 원격 실행 HOLD. 순정 시동 직후 후방 P0 별도 유지.

## OASIS 64 · 4f4954f 이후

[결과 및 가상 CE 화면](research/gd13my-hardware-acceleration/oasis64/README.md) · [실폰 계측](research/gd13my-hardware-acceleration/oasis64/PHONE.md) · [35개 진행표](research/gd13my-hardware-acceleration/oasis64/FEATURES.md) · [현장](research/gd13my-hardware-acceleration/oasis40/FIELD.md).

- **P0 추가**. tab64f에서 USB 설정 선택 복원 후 순정 완료 정체와 후방 진입·해제 뒤 검은 LCD. tab64g에서 복귀했다. 별도 대조한 63·64 후보(tab64h·i)는 각각 후방 LCD 번호 16개와 전체 지도 복귀를 확인했으나 실패 시점과 부하가 달랐다. 기존 시동 초기 지연과 분리하고 번호가 표시된 후방 프레임과 해제 후 올바른 화면을 확인한다. 64 버튼은 --backup64 PC 전용으로 격리했고 63 실행 파일 해시를 유지했다.
- 선발행은 512바이트 IN 한 개로 제한한 PC 실험이다. 개선형 호스트 실시간 소비율 34.53 → 39.27%, 기본형 41.30%. WaveOut을 생략해도 정체가 남았다. 기본형 및 개선형 DSP AAC의 앱 목록 종료 경로만 통과했다. ACK·보호 시간·인증을 변경하지 않았다.
- 19번 하단 바로가기에서 선택·저장·복원·음량창·첫 탭 복귀까지 확인했다. P0과 실기 ACC 확인 전 제품 완료 판정 보류. 무료 기본형·개선형 정책, A009 보존, A010 동결, Gate 0 준비, NEON 종료, 실기 설치·물리 DSP·차량 원격 실행 HOLD 유지.

## OASIS 63 · 671f75d 이후

[결과와 CE 화면](research/gd13my-hardware-acceleration/oasis63/README.md) · [실폰 전송](research/gd13my-hardware-acceleration/oasis63/PHONE.md) · [순정 FM·위치](research/gd13my-hardware-acceleration/oasis63/STOCK.md) · [35개 진행표](research/gd13my-hardware-acceleration/oasis63/FEATURES.md) · [현장](research/gd13my-hardware-acceleration/oasis40/FIELD.md).

- 개선형 GDdNavi는 1e9ef12 tabW. 미디어 접근 정보와 USB v2 홈 하단 선택 복원을 포함한다. 홈의 별도 설정·연결 버튼은 없다. 음량 해제 뒤 터치가 지도로 흐르는 자식 창 실험은 채택하지 않았다.
- PC 기본형 base63b의 DSP → 후방 → SW → FM → DSP 후 정상 종료 미확인. 개선형 plus63a·b는 실폰 AAC와 DSP로 인증 종료했지만 음악 중 영상 공백이 있다. 마지막 시험 후 삼성폰은 호스트에서 일반 USB로 반환했다. 연결 대상이 일치하지 않아 A2DP를 열지 않았다.
- 다음 시험의 호스트 계측은 7374450. 메시지 완료 뒤 요청 사이의 46.909 ms 평균을 USB·게스트·TLS 단계별로 더 나눌 것. 기존 ACK·시간·TLS 보호 유지. A009 보존, A010 동결, Gate 0 준비만 유지. 실기 설치·물리 DSP·차량 원격 실행 HOLD. 시동 직후 후방 복귀는 실기 P0다.

## OASIS 62.2 · 개선형 후속 c12373a

[실제 800×480 가상 CE 화면과 판정](research/gd13my-hardware-acceleration/oasis62/integrated/README.md) · [35개 진행표](research/gd13my-hardware-acceleration/oasis62/FEATURES.md) · [현장](research/gd13my-hardware-acceleration/oasis40/FIELD.md). 99684ad에서 설정 진입을 내비설정 → 기타 → 편의 기능으로 통합했다. 연결 관리와 소프트웨어 정보는 시작 및 연결 탭 안에만 있다. 홈 상단은 홈·순정 AV 시계·AA다. 미수신 시 순정 0을 노출하며 속도 가림막이 없다. 안전 판단으로 사용하지 않는다.

tabT는 `tools/oasis50_live.py --map63 <새 실행명>`으로 가상 부팅했다. 마이 메뉴와 지도 음량 중 하단 한 칸을 선택하고 개별 초기화·재진입, 실제 순정 음량창, 지도 북쪽 고정, 연결 관리 재조회, 정보 화면 위 가상 후방 선점과 복귀를 확인했다. 확대 시험 190건 통과. tabQ의 기타 무응답 1회, 음량창 종료·자동 실행 설정 뒤 홈 아이콘 누락, 유효 GPS 미확보는 남았다. 실폰 재시험은 하지 않았다. 아래 linkH는 통합 이전 후보이며 음악 중 영상 정체는 여전히 미해결이다. 설치·물리 DSP·차량 원격 실행 HOLD, A010 동결.

**최종 확인** · [linkH](research/gd13my-hardware-acceleration/oasis62/PHONE.md)에서 23.597초 대기, PING/PONG 3쌍, 홈 복귀, 실제 새 영상과 GOODBYE를 확인했다. 음악 없음. linkD·E·G 실패는 보존한다. 마지막 시험 후 폰은 일반 USB 모드다.

## OASIS 62 · 16fce86 이후

[실제 CE 화면](research/gd13my-hardware-acceleration/oasis62/README.md) · [실폰과 DSP](research/gd13my-hardware-acceleration/oasis62/PHONE.md) · [35개 기능](research/gd13my-hardware-acceleration/oasis62/FEATURES.md) · [현장](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

- c98b04c 기준 home62 + route1과 선택형 idle1은 PC 전용이다. 등록한 파일과 빌드 옵션은 tools/oasis47_phone.py, tools/oasis58_live.py에 있다. route1은 linkB~F, idle1은 linkG부터다. 개선형 UI만 GDdNavi의 지도/메뉴 처리와 AV 리소스를 사용한다.
- 단일 폰 인증 중 가상 NAVIMENU로 지도, 집 아이콘과 ‘AA로 복귀’로 투영을 확인했다. 20초 수신 기한에 닿는 문제를 분리하려고 기존 AAP PING을 사용했다. 8초 보호, USB 기한, 엄격한 인증과 ACK 유지. 음악 도중 영상 117.158초·86.043초 공백은 미해결이다.
- 순정 기타 설정과 홈의 저장 보호 공통화, 선택 초기화·USB 파일 선검사·FM·DMB 수정과 해당 검증 경계는 기능표에 있다. 순정 소유 데이터와 경고음에는 개입하지 않는다.
- 실기 설치·물리 DSP·차량 원격 실행 HOLD, Gate 0 준비와 초기 후방 해제 P0 유지. A009·이전 후보 보존, A010 동결, NEON 종료. 실폰은 가상 CE를 끝낸 후 전용 도구로 일반 모드 복귀가 우선이다.

## OASIS 61 · 8deae32 이후

[총괄 및 CE 화면](research/gd13my-hardware-acceleration/oasis61/README.md) · [실폰·DSP](research/gd13my-hardware-acceleration/oasis61/PHONE.md) · [35개 기능](research/gd13my-hardware-acceleration/oasis61/FEATURES.md) · [회수본 검사](research/gd13my-hardware-acceleration/oasis61/FIELD_TOOLS.md) · [현장](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

- PC COW 한정. 64e5aae AAC 재합류 및 서비스 상태, 5ad0bb4 회수 자료 검토, 252ba81 홈과 소리 선호, 899059c 전환 판독, c943b0d USB 선택 복원, 12dbdc7 표시 권한 재검사, 31403c5 빈 가수명 처리. 초기에 만든 status1과 최종 visible을 구분한다.
- Workspace/astra61의 ownerH 개선형은 후방·FM, coreI 기본형은 후방·무신호 DMB 뒤 같은 실폰 세션에서 DSP→SW→DSP, NAVI 복귀와 정상 GOODBYE를 통과했다. 51/51와 55/55는 PC DSP 반환 수다. LCD 확인 DSP 36·39장. 실폰 이후 BT 가수명 변경은 ARM과 artJ COW 사전 검사만 통과했다. 67개 회귀 통과. 폰 일반 모드 확인.
- AAC START/DATA가 없어 실제 음악 영상 공백과 재합류·안내 혼합은 미확인이다. A2DP는 활성 페어링 없음. 장시간 자원, 부분 지도·유휴 정지, 실버튼 NAVI, 시동 후방 P0가 남았다. 이전 화면 판정 실패는 그대로 보존했다. ACK·8초·엄격한 TLS 유지.
- 무료 기본형·개선형 정책 유지. A009·이전 후보 보존, A010 동결, Gate 0 준비 유지. 실기 설치·물리 DSP·원격 실행 HOLD, NEON 종료.

## OASIS 60 · 81caa61 이후

[실행 요약](research/gd13my-hardware-acceleration/oasis60/README.md) · [폰과 USB](research/gd13my-hardware-acceleration/oasis60/PHONE.md) · [공개 SDK·대체 경로와 HG](research/gd13my-hardware-acceleration/oasis60/SDK.md) · [기능표](research/gd13my-hardware-acceleration/oasis60/FEATURES.md). d2417be 단축 IN·선읽기 대조와 guide60, 85c2981 DSP 회수와 LCD 검사, d64c088 개선형 제품 정보. 별도 PC 후보이며 기존 prompt59의 ACK와 8초 보호 유지.

- 미보정 stockC 302/512 B 이후 인증 미완. 물리 단축 IN 완료 검증을 최우선으로 분리한다. pauseB 음악 중 새 영상 시작 전 74.222초 공백. 선읽기 기본 비활성. guideD 음악 채널 0건과 정상 종료, 실제 A2DP 미확인. 삼성폰 일반 모드 복귀.
- DSP 자동 왕복 39/9/4장. 임시 포커스 복원 2, AAC 재합류 1. 다음은 철회 구간별 음악 DATA와 재합류 및 정상 종료를 같은 실행에서 확인한다. home60은 별도 가상 CE 화면 검증이다. 실기 설치·물리 DSP HOLD, Gate 0 유지, A010 동결.

[OASIS 59 · 개선형 통합](research/gd13my-hardware-acceleration/oasis59/README.md) · 기준 8d283ca. adec0a6 홈 소스 재검사, 6662ea1 가상 개선형 AV·BT와 DSP·AAC 결합, 2c9fad8 WaveOut 지연 확인, 5fbaeff 안내 링, 527e908 DMB 재표시 판독, ecfe269 정상 종료 판정. prompt59 + --enhanced로 진행한다. USB tail 실험은 첫 영상 전 실패로 제외했다. 기본형에는 AV 강제 의존성이 없다.

[실폰](research/gd13my-hardware-acceleration/oasis59/PHONE.md) · pauseK의 영상 DATA 70→71 공백 116.215초에 음악 1,580개, 음악 STOP 후 459ms에 같은 영상 스트림 재개. 이 시험과 exitI에서 정상 종료를 확인했다. [DSP](research/gd13my-hardware-acceleration/oasis59/DSP.md) · exitI는 음악 정지 중 후방·DMB·NAVI 왕복 통과, promptE는 AAC 자동 재합류 2회이나 마지막 구간 3장으로 실패. [iPod](research/gd13my-hardware-acceleration/oasis59/REVERSE.md)은 직접 대조에서 재현하지 못해 열린 결함이다. [35개](research/gd13my-hardware-acceleration/oasis59/FEATURES.md) · [현장](research/gd13my-hardware-acceleration/oasis59/../oasis40/FIELD.md). Gate 0 준비만 유지한다. A009 보존, A010 동결, 실기 설치·물리 DSP HOLD.

[OASIS 58 · 실행과 검증](research/gd13my-hardware-acceleration/oasis58/README.md) · 기준 09fc17e. 05cd796 fusion58, 543019b 음악별 후진 이득, 78af66d 전송 대조, e875998 무신호 DMB, da26e69 개선형 홈·AV와 선점 재현, 8509e4a 음향 지연 계측 및 START별 검증. [실폰](research/gd13my-hardware-acceleration/oasis58/PHONE.md) · [DSP](research/gd13my-hardware-acceleration/oasis58/DSP.md) · [35개](research/gd13my-hardware-acceleration/oasis58/FEATURES.md).

단일 인증으로 mixD와 dmbI 양방향 전환 통과. traceJ는 수동 조작 포함 5 START, AAC 재합류 3회. 과거 누계 cycle을 자동 시험 통과로 읽지 않는다. 음악 중 영상 공백·포커스 상실과 가상 iPod 대기 중 후방 누락이 남았다. 폰 재연결은 등록된 시험폰의 return_oasis56_phone.ps1 -ReturnToMtp를 먼저 사용한다. 시험 종료 후 일반 모드 확인. 무료 기본형과 개선형 분리, SW 기본, 엄격한 TLS 유지. A009 및 원본 보존, A010 동결, Gate 0 준비 유지, 실기 설치와 물리 DSP HOLD.

[OASIS 57 · 실행과 검증](research/gd13my-hardware-acceleration/oasis57/README.md) · 기준 5b61966. 87414da 1회 포커스 복귀, 27105c1 설정 생략 재시작, 2250eae PC DSP, db6db2f 구간별 판정. [실폰](research/gd13my-hardware-acceleration/oasis57/PHONE.md) · [DSP](research/gd13my-hardware-acceleration/oasis57/DSP.md) · [35개](research/gd13my-hardware-acceleration/oasis57/FEATURES.md) · [현장](research/gd13my-hardware-acceleration/oasis40/FIELD.md). focusC의 FM·후방 후 재합류 4회와 정지 후 재허가 없음, GOODBYE·홈 복귀를 확인했다. 음악 중 부분 화면 정체는 미해결이다. 실폰 PC 시험 종료 뒤에는 등록된 전용 포트에서 return_oasis56_phone.ps1 -ReturnToMtp로 먼저 복귀를 확인한다. PC DSP는 별도 영상 시험이다. dspG 후방과 dspH FM에서 새 AA 4장씩 확인했으나 FM 전환 한 장 미확인으로 전체 통과 보류. 시험 종료 후 삼성 일반 모드 확인. SW 기본, A009 보존, A010 동결, 실기 설치·물리 DSP HOLD.

[OASIS 56 · 화면·음향 복귀](research/gd13my-hardware-acceleration/oasis56/README.md) · 84c8d72 기준. 32af2d1 후방 대조 및 삼성 재연결, 1ce0733 STOP 중재, b1b346f 늦은 AAC, 5e70dab 개선형 연결 관리. [실폰 5세션](research/gd13my-hardware-acceleration/oasis56/PHONE.md) · [기능 35개](research/gd13my-hardware-acceleration/oasis56/FEATURES.md) · [개발 계획](research/gd13my-hardware-acceleration/oasis56/PACKAGES.md). 무료 기본형은 순정 UI와 최소 AA 변경, 무료 개선형만 OASIS UI·시동 홈·빠른 설정을 선택한다. 핵심 안정화·필수 안전·순정 복구는 동일하게 적용한다. 배포기·A010 미제작.

다음 PC 시험은 retire56부터. 삼성폰이 AOA에 남으면 PC 시험을 끝내고 `tools/return_oasis56_phone.ps1`로 조회한 뒤 필요한 경우 `-ReturnToMtp` 한 번으로 처리한다. 소프트웨어 복귀 불가 시에만 사용자에게 물리 재삽입을 요청한다. 이번 마지막 시험 뒤 normal을 확인했다. 순정 포함 부팅 초기 후방 지연 미해결. 5회 중 4회 정상 GOODBYE, claim56 예외. retire56 실폰은 정상 종료했으나 늦은 새 START는 ARM 재현으로만 검증했다. A009와 이전 후보 보존, Gate 0 준비 유지, 설치·실물 실행·물리 DSP HOLD.

[OASIS 55 · 순정 설정과 종료 경합](research/gd13my-hardware-acceleration/oasis55/README.md) · 기준 0a9a533. f50aa8c 종료 추적, 18e9d72 재개 화면과 STOP 경합, eb3276e USB 수동 설정, 3360e26 순정 기타 탭, ba2b56c 가상 후진 입력. nativeC 전체 CE와 usbA FAT 재독 통과. [P0 근거](research/gd13my-hardware-acceleration/oasis55/PHONE.md) · [기능 35개](research/gd13my-hardware-acceleration/oasis55/FEATURES.md). 삼성 AOA 잔류로 새 실폰 결과 없음. 물리 재삽입 뒤 owner54부터 대조. 지도 준비 전 후방 해제 지연 미해결. A009 보존, A010 동결, 실물 실행·설치·DSP HOLD.

[OASIS 54 · 제품 개발 후보](research/gd13my-hardware-acceleration/oasis54/README.md) · 기준 9e3fec2. bfd653b compact54 실폰, e443f95 owner54 ARM, 2f622fc 및 fc07bbb 음향·설정, 3fe0efc 홈. [기능 35개](research/gd13my-hardware-acceleration/oasis54/FEATURES.md) · [삼성폰 기록](research/gd13my-hardware-acceleration/oasis54/PHONE.md). 101건 통과. 가상 홈 후방 복귀 5/5는 폰 없이 확인했다. 삼성폰 음악 정체·새 권한 후 0.491초 조기 종료·AOA 잔류 미해결. 실제 폰 재삽입 뒤 owner54로 종료 원인을 먼저 확인한다. 주행·설치·물리 DSP HOLD, A010 동결. Gate 0 및 A009 유지.

[OASIS 53 · 기능 실현성](research/gd13my-hardware-acceleration/oasis53/README.md) · 기준 6c4e764. 2d964b2 순정 ARM 및 공간 검사, 7198a0c 미등·후진·NAVI·영상 시험. [35개 판정](research/gd13my-hardware-acceleration/oasis53/FEATURES.md) A3 B20 C9 D1 U2. 시동 홈, AA 자동 실행 기본 끄기, NAVI 전환 등 확정 요구는 보고서에 반영했다. 사용자 선택과 실제 상태를 구분한다. 일반 음량은 BT·내비 보고로도 바뀐다. 방향 제어와 HFP·경고음 실물 확인 전 쓰기 금지. 51 후보를 유지하고 기동 포화·영상 정체·순정 전환 유휴를 우선한다. A010 동결, 실기·DSP HOLD.

[OASIS 52 · 두 세대 제품 사전 연구](research/gd13my-hardware-acceleration/oasis52/README.md) · 137f1c2 기준. [GDAS와 .061 분기 대조](research/gd13my-hardware-acceleration/oasis52/FIRMWARE.md) 및 [34개 기능](research/gd13my-hardware-acceleration/oasis52/FEATURES.md). 4세대 홈·전체·마이메뉴의 상태 6 비교, LastModeController와 순정 USB·음량·내비 참조를 확인했다. recover51의 영상 38~40은 NATIVE 이후 STOP 전 도착분, 후방 해제·재시작 뒤 첫 DATA는 41이다. 상태 전달·오류 안내와 복귀 판단부터 분리한다. 51 실행 후보와 UI를 변경하지 않았다. 레이아웃·기본값·키 논의 대기. Gate 0 준비 유지, A010 동결, 실기·DSP HOLD.

[OASIS 51 · USB 대기와 AAC 재개](research/gd13my-hardware-acceleration/oasis51/README.md) 12월 22일. ee3958e 기준 PC 후보만 추가했다. c5d6322는 USB 대기, a8911a0은 1024→960 샘플 출력 주기와 포화 격리, cdd6408은 기존 세션 재개다. 개발 기준은 recover51, 비교는 join·cadence다. pace와 yield51은 실패 조건 분석용이다. 실폰 재생 중 영상 정체와 기동 직후 포화가 남는다. 승인된 PC 절차로 삼성폰 일반 USB 복귀를 확인했다. A009·기존 후보 보존, A010 동결, Gate 0 키트 유지, 실기·DSP HOLD.

[OASIS 50 · 음향 경로](research/gd13my-hardware-acceleration/oasis50/README.md) 12월 22일. 삼성폰 유선 raw/ADTS 협상, 고정소수점 ADTS 실폰 복호와 가상폰 안내 혼합 확인. PC 전용 join 후보에서 가상 후방·대시보드 복귀 5/5, 각각 재생 터치 후 비무음 출력 재개 5/5. 자동 음악 복귀 미확인. 정체 구간 PCM 28.4~28.5%, Null 31.1%, LC 32.6%. 전송량 감소로도 영상 정체가 남는다. 기본 PCM 유지. 다음은 브리지 요청 간격·CE 유휴와 정상 종료 분리, 활성 A2DP 수신기에서 안내와 미디어 경로 확인. [현장 기준](research/gd13my-hardware-acceleration/oasis40/FIELD.md) 유지.

[OASIS 49 삼성폰 대조](research/gd13my-hardware-acceleration/oasis49/PAIR.md) 12월 22일. 동일 재생 시계에서 pc4는 음악 없이 가상 후방 5회 복귀했다. 자동 음악 중 pc4와 trial2는 영상 정체, 최장 535·507개 연속 음악 DATA와 후방 복귀 실패를 재현했다. pc4에서 새 프레임 대기 만료를 확인했다. 다음은 선점 전 영상 정체가 시작되는 구간의 폰 송신과 게스트 수신 경계 분리다. 입력·ACK 순서와 8초 제한 유지. 앱 종료, 첫 안내와 실제 가청 출력은 미확인이다. A009 보존, A010 동결, [실기·DSP HOLD](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 48](research/gd13my-hardware-acceleration/oasis48/README.md) pc4와 pressure/i30sf48.dll이 최종 PC 조합이다. 영상·PCM 교환, 메모리 거절 시 IDR 폴백, 드래그 취소와 불필요한 무음 수정. 가상 CE 24장 및 가상폰 동시 120장 통과. 삼성폰 재삽입 대기. Gate 0 매체 47 유지, 4섹터는 순정 보정. A009 보존·A010 동결, 물리 매체·본체·설치·DSP HOLD. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 47](research/gd13my-hardware-acceleration/oasis47/README.md) PC 전용 FFmpeg·RGB565 후보와 주말 키트 준비. 순정 APP 119개 대조, 별도 DD·Wave 조회. 실폰 초기 후보 첫 화면 성공, 최종 후보는 가상폰 검증. 물리 재삽입·최종 실폰 종료 미확인. A009 보존·A010 동결. 실물 USB·본체 실행·설치·물리 DSP 제출 HOLD. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 46](research/gd13my-hardware-acceleration/oasis46/README.md) A009 보존·A010 동결. APP-return45 정상 복원과 콜드 부팅 119개 일치, 기존 리소스 11구간으로 실기 승격 보류. 관리자 정상·마커 잔존 조건의 내비게이션 손상 모형만 복구했다. SW46 동시 비교 480장 통과. Gate 0 PC 준비 완료, 물리 매체·실기 실행·설치·DSP 제출 HOLD. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 45](research/gd13my-hardware-acceleration/oasis45/README.md) A009 보존·A010 동결. APP 복원 편집본 45에서 PEM 삭제를 제외하고 원본 대비 설정·파일 전수표와 외부 사전·사후 검사를 추가했다. install.a 잔존·불명 시 진단 매체도 연결하지 않는다. 비상 파티션 경로 제외. Gate 0 PC 준비 완료, 실물 매체·실행·설치 HOLD. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 44](research/gd13my-hardware-acceleration/oasis44/README.md) Gate 0 PC 준비 완료. 진단 전용 gate0 ZIP과 새 SW 판독기를 사용한다. .061 게스트 각 240장 CRC·종료 정상. RAMFS 용량은 충분했지만 HKLM·USBD·인증·화면 소유권 미해결로 AA 임시 실행은 보류했다. APP 일반 복원과 비상 분기를 분리했다. DSP 정지 미확인. A009 보존, A010 동결, 실물 매체·실기·설치 HOLD. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 43](research/gd13my-hardware-acceleration/oasis43/README.md) 2026-12-21 · cfc6a92의 A009 보존, A010 동결. 독립 ARM 3종과 검증 ZIP은 Workspace/astra43/kit43 및 OASIS43-PC-HOLD.zip에 있다. 빈 APP 게스트 Gate 0 부분 수집, SW 48장 CRC 일치, DSP dry-run만 통과. 405개 적체와 순정 BT 초기화 미완료를 분리했다. 공장 배포본과 normal_restore는 3개 파일이 다르다. 매체·실기·DSP 제출 HOLD. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 42](research/gd13my-hardware-acceleration/oasis42/README.md) 2026-12-21 · A009 PC 전용. 새 OEM 44개 → 설치 123개 → 공식 복원 119개와 양쪽 콜드 부팅 확인. 실폰 4회 인증과 첫 영상, 2회 정상 종료. 첫 WODM 유음 직후 후방 5회 연속 새 영상, DMA 진행 중 별도 2회 복귀 실패. 음악만 405개 연속 수신, 첫 안내·자동 복귀·전화·핸들 미확정. 세 시험 옵션은 패키지에서 제외했다. Workspace/astra42의 저널 보존. 실차와 DSP 제출 HOLD. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 41](research/gd13my-hardware-acceleration/oasis41/README.md) 78f415a 기반, eccb9bd의 A008-OFFLINE-PC-ONLY-HOLD. 기존 본체 신원·키와 CA 원본 보존. 내장 CA로 실폰 TLS·탐색·TMAP·터치·USB 음향 및 수동 재생 재개·후방·정상 종료 확인. 짧은 후방 전환 취소 1회. 가상 OEM 44개 → 설치 123개 → 공식 순정 119개와 양쪽 무매체 부팅 확인. 복원 뒤 512B는 UComH_new.up 임시 슬롯의 디렉터리 확장이다. 실차 설치와 DSP 활성화는 HOLD. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 40](research/gd13my-hardware-acceleration/oasis40/README.md) 2026-12-20 · A008 PC-ONLY-HOLD. Workspace/astra40의 OEM 주기 종료 0, APP 123개와 공식 복원 119개, 무매체 콜드 부팅 2회 통과. /Application 디렉터리 512바이트 추가. 기존 결과는 --audit으로 재독한다. 가상 USB·BT와 Samsung을 구분한다. Samsung은 기본 검증으로 오류 62, 두 번의 새 AOA 관찰에서 같은 CA 서명 리프를 확인했다. PC의 CA 기반 검증은 제안 상태다. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

OASIS 39 guide timing control. In tools/oasis39_late_guide.py use the pinned DD DLL, a fresh virtual-chain39-* folder and --offset8. guide2.log SHA256 f5129f6a478f317af46af17db138dd52800a738a124fbd53cb6b7e16e34ddee0. 23/23 frames credited, 12 guide ACKs, rear and post-rear touch/color, 800 Hz after restart, authenticated exit and stock map. Mixed 10 ms windows (overlap) 56 Wave / 8 McBSP / 10 host. At offset 12, guide1 reached 10/12 then missed the rear session gate, despite 20 mixed host windows. Initial concurrent start check3/4 still fails downstream. Do not delay actual guidance as a workaround. tests/oasis39_host_capture.py <zig> Workspace/astra35/virtual-chain39-guide2/utc.wav pinned 47f12633cd9aeff8f21d8cc7071bac5f6cbb6378cf4d62fcad025235e1ffe7d0. Realtek muted, playback skipped, no physical sound claim.

OASIS 39 stock8 correlation tightened. All 427 submissions inside live compressed descriptors. 12 alloc/free request pairs. New lock invalidates old result, including the 42 no-decode locks. All 71 BA0 matches remain. Distinct last store 83f02b50 on 101 complete status-zero replies. Four altered memory-only traces rejected. See oasis39-stock.md for exact flip caller split and 5ba18 static exception.

OASIS 39 PC input correction. Run tools/oasis39_touch_guest.py with the chain DLL and a new virtual-chain39-* name, append --held for old control. No video pause. .061 digen_touch wait 2708(100ms) → 270c(102h) → 27b4 clears DOWN → 2abc(0xd), then queued C1 → 2abc(0x7). At 19006171/2 the old held replay split tap 7. Also taps 23/24. 24 commands → 27 pairs in touch3.log (869e5d9dfd023286285fa484611c00b20fa285383b79312da6611428a05178e7). Edge-only projected tap → 24/24, 48 SPI reads, zero timeout in touch4.log (25b71e55ac1d37d43563df266f63abc0ddd9f20cd4006fa1f1ad0036cdaacd11). No guest debounce, hold/drag filtering or driver change. Virtual phone reproducer only, stops before regular rear/audio gates. Retest Samsung separately.

OASIS 39 real Samsung + pcm48 + chain via A007 volatile overlay. Workspace/astra39/run39b.log sha256 792849c0db4589621c87b041b964ab7a484fe6fe92e3f89d975514916b8053b9. Strict TLS with PC credentials/time. Virtual LCD showed TMAP, app list and dashboard. Two rear cycles restored AA, authenticated goodbye to stock map. 140 push entries are not a display count. No media PCM claim. Five single taps produced seven sent pairs (pcm48 USB +7238 successful branch, not +70d8 attempts). Extra pairs on taps 3 and 5. Virtual phone touch1 separately reproduced 14 pairs for 12 explicit single contacts. No unverified DSP or device access.

OASIS 39 A007 RAM chain only (no package): tools/oasis39_chain_guest.py build/oasis39-chain/i30ddraw.dll virtual-chain39-<fresh> [pcm48]. Original pair check3, pcm48 check4. Both failed the 1200 Hz host gate. Keep this failure. Both passed mutual TLS, 23 ACKs, touch color feedback, rear during session 37, restored LCD + touch and PCM 38, goodbye and map. Three 768000-byte BA0 buffers before and after rear, no direct DSP page attached. Do not promote. See oasis39-stock.md.

OASIS 39 CE6 optional driver chain: CL=/DOASIS_HIDE28 /DOASIS_DD_CHAIN39, build_ce_sdk_probes.py --rom-evidence <phase1-rom.json> build --ddraw-output --sdk <CE600> --ce-tools <VC/ce> --output build/oasis39-chain. GDDTDMB 574e0..575bc (1027,14,2), 57238, 57150, 5721c and 57064 inform allocation/enum/flip. Use nonwaiting back Lock, no stock busy loop. tests/oasis39_chain_arm.py <chain.dll> <hide28-only.dll> passed nine presentations and error cases plus legacy suite. Device-capable detached presentation, not a DSP producer or evidence of physical completion. No changes to A007.

OASIS 39 live .061 TV: see research/gd13my-hardware-acceleration/oasis39-stock.md. stock8 guest ended cleanly. 427 real guest requests, 71 matching flips, rear takes VID2 before the input free call. 3 status-4 replies filled the entire target. Never use coverage as completion. Post-rear menu, FM then tuner loss/reacquire with fresh TV video. Physical writer and scanout retirement still open. No A008 or device use.

OASIS 39 pinned command: src/ce/ce_vid_pinned.h assembles the 64-byte stock codec-6 command from the original fully locked spans, avoiding a second page lookup. tests/oasis39_vid_work_arm.py matches every byte at slots 1/16 to +999c, +b1c0, +9af8 under zeroed slot/CSC conditions. DMB block before publication yields no command. The metadata parser matches all 300 archived .061 C64x+ PC DMB replies (352x240 only) and rejects AA geometry for them. No public PA submission API or hardware transport. A trusted exclusive owner, fresh work binding and independent writer retirement are still required. Keep A007 unchanged.

OASIS 39 CE: new ce_vid_work.h worker (unlinked). tests/oasis39_vid_work_arm.py compiles ARM and follows pinned .061 videodev +b1c0 to +b264, using modeled VM/slot and original +9af8. Independent caller pins do not repair an internal LockPages failure. Either PA was zero at pre-bridge in the corresponding negative test. No DSP result injected. Keep shipping software. Preserve detached display, retire only on matching real producer evidence.

OASIS 38 pcm48 phone21: Samsung accessory reset via PC to MTP, A007 RAM overlay bench TLS. 85 i30_video_push entries (not LCD frames), two video resets. First STOP after regrant, second while yielded. Both sent fresh 28-byte SPS/PPS then 1516-byte IDR (NAL 1/2,23/24,63/64). No 5f3c decode error or channel 03 rejection before host ended ~338s. Second rear test image observed, app grid restored and one TMAP tap opened the map. Not an input dedupe proof. No new music requests. Local astra35/probe21.log and state21.jsonl. tests/oasis38_restart_software.py <pcm48-worker> --rom-exports <CE exports> confirmed contiguous and split headers match both output hashes; clean decoder rejects bare IDR and headers+P. Do not splice old SPS/PPS. Earlier playback-associated rejection needs a trace with an available music stream. No default or version change.

OASIS 38 ARM audio soak (mock clock, mock WaveOut only): AudioPreemption().run_arm('ce_oasis38_soak.c','-DOASIS_CYCLES=1000') passed 32000 20ms blocks (640s signal), every sample checked, 15000 x 8192-byte music and 12000 guidance packets, alternating 20/40/80ms and full-volume intervals, busy retry every 13th block, 250 regrants. Uses controlled gain/echo and picture inputs. Does not cover USB timing, DAC, speakers or genuine phone focus. Same freestanding wchar_t link warning as existing harness. Default short regression is four cycles.

OASIS 38 pcm48: ARM rejoin regressions reproduced rc44 (stale picture after late video STOP) then rc45 (lost paused media session on second rear). Reset invalidates old picture/echo; repeated preemption returns WaveOut and requires fresh grant, picture and new echo again. Both and delayed STOP/burst regressions pass. Built CE worker i30usb.dll f5a3b69d8d1a576873c5bc19c4a2f615bf108cdbd3e9a6d15c085d5b5d02ce82, nav unchanged vs pcm47. Private opt-in, no phone or OEM trial for pcm48.

OASIS 38 producer: SPRUF98Y tables 14-199,14-559 and section 14.4.3.4.6, SPRZ278F advisory 3.1.1.13 (OMAP3530/25 rev <=3.1.2). .061 DSP 83d9b820(A4 base,B4 bytes,A6 wait) writes 0x2ee00 for one 768000-byte call, outside 16-bit L2WIWC. Negative control only, NOT the stock global flush. src/dsp/oasis_uyvy_publish.h splits into 3 x 160 rows (0xfa00 words), requires preexisting true completion and a noncached same-target dependent read before signaling ARM. tests/oasis38_cache_range.py runs ARM planner and C64x+ issue/poll separately per band; all 72 busy polls, never supplied completion. DSP-side hook syntax checked only: no TI compiler integration, approved BSP link map, private uncached word or permitted insertion point yet. Do not modify the stock image or infer hardware retirement.

OASIS 38 CE .061: ce_vid_detach.h joins validated writer retirement to an owned UYVY snapshot and next-AU rebind or verified VID return before display IPC. Revalidate the nonrecycled projection grant on both sides of a single presenter call. No DSS scan of VID pages. tests/oasis38_detach_arm.py (PYTHONPATH=tools;src;tests) covers stale grant, busy/reentrant callback, loss during delivery and rear cancellation through pinned videodev. Pending submission retains two mappings, no FREE. Pre-submit cancellation frees both; two partial unmap failures isolate. No producer completion supplied; no live snapshot, hardware enable, or A007 modification. Requires global exclusion, genuine producer evidence and live grant provider.

OASIS 38 phone20b: Samsung via PC AOA, authenticated bench UTC/credentials, private pcm47 pair over A007 in RAM. UART authenticated, H.264, yielded, resumed, restart picture accepted, post-rear dashboard visible after two distinct taps. No channel 3 rejection to manual end at ~539s (not proof of fix or one-to-one input). 61 music DATA hooks, 128 accepted 20ms writes and 4 busy. Music service explicitly stopped due to concurrent stream limit before rear. No evidence of post-rear PCM, sustained music or audible speaker. No further play requests. Local astra35/probe20b.log, state20.jsonl. Keep rejoin opt-in; recheck with uninterrupted permitted music, no STOP, fresh resume barrier, new PCM and actual output.

OASIS 38 stock DMB boundary. tests/oasis38_dmb_surface.py runs pinned GDDTDMB ARM 57034. Persistent DDERR_WASSTILLDRAWING at surface +1c loops 5707c..570c8 without checking 79a918 again (227 calls/4096-instruction cap even if the initial selector changes). An unrelated failure on call 4 returns it. 5c078 and 5c088 do not wait on a separate read fence here. Synthetic failure only, not evidence of the same failure on a car. Copy to a distinct display surface after actual writer release, never reuse this retry loop as a DSS retirement predicate.

OASIS 38 opt-in --media-rejoin on pcm46 options, private pcm47 USB c39e5edb3acf2a137f969ebf501e9320b596791f5f5485da8706185d1cc1d58c. tests/test_ce_audio_preemption.py -k oasis38 passed ARM. Surface loss discards audio, no old credit. A wire session without STOP can resume only after new projected picture, explicit media gain, new playback lease and exact timed ping echo on the authenticated stream. Never authorizes a closed or stopped session. Echo orders transport only, not samples buffered upstream. Phone trial pending. Test flag only.

OASIS 38 writer. Run tests/oasis38_writer.py from Repo with PYTHONPATH=tools. Pinned C64x+ 83d94fbc/c0 executes two parallel STDW (four 32-bit model writes). 192000 words is not a CPU instruction or physical bus count. Two isolated callers 83d9add8 and 83d9b1a4 set A4=1 and poll L2WBINV (op 13). 83d9b470 increments ring+54h before its one-word L2WIBAR/WIWC (op 14). Both paths stall with the submitted value held busy for 1024 steps. No completion injected. GNU shows b5d6 loading ring+42h then calling 83da0980 for the mailbox, not reading pixels. Distinct entry tests do not establish the caller used for every decoded AU. TI SPRUF98Y 14.4.3.4.6 still requires a same-target noncached read and GEMTRUECOMPEN before producer writes. No hardware enable.

OASIS 37 opt-in --contact-release (same private build as pcm43 plus this nav flag). Tests test_oasis32_touch and tests/oasis37_touch_pe.py execute the queue and pinned ARM i30nav.dll with visibility modeled. A held DOWN across a reset formerly queued another tap. pcm46-worker nav ccd0388ca0af2c7a61b0027830f5a5cca4364047514fe2d0e223529764cac216 queues none and preserves two fast taps following UP. USB identical to pcm43. Only pcm46 uses the corrected C++ compile flag. If UP occurs off-window the next tap may be consumed, so keep opt-in pending phone contact tracing. No OEM build, no claim this explains every duplicate.

OASIS 37 .061 ARM allocation and return connected in src/ce/ce_vid_acquire.h (not linked into A007 or enabled). Supply a verified target SDK LOCKFLAG_WRITE, OS page size/shift and exclusive platform owner. tests/oasis37_acquire_arm.py executes actual VID list and dispatcher under modeled CE VM with a test-only flag. 75 source + 188 destination pages pin and return output first on pre-submit rear cancellation. Partial PFNs, middle mismatch, alias and failed mapping never issue FREE. A failed destination unmap leaves source pinned without retry. No frame submitted or device accessed. Device cache/write retirement and exclusive DMB interlock still required. Separate CE audio preemption selection passed 16 tests.

OASIS 37 combined private DLL astra35/pcm43-worker/i30usb.dll SHA256 c9d9ec905cb97c65f2aedf0867f1c976c44cd0e0a5517e59e6c40cb074368bda. tests/oasis37_pcm.py --combined passed ARM full/short RX, 46 PCM blocks, 12 pictures and goodbye. Music IN calls 255 to 60 on full reads. Separate phone trial astra35/probe19.log used pcm42 (before silent-prompt and solo-copy changes) on volatile A007, personal lab trust and bench time. 500 music credits entered, 1065 accepted 20ms writes across several periods. Guest dispatch spacing #25-500 averaged 163.45ms per 42.67ms of audio. Rear LCD, AA redraw and touch returned but 325 more media packets without new START never reached the playback queue. Later channel 3 rejected, session ended abnormally. Next distinguish stream generation, focus and START before any resumed audio. Do not replay preemption backlog. No physical speaker proof, DSP disabled, HOLD.

OASIS 37 media-only output. Borrow the full stereo block until synchronous WaveOut slot copy finishes. A busy slot keeps the same bytes and ticket discipline. No intermediate 3840-byte mix/copy per unaccompanied render, no OS pointer into the queue. tests/test_ce_audio_preemption.py -k oasis36_burst covered borrowed identity, retry, mixed output, rear and byte order. Not in pcm42 or A007.

OASIS 37 silent-prompt catch-up. A navigation stream can stay STARTed with zero queued guidance. Under four overdue 8192-byte media packets this used to miss even the first music credit at +200ms (ce_guidance_wire returned 4). The device media-burst path may now drain at most one four-buffer ring, only with real backlog and no pending prompt/tail. ARM verified fifth packet admission, busy retry, 20000 -> 21000 (25% plus 16000 guidance), rear revocation. No early ACK. Phone19 uses pcm42 (TLS and PCM window only), so this last change requires separate integrated verification.

OASIS 37 TLS. The private pcm41 build accepted a phone leaf expiring between its two CE clock reads (initial notAfter-1s, final notAfter+1s). tests/oasis35_identity.py now verifies exact expiry accepted, one second beyond rejected before AUTH_COMPLETE, rolled clocks and identity mismatch denied in an ephemeral enrolled ARM build. Final peer validity uses the BearSSL 0.6 date fields. Separately, tests/oasis36_guest.py virtual-burst-pcm41 --pcm-window (before this TLS patch) passed virtual CE on a volatile A007 overlay: 22 ACKs, 3 guide ACKs, rear preemption, touch, music restart, goodbye and map return. Local astra35/window37.out. Injected bench time, synthetic TLS peer/tones, capture only, no proof of RTC, physical speakers or phone endurance. No A008.

OASIS 37 audio. Add --pcm-window to the private burst39 device build in astra35/pcm41. No A008. SHA256 c740742efe879d1622d3f38f94c47d41ec7c7ee31fb607d951528d1021be06e1. tests/oasis37_pcm.py uses distinct ephemeral TLS identities and identical PCM, 12 video frames and gestures. 15 x 8192 music with guide stopped after six mixed pairs: 255 -> 60 USB IN requests (255 on forced 513-byte shorts), total 636 -> 356, peak +4096 bytes, 46 WaveOut blocks matched. No timing or audibility inference. On unfinished USB cancellation with failed close, deliberately retain the uncertain scratch allocation (4 KiB per such failure). Not enabled by default. ROM/USB testing outstanding.

OASIS 37, src/ce/ce_vid_return.h is the opt-in .061 same-process release adapter, not linked into A007. tests/oasis37_return_arm.py connects compiled ARM to pinned stock VID_ALLOC/FREE with modeled CE VM calls. Outstanding writer on rear revoke issues zero unlock/free. Before-use cancellation frees both on clean VM. VirtualFreeEx failure on either span leaves a VA live despite stock success, so abandon the pair without retry. Requires external VIDEO exclusion through quarantine, verified lock ownership and prior physical retirement for submitted work. No actual device validation. Never infer global exclusion or DMA retirement from this test.

OASIS 37, A007 HOLD. Run tools/oasis37_cache_boot.py with .061 dsp_bridge.dll and astra35/read36f/libc6x.dll. No decode. At the first command wait the three synthetic queue PAs 80100000/81100000/82100000 cover all MAR windows admitted by oasis_guest_core. L2IBAR followed PA, MAR80..83 all 1, L2CFG 2, L1DCFG 7, reset-seeded LICFG0 f0. A queue invalidate does not make subsequent reads noncacheable. Neither this nor the seven prior post-poll reads proves end-memory visibility (TI SPRUF98Y 14.4.3.4.6). Actual boot state and later MAR changes require board traces. Keep DSP disabled.

[OASIS A007 OEM](research/gd13my-hardware-acceleration/oasis36/README.md) PC-ONLY-HOLD. 01cd24a A007-UTC-PC-ONLY-HOLD remains pinned. Fresh stock OEM install, cold without USB, 123 APP files, real phone on its cold journal and official OEM restore to 119 verified. Read the [identity instructions](research/gd13my-hardware-acceleration/oasis35/README.md) before interpreting TLS results. Bench clock and ephemeral credentials were used. Native guest RTC failed closed. DSP stays blocked pending physical writer, scan, allocator and exclusion evidence. No A008, vehicle writes or release approval.

[OASIS USB audio follow-up](research/gd13my-hardware-acceleration/oasis36/AUDIO.md) ea52724. The OEM A007 USB mixer still terminates on back-to-back 8192-byte music packets. Private burst39-worker c5aecaf4 on a volatile A007 copy survived active music and rear preemption, accepted new audio after manual requests and exited cleanly. 602.02 seconds of synthetic samples passed. Real sustained playback, host speaker audibility, HFP and vehicle output remain open. No release or packaging of that DLL.

[OASIS A006](research/gd13my-hardware-acceleration/oasis34/README.md) PC-ONLY-HOLD. Use only astra34/A006-REAR-PC-ONLY-HOLD with --rear journals. OEM install, cold boot, normal restore, Samsung manual USB and automatic Bluetooth preference returned from rear and exchanged GOODBYE. Retain the first virtual duplicate-input failure. Keep device DSP blocked. Verify credentials and UTC, rear priority, warning audibility, stock resource layout, physical replacement media and a service recovery path before any vehicle trial. No vehicle writes.

[OASIS A005](research/gd13my-hardware-acceleration/oasis33/README.md) PC-ONLY-HOLD. Use astra33/A005-PC-ONLY-HOLD with pinned A005 journals. OEM install and ordinary restore passed. Real Samsung manual USB and automatic Bluetooth preferences reached AA, rear and return. Keep VID1 blocked. Next separate the slow 20 ms credit cadence from driver underruns and verify audibility, clean exit, physical media and service recovery. No vehicle writes. Older reports describe earlier builds.

[OASIS 32 · A004](research/gd13my-hardware-acceleration/oasis32/README.md) Prefer A004-AV-PC-ONLY-HOLD by hash. OEM install and ordinary restore passed. Installed virtual AA passed 40/80 ms mixing and stock return. Verify 20 ms audio, physical phone and speaker routing, rear priority and manual recovery. Vehicle HOLD. Earlier entries below describe their own builds.

[OASIS 31](research/gd13my-hardware-acceleration/oasis31/README.md) A003 remains on HOLD. Device USB retry and ownership guards built separately. Use A003 pinned rollback and CE preflight before further work.

OASIS A003 is a PC-only HOLD comparison with one changed provider. See
[OASIS A003](research/gd13my-hardware-acceleration/oasis30/README.md).
Use Workspace/astra30/cycle and cycle-A003 for the completed
OEM install, cold boot, OEM return and restored cold boot. Both cycles ended
with 119 verified originals. Read -cycle.json and -cut.json before new runs.
The quarter-gain CE audio trial and host playback tests in c820a86 are excluded from the device build and this package.
Do not install or request a service-button experiment.

A002의 장치용 디코더 진단은 명시적 마커가 있을 때 파일 대신 디버그 출력으로 제한했다. .061 ROM에서 보정 실패 뒤 Explorer 요청과 이어지는 일반 APP 실행을 분리 확인했다. [A002 실기 시험 준비](testing/GD13MY_A002_TRIAL.md)

사용자 본체의 라벨 확대와 동일 품번 사진, KC 재게시 목록을 대조했다. `96560-A5010GU` / `AV111A5DG` / `G51`이며 PCB 리비전과 APP 비의존 서비스 진입은 미확인이다. 새 읽기 전용 진단기는 DiskA2 형상·조회도 전체 로컬 판정에 반영한다. [대상 본체 식별·정비 경로·A001 검증 범위](testing/GD13MY_AV111A5DG_IDENTIFICATION.md)

`GD13MY.KOR.SOP.00.061.A001`은 최초 실기 시험용 HOLD 후보의 식별자다. PC에 설치 후보 44개와 순정 비상 복구 자료 57개를 별도 스테이징했다. OEM 모델은 기존 .061을 사용한다. [보관 위치·매니페스트·시험 절차](testing/GD13MY_FIRST_VEHICLE_TRIAL.md)

APP 없는 case 13의 읽기 전용 검사본을 순정 비상 복구 자료와 분리했다. 순정 비상 복구 세 회차에서 DiskA 길이가 매번 512바이트 줄었고 새 PC 형상 검사는 해당 MBR 기록을 거부한다. 실제 본체의 독립 진입과 전원 차단 영속성은 HOLD다. [A001 복구 범위](testing/GD13MY_FIRST_VEHICLE_TRIAL.md#app-없는-복구-진입과-전원-중단)

Sol이 `54924e9`에서 만든 독립 `integration/oasis-sol-lead`를 통합 검토에 사용한다. WinCE의 USB 상태 이벤트 오류, 종료 중 오디오 반환 및 등록·파이프 수명을 관련 PC·ARM 시험에서 검증했다. 실폰의 같은 케이블 재연결은 아직 첫 bulk OUT 121에서 막힌다. 실기 설치 HOLD와 RC6 보류를 유지한다. [실폰 재현](research/gd13my-hardware-acceleration/oasis29.md) · [WinCE 수명 시험](research/gd13my-hardware-acceleration/terra-usb-handoff.md).

PC LCD의 RGB565 키 합성은 혼합 행에서 픽셀별 Python unpack·pack을 정렬된 바이트 선택으로 대체한다. 800×480 합성 프레임 네 종류에서 전체 출력이 기존과 동일했다. 서로 다른 두 프레임을 반복한 7회 교차 측정에서 희소 키는 10.34→7.48ms, 혼합 키는 46.78→14.24ms였고, 키 없음·전체 키의 범위는 각각 겹쳤다. 이는 합성 캡처별 host 중앙값이며 순정 부팅 전체 개선 수치가 아니다. [합성 회귀](../tests/test_oasis_calibration_fast.py).

순정 부팅 A/B 각 3회에서 최종 지도 PNG는 시계 영역 밖에서 일치했다. 메뉴 ACK 뒤 화면 변화까지의 host 중앙값은 99.275초와 90.596초였고 측정 범위가 겹쳐 전체 속도 판정과 기본값 변경은 보류한다. 시험 종료 뒤 기존 통합 홈의 지도와 FM 94.5 표시를 확인했다. [입력과 재계산](research/gd13my-hardware-acceleration/terra-pc-fast-viewer.md#현재-소스의-순정-부팅-33-비교).

후방 선점 시 영상 워커의 중지 이벤트 설정에 실패해도 Android Auto 오디오의 로컬 소유권을 반환한다. 수정 전 ARM 부정 대조는 실패했고 수정 후 관련 24개 시험이 모두 통과했다. 영상 작업 버퍼 수명과 물리 오디오 반환은 별도다. [후방 선점 ARM 대조](../tests/ce_worker_wave_preemption.c).

Terra가 별도 worktree에서 `68b1b9a`로 진단 zipapp을 재생성하고 .061 ARM 사본을 사용했다. 첫 전체 회귀는 682건 중 오류 2건(고정 WinCE 압축 해제 도구 누락), skip 33건이었다. 도구 해시를 확인해 복사한 뒤 오류 2건이 통과했고 별도 native 시험 18건도 통과했다. 합산하면 667개 확인, 게스트 등 15개 미실행이다. 원본은 `Workspace/terra-perf/integration-full-unittest-68b1b9a-20261217.log`, `integration-retest-decoder-68b1b9a.log`, `integration-optional-native-68b1b9a.log`에 보존했다.

Terra·Sol 독립 후보를 별도 통합 worktree에서 결합했다. Sol `5811b88`까지의 선별 변경과 Terra의 연구용 timer DLL·ARM 벤치 입력을 포함한 PC 전체 646개 시험 중 실패 0, skip 15이며 실기 승인을 의미하지 않는다. 기준·누락 자산·부정 픽스처와 다음 작업은 [통합 기록](research/gd13my-hardware-acceleration/terra-sol-integration.md)을 따른다. 실기 HOLD, RC6 보류 유지.

보조 순정 부팅 Step1에서 `exfat`의 시작 클러스터 `322478`→EOC 호출은 19.533초였고 동시에 관측된 두 번째 파티션 FAT 요청 범위는 연속 지도 파일 `HM_LE_3d.hafp`의 전체 체인 범위와 일치했다. 다른 요청·선점과 계측이 중첩돼 물리 I/O 시간은 아니며 파일 핸들은 직접 확인하지 않았다. [원본과 한계](research/gd13my-hardware-acceleration/terra-pc-fast-viewer.md#순정-exfat-extent와-지도-fat-범위의-동시-관측).

합성 보정 입력 유실과 제한 재입력 시험의 timer 상위 스택 표본은 `0x8401ff44` 복귀 후보를 가리켰다. 정적 순정 호출과 일치하지만 자연 정체 원인·반복 목적·실기 영향은 미확정이다. [재현과 한계](research/gd13my-hardware-acceleration/terra-pc-fast-viewer.md#합성-재입력-후-상위-복귀-주소-표본).

PC 브리지의 가상 케이블 분리가 실패해도 읽기·데이터 정리가 완료되면 별도 제어 핸들 반환을 시도한다. 읽기나 데이터 정리가 미완료면 객체를 보존하고 다음 종료 호출에서 재시도한다. [PC USB 인계](research/gd13my-hardware-acceleration/terra-usb-handoff.md#진행-중인-usb-읽기의-정리-한계).

PC AOA가 재열거될 때 같은 포트의 보류 제어 핸들 반환이 끝날 때까지 새 데이터 링크를 열지 않는다. 브리지 종료 중 반환 실패도 보고하며, 추적을 보존해 다음 종료 호출에서 재시도할 수 있다. [PC USB 인계](research/gd13my-hardware-acceleration/terra-usb-handoff.md#진행-중인-usb-읽기의-정리-한계).

PC AOA 제어 핸들은 첫 구성 조회 전부터 추적한다. 저장장치 판정 후 반환 실패와 별도 ARM 진단 도구의 구성 조회·반환 동시 실패를 합성 대조했다. [PC USB 인계](research/gd13my-hardware-acceleration/terra-usb-handoff.md#진행-중인-usb-읽기의-정리-한계).

PC 수신기에서 AOA 제어 전송과 핸들 반환이 함께 실패하면 전송 오류 유형과 원인을 유지하고 반환 오류도 기록한다. 사용자가 중지하더라도 핸들 반환 실패는 오류로 보고한다. [PC USB 인계](research/gd13my-hardware-acceleration/terra-usb-handoff.md#진행-중인-usb-읽기의-정리-한계).

PC 수신기는 AOA 제어 요청 사이에 중지를 확인하고, 중지가 감지되면 남은 문자열·`START` 요청 없이 제어 핸들을 반환한다. 세 중지 시점과 관련 PC 시험 100건을 통과했다. [PC USB 인계](research/gd13my-hardware-acceleration/terra-usb-handoff.md#진행-중인-usb-읽기의-정리-한계).

PC 수신기의 AOA 인터페이스 대기 중 사용자 종료를 대기 시간 초과와 구분한다. 늦게 열린 링크는 요청을 전송하기 전에 반환하며, 취소와 겹친 비복구 오류는 남긴다. [PC USB 인계](research/gd13my-hardware-acceleration/terra-usb-handoff.md#진행-중인-usb-읽기의-정리-한계).

별도 PC 수신기는 이미 AOA 모드인 폰의 데이터 인터페이스 개방이 일시 실패해도 같은 포트에서 재열거를 기다린다. USB 모드 변경 요청 없이 만료·포트·저장장치 거부를 대조했다. [PC USB 인계](research/gd13my-hardware-acceleration/terra-usb-handoff.md#진행-중인-usb-읽기의-정리-한계).

PC 브리지의 실패한 USB 인계에서 읽기 정리 뒤 장치 열거가 재개되도록 수정했다. 정리 중에는 기존 핸들을 보존하고 새 버전 응답을 얻은 링크만 한 번 인계한다. 관련 PC 시험 93건 통과. [PC USB 정리 경계](research/gd13my-hardware-acceleration/terra-usb-handoff.md#진행-중인-usb-읽기의-정리-한계).

PC USB 읽기 대기·작업자 정리 중 예외가 발생하면 브리지가 물리 핸들을 계속 소유하고, 다음 폴링에서 장치 열거 전에 정리를 다시 시도한다. 관련 118건 통과·1건 건너뜀. [PC USB 정리 경계](research/gd13my-hardware-acceleration/terra-usb-handoff.md#진행-중인-usb-읽기의-정리-한계).

가상 USB 연결 실패 시 새로 연 물리 링크를 정리해 다음 열거에서 같은 장치를 다시 열 수 있다. 실행 중인 가짜 읽기의 정상 종료는 완료를 기다렸고, 대기 예외 주입에서는 링크 추적 유실과 인계 실패의 조기 `close()`를 확인했다. [PC USB 인계](research/gd13my-hardware-acceleration/terra-usb-handoff.md#진행-중인-usb-읽기의-정리-한계).

PC USB 브리지의 가상 포트 분리 실패 시 읽기 작업자를 정리한 뒤 데이터 링크와 별도 제어 핸들을 닫는다. 일반 종료·인계 실패 대조를 포함한 관련 시험 64건 통과. [PC USB 경계](research/gd13my-hardware-acceleration/terra-usb-handoff.md#pc-winusb-파이프-유형-확인).

WinCE 초기 AOA·AAP 전송은 완료 또는 핸들 정리 중 정지 이벤트가 설정되면 성공으로 전달하지 않는다. ARM에서 세 전송 방향·종류와 두 취소 시점을 교차 검증했다. [개방과 취소 경계](research/gd13my-hardware-acceleration/terra-usb-handoff.md#wince-파이프-개방과-리스너-취소).

WinCE USB 장치 경로에서 파이프 개방 중 기존 리스너의 취소를 관측하면 Attach를 수락하지 않고 이미 확보한 파이프만 닫는다. ARM 취소·실패 후 재진입 대조와 관련 회귀 23건을 확인했다. [개방과 취소 경계](research/gd13my-hardware-acceleration/terra-usb-handoff.md#wince-파이프-개방과-리스너-취소).

WinCE PCM 크레딧과 사용자 종료 기능을 함께 켠 ARM 대조에서 `57e2b9a` 전후 네 종료 조건 모두 보류 버퍼를 반환하고 오디오 크레딧을 보내지 않았다. 활성 스트림의 포커스 상실은 기존대로 크레딧을 반환한다. [종료 경계](research/gd13my-hardware-acceleration/terra-usb-handoff.md#wince의-동시-종료-요청).

선택형 WinCE 사용자 종료의 WaveIn·WaveOut 반환 요청을 USB 입력 해제 및 `GOODBYE` 송신 앞으로 옮겼다. ARM 대역에서 두 송신 실패 조건을 확인했다. [WinCE 종료 경계](research/gd13my-hardware-acceleration/terra-usb-handoff.md#wince의-동시-종료-요청).

폰이 먼저 요청한 종료에서도 PC 수신기는 화면과 로컬 오디오를 먼저 반환한다. 응답 쓰기 실패·로컬 반환 실패·동시 종료를 대조했고 관련 PC 시험 73건이 통과했다. [PC 종료 경계](research/gd13my-hardware-acceleration/bluetooth.md#재현과-남은-조건).

PC 수신기의 사용자 종료도 순정 화면과 로컬 오디오를 USB 키 해제보다 먼저 반환한다. 오류 121 대조를 포함한 관련 시험 70건 통과, CE 프로브와 zipapp 2건 건너뜀. [PC 오디오 인계](research/gd13my-hardware-acceleration/bluetooth.md#재현과-남은-조건).

PC 수신기의 순정 선점 경로가 USB 메시지보다 먼저 로컬 마이크와 재생 장치를 반환한다. 오류 121과 캡처 반환 실패를 각각 주입했고 PC 46건 통과, 선택형 ARM 1건 건너뜀. [오디오 경계](research/gd13my-hardware-acceleration/bluetooth.md#재현과-남은-조건).

PC 수동 복구 검사 실행기·판정기는 잘리거나 다른 행에 포함된 UART 종료 문구를 거부한다. 관련 26건을 통과했고 기존 13번의 판정은 일치한다. [수동 검사 근거](research/gd13my-hardware-acceleration/recovery29.md#oasis-29--13번-정상-대조-완료).

선택형 통합 홈 Bluetooth 경로에서 순정 곡 표시가 무효화되면 이전 관측에 연결된 대기 명령을 거부한다. ARM 격리 시험으로 게시 전·후 무효화와 새 입력을 대조했다. [Bluetooth 인계](research/gd13my-hardware-acceleration/bluetooth18.md).

격리 실폰 벤치에 AOA 열거 시간 초과와 WinUSB 인터페이스 개방 실패를 구분하는 `host_acquire_failed` 진단을 연결했다. 가짜 API와 관련 PC 시험 65건 통과. [USB 인계](research/gd13my-hardware-acceleration/terra-usb-handoff.md#pc-winusb-파이프-유형-확인).

PC USB 브리지는 호스트 파이프 timeout 설정 실패 시 발행하지 않은 버전 요청을 근거로 응답 복구를 시작하지 않는다. 실제 bulk OUT timeout의 기존 동작을 보존하고 두 경우를 로그에서 구분한다. [PC 브리지 결과](research/gd13my-hardware-acceleration/terra-usb-handoff.md#pc-winusb-파이프-유형-확인).

PC 격리 실폰 벤치에서 같은 오류 121이라도 파이프 timeout 설정 실패와 실제 bulk OUT 실패를 별도로 기록한다. 둘에 같은 오류를 주입한 대조와 관련 PC 시험 58건이 통과했다. [오류 분류](research/gd13my-hardware-acceleration/terra-usb-handoff.md#pc-winusb-파이프-유형-확인).

PC WinUSB 핸들 개방 시 구성에서 고른 양방향 엔드포인트를 실제 열린 인터페이스의 bulk 파이프 목록과 대조한다. 잘못된 유형은 전송 전에 거부하며 관련 55건이 통과했다. [USB 관찰 범위](research/gd13my-hardware-acceleration/terra-usb-handoff.md#pc-winusb-파이프-유형-확인).

격리 실폰 벤치의 선택형 `--observe-failed-out`은 bulk OUT 121 실패 뒤 핸들 해제와 USB 재열거 표본을 남긴다. 가짜 장치와 관련 시험 20건 통과. [실폰 진단](research/gd13my-hardware-acceleration/terra-usb-handoff.md).

PC 복구 모형은 독립 기준 해시와 마지막 확정 기록 해시를 먼저 검증하고 미확정 꼬리를 거부한다. 관련 단위 시험 15건 통과. [재시작 경계](research/gd13my-hardware-acceleration/recovery29.md#pc-재시작--독립-해시-입력-검사).

선택형 WinCE 종료 경로에서 동시 `GOODBYE`의 성공 응답 뒤 사용자 종료 리스너를 정리한다. ARM 격리 4조건과 관련 시험 21건 통과. [종료 경계](research/gd13my-hardware-acceleration/terra-usb-handoff.md#wince의-동시-종료-요청).

Sol의 격리 실폰 시험은 세션별 PC 인터페이스·엔드포인트와 종료 후 AOA 주소 변화 유무를 구분해 기록한다. USB 주소 원문과 인터페이스 경로는 출력하지 않는다. [계측과 한계](research/gd13my-hardware-acceleration/terra-usb-handoff.md).

## Terra 인수 · PC 관찰기 요청 결속

가상 MMC 게시 전 guard와 백업 관찰기가 검사한 요청의 주소·위치·버퍼·내용을 다시 결속하도록 PC 시험 경로를 보강했다. 네 변조 부정 대조, 관련 unit 11건, PC26 6,780명령과 27C 2,719번째 차단, 3,556번째 fsync 실패 및 별도 프로세스 복구 대조 통과. [조건과 한계](research/gd13my-hardware-acceleration/recovery29.md). 실제 장치의 보호·영속성·독립 진입은 미검증이며 43/100, 실기 HOLD와 RC6 보류는 변하지 않는다.

PC WinUSB bulk read/write가 닫힌 핸들에 접근하기 전 거부하도록 수정했다. host USB 관련 unit 36건 중 35건 통과·1건 건너뜀. [범위와 남은 121 조사](research/gd13my-hardware-acceleration/terra-usb-handoff.md). 실제 CE USB 및 동일 케이블 재접속 해결의 증거는 아니다.

PC WinUSB의 인터페이스 및 파일 핸들 종료 반환과 오류를 별도로 기록하도록 선택형 실폰 시험의 진단을 추가했다. 실패 주입을 포함한 host 40건 중 39건 통과·1건 건너뜀. 실제 폰에서 새 진단은 아직 관측하지 않았고 USB 121 해결로 판정하지 않는다.

가상 USB의 선택형 종료 진단도 WinUSB 해제 결과를 기록하며, 수신기에 핸들을 넘기는 경우는 해제로 기록하지 않는다. host 79건 중 78건 통과·1건 skip. 실폰 관측은 별도다.

PC 격리 실폰 어댑터의 실패한 OUT에 요청 크기·설정 기한·호스트 경과·native 오류를 추가했다. 가짜 링크 121 및 관련 host 13건 통과, 데이터 내용은 기록하지 않는다. 실제 실폰 재시험과 121 원인은 미완료다.

격리 실폰 시험에서 trial이 예외 종료돼도 PC 핸들 해제 결과를 별도 행으로 남긴다. 가짜 링크 정상·trial 및 close 동시 예외와 관련 host 55건 통과. 동시 예외 때 trial 오류를 유지하고 close 오류를 연결한다. 실폰 실행은 아직 없다.

기존 선택형 LCD 스냅샷 reader를 PC 뷰어에서 명시적으로 실행하는 `tools/oasis_fast_viewer.py`를 추가했다. wrapper·viewer 단위 27건과 `--help`만 확인했다. [독립 3+3 근거와 미검증 범위](research/gd13my-hardware-acceleration/terra-pc-fast-viewer.md). 기본 뷰어는 변경되지 않았으며 이번 실행기의 GUI·실폰 회귀는 미완료다.

개발 브랜치 reader를 진단 보조 WinCE로 교차 3+3회 추가 시험했다. 기준 3회 전부 지도에 도달했으나 후보 2회차는 동의 전 idle이며 원인 미확정이다. 다섯 성공 캡처의 시계 제외 픽셀은 일치한다. 실패를 보존하고 속도 우위와 기본 활성화는 보류한다. wrapper GUI와 실폰은 시험하지 않았다.

동의 전 idle을 즉시 종료하던 연구 probe를 진단 보조 시험에서만 유휴 입력 대기와 300초 제한을 허용하도록 보완했다. 재시험 후보 2회차는 여전히 두 번째 보정 표적에서 300초 유휴였다. 표적 큐 등록 시 바로 방문 처리하는 코드와 구별하기 위해 후속 probe에 큐 등록·터치 소비 계측을 추가했다. 기존 실패의 방문 집합은 없어 원인은 미확정이며 반복 실험과 reader 기본 활성화는 보류한다. [원본 및 분석](research/gd13my-hardware-acceleration/terra-pc-fast-viewer.md).

큐 등록 계측을 켠 추가 후보 1회는 여섯 보정 입력을 35 샘플 간격으로 큐에 넣고 동의 화면에 도달했다. 성공 대조 한 건이며 실패 시 방문 집합이나 터치 수락은 여전히 미확인이다.

## OASIS 29 후속 · 187d106 → 50902ad

- 완료한 PC 검사. 27C 초과 할당은 명령 2719에서 중단, 기존 정상 6780명령 일치. PC용 보수적 기준으로 전체 할당을 기존 393214개 예산에서 차감한다. 0f2d015·a82559f의 MMC 오류 기록 및 제어기 상태 처리, 검사기와 백업·실폰 기록 판정까지 125건 통과. 원본 전용 운영체제나 실물 MMC의 내구를 뜻하지 않는다.
- 부분 완료. 6개 경계와 재중단 8조건, 사전 쓰기 순서 없이 손상본 4종 재복구, APP 누락 및 로더 변조 2종은 사설 메모리에서 기준 DiskA와 일치했다. 물리 쓰기 코드가 없다. PC26 일반 복원만 정상으로 인정한다. APP 없는 WinCE에서 손상 자료 거부를 8·9번 부팅에서 네 번 확인했다. 5·6은 쓰기 보호 후 탐색기 대기, 10은 CSRE=0. 27D 헤더·본문 결속은 실험용 ARM 21건 및 호스트 두 스레드 1000회 대조만 통과했다.
- 복구 증거 업데이트. 14ffd56의 13번 WinCE 검사와 최종 판정 모두 정상 종료했다. APP 부재 상태에서 탐색기로 수동 실행, USB 아래 57개 전체 재해시와 마지막 열거 통과. DiskA·지도에는 쓰지 않았다. 정상 대조를 반복하지 않는다. a4f9825의 366472개 섹터 기록 지점에서 최초 원문 보존 확인. 50902ad에서 3556번째 백업 fsync 실패를 주입해 가상 MMC 적용을 차단했다. 3555까지 확인된 백업과 손상 사본으로 다른 프로세스의 메모리에서 순정 해시 대조. 장치의 영속성·독립 복원은 여전히 미확인. 상세 근거는 docs/research/gd13my-hardware-acceleration/recovery29.md.
- 삼성폰 실험 1221973. 한 세션의 화면 양보와 재제출 10회. 가상 CE와 h264bsd, 실제 LCD 및 카메라 미사용. 늦은 STOP→START→재승인 순서 관측. 종료 뒤 45초 이상 대기해도 AOA 유지. 대조 세션의 다음 USB OUT 121, TLS 진입 전 실패. 실험 사이와 종료 후에만 PC 초기화했고 폰은 일반 모드로 돌려놓았다. 10회 자동 재접속으로 집계하지 않는다.
- 다음 확인. 정전 후 마지막 확정 위치를 신뢰할 독립 매체와 장치별 원본 없이는 복구 쓰기 금지. 승인된 벤치에서 APP 기동과 무관한 서비스 진입의 존재 및 보호 상태를 읽기 전용으로 먼저 확인한다. 실폰 문제는 장치 USB 호스트의 종료 직후 열거·엔드포인트 상태와 PC WinUSB 전송 결과의 대조가 필요하다. PC26 뷰어는 20261217-030224에서 FM→CLOCK→통합 홈 확인. 캡처 SHA-256 92dc004a6de1eea5ce7d432f171d585a3addbe88e8a65a1fce32e92e5a53c322. 검사 게스트는 종료됐고 뷰어만 유지한다.
- 미해결. PC에서는 수동 매체 검사와 별도 사본 복구까지만 확인했다. 실제 장치별 신뢰점과 전체 원본 확보, 보호 설정 결과 확인, 장치용 독립 진입과 재복구, 건강한 물리 매체, 후방카메라·DMA 소유권이 필요하다. 외부 초기화 없는 실폰 재접속 및 순정 Bluetooth 무선 출력도 미완료다. DSP 진단 0c6ad66은 가속 허가가 아니다. 43/100, 실기 HOLD와 RC6 보류 유지.

## OASIS 29 · 27C 저장장치 판정 정정 · 실기 HOLD

27C의 두 순정 반환 경로는 파일 119개 및 화면만 일치했다. 양쪽 FAT[0]이 모두 0x000334d4로 손상되어 콜드 부팅 후에도 저장장치 불합격이다. 기존 정상 PC26 여섯 단계는 재대조 통과했으나 전원 중단 후 재시도는 실패한다. 이전 27C 성공 표현보다 이 판정이 우선한다. 미소유 체인 자동 수리, 동일 매체 재시도, 일반 설치·RC6 금지. PC 단계 전후 원본 해시와 소유권 검사 및 적용 중 명령별 사전 차단 구현. APP 없는 가상 WinCE의 수동 검사기 실행과 독립 순정 복원은 별개다. 근거는 docs/research/gd13my-hardware-acceleration/oasis29.md 및 recovery29.md.

## OASIS 27 · [중단·재시도와 보존 설치](research/gd13my-hardware-acceleration/oasis27.md)

27D 추가 검증으로 43바이트 헤더의 닫기 누락 경로를 확인했다. HEADER27 분리 후 ARM 34건 통과. 다음은 본문 공유 객체의 최종 닫기와 스레드 경합, 헤더와 본문 사이 원본·델타 고정 수명 확인이다. tests/oasis_open27_arm.py 참조. PC26 통합 홈 지도·FM 캡처 확인.

PC26 뷰어가 정상 기준이다. 27C 적용 err 112 불합격, 순정 반환 두 경로 119개·USB 없는 콜드 일치. 복원 중 8번째 쓰기에서 재중단 후 OEM 완료에도 미소유 69809로 실패했다. 27D는 차등 리소스 ARM 판독기 실험이며 패키지가 아니다. tools/oasis27_results.py 및 tests/oasis_fat27_arm.py로 자료 재대조 가능. Workspace/oasis27c 및 oasis26/cycle/side27-* 보존. 실기 HOLD, RC6 보류.

[안전 감사](testing/OASIS_27_GATE.md) 43/100. 8ca3738 DSP 진단만, 8c3f6c1 동시 콜백 격리, 9bc78b0 숨김 실패 격리. 실폰 재열거·장치 DMA 완료로 집계하지 않는다. 27D 단일 슬롯 ARM 27조건 통과. 다음 순서는 실제 지도 로더 동시 핸들·닫기 관측, 최초 쓰기 전 보호 상태를 입증할 독립 진입 조건 확인이다.

## OASIS 26 · 2026-12-16 · [총괄 통합 및 재현](research/gd13my-hardware-acceleration/oasis26.md)

488796c, 93a3bfb, 92af8f1, 089d22a, 82c2354. Workspace/oasis26/PC-ONLY-HOLD와 cycle 보존. 후보와 복원 메뉴 기준을 분리했다. 설치본의 첫 관찰은 시간 초과 뒤 전체 PNG 해시 확인, 복원 뒤에는 자동 인식. tools/oasis26_results.py로 저장된 자료를 재검사한다. OEM 재실행은 새 실험 폴더가 필요하다. 기존 저널을 재설치 성공으로 재사용하지 않는다.

DSP 장치 활성화 금지. 우선 실제 펜스와 핸들 격리 근거가 필요하다. 기능별 상태는 체크리스트 26 참고. PC 전용 DLL과 개인 키를 설치본에 넣지 않는다. 독립 복구, 실제 후진 및 실물 매체 조건이 남아 있어 RC6와 실기 설치 HOLD.

## OASIS 20 · 2026-12-16 · [실폰·USB·DSP 인계](research/gd13my-hardware-acceleration/oasis20.md)

28d5c72, ca2f709, 3e7a69d. 삼성폰 직접 ARM에서 이전 링크 유지와 재개방 모두 종료 뒤 두 번째 OUT 10바이트 이후 버전 IN 없음. 30초 대기 대조는 accessory,adb 유지 후 첫 OUT 121. USB 모드 외부 전환 대조만 10/10. 단일 TLS 표시 복귀 10/10, STOP은 모두 해제 이전. tools/evidence20.py 및 result20.json 참조. 재시험 시 폰 reader 수명과 실제 전기적 재열거를 분리한다. 단순 파이프 초기화 반복 금지. OASIS_TRIAL_READY_POLL은 PC 실험 전용 기본 OFF. Terra 37fcceb는 CSR 합성, 다음 간접분기 이전까지. RC5 뷰어 20261216-001119 통합 홈 복원, 신규 OEM 아님. RC6 및 실기 설치 HOLD.

## OASIS 19 · 2026-12-15 · 1df97f7 이후

19c 실폰과 FF10 저장 공간 비교까지 완료. 44a91e1 기준 unittest test_ce_audio_preemption test_gd13my_preflight test_gd13my_projection test_gd13my_viewer test_reconnect19 84개 통과. GCC wchar_t 4/2바이트 경고 유지. 기존 설치 RC5 뷰어 20261215-233204 통합 홈 복원, 새 OEM 시험 아님. [실폰 대조](research/gd13my-hardware-acceleration/oasis19.md) 끝부분 참조. 336bb96은 사용자 종료 뒤 다음 리스너 전까지 중복 open 0건, 같은 케이블 재실행은 기존 AOA에서 native 121로 실패했다. 폰의 USB 기능을 바꾼 대조에서만 회복했다. 다음 시험은 폰 쪽 accessory reader 상태 또는 독립된 실제 포트 연결 해제를 관측할 수 있을 때 진행한다. 동일 파이프 초기화만 반복하지 않는다. fbe759d의 소형 버퍼는 사설 ARM 실험 전용이며 OOM도 분리 검증했다. 19c 폰 시험과 섞지 않는다. 실기 HOLD 유지.

[실험과 재현](research/gd13my-hardware-acceleration/oasis19.md) · [상태표](research/gd13my-hardware-acceleration/checklist.md). 23d80da까지 실험용 소스와 19a 실폰·가상폰 자료를 분리했다. Terra a2b91b9 및 e4605c5에서 분기 지연 5슬롯과 목적지 12명령 제한 실행. 0x83f21af0 이전 CSR과 필드별 동작 검증 필요. 실제 DSP 부팅 미확인. 실폰 AA 창 중복 발생, 후진 해제 뒤 늦은 STOP/START와 실제 화면 변화, 메뉴 재연결 시 1.7 이후 TLS 무응답을 확인했다. 19b 종료 응답 후 추가 USB 콜백을 확인했다. 19c 사설 실험은 tools/build_phone17.py grace19c, tools/stage_phone16.py grace19c이며 기존 파일이 있으면 재생성하지 않는다. PC USB 감시기 변경은 게스트에 주입하지 않는다. RC6 제작 금지, 실기 HOLD, 컨트롤러 추가 작업 중단. Terra의 자료는 연구 브랜치에서만 참조한다.

## 2026-12-15 · OASIS 18 · 통합 홈 Bluetooth 부분 완료

[ARM 재현과 제한](research/gd13my-hardware-acceleration/bluetooth18.md) · a93833b. 순정 UI와 홈의 네 조작을 전송 함수 직전까지 대조했다. 곡명·가수는 합성 입력으로 확인했다. 73건 통과. 다음 검증은 BT HMI 유휴 주기와 실제 기기 메타데이터·통화 경합·가청 출력이다. PC 사본 전용, RC5 보존, 실기 HOLD.

## 2026-12-15 · OASIS 17 · 실기 HOLD, RC6 보류

[OASIS 실험과 재현](research/gd13my-hardware-acceleration/oasis17.md) · [영상 A/B](research/gd13my-hardware-acceleration/pipeline17.json) · [실폰 30분](research/gd13my-hardware-acceleration/phone17.json) · [RC5 홈 대조](research/gd13my-hardware-acceleration/home17.jsonl).

- 완료 범위 — 4d05867 순정 ARM 적재 50구간 및 실제 WinCE 요청 시 전 구간 일치 3회. 로컬 ARM 에뮬레이터에 DSP 실행 백엔드가 없어 생존 응답 0. 합성 성공 배제 유지. 실기 의존 — 코덱 Level 3.1, 버퍼 반환과 DMA·LCD 동기화.
- 부분 완료 — c72a0a6 정수 FFmpeg word17 DD. 동일 36 AU 게스트 ACK 평균 5.9% 단축. 0a77f23, 9fb1f2e 삼성폰 1802초, 후진 3회, 재승인 뒤 STOP 2회 복귀. 실폰 아이콘 5회 중 2회 이중 입력, 3회 16.27~32.54초. 다음 계측은 Terra 4b28ee6의 접점·메시지·리셋 구분. 시간 기반 중복 제거 금지.
- 미완료 — 동일 케이블 재시작 시 버전 응답 후 ClientHello 만료 2회. 별도 PC 초기화로 원상 복구했다. 실제 A2DP/HFP 동시 출력, 저장장치 형상, 독립 복구 진입, 후방 지연 위험은 계속 열려 있다.
- e043d82 홈 미디어 바, 빈 소스 정상 처리, FM 선국, FM·DMB 음소거 가상 왕복, 64개 회귀 통과. OASIS_MEDIA_LAB 전용 명령이다. 실제 안내·통화 음성 보존 및 DMB 채널 목록 수명은 미검증. 실험 볼륨과 RC5를 혼용하지 않는다. RC5 원본 뷰어를 통합 홈으로 복원했다. D 여유 58.09GiB, 삭제 없음.

## 2026-12-15 · OASIS 16 · Astra 270bcf8 · 실기 HOLD 및 RC6 보류

[OASIS 상세 결과와 재현](research/gd13my-hardware-acceleration/oasis16.md) · [Level 3.1](research/gd13my-hardware-acceleration/level16.md) · [USB](research/gd13my-hardware-acceleration/usb16.md) · [정수 FFmpeg](research/gd13my-hardware-acceleration/ff16.md). 기존 경로 및 원본 보존. 아래 15차 기록을 보완한다.

- 완료한 PC 검증. Terra 8638a65까지 대조. 부팅 시 생존 응답 미관측과 할당 분기, 합성 풀 6조건 30개 게시 확인. guard16에서 확인되지 않은 VID 반환을 일반 경로에서 차단하고 소프트웨어 전환. ARM 72/72 연속 대조. 5400장 정답 대조는 호스트 복호에 한정.
- 부분 완료. 312b3e8 실폰 시험 3회에서 후방 두 표본, 복귀 뒤 두 변화 확인. 지연 STOP 두 건 복귀. 5a759a2 이후 시험 옵션에만 복귀권 만료 적용. 15건 ARM 시험 통과. 후속 검증은 별도 새 사본에서 9cb80988… DLL 해시와 이미지 목록을 다시 고정하고 반복 후진·만료 경계·명시적 종료를 실폰 대조한다. 기존 stage_phone16.py는 최초 시험본에 고정돼 있다.
- 미해결. 후방 첫 두 표본 및 AA 복귀 속도, DMB 교착, 자동 재열거, 순정 독립 복구 및 불리한 초기 설치 배치. 측정된 아이콘 변화 27.59초. ACK 앞당김·NEON 강제·시험 기능 기본화 없음.
- 실기 의존. C64x+ 동작과 L3.1 수용, 셔틀·DMA·표시 반납 및 차량 LCD, 실제 카메라 전환, A2DP/HFP·저장장치 형상·복구 진입. 완료 근거 없이는 DSP 직접 표시·실기 설치 보류.
- 작업 중 D 여유 58.65GiB, C 약 7.50GiB. 추가 정리·프로그램 삭제·개인 자료 이동 없음. 불량 USB 미사용. Terra에 독립 결과 공유.

## 2026-12-15 · Astra 15 · 10bb4b3 · 실기 HOLD, RC6 보류

- 완료 범위는 [TI 패키지·ABI 및 저장 기록](research/gd13my-hardware-acceleration/ti15.md), [ARM 77개 대조·WinCE 명령 추적](research/gd13my-hardware-acceleration/dsp15.md), [소프트웨어 폴백](research/gd13my-hardware-acceleration/fallback15.md), [AVC 조건·실폰 후진 3회](research/gd13my-hardware-acceleration/sps15.md)에 명시했다. SDK와 인증 자료는 저장소에 없다. TI 예제 RAM 충돌 47MiB+4KiB와 실폰 L3.1이 확인됐다.
- 실기 의존. 두 가상 AA 실행 모두 VID_INIT의 첫 CAP 전송 실패, 둘째의 dsp_bridge +0x256304 공유 포인터 부재를 직접 관측했다. VID 디코드 0건. FF10 전환 후 가상폰 39/39 및 45/45 ACK가 DSP, 실제 DMA·캐시, 30FPS 또는 DSS 직접 연동의 증거가 되지 않는다. 직접 출력은 현재 차단한다.
- P0 실패. 실폰 FF10 시험 첫 후방 LCD 호스트 8.637/5.169/6.827초. 첫 해제만 DD 이후 LCD 변화, 둘째 재복호 후 DD 미관측, 셋째 USB read cancelled. 시험 ADB 초기화가 필요했다. raw 경로 Images/Scratch/rc5-phone-rc5-phone-20261215-110827. 실폰 터치 복귀, 실제 A2DP/HFP, 자동 재연결, 순정 복구 및 저장장치 안전은 미확인이다.
- 부분. I30_RETURN15_TRIAL은 ARM 대조 및 격리 DLL 빌드만 완료했다. 다음에는 기존 창에서 실폰 표시를 시작하기 전 STOP/START/FOCUS 순서, 승인 상태와 세션 전환을 숫자로만 계측한다. 정상 종료·재설정과 늦은 STOP을 구별하기 전 적용 금지. 기존 P0 보류 조건 및 단일 게스트 유지.

## 2026-12-15 · Astra 14 · 609b07f 이후 · 실기 HOLD, RC6 보류

- P0 실패 [후방카메라](research/gd13my-hardware-acceleration/cam14.md). 가상폰 처리 중 두 차례 후진과 새 AA LCD 복귀, 별도 복귀 터치 대조 완료. DD 선행 재확인, Sleep(1), 세션 우선순위 하향은 채택하지 않았다. 단일 DiskA 4KiB 읽기 1바이트 부족 시 3회 모두 후방 영상 없음. 483c07b의 driver14b에서 moviDisk 0x15134 반복 58619회. 다음에는 정상 읽기에서 0x13bd0 전후와 0x15400 외부 잠금 진입부터 대조하고, 게스트 IRQ 재발행과 실제 드라이버 분기를 분리한다. TC 합성 금지. 실폰·DMB·미디어·실기에서 동일 원인이 확인되지 않았다.
- P0 부분 [복구](research/gd13my-hardware-acceleration/recovery14.md). ARM 분기 19건. 저장소 하위 실패와 상위 성공의 불일치가 남았다. 독립 복구·보호·반복 설치 배치는 미해결이다. 신규 설치·물리 USB 시험 없음.
- P1 [Terra 962483e 재검산](research/gd13my-hardware-acceleration/terra14.md) 및 [RC5 홈](research/gd13my-hardware-acceleration/home14.md). 15개 가상폰 기록과 실패 대조 확인. 정수 FF10은 격리 전용, 실제 DSP·NEON·Bluetooth 음향·동일 케이블 재연결·실폰 장기 안정성 미확정. 새 실폰 시험 없음. RC5 OEM 뷰어에서 첫 장치 0xffffffff와 FM 선택 뒤 0x81 전달을 확인했다. 다음 게스트 실행 전 뷰어 정상 종료 필요. 실험 원본은 Workspace/accel10/av13, RC5와 순정 원본 보존.

## 2026-12-15 · Astra 13 · 8058727 이후 · 실기 HOLD

- P0 부분 완료 [후방 계측](research/gd13my-hardware-acceleration/clock13.md)과 [카메라 ARM](research/gd13my-hardware-acceleration/cam13.md). 실폰 FF10 첫 LCD 8.340/10.490초, USB 가상 시계 16에서 8.088/5.919초. 후진 4회 모두 FF10 종료 전 표시. 디코딩 전 USB 대기에서도 9.477초. CAM 초기화 구간에 카드 읽기 증가가 0인 지연도 있다. 이전 14–15초 로그만으로 대기 원인을 하나로 정할 수 없다. 실기 응답, 반복 터치, DMB·미디어 교착, 오류 동시 발생은 미해결이다. 순정 지연·경고와 화면 소유권 검사를 유지한다.
- P0 [설치 배치](research/gd13my-hardware-acceleration/keep10.md). 기존 적용·보존 복원·재설치의 전체 체인 재검사와 9개 기록 오류 거부 완료. RB는 보존되나 다른 파일은 최대 21단절. 4fa9878 사전 검사에서 경쟁 1클러스터 조건은 두 이력 모두 거부. Terra cc18906 반영, c8d83ab에서 일시 파일 추가·삭제 감시 및 가상 FAT 경계 교정. 임의 배치에서 연속성, 전원 차단과 재복구, 실기 쓰기 차단은 미확인이다.
- P0 [독립 복구](research/gd13my-hardware-acceleration/recovery13.md). 보호 비트만으로 크기 변경 export의 MBR 쓰기 전달을 차단할 수 없다. 순정 경로의 실제 호출 여부와 APP 없이 검증기를 먼저 실행할 승인된 진입 경로는 미확인이다. 실제 장치, 불량 USB, RC6 사용 금지.
- P1 [가상폰 3경로](research/gd13my-hardware-acceleration/clock13.md) 완료. 6dd86d9, Workspace/accel10/av13/vp2·3·4. 동일 36개 입력에서 정수 I420 디코딩 198.31 대 286.36 게스트 ms. 손상 NAL 중단은 ARM 시험. 실폰·가상폰의 장시간 내구성과 실제 A2DP/HFP는 미확인. [DSP](research/gd13my-hardware-acceleration/dsp13.md) UYVY 수용과 새 화면 보장은 별개다. 실 DSP 및 NEON 기본 사용 금지.
- P1 [재연결](research/gd13my-hardware-acceleration/bt13.md). 247c431 등록 실패 인계 중단은 ARM 시험만 통과했다. 이번 WinCE와 실폰 시험 DLL에는 해당 변경이 없다. 기존 AOA 상태에서 재시도 실패로 PC USB 모드 초기화에 의존했다. 다음에는 동일 PE로 버전 응답부터 재진입 및 실제 음향을 분리 검증한다. 개인 시험 인증 자료는 저장소와 후보에 포함하지 않는다.

## 2026-12-14 · Astra 12 · 실기 HOLD

- P0 [배치와 복원](research/gd13my-hardware-acceleration/keep10.md) PC 전용. 최초 순정 RB 보존 설치 123 → 보존 복원 119 → 재설치 123. 전부 순정 메뉴 승인·적용·가상 USB 없는 콜드 부팅과 두 FAT·해시 확인. 4개 모듈을 지정 삭제해야 한다. 삭제 누락 대조는 4개 잔존, 기존 전체 복원 대조는 RB 10단절. 손상된 RB 또는 공간 부족 시 사용 금지. 실기·RC6·불량 매체 금지.
- P0 [후방](research/gd13my-hardware-acceleration/keep10.md) 보존본 DMB 선국 중 FRAME 008/010. [실폰](research/gd13my-hardware-acceleration/runtime10.md) single 16단절 대비 보존본 0단절에서 후진 첫 표본까지 호스트 기준 약 35–38초 → 14–15초. 각 2회. 양쪽 모두 AA 복귀 뒤 재디코딩과 LCD 변화. 실기 지연·구조적 해결 미입증. 단축 읽기 장애와 [독립 복구](research/gd13my-hardware-acceleration/recovery10.md) 보호 실패 시 쓰기 위험 유지.
- P1 개인 시험 경로 Workspace/accel11-usb/{single,contiguous}. 공개 금지. 단일 콜백으로도 기존 AOA에서 TLS 기한 초과. PC USB 모드 초기화 뒤 실폰 투영 가능. 순정 BT 출력 및 자동 재연결 미해결. [DSP](research/gd13my-hardware-acceleration/dsp11.md)와 NEON 강제 사용 금지. 다음 비교는 동일한 리소스 내용 및 같은 호스트 부하에서 UART와 LCD 시간축을 별도 계측한다.

## 2026-12-14 · Astra 11 · 실기 HOLD

- P0 설치 부분 완료. [keep10](research/gd13my-hardware-acceleration/keep10.md) 122개 변형으로 기존 순정 RB를 연속 보존. USB 없는 메뉴 LCD 재확인. 기존 RC5 불합격 유지. [av11_bind](../tools/av11_bind.py)는 PC의 가상 입력에만 적용. 공식 전체 복원과 118개 실험 복원을 구분한다.
- P0 후방 미해결. 지연 조건 FRAME 005/006 확인, 단축 읽기 뒤 72.477초간 후방 LCD 0. [순정 MMC ARM 대조](research/gd13my-hardware-acceleration/mmc10.md)에서 대기 또는 거짓 성공이 가능해 강제 완료 금지. [독립 복구](research/gd13my-hardware-acceleration/recovery10.md)는 보호 실패 후 쓰기 가능성, 실제 진입과 반복 시 파티션 안전성 미확인.
- P1 [정수 FFmpeg](research/gd13my-hardware-acceleration/runtime10.md) 개인 실폰 30분 이상, 게스트 DD 698/698, 실제 FPS 우열 미판정. 연결 중 버즈 소리 없음, 분리 재생 정상. 재생 서비스 미광고 시 폰 상세 72. 같은 케이블 TLS 기한 두 차례 초과. 단일 콜백 실험은 ARM에서 중복 요청 2→1, 실폰 확인 전 미통합. 새 빌드 경로 Workspace/accel11-usb, 이전 사본 보존.
- P1 [DSP](research/gd13my-hardware-acceleration/dsp11.md) 640조건에서 DMB 형식 6의 명령 쌍만 확인. 실제 DSP 완료와 DSS 직접 출력 미검증. Terra 9ef761a의 docs/research/{fat-storage-validation/RECHECK_43.md,neon-kernel-validation/README.md,aa-pipeline-profiling/HANDOFF.md} 대조. 독립 FAT 59조건과 구간 창 9 확인. VFP 소유자 전환 대조에서 D16–31 보존 근거 없음. NEON 강제 금지. 동일 12 AU 3회씩 h264bsd DD 1.40/1.22/1.51, 정수 UYVY 1.16/1.20/3.25, 정수 I420 1.36/1.40/3.75 ARM ACK/s. 부하가 달라 속도 우열 미판정. RC6·불량 USB·실기 쓰기 금지.

## 2026-12-14 · Astra 10 · 43a0f44 후속 · 실기 HOLD

- P0 배치 부분 완료. [보존 실험](research/gd13my-hardware-acceleration/keep10.md)에서 119개 순정 시작 → 순정 설치기 122개 적용 → 합계 123개 정확, 순정 RB 유지, 단절 0. 변형된 RC5 테마를 일부 포기한 사전 조건부 실험이다. 기존 RC5 불합격과 순정 전체 복원 시 재단편화 위험은 유지한다.
- P0 후방 부분 완료. 보존 실험 DiskA에 종전 DiskA3 설정을 조합한 USB 없는 새 CE에서 순정 경고, DMB→후진 LCD 서로 다른 FRAME 208/223/236, 후진 해제 후 DMB를 육안과 PNG 판독으로 확인했다. 자동 초기 두 장 기록 누락으로 첫 지연 판정 보류. tools/av10_io.py 단위 대조 4조건 통과. 실기 표시·교착 미해결.
- P0 [보호·독립 재시도](research/gd13my-hardware-acceleration/recovery10.md) 부분 완료. 합성 보호 실패 뒤 하위 쓰기 요청 도달, APP 누락 시 강제 입력 지속 보장 없음. 실제 저장소, 강제 입력, 독립 사전검사와 재파티션은 미해결.
- P1 [FFmpeg 및 BT 우선](research/gd13my-hardware-acceleration/runtime10.md) ARM 12조건 완료. 실제 AA 연결 성능·복귀·장시간·동일 케이블과 A2DP/HFP 실음 검증 별도. 기존 ACK 및 TLS 유지. NEON, 배포 및 RC6 보류.
- P1 [DSP](research/gd13my-hardware-acceleration/dsp10.md) ARM 부분 완료. 잔류 슬롯, 대기 인자, 오래된 성공 응답 재현. 실제 DSP 결과·해상도·DSS 공유 미검증. Terra 담당 커널·캐시·독립 FAT 결과는 별도 대조.

## 2026-12-14 · Astra 9 · fe25087 + Terra 9a2fe59 검토 · 실기 HOLD

[최신 점검표](research/gd13my-hardware-acceleration/checklist.md) · [Terra 재현](research/gd13my-hardware-acceleration/lcd9.md) · [재설치](research/gd13my-hardware-acceleration/fat9.md) · [스냅샷](research/gd13my-hardware-acceleration/binding9.md) · [CE](research/gd13my-hardware-acceleration/runtime9.md)

RC5 123개 일치, RBMedia만 연속인 대조군 첫 판독 가능 LCD 2.618초, 설치 원형 184.641초. 순정 복원 후 재설치 13단절로 불합격. RC6 금지. NEON 강제 사용 금지. 4프레임을 검증한 정수 연산 DLL은 실험 전용이다.

Workspace/accel9/{lcd9-run,rb-only-run,re-prepared,re-applied,bt14-worker} 보존. 뷰어는 기존 RC5 통합 홈이며 변경 DLL은 미반영. 중복 실행 금지. 다음 대조는 가상 매체 읽기 오류와 자동선국 도중 실제 LCD 번호, 순정 할당자 회전 조건의 독립 확인이다. 복구 선검사 이후 실기 재개방과 네이티브 디스플레이에서 설정 변경 경쟁을 검사한다. Terra 브랜치는 읽기 전용으로 사용했다. 실기·VendorCo 금지.

## 2026-12-14 · 7831397 / Astra 8 · 실기 HOLD

[요구별 현황](research/gd13my-hardware-acceleration/checklist.md) · [후방 P0](research/gd13my-hardware-acceleration/av8.md) · [ARM AA 통합](research/gd13my-hardware-acceleration/runtime8.md) · [복구](research/gd13my-hardware-acceleration/recovery8.md)

기준은 renew-28-rc5. RC6와 물리 매체 제작 보류. OEM 설치 사본에서 후진 큐→상태 13이 호스트 약 209초, 동일 123개 파일 배치 대조는 1.47–2.47초였다. 대조용 이미지는 설치 금지. 순정 응급 진입도 미확인. 다음 PC 후보는 OEM 검증에 --require-contiguous-av를 추가하고 가상 후진과 DMB 자동선국 전환을 별도 확인한다.

- 88a1a62 [BT](research/gd13my-hardware-acceleration/bt8.md), 905f0e5 [DSP](research/gd13my-hardware-acceleration/dsp8.md), ab61444/3476233 표시권, 5cab18f/f73d915 실험 PE, 677b2b6/e9ca084 대조와 배치 검사. Terra 768c230은 별도 브랜치다.
- Workspace/accel8/strict/decoder.bench는 격리 PE만 허용한다. 재현 명령과 이전 해시 구별은 runtime8.md에 있다. 기존 h264bsd 3.57 → I420 5.49 ACK fps는 호스트 시험이다. CE 로드·30fps·실제 DSP 출력은 미확인.
- Workspace/accel8의 stock-run, rc5-run, layout-run 관측 기록을 보존했다. detail-run에서 긴 읽기 10건 모두 객체 2의 512 B 요청이었다. [호출별 근거](research/gd13my-hardware-acceleration/av8-extents.json)에 FAT 전환 7개를 대조했다. 다음 검증 대상은 실제 OEM 설치가 만드는 불연속 배치의 재발 조건과 순정 DMB 자동선국 중 미디어 전환이다. 단편화가 없는 OEM 설치를 확인하지 않고 사후 재배치를 실기 해법으로 사용하지 않는다.
- 사용자 위임으로 로컬 사본 생성, 단일 뷰어 정상 종료·재시작, 격리 시험 및 검증 코드 푸시를 수행했다. 실제 기기·USB·인증 자료 반출 없음. 신규 OEM 설치나 장시간 실폰 시험을 이전 결과로 대체하지 않았다.

## 2026-12-14 · 168a8bf 이후 · 실기 HOLD

[원문 행별 진행표](research/gd13my-hardware-acceleration/checklist.md) · [ARM 디코더 비교](research/gd13my-hardware-acceleration/arm7.md) · [순정 미디어와 교착](research/gd13my-hardware-acceleration/dispatch7.md) · [DSP](research/gd13my-hardware-acceleration/dsp7.md) · [Bluetooth](research/gd13my-hardware-acceleration/bt7.md) · [독립 복구](research/gd13my-hardware-acceleration/recovery7.md)

7778286의 후방 표시권 재검사와 종료 리스너 대기, f16b14b의 순정 대조, 58f9120 이후 ARM 실험을 구분한다. FFmpeg 실험은 Cortex-A8 ELF와 UYVY 메모리까지 진행했다. RC5는 그대로 보존한다. 카메라와 독립 복구 P0가 열려 있으며 RC6 제작과 물리 설치는 보류한다.

[복구 마지막 재확인과 VID1 주소 겹침 시험](research/gd13my-hardware-acceleration/follow-up.md) · 2026-12-14 · 격리 시험, RC5 불변

## 2026-12-14 [가속 연구와 실폰 비교](research/gd13my-hardware-acceleration/README.md)

8150392 기반 가속 연구와 실폰 분리 시험을 보존했다. 삼성 기본 USB로 복귀했다. 다음 검증은 A2DP 실출력, AOA 동일 케이블 재시작, 카메라와 DMB 전환, 독립 복구다. RC5와 순정 원본 유지, 실기 HOLD.

2026-12-14 [RC5 PC 시험과 승인 기록](testing/GD13MY_RC5_GATE.md) · 실기 HOLD 52/100. RC4 대비 동일 입력 ACK 중앙값이 1257→1296 ms로 늘어 속도 개선은 미입증. Workspace/rc5의 oem-onoff 및 phone-closed 기록을 참조한다. renew-28-rc5-hold에는 개인 인증 자료가 없다. 기존 5회 일반 복원은 그대로 유지한다. VendorCo는 재검사 대상에서 제외한다.

2026-12-14 [RC4 종료 기록](testing/GD13MY_RC4_GATE.md) · [4세대 심층 대조](research/standard-gen4-gd/README.md) · [VID1 격리 시험](testing/GD13MY_RC4_DSP.md). 실기·USB HOLD 52/100. 가상 OEM 119→123→119, 가상폰 60분, 삼성폰 30분 및 분리 복귀 확인. RC4 설치 파일 불변.

다음 대조는 실폰의 마이크 요청 필드 존재 여부와 WaveIn 첫 완료를 분리 계수한다. 음성·키는 보존하지 않는다. 가상 전용 직접 요청 ARM 9건 통과와 기존 가상 WinCE 입력 0블록을 구별한다. 음악 지속과 동일 케이블 TLS는 미해결이다. DMB 전환·후진 P0 유지. X는 성공 응답과 이전 프레임을 구별하지 못한다. C:/Users/Admin/astra27/rc4의 종료 기록을 보존하고 기존 뷰어 실행 여부부터 확인한다.

2026-12-13 [RC4 검증과 4세대 비교](testing/GD13MY_RC4_GATE.md) · 실기·USB HOLD. RC3 실폰 30분 및 후방 전환 재검증. RC4 PC 시험 전용. 마이크 열기·음악 지속·동일 케이블 TLS와 독립 복구 미해결.


2026-12-14 [4세대 AA 명세](research/standard-gen4-gd/system-spec.md) · [ARM 선택 실험](research/standard-gen4-gd/implementation.md) Workspace/after5의 test-field-diagnostic-worker와 mix-field-diagnostic-exchange-worker-batch를 비교한다. 다음 검증은 포커스→START→PCM, 마이크 허용 단계, 실제 후방 표시와 재연결이다. RC6·실기 HOLD.
2026-12-13 18:42 [RC3 중간 정지 및 재개 순서](testing/GD13MY_RC3_GATE.md) · **실기·물리 USB HOLD**. RC3 가상 OEM 설치·일반 복원 및 60분 완료. 실폰 진단 파일 꼬리와 DiskA3 소유권부터 점검. WinCE 종료.

2026-12-13 [renew-28-rc2 검증](testing/GD13MY_RC28_GATE.md) · **실기·매체 기록 HOLD, 검증 52/100**. 순정 메뉴 설치 123개, 정상 복원 5회와 USB 없는 콜드 부팅 확인. 후방 전환 실패, 강제 재생성 축소, 독립 복구 미확보. 실폰 TLS 시험은 별도 사본이다. renew-27 보존.

2026-12-12 [역공학 재검증](testing/GD13MY_ASTRA_RECHECK.md) · **설치 HOLD**. 기존 FAT32 설치·복원 합격 취소. 별도 대조군에서 renew-27 적용·복원 후 USB 없는 메뉴 부팅 확인. 응급 복구 시 축소 지속. CE 57개 검사 통과, 독립 진입 미확인. VendorCo 읽기 불일치 재현. 진단본 배포 금지.

2026-12-12 [독립 감사](testing/GD13MY_ASTRA_AUDIT.md) · **실기·매체 기록 HOLD**. renew-27 보존. 기존 VendorCo 재독 불일치, 독립 진입 미확인, DiskA 축소 지속. CE 검사기와 AA 수정본은 시험 전용이다.

`renew-27`의 강제 복구 벤치는 `--recovery-preflight`로 고정된 구조의 USB 이미지를 검증할 수 있다. 사용 조건, 시험 기록, 미해결 실기 시작 경로는 [복구 사전 검사](testing/GD13MY_RENEW27_RECOVERY_PREFLIGHT.md)에 있다.

`renew-27` 유지. APP 부재 상태의 강제 복구 및 재시도 검증과 실기 진입 전 확인 사항은 [독립 복구 후속 기록](testing/GD13MY_RENEW27_RECOVERY_FOLLOWUP.md)에 있다.

`renew-27` 설치 중단 사본은 정상 UI에 진입하지 못했다. 같은 사본에서 가상 강제 복구로 공식 APP 119개를 복원하고 USB 없는 콜드 부팅을 확인했다. [시험 조건과 원시 기록 위치](testing/GD13MY_RENEW27_FAULT_RECHECK.md)

renew-27은 D:/GD13MY-Dev-Interim의 Workspace/work/renew-27-oem-preflight/USB에 있다. 설치·복원 저널, 실제 APP SHA-256과 세 매니페스트는 Reports/renew-27-*와 시험 폴더에 남겼다. 정확한 실폰 사본에는 APP 125개와 PC에서만 쓴 신뢰 자료 두 파일이 있다. [최신 인계](testing/GD13MY_RENEW27_BENCH.md)

보존한 renew-26 OEM 기준 설치본은 `Workspace/work/renew-26-oem-native/installed.img`다. 삼성폰 시험용 DiskA 사본의 파일 125개를 같은 APP에 대조했고, 로컬 상대폰 인증 자료 두 파일만 별도 적용했다. 시험 사본과 설치 매체는 각각의 해시를 유지한다. [실폰 시험 기록](testing/GD13MY_RENEW26_PHYSICAL_PHONE.md)

최신 D: 후보는 `renew-23`이다. 설치본은 `D:/GD13MY-Dev-Interim/Workspace/work/renew-23-oem-native/installed.img`다. `Ops/Start-Home-Trial.ps1 -Version 23 -OemInstalled`로 두 FAT의 APP를 대조하고 WinCE 한 개를 시작한다. [현재 인계](../AGENT_README.md) · [설치·복원 기록](testing/GD13MY_NATIVE_UI_RENEWAL.md#renew-23-oem-설치-일반-복원과-저장-공간)

홈 조작·미디어 개발 후보는 `build/native-home-controls-v3/app/GD13MY`다. 빌더는 `tools/build_gd13my_home_trial.py`를 사용한다. WinCE에서 전체 지도의 집 아이콘으로 홈을 연다. 실기 설치는 **HOLD**다. [후보와 검증](testing/GD13MY_HOME_CONTROLS.md)

통합 홈의 최신 PC 검증 후보는 `experiment/native-navy` 작업 트리의 `build/native-home-stable/app/GD13MY`다. 시험 FAT는 `D:/gd13my-h264-neon/build/gd13my-home-pc-trials/home-stable.img`에 둔다. 순정 화면을 띄운 뒤 현위치 지도 시계를 눌러 진입한다. 한 번에 게스트 하나, 순정 경고의 활성 확인, 실기 설치 HOLD를 적용한다. [APP 재현과 검증](testing/GD13MY_NATIVE_HOME_TRIAL.md)

정상 기준 PC 후보는 `experiment/native-navy` 작업 트리의 `build/native-faces-lcd/app/GD13MY`다. [기준 해시, 재생성 명령 및 WinCE 확인 범위](testing/GD13MY_NATIVE_FACES.md)

공통 버튼 디자인의 PC 후보는 `experiment/native-navy`의 `build/native-navy-consent-polished/app/GD13MY`에 있다. 기존 승인 후보는 별도로 보존한다. [공통 디자인과 검증](testing/GD13MY_NATIVE_NAVY_LAYOUT.md#동의-버튼-계열의-공통-디자인)

볼륨·DMB 후보는 `experiment/native-navy`의 `build/native-navy-details/app/GD13MY`에서 재개한다. 직전 CE UI 빌드와 기존 승인 후보는 별도 보관한다. [변경과 재현](testing/GD13MY_NATIVE_NAVY_LAYOUT.md#볼륨음소거-팝업과-dmb-검색)

음향·업데이트·Android Auto 네이비 후속 후보는 `experiment/native-navy`의 `build/native-navy-polish/app/GD13MY`에 있다. 이전 승인 후보와 복구 자료는 별도 보관한다. [변경과 재현](testing/GD13MY_NATIVE_NAVY_LAYOUT.md#음향업데이트android-auto-화면-후속)

확정 네이비 디자인은 `experiment/native-navy`의 `build/native-navy-approved-final/app/GD13MY`에서 재개한다. 기존 OEM 검증 후보와 자료는 별도로 보관한다. [새 후보 검증](testing/GD13MY_NATIVE_NAVY_LAYOUT.md#확정-디자인의-하위-화면-적용)

네이비 시각 자원 후보는 `experiment/native-navy`에서 재개한다. 기존 `797c6b0` APP과 작업 트리는 보존하고 별도 APP을 생성했다. [재현과 검사](testing/GD13MY_NATIVE_NAVY.md)

나머지 순정 UI 작업은 `experiment/native-ui-completion` 브랜치에서 재개한다. APP 아카이브는 `build/gd13my-ui-native-completion-hold-final/app/GD13MY`에 있다. 이 채팅의 `work/gd13my-ui-remainder/release-4/`에는 44개 OEM USB와 검증 결과를 보관한다. PC 실폰 시험 이미지는 배포 APP과 별도로 유지한다. [빌드와 근거](testing/GD13MY_REMAINING_UI.md)

읽기 전용 WinCE 사전 검사 EXE는 `build/gd13my-field-preflight-6aee-lcd/`에 있다. 영상 계측 전용 ARM 빌드는 `build/gd13my-6aee-final-field-diagnostic/`에 있으며 동결 배포본과 별도로 보관했다. 로컬 `work/gd13my-field-6aee/`에는 OEM 준비·적용의 FAT 최대 사용량과 폐기용 공간 부족·단편화 시험이 있다. [용량·TLS·실기 게이트](testing/GD13MY_FIELD_INSTALL_PREFLIGHT.md)

`build/gd13my-product-final-hold/`의 OEM USB와 `build/gd13my-launcher-assets/product-efa20d46/`의 런처 사본은 [매니페스트 해시](testing/GD13MY_PRODUCT_AND_LAUNCHER.md#최신-app의-가속과-12프레임-회귀)로 식별한다. Windows 바탕화면의 GD13MY WinCE 런처는 로컬 승인 프로필을 확인한다. 이 채팅의 `work/gd13my-product-3072108/`에 엄격 TLS 실폰 로그, 가상폰 PCM·LCD 기록과 신설 OEM 시험 저널이 있다. [차량 FMEA](safety/GD13MY_PRODUCT_FMEA.md)

AA 화면, ARM 빌드, 후보 APP과 WinCE 검증 기록은 이 채팅의 로컬 `work/gd13my-native-ui/`에 있다. 후보와 이전 125개 사이의 변경 범위, 해시와 복구 GPIO 근거는 [AA 화면과 복구 신호](testing/GD13MY_NATIVE_AA_POLISH.md)에 기록했다.

최신 후보의 새 준비·적용 기록, 설치 중단 상태의 섹터 저널, 프로세스 생성 후 대기 중인 로더의 복구 증거는 이 채팅 로컬 `work/gd13my-final-install-6424de7/`에 있다. [최종 설치 안전성](testing/GD13MY_FINAL_INSTALL_SAFETY.md)에 매체 해시와 실기 전제 조건을 기록했다.

`build/gd13my-deployment-hold-818d/`에 일반 OEM 설치 패키지와 ARM 검사 결과를 보관했다. 독립 TFAT16 USB의 로컬 위치, 파일별 읽기 검사, 실기 서비스 진입점과 VID1의 남은 검증은 [배포 후보와 독립 복구](testing/GD13MY_DEPLOYMENT_RECOVERY_AND_VID1.md)에서 재개한다.

두 번째 USB 세션의 오디오 회귀 재현과 WAV는 `build/gd13my-autonomous-stability/second-aa-session/`에 보관했다. 가상폰 시험기의 후방 타이밍, 포트별 큐 초기화, 효과음 경계는 [AA 재연결과 오디오 안정화](testing/GD13MY_SECOND_SESSION_AUDIO.md)에 기록했다.

MICOM 음소거와 AV 우선 진입 회귀는 `tools/gd13my_mmio.py`, `tools/gd13my_guest_audio.py`, `tools/view_gd13my.py`에서 재개한다. PC 전용 VID1 오버레이의 정리 경계와 실제 Windows 조작 기록도 함께 보관했다. [조작과 회귀 기록](testing/GD13MY_VIEWER_USABILITY_REGRESSION.md)

가상 WinCE VID1의 호스트 디코드, 순정 후방 CCDC·DISPC, COM4 기동 및 반복 TFAT16 감사 결과는 `build/gd13my-autonomous-stability/`와 C: 로컬 시험 폴더에서 재개한다. [구간별 검증](testing/GD13MY_AUTONOMOUS_STABILIZATION.md)

DirectDraw LCD 복구와 PC 전용 WGL·영상 디코드, I2C 시계, NMEA, PCM 시험의 인자와 근거를 기록했다. `build/gd13my-ddraw-key-provider/`에 별도 SDK 공급자를 보관한다. 실폰 APP과 설정 기준점 및 시험 캡처는 C:의 로컬 작업 폴더에 있다. [에뮬레이터 시험](testing/GD13MY_EMULATOR_HARDWARE_FIDELITY.md)

`build/gd13my-final-polish/`에 새 CE 빌드, APP·복원 검증, 가상폰 시험 및 장시간 시험용 상세 UART 비활성 빌드를 보관했다. [최종 안정성 점검](testing/GD13MY_FINAL_STABILITY.md)

`build/gd13my-native-observation/`에 30초 영상 검사, 가상 후진 타이밍, 순정 MICOM 입력 재생과 백엔드 ARM 시험을 보관했다. [계측 및 재현](testing/GD13MY_NATIVE_VIDEO_INPUT_OBSERVATION.md)

`build/gd13my-tfat16-followup/`에 WinCE 셸 경유 복구, 반복 복구의 길이 감소, 일반 APP 재적용, 메뉴 장애 격리 검증을 보관했다. 기존 `build/gd13my-final-recovery` 성공 저널을 유지한다. [후속 증거와 실행 절차](testing/GD13MY_TFAT16_SERVICE_FOLLOWUP.md)

`build/gd13my-final-recovery/`의 `fat16-stock-profile`과 `cold-stock-profile`에서 실제 WinCE 레지스트리 경로, 공식 119개 및 콜드 부팅을 재개할 수 있다. `app`은 직전 125개 후보에서 내비 EXE만 변경했다. 실제 설치는 HOLD다. [최신 증거](testing/GD13MY_TFAT16_RECOVERY.md)

`build/gd13my-recovery-qualification/`에 최신 후보의 OEM 검사·인계·적용·콜드 부팅, 여섯 파일을 삭제한 순정 복귀, .061 FAT 프로필과 고정 클러스터 선택 증거가 있다. [순정 포맷과 설치·복귀 결과](testing/GD13MY_OEM_RECOVERY_QUALIFICATION.md)

`build/gd13my-accel-recovery-focus/`에 최신 별도 APP, OEM USB 변경 블록, ARM 가속 시험, 64 MHz 가상 후방카메라 시험과 PC 설치·콜드 부팅 증거가 있다. `qualification-summary.json`에 일반 순정 APP 복귀와 잔존 파일 수를 포함했다. TFAT 조건은 `tfat-native-sweep.json`, FAT 판별 대조는 `tfat-detector-sweep.json`에서 재개한다. 실기 HOLD다. [검증 및 다음 조건](testing/GD13MY_ACCEL_RECOVERY_FOCUS.md)

순정 BT 호환과 런타임 가속은 `build/gd13my-bt-runtime/`에 있다. 이전 후보와 동일한 WinCE에서 선택별 검증을 재개할 수 있다. [설정 및 시험](testing/GD13MY_BT_COMPAT_RUNTIME_ACCEL.md)

가상 WinCE 오디오의 DMA 추적, 실폰 UART 및 Windows 출력 집계는 `build/gd13my-guest-audio/`에 있다. [오디오 경로와 시험](testing/GD13MY_GUEST_AUDIO.md)

`build/gd13my-recovery-writer-and-video/`에 USB DLL만 바뀐 별도 APP 125개, 순정 APP 검증, 64 MHz 헤드리스 시험과 DiskA 쓰기 추적을 보관한다. TFAT부터 다시 조사할 때는 `application-entry-audit.json`과 `allocator-boundaries.jsonl`을 연다. [재현 범위와 보류 근거](testing/GD13MY_RECOVERY_WRITER_AND_VIDEO.md)

`build/gd13my-autonomous-recovery-and-runtime/`에 새 APP, 선택형 DSP, 메모리 대조 및 64 MHz 헤드리스 결과가 있다. 전체 설치 USB는 이전 검증본을 보존한다. [이번 수정과 검증](testing/GD13MY_AUTONOMOUS_RECOVERY_RUNTIME.md)

비상 복구의 DiskA 등록 핸들과 순정 로더 조회 실패를 `build/gd13my-tfat-mount-triage/`에 저장했다. [재현과 판정](testing/GD13MY_TFAT_LOADER_PATH.md)

`build/independent-safety-oem/qualification-summary.json`에 매체, 직접 준비의 한도, 적용·콜드 부팅, 자원 및 여유 공간을 저장했다. [설치 증거와 경계](testing/GD13MY_INDEPENDENT_OEM_FOLLOWUP.md)

최신 기본 APP과 별도 DSP 빌드의 시험은 `build/independent-safety-review/`에 있다. 전체 설치 USB는 기존 검증본을 보존했다. [변경과 검증 범위](testing/GD13MY_INDEPENDENT_SAFETY.md)

최신 PC 후보 `build/gd13my-native-press-final/`에 순정 누름 화면과 입력 검증, APP 아카이브, OEM USB 이미지와 재고를 보관한다. 승인된 휴대폰 신뢰와 독립 순정 복구의 재개 지점은 [최신 시험 결과](testing/GD13MY_NATIVE_MENU_TLS_TFAT.md)에 있다.

일반 OEM 설치 체크포인트와 독립 복구 결과, USB 구성 및 실기 보류 사유는 [최신 설치·복구 판정](testing/GD13MY_OEM_RELEASE_CHECK.md)에 있다. 다음 실행은 `build/oem-neon-bt-qualification/advance-status.jsonl`과 단계별 감사 결과부터 확인한다.

`build/gd13my-neon-bt-integrated/`가 순정 BT와 선택형 가속의 통합 후보다. 매체 감사, 새 진단 필드 및 실기 HOLD 조건은 [최종 검증](testing/GD13MY_NEON_BT_FINAL.md)에 있다.

최신 통합 후보는 `build/gd13my-final-integrated/`다. 가상폰 결과, 진단 파일 경로, 매체 재고 및 실기 체크리스트는 [통합 시험](testing/GD13MY_INTEGRATION_QUALIFICATION.md)에 있다. 실기 설치 HOLD를 유지한다.

순정 블루투스 우선·AA USB 오디오 선택은 `build/stock-bt-audio-candidate/`의 별도 APP 후보에 있다. [설정·오디오 경로](testing/GD13MY_STOCK_BT_AUDIO.md)

순정 VID1 DSP·NEON UYVY 후보는 `build/stock-vid1-final-candidate/`다. 순정 UI·오디오를 포함한 가상 시험과 후보의 실기 한계는 [최신 인계](testing/GD13MY_VID1_EXPERIMENT.md)에 있다.

기존 GDI·NEON 후보를 보존했다. 순정 DSP 종료 근거와 TFAT 루트 섹터 누락은 [최신 시험](testing/GD13MY_DSP_OWNERSHIP_TFAT.md)에서 이어간다.

기존 GDI 후보와 USB는 `build/oem-first-gdi/`, 별도 NEON 125개 후보는 `build/accel-opt-candidate/`다. 순정 복구가 콜드 부팅을 통과하지 못해 실기 HOLD다. [최신 복구·가속 증거](testing/GD13MY_ACCEL_RECOVERY_RESUME.md)

첫 실기 후보 인계는 [GDI 후보, 동일 클록 비교, 설치·복구 게이트](testing/GD13MY_FIRST_UNIT_GATE.md)에서 재개한다.

[APP 전용 벤치 후보·오디오 선점·외부 복구 검증](testing/GD13MY_OEM_APP_AUDIO_BENCH.md)이 최신 인계다. 아래는 이전 단계의 근거다.

최신 결과는 [MUSB Mode 1 RX와 순정 OEM 설치기 로드](../AGENT_README.md#2026-12-06-musb-mode-1-rx와-순정-설치기-로드)에 있다. [스칼라 h264bsd 소프트웨어 후보](hardware/hardware-acceleration/CE_DDRAW_OUTPUT.md#dsp-없이-쓸-소프트웨어-후보)와 [OEM 안전 판정](OpenCode-search/installation-recovery/07_RISKS_UNKNOWNS_AND_NEXT.md#2026-12-06-재입수-원본과-app-후보-판정)을 확인한다.

순정 지도 리소스 및 영상 경로 조사는 [A 기준 계측과 후속 분석 위치](testing/AARE_STOCK_RESOURCE_BASELINE.md)부터 확인한다. 내장 DSP 이미지와 H.264 디블록 코드, 순정 응답 수집 절차는 [DSP 펌웨어 판별](hardware/hardware-acceleration/GD13MY_DSP_PAYLOAD.md)에 있다. UYVY 스테이징과 BGRA 폴백을 ARM에서 대조했다. 실제 오버레이 수명과 카메라 인계는 미검증이다. 기본 CE 바이너리는 기존 P0 복구 이미지와 동일해 물리 USB 대기 뷰어는 현재 이미지로 유지한다. AARE 1.6.0 APK는 2026-11-28에 실폰 설치 성공을 확인했다. 과거 성공 이미지의 인증서 세트는 로컬 `build/aare-tools/identity`와 파일 단위 SHA-256이 일치함을 확인했고 내용이나 개인키는 전송하지 않았다. [설치 기록](android-auto/aare/AARE_APK_INSTALL_ATTEMPT.md)

1. [PROJECT_STATUS](PROJECT_STATUS.md)와 [NEXT_TASKS](NEXT_TASKS.md)를 읽는다.
2. 현재 git status 및 최신 커밋을 확인한다. v8 실폰 시험은 `f004f6f` 소스와 기존 v8 이미지를 사용했다. [실폰 재연결 시험](testing/AARE_PHYSICAL_USB_RECOVERY.md)
3. P0 시험 이미지는 `build/p0-usb-repro/recovery-build/gd13my-aa-autostart-p0.img`다. 별도 DiskA 상태 파일을 사용한다. 2026-11-28 재실행 로그는 `build/p0-usb-repro/live-fresh-agent/gd13my-window-20261128-235207-387221.*`이며 AOA 2 후 첫 AAP 버전 요청이 USB I/O 오류로 실패했다. 폰에는 Google Android Auto의 `통신 오류 16`이 표시됐다. v2/OAP 후보도 같은 지점에서 실패했고, v2/OAP 세션의 앱 소유권은 `UNKNOWN`이다. 2026-11-29에는 과거 수동 성공 이미지도 현재 폰/호스트에서 같은 `[Errno 5]`로 실패했다. 설치 APK filter, Android resolve 이벤트, 저장 preference, CE→host 오류 경로와 과거 성공 이미지 인증 자료 진단을 정리했다. manufacturer 후보는 보류 중이다. OAP/manufacturer viewer는 종료했지만 03:07에 시작한 성공 이미지 viewer는 증거 수집 후에도 남겨 두었다. 사용자가 직접 닫은 창을 재실행하지 않고 재연결도 요청하지 않는다. 실패 후 ADB는 device를 보지 못해 새 로그 덤프는 없다. 구현 방향은 상위 판단을 기다린다. [진단 근거](android-auto/aare/USB_OWNERSHIP_DIAGNOSIS_20261129.md#8-과거-성공-이미지를-현재-폰호스트에서-재실행), [자동 연결 작업 상태](android-auto/aare/AARE_AUTO_CONNECT_STATUS.md), [실행 명령과 인증 절차](android-auto/aare/FINAL_HANDOFF.md), [최신 추적](testing/AARE_PHYSICAL_USB_RECOVERY.md#2026-11-29-과거-수동-성공-이미지-재실행)
4. 성능·DSP·GPU 작업: [가속 인계](hardware/hardware-acceleration/FINAL_HANDOFF.md).
5. 새 환경의 로컬 입력과 과거 재현 명령: [기존 세션 인계](archive/SESSION_HANDOFF.md). 상태 설명은 역사적 기록이다.

TLS 자격 증명 분리 Phase 1은 `experiment/tls-credential-separation`에서 완료했다. 기본 AARE 인증·USB·영상 경로는 그대로이고, 로컬 mTLS 프로필은 빌드 옵션과 헤더 계약만 분리했다. 자격 증명 생성과 시험 프로필 mTLS 연결은 하지 않았다. 코드 `5c21644`, 인계 기록 `f7fdfc6`. Phase 2 시작 전에 [TLS 리팩터 상태](testing/TLS_CREDENTIAL_REFACTOR_STATUS.md)를 먼저 읽는다.

6. 후속 기술 조사 및 시험 산출물 (2026-11-27):
   - 작업 A: [순정 DSP 인터페이스 증거](hardware/hardware-acceleration/DSP_INTERFACE_EVIDENCE.md)
   - 작업 B: [AARE 영상 처리 파이프라인 인벤토리](android-auto/aare/VIDEO_PIPELINE_INVENTORY.md)
   - 작업 C: [에뮬레이터 성능 반복 벤치마크](testing/EMULATOR_REPEATED_BENCHMARK.md)
   - 작업 D: [티맵 분할 화면 증거 자료](android-auto/aare/TMAP_DISPLAY_EVIDENCE.md)
   - 작업 E: [AARE 자동 실행 검증 보고서](testing/AARE_AUTOSTART_VALIDATION.md)
   - 작업 F: [AARE H.264 디코더 최적화 결과](android-auto/aare/H264_OPTIMIZATION_RESULTS.md): 내부 함수 프로파일, codegen 비교, opt-in fast-copy. 기본 배포 경로는 그대로 BGRA/ARMv4T이며 NEON과 Cortex-A8은 실험용이다.
7. 신규 조사·인계 (2026-11-28):
   - [AARE 자동 연결 및 USB 안정성](android-auto/aare/AARE_AUTO_CONNECT_STATUS.md): `feature/aare-auto-connect`의 증거·빌드 옵션·실폰 대기 작업. 기본 AOA 신원은 그대로이고 `2.0` version 후보는 opt-in.
   - [AARE 1.6.0 설치 기록](android-auto/aare/AARE_APK_INSTALL_ATTEMPT.md): 최초 `unauthorized`, 사용자 승인 후 `adb install -r` 성공, 패키지/버전/실행 액티비티 확인, ADB 점유 해제 완료.
   - [티맵 분할 화면 Upstream 재대조](android-auto/aare/TMAP_DISPLAY_UPSTREAM_CROSSCHECK.md): GD13MY는 margin/insets/ui_config 미전송, `0x8009`를 거부하고 세션 종료. 원인은 미검증. 6절에서 AARE 1.6.0의 `0x8009` HU→phone / `0x800A` phone→HU 방향과 GD13MY의 양방향 경로 부재, 회귀시험 결과(관련 39개·전체 98개 통과)를 확인했다. 에뮬레이터 미실행으로 라이브 캡처는 BLOCKED.
   - [UYVY DirectDraw 구현 명세](android-auto/aare/UYVY_DIRECTDRAW_IMPLEMENTATION_SPEC.md): CE6 API 계약, 호출 순서, 실패 처리, 활성화 전 검증 게이트. 기본 경로는 변경하지 않음.

원본 로그와 빌드 이미지는 로컬에 있을 수 있다. 원격에서 존재를 가정하지 않는다. 기존 실행 세션을 확인하고 필요한 경우에만 재부팅한다. 완료 후 최신 시험 이미지를 사용자에게 제공할 때 실폰 연결 가능한 상태와 실행 모드를 명시한다.

2026-11-29 11:38 실폰 복구 VERIFIED: 63 B AOA 구성의 AOA/ADB WinUSB interface가 libusb에서 모두 interface 0으로 매핑되던 문제를 `src/i30_receiver/usb_winusb.py`와 `usb_pc.py`의 Windows 한정 직접 AOA 핸들로 수정했다. `build/winusb-fix-20261129/live2/gd13my-window-20261129-113840-713932.*`에서 AAP Version Response, TLS 1.2 상호인증, `AUTH_COMPLETE`, 서비스 탐색, H.264 첫 프레임을 확인했다. state DB hash는 baseline과 동일하고 세션은 종료했다. 복구 커밋 `876f3c6`과 AARE 전용 소스 정리 커밋을 분리해 푸시했다. 정리 커밋은 기존 v8 DLL로 TLS 회귀를 통과했고 인증서·이미지·winusb-direct는 변경하지 않았다. [진단과 수정](testing/USB_WINUSB_INTERFACE_BINDING_FIX_20261129.md), [AARE 전용 정리](android-auto/aare/AARE_ONLY_RECEIVER_CLEANUP_20261129.md), [작업 카드](testing/AARE_REGRESSION_TASK.md).

2026-11-29 연결 안정화·티맵 작업 인계: 사용자 지시가 기존 로드맵보다 우선한다. 작업 카드는 [AARE_CONNECT_STABILITY_TASK](testing/AARE_CONNECT_STABILITY_TASK.md), 전체 결과는 [검증 기록](testing/AARE_CONNECT_STABILITY_VERIFICATION_20261129.md)이다. 기준 성공 이미지 `build/aare-only-v8-rebuild/gd13my-aare-only.img`(`4c79b496…`)와 인증서·AOA 식별자·winusb-direct는 그대로다. 별도 이미지는 `build/connect-stability-20261129/`(`52fe4ab1…`)와 `build/uiconfig-experiment-20261129/`(`fc09556b…`)에 있다. 호스트는 비정상 투사 해제 시 세션당 최대 3회 재연결, 게스트는 남은 드라이버 등록 키를 재사용한다. UiConfig는 옵티인이며 인셋 0이라 티맵 증상 해결은 미검증이다. 단위 114개·ARM/API·가상폰 재연결(재인증+ACK) 통과. 실폰 재연결·시동·터치·후방카메라는 사용자 승인 대기이며, 승인 전 요청하거나 사용자가 닫은 창을 다시 열지 않는다.

2026-11-29 AARE 전용 재빌드 인계: 신규 바이너리와 이미지는 `build/aare-only-v8-rebuild/`, 해시·명령·결과는 [빌드·검증 기록](testing/AARE_ONLY_FIRMWARE_BUILD_VERIFICATION_20261129.md)에 있다. 신규 바이너리 ARM/API 8/8, 단위 36/36 통과. 실폰 뷰어는 새 이미지와 별도 상태 DB `live-aare-only-final.sqlite3`로 1800초 실행 후 정상 종료했고 `gd13my-window-20261129-135100-529015.*`에서 `transport=winusb-direct`, AAP Version Response, TLS 1.2 상호인증, `AUTH_COMPLETE`, 서비스 탐색, H.264 첫 프레임까지 확인했다. 사용자가 화면에서 확인한 Google AA `통신 오류 16`은 `표시되지 않음`이다(도구 관측 아님, 의미 UNKNOWN). 사용자가 요청 범위를 `연결/영상만`으로 제한해 터치·분리·재연결·시동 재시작·후방카메라는 미확인이다. 하네스 수정(`tools/emulate_ce_usb.py`, `tools/verify_gd13my_virtual_phone.py`)만 로컬에 남아 있고 제품 코드·인증서·AOA 식별자는 변경하지 않았다. 가상폰 자동 재연결은 PASS, 스트리밍/카메라는 제품 로그만 관측하고 자동 판정은 하네스·셸 오류로 미확정이다. 문서 확정 후 커밋·푸시한다. 사용자가 닫은 창은 재실행하지 않는다.

### 2026-12-14 후속 인계

- b6ccda2에서 ARM FFmpeg 시험 및 반복 시험기 수정. fc13ee7 뒤 AV 수신 순서 대조 추가. 115307의 RC5 통합 홈 뷰어는 실험 관찰기를 포함한다. 다른 인스턴스를 동시에 열지 않는다.
- 다음 대조는 튜너 부팅 연결, 내비 동의 후 최초 DMB, 이후 수도권 응답 0 → MEDIA → 가상 후진이다. 수신 창과 게스트 스레드 대기를 추가로 분리해야 한다. 검증된 정상 세션을 다시 돌리는 것만으로는 원인을 분리할 수 없다.
- 사용자 자율 진행 허용 범위에서 공개 자료 조회, 로컬 격리 빌드, 시험용 뷰어 정상 종료·재시작 및 순정 동의 화면 조작, 가상 튜너와 카메라, 저장소 푸시를 수행했다. Gemini 탭 제어는 초기화 실패로 전송이 없었다. 실기·VendorCo·보호 영역에는 쓰지 않았다.
