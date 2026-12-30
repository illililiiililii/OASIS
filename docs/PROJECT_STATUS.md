# 현재 프로젝트 상태

- 167 · ARM 모형에서 반환 오류 3종 차단. 기존 148 결과 전체 일치, 물리 장치 검증 및 제출 없음.

- 165 · 기본형 162와 동일, 개선형 DLL +512바이트. 상태 게시·회수 112조합 및 설정 회귀 30건 통과. 실제 출력과 구분.

- 164 · 모의 포커스 재요청 뒤 새로운 표본 확인. 거절 99회 고부하 35/36, 실폰 검증 별도.

- 05:36 KST · 최종 0/6, PC 보관물 2/6. 이번 제품용 변경은 임시 SW 빌드, 실제 설치·실폰·물리 DSP와 구분.

- 163 · 고부하 35/36 유지. 시간 한도 연장 없이 두 번째 거절 때 포커스·출력 반환을 검사했다. PC READY 보류.

- 162 · 후방 선점과 일반 장치 오류가 같은 값을 반환해도 실제 창 검사로 구분한다. 제품 옵션 크기 233,984B 유지.

- 161 · 제품 USB 안내 옵션의 로컬 취소와 전송 실패 분리. 제품 옵션 i30usb.dll +512B. 실폰 자동 재생과 35/36 압력 조건 별도.

- 160 · 첫 선점 프레임 BGRA 요청 1,536,000→0B. 정상 프레임 바이트 동일. OS와 실차 시간은 미측정.

- 159 · 다음 연결 USB 변경 중 현재 BT 음악·USB 안내 구분 유지. 모의 34블록 정상, 3·12번 부분 9/35.

- 157 · 통과한 세 실행의 변환 PCM 해시는 동일, 중간 무음 0. 영상 최대 간격은 279.724~310.211ms로 늘었다. 3/12 실폰 검증 대기.

- 158 · 새 제품용 음향 백엔드에 종료 소유권 검사와 실패한 메모리 해제 재시도 반영. 비교용 USB 26조건 동일. 실폰·실기 결과와 구별.

- 154·156 · 잔량 8건의 표시 중첩 2→0, 제출부터 ACK 호출 최대 74.524→1.984ms. 단일 모의 결과이며 고부하 35/36과 실폰은 미해결. PC READY 보류.

- 155 · 16,384B 설정과 268,800B 드라이버 기준 추가 사본 허용량 검산. 드라이버 추가 1개는 300클러스터 부족. 원본·USB 무변경.

- 151·152 · ARM 고부하 동일 35/36. 한 패킷 대기 조건은 영상 30장 동일, 152의 최장 내부 무음 52.125/58.562ms. 실제 출력 통과 아님.

- 153 · 사용자가 변경하지 않은 파일을 다시 쓰지 않고, 외부 데이터와 저장 중 충돌을 거부한다. 12번 실출력과 3번 실세션은 미완료다.

- 수정 후 ARM 16/16 수락 뒤 ACK. 원본 Burst·Last 가상 CE는 680ms 중 무음 52.812·49.583ms로 실패.

- 149 최대 ACK 190.277ms, 최대 영상 간격 287.567ms. 제품 채택 보류.

- 149 ARM 3건과 별도 빌드 통과, 가상 CE 판정 대기. 148 DSP 긴급 변환 95사례 통과. PC READY 보류.

- 148은 프레임당 검사 구간 240→1,200. 실제 DSP 성능·후방 표시 실측 없음.

- 147 ARM 재사용 성공·거부·열기 초기화 통과. 144와 147 모두 기본 채택 보류.

- 145 최대 안내 ACK 155.396ms, 영상 ACK 324.280ms. 3·12번 부분. 실폰 자동 재개 미확인.

- 설치·복원 적용 순간 드라이버 추가 한 벌을 가정하면 기존 안전 한도 초과. 실물 승인 없음.

- 가상 .061 각 30장 일치, 144의 영상 간격 악화로 기본 채택 보류. 실폰 복귀 미확인.

- 142 · PC63 장치 1의 240ms 모의 안내 내부 무음 0. 141의 끊김과 실폰 검증은 별도다. 9/35 유지.

- 141 미디어 위치 전부 유지, 30장과 ACK 12건 확인. 짧은 안내 연속성 실패로 기본값 보류.

- 141 · 제품 기본값 보존, 3번 DMB 모서리와 실폰 12번 대기. READY.md의 6개 필수 범위 및 예상 24~48시간 유지.

- 139 두 차례 동일 입력 영상 30장, 안내 ACK 12건, DMA 내부 무음 0. 실폰 BT 재개 미확인.

- 140 · 48ms 지연에서 실제 거절 5회 후 미완주. 별도 유한 거절은 새 안내 38 및 영상 응답 확인.

- 137 · 홈 FM 터치→홈 AA 터치 12.901초, 영상 42장, ACK 121건. 3번·12번 부분 구현 유지.

- 139 · 9칸 기준 최대 영상 간격 299.683→287.079ms, 최대 안내 ACK 175.812→184.418ms. 단일 모의 시험, 기본값 유지.

- 138 · 2,400바이트 소스와 3,200바이트 출력 대조. TI 성능 미판정. 137의 DMB 본문 불일치 분리 중.

- 136 · 30장과 12개 ACK 대조 완료. 회귀 판단 및 실기 성능은 별도. 137 RF 없는 DMB 시험 진행.

- 135 · 9칸 ARM 4,608 조합 및 CE 30장·12건 확인. 8칸 대비 영상 지연, 실폰 음향은 미해결.

- 134 · 10칸 두 번째 독립 시험 종료. AUDIO.md에서 영상 간격과 포커스 순서 별도 판정. PC READY 보류.

- 134 · AA 영상과 안내 순서 동시 검증 대기, 최종 기준 0/6, PC 보관 2/6, 편의 9/35.

- 132 · 대조군 8칸의 8.917ms 무음 재현. 10칸은 12회 제출·30장 일치, 영상 314.148ms와 복귀 경합 후보. 고부하 35/36 및 PC READY 보류 유지.

- 133 · PC 보관 2/6. 11건 통과. 01·02·03·06 최종본 미생성, USB 미변경.

- 129 · 모의 대역 전환 4회와 동일 AA 세션 복귀 확인. 3번 부분, 9/35 유지.

- 128 첫 녹음 135832바이트 접두부 일치, 나머지 9056바이트 무음. 12제출, 실제 녹음 내부 무음 8.917ms 유지.

- AV101 독립 병합 ARM 명령 가중 합계 41081639→28542530, 읽기·쓰기 각 10030212바이트 절감. 646개 완전 일치.

- 127 계측군 30장 일치, 12블록 제출, 최장 무음 26.375ms. 계측 차이를 제품 개선으로 집계하지 않는다.

- Prime125 8·9·10번째 WaveOut 쓰기는 각 0.366ms. 9번째 IN 대기 64.423ms, 8·10번째는 영상 ACK 동반. 새 실폰 시험 없음.

- 125 · ACK 최대 108.215→96.741ms, 최장 무음 28.917ms 유지, 영상 최대 간격 236.389→274.078ms. 35/36 유지. 제품 승격 보류.

- DSP 변환 참조 시험 128조합 중 6개 읽기 요청 600→500, 나머지 동일. 출력 경계·선점 23건 일치.

- 가상 CE 제출 성공 후 ACK. 비영 프레임 9706→10594. 무음 8.917→28.917ms, 30장 일치, 잔여 0건. 고부하 35/36 유지.

- 가상 FM1 조회 2회 응답, 실제 CE 선택 요청 3→2와 94.5→101.1→94.5 화면 일치, 42장·ACK 121건. 시험 주파수 한정, 완료 9/35 유지.

- 8헤더 최대 무음 8.917ms, 영상 간격 296.875ms. 음성 11/12로 불합격. 설치 적용 제외.

- PC63 가상 FM 카드→선국 501.801ms. 원래 4헤더 재충전과 별도 8헤더 장치 1 비교 중.

- 최대 무음 36.042ms 잔존. 재충전 단독 채택 보류. 실제 장치 및 앱 업데이트 없음.

- 가상 장치 1 단일 20ms 안내 재충전 후보. ARM 정상·거절·선점 등 6건 통과. 사용 창과 실폰, E 및 실기 변경 없음. PC READY HOLD.

- FM 3섹터 가상 확장과 121 ACK 확인. 홈 카드→FM 661.499ms는 비교군 게스트 한정. MEDIA.md 참조.

- 패킹 후보 화면 일치, 안내 최대 무음 59.250ms 동일, 영상 지연 악화. 채택 보류.

- 이미지 대조로 첫 미디어 카드가 빈 상태임을 확인. 최초 FM 진입은 실패, 완료 집계 유지. 가상 튜너·홈 수신 구분 추가.

- 장치 1 전환으로 AA 모의 안내의 미디어 DMA 0, 안내 133120바이트 확인. 최대 내부 무음 36.042ms 잔존, 30장 일치. PC READY HOLD.

- PC 가상 최종 안내 무음 320.250→59.250ms, 영상 간격 195.801→311.340ms로 악화. 사용자 기본값 유지.

- 지도 버튼 복귀 양쪽 모의 경로 확인. 안내 최대 내부 무음 320.250ms 유지. 9/35.

- 지도 홈 복귀 PC63 USB 모의 통과. 28번 GNSS 유효성 판정 ARM 1건 통과. 실차·실폰 출력과 UI 연계 미확인. 9/35 유지.

- PC63 가상 CE USB 모의 23단계, 지도 홈 차이 4,104→0픽셀, 같은 세션 42장·안내 12·121 ACK와 종료 확인. 52개 시험 통과. 기본형과 실기 불변.

- 개선형 전용 설정 버튼과 토글 구현. 4개 탭 및 미디어 페이지를 실제 가상 CE에서 관찰. 소리 선호와 실제 출력은 구분.

- PC56 가상 CE 원본 GOODBYE 후 61.15초까지 미종료, 표시 후보 51.666ms에 종료. 똑같은 30장과 안내 12개. 실제 스피커·무음·재연결 별도.

- PC58 설정 20회, 영상 42장·안내 12개와 수동 복귀·종료 검산. 현재 BT 음악/USB 안내와 다음 연결 USB 표시, 원복 확인. 지도 O108 16/16이나 이전 지도 창 불일치와 버튼 누락은 유지. 실제 음향 검증 대기, 9/35.

- ARM 수동 AA 첫 DirectDraw 표시와 연결 종료 사이 경합 재현. 후보 회귀 12건 통과. 가상 CE 종료 실패와 인과관계 미확인. PC READY HOLD.

- 안내 첫 읽기 최대 185.791→4.913ms, 최종 무음 320.250→152.146ms. 영상 소요는 3.688→7.248초로 악화되어 채택 보류. guide105-worker.json, guide106-fail.json 참조.

- 모의 안내 전송 중 영상 부하 대조 완료. 첫 읽기 대기 최댓값 185.791→8.27ms. 대조군의 영상 보류는 해결책에서 제외.

- PC56 외부 음악 모드 모의 AA에서 영상 30/30·안내 12/12·재요청 응답·정상 종료 확인. 음향 연속성 실패. 실폰 및 자동 재개 미검증. oasis91/guide104-active.json 참조.

- 개선형 PC57 단일 합성 가상 CE 한 쌍에서 첫 부분 표시 해소. 버튼 노출 지연과 완성 시점 구분. 9/35 유지.

- 개선형 순정 복원 1→2차 전경 20.650→3.217초, 검정 DMA 187→12, 첫 8쌍 양쪽 실패. 순정 기능 및 실기 성능으로 확대하지 않음.

- ARM 26건 통과. 홈 배경 45,056픽셀 일치, PC57 실행 파일 6,201,856바이트. 아직 제품 채택 전.

- PC56 모의 영상 42 ACK 42, AAC 66개 전송·안내 ACK 12개, 수동 복귀와 종료 확인. 자동 지도 복귀 미통과.

- AA 버튼이 처음 보인 뒤 19,400틱 후 미디어 안내 및 하단 세 버튼까지 확인. 차이 29,671픽셀. 12번 부분 구현, 9/35 유지.

- 첫 정상 복원 참조와 2회차를 구분하는 검산 추가. 13개 저널과 순정 119개, 미디어 8구간. 첫 8쌍 판정 유지.

- 연속 ARM 빌드 시 API 중복 수정. 안내 실패 격리와 BT 선택 통합 후보 266,240바이트, 기존 미디어 체인 유지. 실제 출력과 안내 완주는 별도.

- 개선형 두 번째 정상 복원 후 RBMedia 27→8구간, 전체 파일 148→154구간. 표식 뒤 19회 쓰기의 소유권, 양쪽 FAT 반환 및 변조 거부 확인. 후방 지연은 미측정.

- 동일 시험폰 1-2 일반 모드 읽기 확인, 포트·소유권 등 PC 회귀 54건 통과. 실폰 음향 성공은 미판정.

- check101_release first에서 앱 6개 5,687클러스터 반환과 완료 표식 뒤 21건 및 119개 파일 일치. 기본형과 개선형 과거 검사 결과 각각 동일. 두 번째 복원은 미판정.

- 순정과 기본형 정상 복원만 119개 일치 및 미디어 주소 152,767개 일치. 개선형 전체 복원 1회는 119개 일치, 같은 위치 0개. 다음 설치에 이전 배치 효과를 이월하지 않는다.

- DSP 생산자 128조합 중 14개 두 행 요청 600→400, 나머지 동일. 선점 및 기존 4종 통과. PC 참조 모형.

- 개선형 직접형 2,048,739바이트. ARM 646개 일치, 동의 전 72개 복호 293→264, 연산량 지표 139,584,686→132,571,047. 선별 구성 조건부 잔여 246클러스터.

- 안내 5회 거절 전후 영상 세션 71에 4건 ACK. 디코더 모형으로 한정. 지속 거절 99회 조건 포함 35/36 유지.

- 순정 RBMedia 등 108개 보존 모델에서 17개 설치·11개 복원 후 119개 해시 일치. 여섯 앱 반환 전 복원 예산 1,411클러스터 초과. 새 구성은 미승인.

- PC ARM 안내음 36조건 35개 완주, 점유 헤더 제출 0. 별도 5회 거절 뒤 새 포커스·세션 38에서 첫 PCM 20ms와 ACK 1 확인. 99회 주입과 실제 AA·BT 재개 미해결.

- PC56 가상 CE 첫 홈과 마지막 렌더 비교. 이전 기준의 544픽셀 누락, 완성 화면은 독립 OASIS 89 우측 168,000픽셀과 일치. 지도 버튼 누락은 미해결. 9/35 유지.

- 안내음 대기열 소진 뒤 정상 포커스 상실 통지와 해제에 한해 다른 채널 수신을 계속할 후보를 확인했다. 99회 주입 실패는 13·5·17로 유지. 35/36, PC READY HOLD.

- 기존 30분 예약 저장 지시문 재조회 일치. 최신 개선형 미달 시 기본형 대체 금지. Gate 0 원본 키트 3개와 SW·AAC 7개 파일을 독립 PC 폴더에서 원본 대조. 테스트 8건 통과. PC READY HOLD.

- 정렬된 I420 두 행의 읽기 요청 600→300회, 비정렬 15조합과 기존 4종 및 선점 23건 대조. GNU ARM 참조 모델이며 TI 명령량·속도는 미측정.

- 2회차 개선형 APP 125개·설정 18개 재검산, 콜드부팅 APP 쓰기 0. 설치 적용 후 총 파일 구간 146→156, RBMedia 17→13. 표식 삭제 뒤 21건 소유 확인. 후방 P0 및 PC READY HOLD.

- PC READY HOLD. 실제 하드웨어 전용 조건과 PC 검증 분리. 기존 35개 분류 전수 집계, 9개 지정 범위 완료. 업데이트 USB는 PC READY와 기존 승인 장치 식별 모두 충족 후에만 제작.

- 순정 LibSound 격리 ARM에서 EQ·페이더·밸런스 단일 변경 50건과 위치 보고 8건 통과. 차량 전송 없음, 실물 스피커 방향·통화·경고 적용 미확인.

- PC55 설정 값과 이번 연결 문구·원복을 실제 CE에서 확인했다. 첫 홈 미완성과 지도 버튼 결손은 유지. PC READY HOLD, 9/35 유지.

- 최초와 2회차 설치 준비 사이 RBMedia 1→27구간, /Application 1→2클러스터. 준비 파일 44개·앱 119개·설정 18개 확인. AV99 순서 후보는 최초 72개 요청의 논리 섹터 315→289. 실기 속도·안전 판정 보류.

- 12번 경로가 다를 때만 다음 연결 설정 표시. 별도 PC55 실행 이미지가 기존 PC54와 같은 6,209,536바이트. 화면·실출력 검증 전 부분 구현.

- AV99 순정 미디어 보존 모형 4,976→4,245클러스터. ARM 시험 코드 합산 여유 11개로 CE 설치 가능 판정 보류. 복호 420회 증가. 9/35.

- 영상 생산자 선점 후보에서 첫 쓰기 직후 취소 시 25,600→3,200바이트. 기존 4종 회귀 대조 일치. ARM 참조 시험이며 실제 후방 지연 개선 판정 보류.

- 야간 모드 송신 실패 수정 후 ARM 전체 회귀 93/93. 순정 미디어 원래 위치 보존 후보는 설치 용량 미충족. 9/35 유지.

- 원본 보존 그림 ARM 검산 완료. 기존 묶음을 모든 단계에 추가 시 개선형 최대 허용량보다 716클러스터 초과. 9클러스터 절감 예측 방식은 채택 보류.

- 3번의 PC49 FM·AA 비교 기준 재확인. 12번 PC54 설정과 현재 경로 구분은 관찰, 초기 홈 비교는 실패 유지. 9/35.

- AA 야간 전송 거절 시 잘못 확정하던 상태 수정. ARM 시계 및 조명 빌드와 LibSystem 합성 관측 8개 확인. 차량·실폰 검증은 미실시.

- 초기 72개 같은 그림의 누적 로더 4,542,220→284,880틱. FM 전반의 단축 미확인, DMB 첫 화면 48픽셀 차이 유지.

- 12번 모의 USB 연결에서 Bluetooth 설정 선택과 원복 확인. 동일 세션 20화면, 영상·ACK 42개, 실기 검증 대기. 9/35 유지.

- 순정 gFile 및 zlib ARM 코드를 거쳐 그림 646개 일치, 보호 177·178·674 변경 거부. 실기 적용 보류.

- 원본 GCF 보존형 AV89 그림 646개와 고장 44건 검산. 순정 gFile·zlib 연동과 화면별 효과, 설치·복원 반복은 별도.

- 복원본 RAM 대조 20.649963→2.520447초, FAT 1171→0, 검정 187→7. 첫 8쌍 실패 유지. 화면 5장 일치.

- 가상 개선형 설치 후 빈 공간 합계 191,067, 최장 118,786클러스터. 복원용 단일 파일 152,767클러스터 부족. 원래 범위 중 69,803개는 다른 점유.

- WaveOut ARM 회귀 93/93. PC54 설정 전환은 검색 전 시각 검증 실패. 14개 방문의 종전 결과만 유효. 9/35 유지.

- 개선형 복원본 단일 배치 대조 후보는 RAM 27→1구간, 119개·설정 불변, 잘못된 대조 6개 거부. 실물 쓰기 없음.

- 순정과 개선형 복원본의 동의·지도·복귀 화면이 일치했다. 188번째 부분 합성은 단색 구간 313개 위치 중 한 곳만 전체 화면 해시가 일치했다. 기존 첫 8쌍 실패 유지.

- CE 3·4슬롯 중간 반환 상태 거절 및 선점 3건 통과. 실폰 및 실물 음향은 미검증. 기존 사용자 창은 유지한다.

- C64x+ 입력 후보는 표시 위치 5개에서 3,840,000바이트 일치, 부적합 입력 및 겹침 35건 거부. GNU ARM 참조 시험만 수행했다.

- 기본형 복원 119개 파일과 설정 해시 일치, 첫 8쌍 통과. 순정과 지도 시계 영역 403픽셀 차이. 개선형 우선 배치는 2.304291초이나 4번째 부분 합성으로 실패 유지.

- 12번 경로와 설정 불일치 확인용 조작 절차를 추가했다. 실제 변경 화면 판정 대기, 완료 9/35.

- PC 분리 후보 OASIS_BOTH97은 4회 출력 거절에서 13/5/17→40/40/128, 사용 중 헤더 제출 0. 실폰은 미검증이다.

- 개선형 검정 DMA 119→3. 4번째 가이드 74픽셀 부족, 5번째 전경 23,223픽셀 완성. 첫 8쌍 FAIL과 P0 유지. 원본 설치·복원에는 미반영.

- ARM 모의 환경에서 오류 승인 두 건 재현 후 2,048개 반환 조합과 표시 권한 회귀 통과. 물리 DSP 미제출.

- MICOM ACC·조명 수신, 지도 자동 주야간 처리 문구를 확인했다. 좌우 및 비상 점멸, 조향각, 실제 거리·전압은 수신 미확인.

- 개선형 674번 오프셋을 94,470바이트로 앞당긴 86개 우선 배치 후보를 구현했다. 원본 675개 레코드가 보존됐다. 실기 미적용.

- 12번 개선형 홈의 세션·설정·장치 구분을 800×480에서 확인했다. 수동 키만 복귀했고 지도 버튼 4,104픽셀 누락은 남았다. 지정 완료 9/35.

- PC54 가상 AA 시험이 별도 실행 중이다. A010 미디어 대조군의 내부 자원 한 파일만 변경되고 124개 파일은 일치했다. 최종 후방 성능 미검증.

- A010 개선형 120번째 DMA에 13.945282 가상초로 전경 완성, 674번 첫 요청이 순정보다 12.521088 가상초 늦다. P0 유지.

- 권한 미확인·거절·DirectDraw 처리 중 권한 소실 시 GDI 호출 0회. 실제 실기 화면 선점과 별도 검증이다.

- 7번째 DMA에서 179행과 192픽셀, 응답 시 180행만 복사. 순정·기본형 모두 첫 DMA부터 전체 합성까지 23,074틱이다.

- 홈 PC54는 PC53과 동일 크기, ARM 설정 시험 22건 및 별도 음향 회귀 93건 통과. 아직 PC54 화면과 실폰 출력은 미확인이다. 9/35 유지.

- 순정과 기본형의 RBMedia 배치 및 674번 내용 일치. 기본형 7번째 부분 합성에서 가이드 0, 8번째 2.640472초에 전경 완성. P0 유지.

- DSP 독립 모의시험에서 변환 10곳·캐시 3곳 선점 시 모두 표시 거부. 기존 11장 8,448,000바이트와 일치. 실기 미제출.

- 순정 .061 첫 7프레임 검정, 8번째 2.480408 가상초에 전경 23,223픽셀과 영상 확인. 첫 8쌍 서로 다른 번호 1개로 기준 미달.

- 완전한 단독 안내 20ms 블록 준비의 ARM 명령 슬롯 78,778→59. 전체 재생 시간은 미측정. 압력 36건 중 34건 완주, 실패 2건 유지.

- 차속 연동 음향 조회와 주행 정보 함수가 존재한다. 방향지시등의 실제 수신 및 앰프의 좌우 출력은 미확인이다.

- 대기 상태 15개 방문 화면과 각 터치 이벤트 일치. 12번 실폰 출력은 미확인, 완료 9/35 유지.

- 가상 GDI에서 32비트 유지, 표시 취소 및 메모리 반환 통과. 실기 출력은 미확인.

- 91 · 제품 6인자 ARM 변환 기준 13,447,214→10,470,505 명령 슬롯. 14장 전체 출력·경계와 16,777,216개 색상 대조 통과. 독립 .text 260바이트 증가.

- 91 · 12번은 대기와 모의 USB 세션 설정·장치 점유 구분을 실제 CE 화면에서 확인했다. 수동 키로 42 영상 ACK 및 종료 인사까지 진행했다. 자동 복귀 실패와 실폰 검증은 남았다.

- 91 · ARM 가짜 장치에서 입력 오류 9종과 좌우 각각 960개 스테레오 프레임을 검산했다. 실제 음향·방향지시등 수신을 의미하지 않는다.

- 91 · 차량 상태 읽기 전용 검산에서 399개 인덱스와 문자열 941,310건, 원본 앱 파일 119개를 확인했다. 미등·후진·공조·속도와 CAN 버전 참조를 구분했다. 송신 없음.

- 91 · WaveOut busy 보관에 직접 한 블록 20,224→3,840바이트, 두 블록 7,680바이트, 이미 조립된 마지막 블록 추가 할당 없음. ARM 모의 결과로 구분했다.

- 91 · 분리된 복호 결과 4장 3,072,000바이트 일치, 부적합 입력 39건 거부. 실제 TI 처리 속도는 미측정.

- 91 · 공통 WaveOut 변경 후 ARM 음향 93건 통과. 세션 경로 이벤트와 종료 시 회수, 상태 갱신을 포함한 별도 설정 회귀 21건 통과. 설치 이미지와 사용자 환경은 보존했다.

- 91 · 가상 ARM에서 사용 중 헤더 제출 시도 23→0. 48ms 및 연속 거절 4·99회 두 사례 미해결. 물리 출력·실폰 연결은 별도.

- 91 · I420→UYVY 7장과 5,376,000바이트 대조, 시작 거절 23건, 캐시 처리 오류 9건 재사용 차단. TI 대상 컴파일 미확인.

- 91 · PCM 복사 전 및 순정 표시권 확인 뒤에 헤더와 저장소를 확인한다. 제품 소스 단계. 실차 출력 검증과 설치 보류.

- 91 · 제품 ARM·C64x+ 35%, 안정성 30%, 편의·UI 30%, 시험 신뢰성 유지보수 5%. 제품 검증용 가상 CE 시간은 해당 분야로 계산. PC 전용 수치는 실기 성능에서 제외. 신규 UI는 개선형에만 적용한다.

- 91 · 후진 중 첫 영상과 전경 완성 14.025330→2.272247초(가상 CE). 카메라 입력 정상, 검정 120→3프레임. 경고문과 가이드선 23,223픽셀 보존. P0 유지.

- 91 · 26M 미디어 배치 5장 모두 이전과 일치. 20M 및 초기 검정 P0 유지.

- 91 · 이전 가상 시험 로그·합성 입력 파일 580개를 NTFS로 압축했다. 총 172,793,856바이트 여유 증가, 모든 파일 해시 일치. 하드링크와 재분석 지점 제외.

- 91 · PC 뷰어 접근자를 적용한 독립 ARM 세션에서 검증 포함 중앙값 2.642→2.370초. 실제 USB·차량은 제외했다.

- 91 · PC52 returned96과 미디어 RAM 배치를 별도 선택 옵션으로 통합했다. 실제 CE 24장 원본 평면과 PC 합성 일치. 3번 부분 유지.

- 91 · PC 전용 I420·UYVY 576장과 양끝 보호 영역 일치. 레지스터 변경 감지 보완. 실제 AA 속도와 분리한다.

- 91 · 페이지 후보 전체 실행 평균 322.923→324.966초. 두 번째 직접 비교 7장 일치, 고정 기준 대조 실패 유지.

- 91 · 12번 Windows 기본 출력 또는 오디오 서비스가 세션 열거 중 바뀌는 경우 이전 측정 폐기. 세션 상태별 안내 9가지와 기존 음량 안내 9가지 모의 확인.

- 91 · Media20 전경 복사 자체는 137틱 짧아졌으나 첫 DMA 이후 창 변경 통지까지 2,237틱 늘었다. 최초 검정 및 부분 합성 P0 유지.

- 91 · Windows 음소거·음량 0·잘못된 값 분리. 선택한 호스트 회귀 462건 통과. 완료 수는 9/35 유지.

- 91 · bt-returned96 전용 실행 추가. 10개 거절 조건 6→8건, 지연 30건 동일, 관련 20건 통과. 네 번 연속 거절과 실폰 확인 미해결.

- 91 · panel28 관찰 모드 결과 기록. 새 경로는 독립 단일 ARM 시험 전용이다.

- 91 · PC52 후방 첫 8회 실패 사유를 원 판정으로 다시 확인했다. 기존 배치는 전경 누락, Media20은 4번째 부분 합성이다. 최초 검정은 독립 과제다.

- 91 · 선택형 MF 평면 복사와 기존 UYVY 조합의 ARM·런처 관련 32건 통과. 기존 기본 선택 유지.

- 91 · 기존 배치 첫 영상은 후진 해제 80.017ms 뒤였다. 674번 최초 요청까지의 구간이 전체 첫 영상 차이의 98.25%를 차지했다.

- 91 · 후방 P0 유지. 2.240295초 최초 일부 영상, 2.336304초 전경 23,223픽셀. 첫 8회 실패.

- 91 · panel26 CPU 364.641초, 경과 387.996초, 관측 중 Python 47.31%, Unicorn DLL 31.284%, 앞선 실폰 관측과 분리.

- 91 · 12번 Windows 패널의 전환 안내 누락 경계 2종 수정. 20종 및 기존 시험 21개 통과. 35개 중 지정 범위 완료 9개 유지.

- 91 · 실폰 BT·TMAP 안내 중 AA 유지. Windows 출력 공백 및 자동 재개 미해결. 후속 ahead96 가상 디스크 검증 통과.

- 91 · PC 단일 스레드 420장 복호·포장 573.894→307.651ms. 가상 ARM 오류 주입 및 재시작 통과. 물리 DSP 보류.

- 91 · bt-ahead96 PC 전용 빌드와 드라이버 해시 대조 및 조작 환경 시험 15개 통과. 실폰 미검증.

- 91 · 독립 ARM 4회 중앙값으로 같은 주소 3,355만 회 읽기·쓰기 4,024.932→202.910ms. 전체 CE 배속으로 환산하지 않는다.

- 91 · PC50 RAM 쓰기 감시에서 빈 페이지의 자료구조 준비를 줄였다. 한 쌍의 관찰로 속도 개선을 확정하지 않는다.

- OASIS 91 · USB 안내음 직렬 출력 지연 26/30 → 30/30. 쓰기 거절 2회 회복, 3회 중단. ARM 모의시험이며 실폰과 구분한다.

- 12월 30일 09시 55분 KST · 사용자 요청으로 일시 중지. 호스트 446건, 앞선 ARM 91건 통과. bt-ring95 실폰 검증 대기. 활성 창은 bt-navi95다.

- 주소 변환과 영역 조회를 분리했다. PC50 쓰기 처리 함수 7.13억 회. 최근 RAM 영역 재사용의 합성 100만 회 쓰기 중앙값 123.596→102.185ms. 실폰·제품 개선 수치 아님.

- 최근 실측 397구간 중 21구간에 재생 확인 안내, 별도 BT 단독 237구간은 0건. 새 연결 종료 표시의 실제 실폰 확인 전까지 12번은 부분 구현으로 유지.

- USB 안내 직렬 완료 지연 30쌍에서 전량 처리 24→26건, 이미 점유된 버퍼에 쓰기 97→18회. 140ms 지연 4조건 실패. 새 PC52 가상 디스크, 호스트 437건, 숨긴 UI 23경로와 ARM 집중시험 통과.

- PC 회귀 436개, 숨긴 조작 22경로, 별도 pythonw 3가지 연결 만료, 09시 계기 397구간 통과. PC 전용 안내 조합 ARM 90건 통과. 실폰 포커스 자동 복귀 미확인.

- 정시 내비 요청과 안내 전용 허용을 확인했다. 45.157초간 자동 복귀가 없었고 10ms 계기에서 CE와 기본 출력 동시 신호 106/319. PC 후보 회귀 436건과 창 22경로 통과.

- PCM 출력 장치가 먼저 거절한 경우 48·64ms 재개에서 2회까지 통과, 3회부터 실패. prime95로 개선되지 않은 조건을 구분했다.

- 실폰 수동 재개 때 6.354~7.386초 후 첫 Windows 출력 구간, BT 1,700개 중 동시 1,693개. 영상과 LCD 85.40초에 312회씩 증가, 0.32152배속. 12번 자료 갱신, 전체 완료 수는 유지.

- PC50의 부팅과 7개 화면 계측을 분리했다. 전체 화면 6개 일치, 첫 FM의 시계 두 픽셀 차이. 연결된 live17 대기 중 동시 부팅 0.32410배, 종료 후 0.47058배. 사용자용 속도 달성 판정은 보류한다.

- PC52 병렬 장치 조회 전용 자원 수명 분리. 일반 모드 및 기존 병렬 시험판은 변경하지 않았다. 가상 재연결 5주기·회귀 435건·숨긴 창 21경로 통과.

- 12번 피크 순서와 출력 누락을 함께 표시한다. 합성 320개와 실폰 기록 657구간 대조, 회귀 431개·Tk 창 20개 통과. SINK92.md 참조.

- PC52 20M 후진 비교에서 첫 영상 30.594→2.360초, 완성 31.299→2.360초. 가상 시간이며 기존 배치는 두 경우 모두 해제 뒤였다. 26M과 다른 조건이다.

- PC52 안내 후보에서 출력 거절 2회와 재개 48·64ms 조건 수신 12/40→40/40. 거절 3회 이상 실패와 무거절 64ms에서 최대 128ms 대기 유지. 기존 사용자 창은 유지 중이다.

- 08시 안내 실패 직전 BT 음악 구간에서 0.27831배속, LCD 461회/100.30초. 안내 DMA 158,080바이트 뒤 AA 종료. 새 창 attach부터 첫 프레임 10.047초. 회귀 427개와 조작 패널 19경로 통과. 층별 대조 av95h 12개 본문 일치. 이전 DMB 48픽셀 불일치는 미해결.

- 가상 CE ARM run_window 371.230초 중 새 코드 번역 3.235초, 준비 후 86.365초 중 0.181초. 관련 회귀 19개 통과. 7장 중 FM 두 장 각각 두 픽셀 차이로 전체 화면 일치 실패. PC 조작판 후방 입력 보호 회귀 421개, 버튼 18개 통과.

- Desktop95Media26에서는 첫 DMA 후 9962틱 뒤 완전한 영상, 그 사이 카드 요청 0회. 창 전환 3775틱과 기본 평면 복사 1886틱. 후방 세 배치의 같은 순정 호출·소유자·표시를 대조했다.

- 동일 AA 세션의 수동 BT 재연결 뒤 자동 무음 복구 1회. 재생 490/493, 재개 3204/3209 신호 동시. 조회 중앙값 383.390 → 11.101ms. 첫 출력 지연 7.564~8.604초는 변경 전이다.

- PC52 가상 후방 후보에서 경고 8005, 가이드 15218, 키 360777픽셀과 지도 복귀 확인. 창 18경로와 호스트 회귀 418개 통과.

- AM에서 DMB·지도·DMB·FM1까지 카드 요청 3501 → 121회, FAT 3443 → 0섹터. 기대 본문 6/12 → 12/12, 무신호 DMB 완성 8.393초. 3번은 부분 구현.

- 안내 요청 분류와 제한된 응답을 PC 전용으로 추가했다. 호스트 417건과 창 동작 17건, 별도 드라이버·설정 대조 통과. 실폰 안내 후 자동 재생은 미확인.

- 07시 실폰 안내 DMA 216320바이트, 해제 0회. 음악 100.28초에 복호·LCD 각 398장. 기본 출력과 동시 신호 BT 9719/9729, 안내 95/242. 자동 재생 실패.

- 장치 열거의 완료·대기 진입·폐기·실패를 첫 완료, 매 120회와 종료 때 기록한다. 관련 123개 통과.

- DMB 첫 67초 무변화. 9초 조건에서 전환 네 단계 중 FAT 읽기 3443섹터. 가상 리소스 675개 보존 배치 검산.

- 실폰 AA 연결 중 가상 CPU 스레드 유효 표본의 9.415%가 USB 열거였다. 모의 링크·실제 목록 교차 시험에서 초당 ARM 연산 묶음 213.842→256.282. 414개 관련 회귀 통과.

- PC52 가상 튜너의 연결과 RF 수신을 분리해 비교했다. 두 조건 모두 12단계 중 5단계 표시 불일치, 3번은 부분 구현 유지.

- 06시 33분 KST · [PC 영상 중단과 재개방](research/gd13my-hardware-acceleration/oasis90/lifetime95.json) 5184장 대조, 96 정상·48 거절·48 중단. 관련 단위 검사 343개 통과.

- 06시 22분 KST · [재생과 창](research/gd13my-hardware-acceleration/oasis90/ui95.json) 재생 60.21초 0.45914배속, BT와 Windows 1202/1206. 가상 대기 시험 1351~1361→120~121ms, 실제 창 정체 해결 여부 미확인.

- 06시 17분 KST · [ready95 합성 ARM](research/gd13my-hardware-acceleration/oasis90/ready95.json) 직전 출력 거절 1회 때 12→40개 수신, 99회는 12개에서 중단. COW 및 105개 검사 통과.

- 06시 KST · pressure94에서 음악 → Android 안내 → guide-6, 포커스 이후 5.033초에 실패. [신호 측정](research/gd13my-hardware-acceleration/oasis90/hour94.json) BT 동시 3421/3429, CE 81/197. 실기 HOLD.

- 원본 7·8회차 준비 330.183/306.963초, 초기 IRQ 후보 269.881초. 새 빌드 IRQ 불발생 예상 2400630회 상태 일치, 첫 FM 상단 2픽셀 차이. 제품 적용 보류.

- 재생과 TMAP 드래그 중 BT 1826회, Windows 동시 1825회. 95.4초 CE 0.28458배속. 26.2초간 LCD 변화 109회, 처리 24장으로 정체 재현. 12번은 부분 구현 유지.

- 안내 큐 포화 후 WaveOut 1회 거절을 독립 ARM에서 재현해 12/40→40/40, 128블록, 표본 오류 0. 무한 거절 시 중단. 실폰 원인·영상 정체와 분리한다.

- 숨긴 창의 전달 지연 20.148→9.931ms(4Hz 중앙값). 2,592장 일치. 실폰의 60초 표시 정체는 별도 확인 필요.

- 35개 중 9개 지정 범위 확인(CE·가상 파일시스템 8, PC 수동 복구 1). USB 안내 재발 및 사용자 창 정체는 미해결. 60.5초간 LCD 변화 220회에 표시 3장.

- bt-rear의 20장 모두 동일. bt-flow는 실험용 과부하 처리. 112개 단위·14개 독립 UI 시험. 시간 표시 폭 수정은 다음 실행부터.

- PC52 실폰 연결 유지. 분리된 후방 시험 전후 주 스레드 약 96%, 작업 집합 889~891MiB.

- 분리 PC52 가상 후방 13.98526→2.37631초. 23223픽셀 및 복귀 지도 일치. 실기 및 사용자 창은 미적용.

- 30번 재시도에 대기 창 USB 복구 추가. 명시 요청 1회와 통화·재생·점유 거부 유지. 실폰 전 과정 미검증.

- 12번 PC 경로 20표본 동시 표시. 재생·직접 정지 검산 완료, 수신만 1회 및 안내·앰프 미확인으로 부분 유지.

- 04:33 KST · 기존 PC52 carry93 유지. pressure94는 대기 시 영상 수신을 늦출 수 있어 시험 한정. live14 실폰 연결 및 E 드라이브 보존.

- 04:31 KST · IRQ 재사용 2700754/3202156, 원본 대조 panel11과 분리. 현위치·메뉴 등 6개 전환 합 33.977초. 첫 FM은 3.812초로 악화.

- 04:19 KST · 수신기와 Windows 기본 출력 3740/3746 동시 신호, 엄격한 검사 1구간 실패. AA 직접 일시정지와 재개 성공, 안내음 실폰 기회 대기. 44개 선별 회귀 통과.

- 04:16 KST · [35개 표](research/gd13my-hardware-acceleration/oasis90/FEATURES.md) 지정 PC 범위 8개 완료, 부분 12개. PC52에 한해 내비 버튼이 필요시 AA 복귀(F2)로 바뀐다. 기존 지도 홈 버튼 소실은 남음.

- 04:09 KST · USB 모드가 표준 오류로 오는 실폰 확인. 소프트웨어 재연결 및 PC52 BT 수신기 시작 결함 수정. 10+28개 검사와 실폰 복귀 확인. 새 안내음 출력 판정 대기.

- 03:50 KST · PC52 정보 조회 및 순정 기타 복귀 확인. 지도 홈 버튼 영역 4104픽셀 불일치로 AA 재개 실패. 편의 기능 완료 7개 유지.

- 03:40 KST · PC52 시스템 상태 가용 RAM, 서비스, 영상·음향 점유와 진입 시 실행 점검. 기본형과 기존 PC50 해시 유지.

- 03:38 KST · carry93의 외부 음악 경로에서 USB 안내음 8종, 총 320개 확인 응답. 실폰 동시 안내 재현은 별도.

- 03:28 KST · 분리 CE split1에서 FM 94.5·101.1 터치·패널 전환 및 전체 지도와 홈 복귀 확인. 25번 주행 시 동시 변화는 별도.

- 03:17 KST · panel9의 주 스레드 유효 표본 27304개에서 엔진 42.09%, IRQ 16.70%, ARM 예외 14.14%. 병렬 PC 복호 10080장 비교 일치. 종료 후 관측 24회 모두 4스레드·192핸들. 미분류 표본과 메모리 증가 기록.

- 03:04 KST · 실폰 AA 영상과 BT 음악 215.84초간 0.31405배, LCD 444장. 3732/3739 BT·기본 출력 동시 신호. 재생 요청 후 6~7초까지 무음 관찰. 실폰 안내음 미발생. 관련 66개 검사 통과.

- 12월 30일 02:48 KST · 네이티브 IRQ 대조에서 영상 구간 27.082→24.175초, 전체 308.244→351.386초로 배포 보류. 42장 일치. 새 실폰 창에서 케이블 유지 재접속 1회 확인.

- 02:23 KST · PC 안내음 32ms 간격 대조에서 128블록 일치. ARM·호스트 53개와 숨긴 Tk 11개 통과. live10 실폰 종료 원인은 안내 채널 내 세부 사유 미확인. 7/35 유지.

- 02:15 KST · 별도 PC50 panel6에서 주파수·복귀 전체 RGB 유지, 다른 첫 FM의 시계 2픽셀 차이. #3 부분 유지. USB 무응답 표시도 분리.

- 02:07 KST · ARM C 확장 20만 회 850.65→270.38ms, PC50 첫 메뉴 10.28→11.11초. 기본 실행은 유지. 실폰 30874장 뒤 end-D, 인증 거절 0.

- 01:51 KST · 독립 32개씩 통과, 새 블록 실행 중앙 548→480ms, PC50 첫 메뉴 10.28→10.83초로 악화. 7장 중 첫 FM 시계 2픽셀 차이. 기본값 미채택.

- 01:46 KST · 두 번의 Closed와 같은 시각에 휴대폰 Classic Bluetooth 시간 초과 0x08 관측. 가려진 주소 끝부분만 일치. 재연결 시 새로 열린 수신기를 유지하는 PC 수정. PS 36·Python 40·Tk 7개 통과.

- 01:42 KST · 가상 CE 마지막 DMA 도달 177/177, 정상 원격 종료만 추가 대기하는 후보. 가상폰 42/66/12와 화면 검사 통과. 이전 미출력 사례와 선호 코어 2·3개 차이 있음. 실기 미반영.

- 12/30 01:23 KST · 독립 ARM 44개 검사 통과. 가상폰 시간 거부 3건을 보존했다. Fast1 영상 42장 동일, 회차별 음악 및 안내 중첩 확인. 마지막 유음 6.531ms 미확인으로 출력 검사 실패.

- 01:10 KST · BT 수신 단절 시 과거 성공 문구가 남던 오류 수정. 실폰 음악 재개 후 2413/2420 동시 신호. 초기 13초 미계측, 끝 2회 불일치로 정밀 검사 실패.

- 01:01 KST · 53개 GLES 등록을 한 구간으로 묶은 별도 시험. 첫 번역 112.296→89.468ms, 첫 내비 메뉴 10.281→13.060초. 7장 중 시계 2픽셀만 다르다.

- 00:47 KST · 가상 장치 전체 IRQ 검사 CPU 중앙 13.113→5.484μs. 50개 시험 통과. 실폰 live10, 사용자 대기 live11 그대로다.

- 00:36 KST · Windows 수신·기본 출력 동시 양성 재생 2916/2960, 직접 일시정지 0/240. 재개 CE 0.3388배속, 영상 378장. 안내 발생 없음.

- 00:26 KST · PC50 bt-rows의 800×480 홈이 별도 panel2와 384000픽셀 일치. FM에서 내비 메뉴 10.281·8.053초 걸림.

- 00:19 KST · 창 순차 종료 중 Tk 오류 재현 뒤 숨긴 창 6개 종료 확인. 실폰 창과 분리.

- 00:14 KST · DrainPairRows1 5개 검산 통과. 무음 1184프레임 미전달, 버스 204/210 유지. AAC 0.1437배속. 전체 개선 판정 보류.

- 00:08 KST · PC50 패널 4.754~9.052ms에 버튼 대기열 소비. 내비 메뉴 두 번째 7987.408ms, 첫 번째 FM 잔류.

- 23:58 KST · 영상 주소 조회 회귀 포함 52건 통과. DrainPairPage1 버스 204/210, 39번 감쇠 재현.

- 23:53 KST · 종료 대기 없는 재합류 대조군의 호출별 검증 실패 보존. 비교 후보는 192건 일치. 39번 감쇠는 공통.

- 23:49 KST · 실폰 동시 재생 양측 출력 123/123, 정지 0/15. 0.3638배, 초당 표시 5.093장, 표본 간격 6초 1회 실패. 실기 및 E 보류.

- 23:34 KST · 사용자용 별도 PC 동기 UYVY 모드와 시작 문제 수정. 회귀 67개, 42장 전체, 독립 COW 원본·설정 검사 통과. 실폰 연결은 기존 live8 유지.

- 23:33 KST · 드라이버와 가상 출력 사이 192개 호출 일치, 42장 화면·음악 66개·안내 12개 판정 통과. AAC 0.162배, 버스 표식 204/210.

- 23:24 KST · 가상폰 종료 시 유음 포함 호출 누락 55.147·7.982ms와 별개로 Drain2 원장 동시성 실패 기록. 실폰 BT 경로는 그대로다.

- 23:19 KST · BT 수신기 무선·출력 계측 병행 후보, 42+22 오프라인 조건 통과. 실제 단축량 미확인.

- 23:11 KST · live8 0.4847배, 176.04초 633장, LCD 595회, 장치·수신기 동시 출력. 시작 시 Windows 무음과 자동 복구 1회. 실차와 E 보류.

- 표시권 구간별 CE 그림 수락과 LCD 간격 관측, 단위 48개 통과. 이전 실폰은 해제 직전 USB DMA 149760바이트. 원인 미확정.

- 가상 CE UYVY 42장 전부 적용. 비디오 ACK 중앙 555.445→453.103ms, 최장 1347.850→1197.264ms. AAC는 0.1967→0.1884배. 이 수치는 실폰 측정과 구분한다.

- PC UYVY 42장 독립 바이트 대조 일치. BGRA 16,777,216조합과 단위 26개 통과. CE 최종 표시와 가속 적용은 별도 판정한다.

- live7 반복 BT 음악에서 187.04초간 711장, 0.4542배. 계측 주기 1회 실패. 추가 무음 복구 0회. 실차·DSP·설치 매체 HOLD.

- PC50 Entry921 내비 249.435초, CPU 265.875초. 기존 16초 기준 실패를 보존했다. 복사 호출 960→3회만으로는 화면 성능을 개선하지 못했다.

- 22:18 KST · 예외 진입 한 건 18.767→5.317µs. 가상 CE 전체 CPU 261.844→254.828초이나 조건 차이와 최대 ACK 악화가 있다. PC 시험 전용이다.

- 22:14 KST · PC 전용 종료 상태를 기존 CE 사유 코드와 연결했다. 관련 시험 40개 통과. 이전 장시간 해제는 여전히 원인 미확인.

- 22:10 KST · 실폰 TMAP 4회 직접 이동과 A2DP·Windows 출력 동시 신호 126/126, 143.316초. CE 0.5027배속, PC 396장, 고유 LCD 변화 370회. 자동 복구 및 수동 일시정지·재생 확인. 이전 창에서 두 차례 장시간 투사 해제 원인 미확인.

- 21:56 KST · 기존 코드도 AAC 0.1967배속, 큐 소진 2회, 추가 감쇠 0회. 초기 표식 미검출 0·35 유지. 입력 42/42 및 버스까지 5개 검산 통과.

- 21:54 KST · Windows 출력 세션이 바뀌면 이전 신호를 현재 결과로 표시하지 않는다. [진행표](research/gd13my-hardware-acceleration/oasis90/FEATURES.md) 12번은 부분 구현, 완료 집계 7/35 유지.

- 21:48 KST · 합성 USB AA 영상 42장과 AAC 66개·안내 12개, 재시작·종료 대조. Gap2 큐 소진 3→2회, AAC 0.1866배속. 단일 표본이다. 4·8·12 논리 CPU에서 합성 입력 일치. 사용자용 및 실기 빌드 변경 없음.

- 두 번씩 교차 측정. bt-ready의 보조 창 CPU 배정과 복귀를 구현했다. 실시간 목표와 음악 재생 동시 성능은 별도 확인한다.

- 독립 준비 창에서 동의·지도·홈과 중복 연결 거절 확인. 새 창의 실폰 연결은 미검증이다.

- 예외 진입 읽기 전용 Win64 후보를 독립 검증했다. 성능 변화와 초기 표시·FM 대조 실패를 분리 기록했다.

- PC H.264 가상 시험 92video1의 ACK 중앙값 576.4ms. 실폰 새 창·실기 미검증. 기존 기본 실행과 안전 정책 유지.

- Windows A2DP 단일 세션 자동 복구를 별도 관측기로 확인했다. 감지부터 신호까지 6.746초. USB AAC·음성 안내와 실차는 별도.

- 2026-12-29 20:32 KST · [가상 ARM](research/gd13my-hardware-acceleration/oasis90/FAULT92.md). 메뉴 내비 준비 291.897 → 264.678초. 가상 AA 42개 입력·표면 동일, 총 334.559 → 292.459초, 응답 최대 2.49 → 2.77초. 일반 창 반영 보류.

- 2026-12-29 20시 · [PC50 실폰 BT 무음](research/gd13my-hardware-acceleration/oasis90/SINK92.md). Windows 세션 복구 전후 출력 확인. TMAP 동시 재생 136.257초, 0.4052배속과 LCD 초당 1.69회. 초기 재생 중단·정체 재발·실제 안내음·스피커 가청은 미확정. 91건 선별 회귀 통과.

- 2026-12-29 16시 · [AA 재생 시 자동 멈춤 수정](research/gd13my-hardware-acceleration/oasis90/BT91.md). 삼성폰과 Windows A2DP, AA 지도 제어와 수동 음악 재개 139.663초 확인. 후속 두 창은 재생 중 PC 출력 신호 0. 17시 02분 창에서 AA 연결을 유지한 채 BT 재연결 확인. 0.314배, 초기 홈과 후방 실패, USB 음악과 실기 적용 대기.

- 2026-12-29 15:54 KST · [OASIS 90 집계](research/gd13my-hardware-acceleration/oasis90/REPORT.md). PC50 BT 실폰 창 유지. CE 진행률 약 0.53~0.55배. [복원 후 후방](research/gd13my-hardware-acceleration/oasis90/CAMERA.md)은 RAM 배치 변경으로 19 → 8번째에 완성, 안전 판정 실패. 선별 시험 283건 통과, 35개 기능 중 지정 PC 완료 7개. 차량·물리 DSP 보류.

- 2026-12-29 · [OASIS 90 실폰 및 직접 조작](research/gd13my-hardware-acceleration/oasis90/README.md). 등록된 PC용 듀얼 음향 경로에서 순정 BT 선택 시 서비스 탐색 중단을 수정했다. 삼성 USB로 BT 설정에서 첫 영상 3회 확인. 이후 수신 끊김과 음악 가청은 별도 검증이 필요하다.

- 2026-12-29 07:57 KST · [OASIS 89 종합 결과](research/gd13my-hardware-acceleration/oasis89/REPORT.md). 35개 중 지정 PC 범위 완료 7개. 가상 CE의 동일 경로에서 전체 최적화 조합은 CPU 24.02%, 경과 23.28% 감소. 가상 후방 시간은 동일하다. 정상 복원 두 건은 R 이후 완성 3.785·3.833초로 첫 8쌍 실패. 실제 음악과 BT·USB 동시 사용은 미검증이다. 단위·회귀 221건 통과. 차량 및 실물 매체 HOLD.

- 2026-12-29 06:33 KST · [35개 진행표](research/gd13my-hardware-acceleration/oasis89/FEATURES.md) 지정 PC 범위 7개. 지도→AA 두 경로와 홈→순정 마이 메뉴→안내 중지·재개를 구분해 검증했다. [AAC 기상](research/gd13my-hardware-acceleration/oasis89/STREAM.md)은 입력에 따라 재합류가 느려져 기본 적용을 보류했다. [후방](research/gd13my-hardware-acceleration/oasis89/CAMERA.md) 우선 배치 #4는 비교군 #5보다 72.0ms 늦다. 첫 검정과 실기 HOLD 유지.

- 2026-12-29 05:27 KST · [PC48 지도와 AA 전환](research/gd13my-hardware-acceleration/oasis89/FEATURES.md) 기본 USB의 동일 가상 세션에서 NAVI와 홈 터치 각각 42장 및 종료 확인. 보류 입력은 첫 표식 실패. 35개 중 지정한 PC 범위 6개. [고정 입력 후방 대조](research/gd13my-hardware-acceleration/oasis89/CAMERA.md) CPU 24.76% 감소, 초기 검정 유지. 실기 HOLD.

89 재개 · [first89와 정상 복원](research/gd13my-hardware-acceleration/oasis89/TAIL.md) 119개 확인. #3642 중단 후 같은 화면과 119개가 보여도 두 FAT는 불일치한다. 실물 작업 HOLD.

89 · [실제 순정 메뉴 연속 복원](research/gd13my-hardware-acceleration/oasis89/README.md)으로 기본형·개선형과 별도 rear89까지 순정 119개를 확인했다. [후방](research/gd13my-hardware-acceleration/oasis89/CAMERA.md)에서 개선형 설치판의 리소스 위치 수정은 효과가 있었지만 완전 복원 후 지연과 조기 R 때의 IRQ 공백은 남아 있다. 실차·실물 I/R·물리 DSP는 보류한다.

88 · [A010 기본형·개선형 가상 설치](research/gd13my-hardware-acceleration/oasis88/README.md) · 두 구성의 순정 119개 복원은 별도 준비 상태 모의 분기에서 확인했다. [후방 P0](research/gd13my-hardware-acceleration/oasis88/CAMERA.md)와 셸 복귀·독립 복구가 미해결이다. PC 후보 제작만 허용, 실물 I·R과 차량 작업 보류. 아래는 이전 회차 기록이다.

[OASIS 87](research/gd13my-hardware-acceleration/oasis87/README.md) · 순정 Type 2 → A009 → 118 가상 복원과 PC44 지도 홈 아이콘 검증. Explorer 종료 후 무복귀, 관리자 동시 장애의 독립 복구 미확인, 첫 검정 P0로 탈거와 차량 작업 보류. 아래 회차별 기록은 당시 기준이다.

[OASIS 86](research/gd13my-hardware-acceleration/oasis86/README.md) · 순정 .061 가상 전면 키 → Explorer → Gate 0·SW·AAC 실행 경로 확인. 가상 Gate 0 자동 판정은 시간·표시 조건으로 중단. 실물 진단 USB 1개 보존. [단일 장착 계획](research/gd13my-hardware-acceleration/oasis86/FIELD.md)의 정상 복귀·독립 복구 조건 확인 전 올인원 탈거 보류 권고. 후방 P0 미해결. A010 동결, 차량 설치·물리 DSP·원격 실행 HOLD.

[OASIS 85](research/gd13my-hardware-acceleration/oasis85/README.md) · 대상 USB에 Gate 0 진단만 준비했다. [현장 순서](research/gd13my-hardware-acceleration/oasis85/FIELD.md). 후방 첫 검정·부분 표시 P0 미해결. PC38을 실차에 적용하지 않는다.

[OASIS 84](research/gd13my-hardware-acceleration/oasis84/README.md) · PC DSP 리셋·반환, 정수 AAC 및 AV 분리 경합 개선. 선별 242건 통과. 후방 최초 검정 P0와 순정 안내 입력 누락은 열려 있다. 새 USB는 비파괴 판독만 통과. 차량 사용 HOLD.

[OASIS 83](research/gd13my-hardware-acceleration/oasis83/README.md) · DSP 종료 중 소유권 및 홈 조작 경합 수정. 회귀 211건 통과. 최초 후방 검정 및 실폰 음악 재합류 미해결. 실기 HOLD.

[OASIS 82](research/gd13my-hardware-acceleration/oasis82/README.md) · 후방 창 배치 2624틱, 최초 검정 잔존. 정수 AAC 두 후보 PCM 일치, 개선형 29 가상 CE 11장 통과. 실기 HOLD.

[OASIS 81](research/gd13my-hardware-acceleration/oasis81/README.md) · 가상 27 순정 전경 일치 및 첫 8쌍 통과, 첫 4회 검정 P0 잔존. 실폰 기본형 음악 미수신, FM 미확인 1. 개선형 상태 표시·복원 CE 및 창 보호 ARM. 현장 HOLD 유지.

[OASIS 80](research/gd13my-hardware-acceleration/oasis80/README.md) · 삼성폰과 가상 CE 기본형에서 인증·DSP 영상·후방 복귀·종료 확인. 음악 미수신. 11개 기록의 공백 분리와 ARM AAC 대조. 개선형 23의 장치 상태 표시와 USB·BT 설정 복원 검증. 순정 전경 합성의 TransparentImage 지연 확인, 첫 8쌍 P0 실패. 77 키트 유지, 실기 설치·물리 DSP·차량 원격 실행 보류.

79 · [개발 결과](research/gd13my-hardware-acceleration/oasis79/README.md). PC DSP 큐·세대·재개방·읽기 후 IRQ 경합 수정. ARM 메일박스 26/26, 반환 14/14, 통합 160건 통과. 가상 CE 20번에서 순정 AV 674번과 화면 관리자 호출·최초 키 복사·부분 합성 확인. media79b는 10번째에 첫 정상 번호가 보여 8쌍 기준 실패. 최초 검정 P0 미해결. clip79와 map65=19·20은 별도 PC 후보. 현장용 파일은 기존 77만 유지한다.

78 · [현장 인계와 개발 결과](research/gd13my-hardware-acceleration/oasis78/README.md). PC DSP 완료 거부 뒤 격리, WaveOut 점유와 홈 복귀 대상 수정. 후방 첫 검정 재현과 가상 합성 원인 대조, 최초 표시 판정 실패 유지. 77 진단 원본과 지도 링크 검증. 실물 매체 작성·연결 미실시. 설치·물리 DSP·원격 실행 HOLD.

77 · [PC 준비 및 검증](research/gd13my-hardware-acceleration/oasis77/README.md). Gate 0와 SW를 별도 로컬 폴더로 준비했다. 132개 매체 항목, ARM 배송 18조건, Bridge와 VID 34건, 회귀 171건 통과. 개선형 CE에서 AA 출력 선호와 장치 점유 표시를 분리하고 원상 복원했다. 12번 실폰 동시 확인은 대기다. 실제 USB 미작성, 실기 설치·물리 DSP·원격 실행 HOLD.

[OASIS 76](research/gd13my-hardware-acceleration/oasis76/README.md) · .061 동적 MMU 풀과 부분 매핑을 분리 검증했다. 실폰 DSP 2세션 종료, FM 2회와 후방 4회 복귀. 카메라 해제 요청 뒤 쓰기와 실제 반환 순서를 가상 CE에서 확인했다. 개선형 USB 설정 선택 복원은 가상 매체에서 완료했다. 실기 설치·물리 DSP·차량 원격 실행 HOLD.

[OASIS 75](research/gd13my-hardware-acceleration/oasis75/README.md) · 가상 CE와 삼성폰에서 후방 첫 DMA·IRQ 경계 재현, 같은 세션 SW→후방→DSP→DMB→SW와 인증 종료 확인. PC DSP 교대 슬롯 및 DMA 검증 수정. [35개 기능](research/gd13my-hardware-acceleration/oasis75/FEATURES.md) 중 31번 동일 파일 확인·충돌 보호·하단 선택 복원 검증. 실차 후방 P0와 실제 음악 출력 검증은 남아 있다. A010 동결, 차량 작업 HOLD.

[OASIS 74](research/gd13my-hardware-acceleration/oasis74/README.md) · 기본형 PC DSP 실폰에서 FM·후방 2회·인증 종료, 126/126 반환. 가상 CE 10번 내비 안내 음량 증감과 복원 완료. A2DP 동시 출력 미확인, 신규 후방 P0 추적 유지. [35개 기능](research/gd13my-hardware-acceleration/oasis74/FEATURES.md). A010 동결, 실기 설치·물리 DSP·차량 원격 실행 HOLD.

[OASIS 73](research/gd13my-hardware-acceleration/oasis73/README.md) · PC DSP 종료 오류 전달, QDMA 범위 사전 검사와 IRQ 직전 출력 재확인 적용. 순정 FM 50행은 주파수·MHz 표시 전 배경으로 식별했다. A2DP는 DSP에서 Windows 출력 미확인. 실기 설치·물리 DSP·차량 원격 실행 HOLD. [기능표](research/gd13my-hardware-acceleration/oasis73/FEATURES.md)

[OASIS 72](research/gd13my-hardware-acceleration/oasis72/README.md) · 실폰 USB 영상과 Windows A2DP 음악, SW 정상 종료 확인. PC DSP 후방 2회 복귀 후 종료 실패, FM 전환 50행 미확인. 개선형 지도 시계 분 경계 수정. [기능표](research/gd13my-hardware-acceleration/oasis72/FEATURES.md). 실기 HOLD.

[OASIS 71](research/gd13my-hardware-acceleration/oasis71/README.md) · 기본형 재합류 ARM 수정. 실폰 후방 3회·FM 1회 검증 중단. 개선형 승인 음원 미리 듣기 확인. 지도 시계 불일치 지속.

[OASIS 70](research/gd13my-hardware-acceleration/oasis70/README.md) · PC DSP와 AAC 실행 중첩 확인. 실폰 GOODBYE 두 회, 영상 공백 98.32초 미해결. 마이 메뉴 두 경로 일치. 설치 HOLD.

## OASIS 69

[PC 시험](research/gd13my-hardware-acceleration/oasis69/README.md)에서 DSP 외부의 영상 공백과 종료 실패 확인. 시계 및 마이 메뉴 미해결. 음원 12종 로컬 검토 대기.

## OASIS 68

기본형 실폰 admit68로 AAC 복호 후 선점과 큐 정리를 구분했다. FM 전환 3회 미확인, 지도 시계 잔류 재현. 개선형 마이 메뉴 가상 CE 확인. 실기 HOLD. [결과](research/gd13my-hardware-acceleration/oasis68/README.md)

## OASIS 67

[실폰 FM 복귀와 CE 미리 듣기](research/gd13my-hardware-acceleration/oasis67/README.md) 확인. 음악 중 공백 두 유형과 시계 불일치, 후방 P0는 미해결. 설치 HOLD.

## OASIS 66

[현재 판정](research/gd13my-hardware-acceleration/oasis66/README.md) · [기능별 상태](research/gd13my-hardware-acceleration/oasis66/FEATURES.md). PC 시험에서 TLS 본문 중 AAC 등록, 포화 시 머리 슬롯 처리와 실제 STOP 정리를 확인했다. 영상 공백과 후방 P0는 미해결이다. 개선형 17~19번은 홈 하단과 지도 복귀 범위에서 완료했다. 숨은 시동음과 신규 AV 리소스는 별도 PC 후보이며 배포·실기 승인 대상이 아니다.

## OASIS 65

[가상 CE 후방 회귀](research/gd13my-hardware-acceleration/oasis65/README.md)에서 타이머 비교 일치 누락을 수정했다. 설정 후 후방 P0는 미종결. [실폰](research/gd13my-hardware-acceleration/oasis65/PHONE.md) 5회 인증 종료, AAC와 USB 대기 일부 개선에도 P1 유지. [35개 상태](research/gd13my-hardware-acceleration/oasis65/FEATURES.md)에서 18·19번의 범위를 구분한다. 실기 설치·물리 DSP·차량 원격 실행 HOLD.

## OASIS 64 · PC 전용

[변경과 한계](research/gd13my-hardware-acceleration/oasis64/README.md). 삼성폰 DSP AAC 4회에서 앱 목록 정상 종료. IN 선발행은 영상 공백을 없애지 못했다. 홈 하단 바로가기와 USB 선택 복원 연동을 시험했다. 설정 종료 뒤 후방 검은 화면 P0이 남아 후보 승격 보류. Gate 0 순정 읽기 조사 준비 유지. 실기 설치·물리 DSP·차량 원격 실행 HOLD.

## OASIS 63 · PC 시험 중

[변경 및 검증](research/gd13my-hardware-acceleration/oasis63/README.md) · [35개 기능](research/gd13my-hardware-acceleration/oasis63/FEATURES.md). 개선형은 홈 63과 기존 idle1, 기본형은 순정 UI를 사용한다. 삼성폰에서 개선형의 음악 수신·일시정지 뒤 AA 복귀와 인증 종료를 확인했다. 음악 중 영상 공백과 지도 음량 뒤 홈 진입 누락은 미해결이다. 실제 설치·물리 DSP·원격 차량 실행 HOLD, A010 동결.

## OASIS 62.2 · 개선형 설정 통합

[가상 CE 동작 및 화면](research/gd13my-hardware-acceleration/oasis62/integrated/README.md) · [기능별 상태](research/gd13my-hardware-acceleration/oasis62/FEATURES.md). 홈 제목을 ‘홈’으로 변경하고 세부 설정을 순정 내비설정의 기타 탭으로 통합했다. 기존 자동 실행과 소리 출력 값을 유지하고, 후진 및 프라이버시 통화 선호는 저장만 한다. 아래 실폰 기록은 통합 이전 버전이다.

## OASIS 62 · 개선형 PC 후보

[인계와 CE 화면](research/gd13my-hardware-acceleration/oasis62/README.md) · [기능별 상태](research/gd13my-hardware-acceleration/oasis62/FEATURES.md) · [실폰 원장](research/gd13my-hardware-acceleration/oasis62/PHONE.md)

linkB/C에서 삼성 실폰 AAC와 DSP를 함께 실행했다. 각각 117.158초와 86.043초의 영상 공백이 남는다. linkF의 같은 인증 세션 내 홈 복귀와 정상 종료를 확인했다. 사용자 설정 단일 항목 초기화와 시동 저장 검사를 연결했다. 기본형은 개선형 리소스를 설치하지 않는다. 실제 설치·물리 DSP·차량 원격 실행은 HOLD다.

[OASIS 61](research/gd13my-hardware-acceleration/oasis61/README.md) · 기본형과 개선형의 COW 실폰 검증을 분리했다. ownerH는 후방·FM·NAVI 복귀 후 DSP에서 정상 종료했다. 음악 영상 공백과 실제 A2DP·동시 안내 출력은 미해결이다. 개선형 가상 CE에서 소리 선호 선택 복원 확인, BT 빈 가수명은 ARM 검증. [전체 35개](research/gd13my-hardware-acceleration/oasis61/FEATURES.md) · [현장](research/gd13my-hardware-acceleration/oasis40/FIELD.md). A009 보존, A010 동결, 실기 설치·물리 DSP·원격 실행 HOLD.

[OASIS 59 · PC 통합](research/gd13my-hardware-acceleration/oasis59/README.md) · 개선형 home59와 AV 646개, BT, FF10, C64x+, AAC를 한 가상 CE에서 실행했다. exitI 실폰 음악 정지 상태에서 한 인증으로 SW→후방→DSP→무신호 DMB→NAVI→SW, 앱 목록 종료, 인증된 응답과 리스너 정지까지 확인했다. 자동 재생 promptE에선 AAC 895개를 복호하는 동안 후속 영상 조각이 오지 않는 구간이 있었다. 마지막 구간 3장으로 미달했다. [실폰](research/gd13my-hardware-acceleration/oasis59/PHONE.md) · [판정표](research/gd13my-hardware-acceleration/oasis59/FEATURES.md). A009 보존, A010 동결, 실기 설치·물리 DSP HOLD.

[OASIS 58 · PC 후보](research/gd13my-hardware-acceleration/oasis58/README.md) · fusion58에서 삼성 한 연결로 DSP→SW→DSP 및 SW→DSP→SW를 각각 확인했다. AAC 재합류와 수동 조작 포함 5회 START도 확인했다. 음악 도중 영상 공백, 완전 포커스 상실, 일부 FM 전환 화면, 가상 iPod 강제 선택 후 선점은 미해결이다. home58은 오프라인 개선형 전용이다. [세부 집계](research/gd13my-hardware-acceleration/oasis58/results.json)와 [기능표](research/gd13my-hardware-acceleration/oasis58/FEATURES.md) 기준. A009 보존, A010 동결. 실기 설치·물리 DSP HOLD.

[OASIS 57 · PC 실험](research/gd13my-hardware-acceleration/oasis57/README.md) · focusC에서 삼성폰 재설정 없는 AAC START 3건을 처리하고 음악 재합류 4건, 앱 목록 종료 후 GOODBYE와 홈 복귀 확인. 음악 중 부분 화면과 영상 공백 미해결. 별도 PC DSP 후보는 .061 C64x+와 실폰 AA 16장 가상 LCD 일치, 가상폰은 후방 선점과 완료 표식 누락 시 격리·정수 폴백 통과. 실기 성능은 모른다. A009 보존, A010·실물 실행·설치·물리 DSP HOLD.

[OASIS 56 · 상태](research/gd13my-hardware-acceleration/oasis56/README.md) · 실폰 5회, FM에서 AA로 같은 세션 내 복귀 9회. 마지막 retire56은 후방·FM·앱 종료와 GOODBYE 응답 확인. 순정에서도 재현되는 초기 후방 해제 지연, 양방향 NAVI, 음악 중 영상 정체와 자동 재개, 장기 회수 미완. [구성 원칙](research/gd13my-hardware-acceleration/oasis56/PACKAGES.md). 제품 설치 승인은 없다.

[OASIS 55 · 순정 설정과 종료 경합](research/gd13my-hardware-acceleration/oasis55/README.md) · nativeC는 전체 CE 전용, resume55는 별도 통합 후보. 첫 화면과 음향 출력의 USB 수동 복원 및 순정 설정→홈 값 공유 확인. 실제 앰프·HFP·실폰 재개·시동 후방 해제 미확정. 설치와 물리 DSP HOLD.

[OASIS 54 · 개발 후보](research/gd13my-hardware-acceleration/oasis54/README.md) · 가상 CE 시동 홈과 빠른 설정, FM, 후방 복귀, ARM PCM 1시간 분량. 실폰 compact54에서 음악 중 영상 정체와 예상 밖 종료 잔존. 후속 owner54는 실폰 대기. 통합 OEM과 실차 검증은 진행하지 않았다.

[OASIS 53 · 기능 실현성](research/gd13my-hardware-acceleration/oasis53/README.md) · 순정 8개 모듈의 함수·부분 경로를 ARM으로 실행했다. 홈·BT 48건, 선점·센서·음향 6건 및 별도 정책 모형 통과. A009 가상 설치 후 DiskA 여유 95,894,016 B. 실물 용량 미확정. 12개 GCF 표본의 CE zlib 해제와 내비 소형 판독을 확인했다. 제품 및 전체 UI 미변경. 실기·DSP HOLD.

[OASIS 52 · 두 세대 제품 사전 연구](research/gd13my-hardware-acceleration/oasis52/README.md) · 더 뉴 i30 GDAS.S4AMC.KR E553.251022와 GD13MY .061의 정적 비교 425행 재현. 기능 34개를 순정·별도 실험·미확인으로 나눴다. 기존 삼성폰+가상 CE 세 구간에서 NATIVE 표식 뒤 STOP 전 영상 DATA가 각각 3개였다. 실차 표시 검증은 별도다. 신규 실행 빌드와 설치·복구 시험 없음. A009 보존, A010 동결, 실기·DSP HOLD.

[OASIS 51 · USB 대기와 AAC 재개](research/gd13my-hardware-acceleration/oasis51/README.md) 12월 22일. 삼성폰·가상 CE 자동 음악에서 join → cadence 처리율은 CE 32.57% → 67.93%, 호스트 19.52% → 31.55%다. 영상 없는 320 AU 구간이다. recover51은 9번째 AU 포화 뒤 수동 재생 시 새 START 없이 복호 재개, 가상 후방 복귀와 앱 목록 종료·GOODBYE에 성공했다. 음악 중 영상 정체, 자동 음악 복귀, USB 일반 모드 자동 복원은 미해결이다. 실기 설치·물리 DSP HOLD.

[OASIS 50 · 음향 경로](research/gd13my-hardware-acceleration/oasis50/README.md) 12월 22일. 삼성폰 유선 raw/ADTS 협상, 고정소수점 ADTS 실폰 복호와 가상폰 안내 혼합 확인. PC 전용 join 후보에서 가상 후방·대시보드 복귀 5/5, 각각 재생 터치 후 비무음 출력 재개 5/5. 자동 음악 복귀 미확인. 정체 구간 PCM 28.4~28.5%, Null 31.1%, LC 32.6%. 전송량 감소로도 영상 정체가 남는다. 기본 PCM 유지. 다음은 브리지 요청 간격·CE 유휴와 정상 종료 분리, 활성 A2DP 수신기에서 안내와 미디어 경로 확인. [현장 기준](research/gd13my-hardware-acceleration/oasis40/FIELD.md) 유지.

[OASIS 49 삼성폰 대조](research/gd13my-hardware-acceleration/oasis49/PAIR.md) 12월 22일. 동일 재생 시계에서 pc4는 음악 없이 가상 후방 5회 복귀했다. 자동 음악 중 pc4와 trial2는 영상 정체, 최장 535·507개 연속 음악 DATA와 후방 복귀 실패를 재현했다. pc4에서 새 프레임 대기 만료를 확인했다. 다음은 선점 전 영상 정체가 시작되는 구간의 폰 송신과 게스트 수신 경계 분리다. 입력·ACK 순서와 8초 제한 유지. 앱 종료, 첫 안내와 실제 가청 출력은 미확인이다. A009 보존, A010 동결, [실기·DSP HOLD](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 48](research/gd13my-hardware-acceleration/oasis48/README.md) 순정 관리자 복구 분기는 동일하다. 자동 실행 보존을 위해 기존 구조 유지. pc4 혼합 재생 모형의 추가 무음과 대기 0. 실제 가청 출력·전화·후방 반복은 미확인. NEON 종료, 물리 DSP HOLD. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 47](research/gd13my-hardware-acceleration/oasis47/README.md) 별도 정수 FFmpeg 후보의 가상폰 ACK 평균 179.0 → 139.2 ms, 추적 힙 증가. 제한 NEON의 문맥 예외 처리 불충분. Gate 0 PC 준비 완료. 실제 단말 미검증. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 46](research/gd13my-hardware-acceleration/oasis46/README.md) 설정이 동일한 기존 118개 보존형 대비 APP-return45 적용 시 155,153섹터 추가 기록. 보호 구간 기록 0, 설정·인증 표식 유지. SW46은 기존·개선·동시 비교를 지원한다. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 45](research/gd13my-hardware-acceleration/oasis45/README.md) 예약 풀 재사용과 Bridge 동적 매핑 확인. 물리 제출은 정지 증명과 소유권 미확보로 보류. PC 색 변환 96회 CRC 일치, 정수 FFmpeg의 UYVY 약 29%, RGB565 약 32% 단축. 기존 배포본은 유지했다. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 44](research/gd13my-hardware-acceleration/oasis44/README.md) 디코더별 240장 I420·UYVY·RGB565 기준 일치. PC의 RAMFS와 DSP 정리 순서를 계측했다. 실차 성능과 복구 승인은 미확인이다. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 43](research/gd13my-hardware-acceleration/oasis43/README.md) 순정 무설치 도구 3개를 WinCE Explorer에서 실행했다. 실제 본체와 장시간 성능은 미확인이다. 실물 조사와 SW 시험은 DSP와 분리한다. A009 유지, A010 동결. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 42](research/gd13my-hardware-acceleration/oasis42/README.md) A009 신규 가상 OEM 주기와 삼성폰 4회 결과를 기록했다. 음악에 의한 영상 정체와 선점 후 재생, PHONE 전환, 첫 음절과 장시간 회수 검증은 미완료다. 장치용 DSP는 계속 차단한다. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 41](research/gd13my-hardware-acceleration/oasis41/README.md) 가상 설치·복원과 저널 대조 통과. 실폰에서 오류 62 해소. USB 음악 선점 뒤 151개 잔여 패킷, 짧은 복귀 실패 1회. 실차 UTC·복구·실음과 DSP 미확인. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 40](research/gd13my-hardware-acceleration/oasis40/README.md) A008 PC 통합본의 가상 OEM 설치와 복원, 수동 USB·자동 BT·후방·터치·지도 복귀를 확인했다. 가상 음향은 최초 네 구간에서 손실이 있다. 실폰은 등록 지문과 다른 CA 서명 인증서로 인해 서비스 탐색 이전에 중단했다. A007 보존. 실물 USB와 설치 HOLD. [실기 조건](research/gd13my-hardware-acceleration/oasis40/FIELD.md)

[OASIS 39](research/gd13my-hardware-acceleration/oasis39-stock.md) Stock TV exercised through original demux, VID, interpreted C64x+ and modeled VID2 with tuner loss, rear and re-entry. No device release. CE6 three-buffer output now exercised on A007 in volatile RAM with a Samsung phone. Two rear cycles and authenticated exit. PC tap replay fixed on virtual peer only. Guide and resumed audio reached synthetic host capture with staggered start, not with simultaneous startup. Speaker muted.

[OASIS A007](research/gd13my-hardware-acceleration/oasis35/README.md) PC-ONLY-HOLD. UTC guard in astra35/A007-UTC-PC-ONLY-HOLD, no production identity. Virtual AA ran on an A006 RAM overlay only. Keep A006 as OEM baseline. Device VID pool remains isolated pending real writer, scan, allocator and exclusion providers. Require authorized enrollment, actual RTC, physical audio and recovery evidence before vehicle use.

[OASIS A006](research/gd13my-hardware-acceleration/oasis34/README.md) PC-ONLY-HOLD. Use only astra34/A006-REAR-PC-ONLY-HOLD with --rear journals. OEM install, cold boot, normal restore, Samsung manual USB and automatic Bluetooth preference returned from rear and exchanged GOODBYE. Retain the first virtual duplicate-input failure. Keep device DSP blocked. Verify credentials and UTC, rear priority, warning audibility, stock resource layout, physical replacement media and a service recovery path before any vehicle trial. No vehicle writes.

[OASIS A005](research/gd13my-hardware-acceleration/oasis33/README.md) PC-ONLY-HOLD. Use astra33/A005-PC-ONLY-HOLD with pinned A005 journals. OEM install and ordinary restore passed. Real Samsung manual USB and automatic Bluetooth preferences reached AA, rear and return. Keep VID1 blocked. Next separate the slow 20 ms credit cadence from driver underruns and verify audibility, clean exit, physical media and service recovery. No vehicle writes. Older reports describe earlier builds.

[OASIS 32 · A004](research/gd13my-hardware-acceleration/oasis32/README.md) Prefer A004-AV-PC-ONLY-HOLD by hash. OEM install and ordinary restore passed. Installed virtual AA passed 40/80 ms mixing and stock return. Verify 20 ms audio, physical phone and speaker routing, rear priority and manual recovery. Vehicle HOLD. Earlier entries below describe their own builds.

[OASIS 31](research/gd13my-hardware-acceleration/oasis31/README.md) A003 USB module authenticated after physical replug on an ARM bench. No device installation approval or A004.

Terra·Sol 통합 후보는 Sol `5811b88`까지의 선별 변경과 Terra의 보정 입력 장애 대조를 포함해 연구 timer DLL·ARM 벤치 입력을 갖춘 PC 전체 시험 646개 중 실패 0, skip 15다. 실폰 재접속, 독립 복구, 물리 DMA 및 실기 안전성은 미검증이며 43/100·실기 HOLD를 유지한다. [통합 범위](research/gd13my-hardware-acceleration/terra-sol-integration.md).

PC AOA 제어 핸들 반환이 실패한 포트는 기존 핸들 반환이 확인될 때까지 새 개방을 보류한다. 주소 변경, 장치 제거, 다른 포트 보호와 반복 종료를 합성 대조했다. 실제 Windows 핸들 반환과 같은 케이블 자동 재연결은 미확인이다. [PC USB 정리 경계](research/gd13my-hardware-acceleration/terra-usb-handoff.md#진행-중인-usb-읽기의-정리-한계).

PC USB 브리지는 가상 연결 실패 시 새로 연 핸들을 정리하고, 읽기 작업자 정리가 중단되면 핸들을 보유한 채 재시도한다. WinUSB·libusb의 실제 장치 재접속 및 버스 정체는 미확인이다. [PC USB 정리 경계](research/gd13my-hardware-acceleration/terra-usb-handoff.md#진행-중인-usb-읽기의-정리-한계).

WinCE USB 파이프 개방 중 리스너 취소를 관측하면 해당 Attach를 수락하지 않도록 수정했다. ARM 격리 시험을 완료했으며 실제 장치 재연결과 121은 미검증이다. [개방과 취소 경계](research/gd13my-hardware-acceleration/terra-usb-handoff.md#wince-파이프-개방과-리스너-취소).

PC 수신기에서 후방 등 순정 화면 선점 시 USB 요청이 지연되거나 실패하기 전에 로컬 오디오 장치를 반환한다. 실제 헤드유닛과 A2DP/HFP는 미검증이다. [오디오 경계](research/gd13my-hardware-acceleration/bluetooth.md#재현과-남은-조건).

PC 수동 복구 검사에서 UART 종료 행의 끝까지 확인하고 잘린 종료 행과 자원 오류를 거부한다. 기존 13번 저장 기록을 재검사했으며 실제 장치 복구는 미검증이다. [수동 검사 근거](research/gd13my-hardware-acceleration/recovery29.md#oasis-29--13번-정상-대조-완료).

선택형 순정 Bluetooth 제어의 곡 무효화와 대기 명령 취소를 ARM 격리 시험으로 검증했다. 실제 AVRCP 전송, A2DP/HFP 가청 출력과 공존은 미확인이다. [검증 범위](research/gd13my-hardware-acceleration/bluetooth18.md).

격리 실폰 벤치가 AOA 인터페이스를 얻기 전에 종료될 때 마지막 WinUSB 실패 호출과 native 오류 번호를 기록한다. 가짜 API로 검증했으며 실제 USB 연결은 미시험이다. [USB 인계](research/gd13my-hardware-acceleration/terra-usb-handoff.md#pc-winusb-파이프-유형-확인).

PC 격리 벤치의 OUT 오류에서 실패한 WinUSB 호출을 기록한다. 파이프 설정과 bulk OUT에 같은 오류 121을 주입해 구분했으며 실폰에서는 새 계측을 사용하지 않았다. [오류 분류](research/gd13my-hardware-acceleration/terra-usb-handoff.md#pc-winusb-파이프-유형-확인).

PC WinUSB에서 엔드포인트 주소와 파이프 유형이 모두 일치해야 전송하도록 보강했다. 실폰의 오류 121에 어떤 영향이 있는지는 미확인이다. [USB 관찰 범위](research/gd13my-hardware-acceleration/terra-usb-handoff.md#pc-winusb-파이프-유형-확인).

실폰 벤치의 121 실패 경로에 핸들 해제 후 PC USB 열거 진단을 추가했다. 가짜 장치 검증을 완료했으며 실폰의 121 원인과 재접속은 미확인이다. [실폰 진단](research/gd13my-hardware-acceleration/terra-usb-handoff.md).

PC 복구 모형에서 독립 해시 누락과 미확정 저널 꼬리를 거부하고, 끝 해시가 같은 저널도 레코드별로 검증한다. 실제 복구 진입과 영속성은 미확인이다. [재시작 경계](research/gd13my-hardware-acceleration/recovery29.md#pc-재시작--독립-해시-입력-검사).

선택형 WinCE 종료 경로의 동시 `GOODBYE`에서 응답 송신 뒤의 리스너 정리를 ARM 격리 시험으로 검증했다. USB 121, 같은 케이블 재접속 및 장치 설치는 계속 미검증이다. [종료 경계](research/gd13my-hardware-acceleration/terra-usb-handoff.md#wince의-동시-종료-요청).

OASIS PC USB 진단에서 종료 후 기존 AOA 주소와의 일치 여부와 세션 인터페이스·엔드포인트를 추가 계측한다. 가짜 열거 검증을 완료했다. 실폰 재접속과 121의 원인은 미확인이다. [계측과 한계](research/gd13my-hardware-acceleration/terra-usb-handoff.md).

## Terra 인수 이후 · PC 경계 보강

PC MMC 사전 검사와 실제 게시 요청을 결속하고 변조·기존 명령 재생·백업 실패 복구를 검증했다. PC WinUSB의 닫힌 핸들 사용을 거부하고 종료·bulk OUT 실패 진단을 추가했다. [복구 결과](research/gd13my-hardware-acceleration/recovery29.md), [USB 결과](research/gd13my-hardware-acceleration/terra-usb-handoff.md). 이 변경들은 실제 장치 복구, USB 121 해결, 후방 안전 또는 DSP DMA 완료를 입증하지 않는다. ARM 격리 후방·USB 회귀 16건 통과, 기존 `wchar_t` 링크 경고 유지. 43/100, 실기 HOLD, RC6 보류.

## OASIS 29 · 27C 저장장치 판정 정정 · 실기 HOLD

27C의 두 순정 반환 경로는 파일 119개 및 화면만 일치했다. 양쪽 FAT[0]이 모두 0x000334d4로 손상되어 콜드 부팅 후에도 저장장치 불합격이다. 기존 정상 PC26 여섯 단계는 재대조 통과했으나 전원 중단 후 재시도는 실패한다. 이전 27C 성공 표현보다 이 판정이 우선한다. 미소유 체인 자동 수리, 동일 매체 재시도, 일반 설치·RC6 금지. PC 단계 전후 원본 해시와 소유권 검사 및 적용 중 명령별 사전 차단 구현. APP 없는 가상 WinCE의 수동 검사기 실행과 독립 순정 복원은 별개다. 근거는 docs/research/gd13my-hardware-acceleration/oasis29.md 및 recovery29.md.

## 2026-12-14 · Astra 9 · fe25087 + Terra 9a2fe59 검토 · 실기 HOLD

[최신 점검표](research/gd13my-hardware-acceleration/checklist.md) · [Terra 재현](research/gd13my-hardware-acceleration/lcd9.md) · [재설치](research/gd13my-hardware-acceleration/fat9.md) · [스냅샷](research/gd13my-hardware-acceleration/binding9.md) · [CE](research/gd13my-hardware-acceleration/runtime9.md)

RC5 123개 일치, RBMedia만 연속인 대조군 첫 판독 가능 LCD 2.618초, 설치 원형 184.641초. 순정 복원 후 재설치 13단절로 불합격. RC6 금지. NEON 강제 사용 금지. 4프레임을 검증한 정수 연산 DLL은 실험 전용이다.

## 2026-12-14 · 7831397 / Astra 8 · 실기 HOLD

[요구별 현황](research/gd13my-hardware-acceleration/checklist.md) · [후방 P0](research/gd13my-hardware-acceleration/av8.md) · [ARM AA 통합](research/gd13my-hardware-acceleration/runtime8.md) · [복구](research/gd13my-hardware-acceleration/recovery8.md)

기준은 renew-28-rc5. RC6와 물리 매체 제작 보류. OEM 설치 사본에서 후진 큐→상태 13이 호스트 약 209초, 동일 123개 파일 배치 대조는 1.47–2.47초였다. 대조용 이미지는 설치 금지. 순정 응급 진입도 미확인. 다음 PC 후보는 OEM 검증에 --require-contiguous-av를 추가하고 가상 후진과 DMB 자동선국 전환을 별도 확인한다.

## 2026-12-14 · 168a8bf 이후 · 실기 HOLD

[원문 행별 진행표](research/gd13my-hardware-acceleration/checklist.md) · [ARM 디코더 비교](research/gd13my-hardware-acceleration/arm7.md) · [순정 미디어와 교착](research/gd13my-hardware-acceleration/dispatch7.md) · [DSP](research/gd13my-hardware-acceleration/dsp7.md) · [Bluetooth](research/gd13my-hardware-acceleration/bt7.md) · [독립 복구](research/gd13my-hardware-acceleration/recovery7.md)

7778286의 후방 표시권 재검사와 종료 리스너 대기, f16b14b의 순정 대조, 58f9120 이후 ARM 실험을 구분한다. FFmpeg 실험은 Cortex-A8 ELF와 UYVY 메모리까지 진행했다. RC5는 그대로 보존한다. 카메라와 독립 복구 P0가 열려 있으며 RC6 제작과 물리 설치는 보류한다.

2026-12-14 [RC5 PC 시험과 승인 기록](testing/GD13MY_RC5_GATE.md) · 실기 HOLD 52/100. RC4 대비 동일 입력 ACK 중앙값이 1257→1296 ms로 늘어 속도 개선은 미입증. 가상 OEM 119→123→119, 가상폰 3605초, 실폰 두 번째 세션 30분 이상. 지속 음악·마이크·동일 케이블 재실행 실패. 실물 USB와 독립 복구 미검증.

2026-12-14 [RC4 종료 기록](testing/GD13MY_RC4_GATE.md) · [4세대 심층 대조](research/standard-gen4-gd/README.md) · [VID1 격리 시험](testing/GD13MY_RC4_DSP.md). 실기·USB HOLD 52/100. 가상 OEM 119→123→119, 가상폰 60분, 삼성폰 30분 및 분리 복귀 확인. RC4 설치 파일 불변.

2026-12-13 [RC4 검증과 4세대 비교](testing/GD13MY_RC4_GATE.md) · 실기·USB HOLD. RC3 실폰 30분 및 후방 전환 재검증. RC4 PC 시험 전용. 마이크 열기·음악 지속·동일 케이블 TLS와 독립 복구 미해결.

2026-12-13 18:42 [RC3 중간 정지 및 재개 순서](testing/GD13MY_RC3_GATE.md) · **실기·물리 USB HOLD**. RC3 가상 OEM 설치·일반 복원 및 60분 완료. 실폰 진단 파일 꼬리와 DiskA3 소유권부터 점검. WinCE 종료.

2026-12-13 [renew-28-rc2 검증](testing/GD13MY_RC28_GATE.md) · **실기·매체 기록 HOLD, 검증 52/100**. 순정 메뉴 설치 123개, 정상 복원 5회와 USB 없는 콜드 부팅 확인. 후방 전환 실패, 강제 재생성 축소, 독립 복구 미확보. 실폰 TLS 시험은 별도 사본이다. renew-27 보존.

2026-12-12 [역공학 재검증](testing/GD13MY_ASTRA_RECHECK.md) · **설치 HOLD**. 기존 FAT32 설치·복원 합격 취소. 별도 대조군에서 renew-27 적용·복원 후 USB 없는 메뉴 부팅 확인. 응급 복구 시 축소 지속. CE 57개 검사 통과, 독립 진입 미확인. VendorCo 읽기 불일치 재현. 진단본 배포 금지.

2026-12-12 [독립 감사](testing/GD13MY_ASTRA_AUDIT.md) · **실기·매체 기록 HOLD**. renew-27 보존. 기존 VendorCo 재독 불일치, 독립 진입 미확인, DiskA 축소 지속. CE 검사기와 AA 수정본은 시험 전용이다.

## renew-27 설치 장애 재시험

APP 적용 중단과 USB 읽기 오류를 WinCE에서 재현했다. 설치 준비 중 DiskA3에 신규 캐시와 로그가 기록됐고 APP 적용 단계의 변경은 DiskA에 한정됐다. [장애 재시험](testing/GD13MY_RENEW27_FAULT_RECHECK.md)

renew-27의 47ecf8a 후방 복귀 수정 두 파일은 최종 벤치 APP에서 확인했다. 새 OEM 설치, 공식 복원, USB 없는 두 콜드 부팅을 WinCE에서 검증했다. 개인 본체에 대한 쓰기와 승인된 USB 제작은 HOLD 상태다. [최신 해시와 결과](testing/GD13MY_RENEW27_BENCH.md)

`renew-26`의 .061 OEM 설치와 공식 순정 복원은 FAT32 32KiB 가상 매체에서 통과했다. 삼성폰은 기존 로컬 신뢰 자료에서 30분 연속 영상과 TMAP 경로·터치를 확인했다. 별도 DLL 수정 사본은 가상 후방 해제 뒤 실폰의 투사 복귀를 두 번 검증했다. 배포 인증 자료와 실제 오디오·마이크, 수정 사본의 OEM 시험이 남아 물리 USB 제작 및 실제 본체 쓰기는 HOLD다. [renew-26 검증](testing/GD13MY_RENEW26_PHYSICAL_PHONE.md)

`renew-23`의 .061 WinCE에서 지도용 홈 아이콘의 TPEG 화면 겹침을 수정했다. TPEG 복귀, 지도·홈 반복, OEM APP 125개 적용, 공식 119개 복원과 개조 파일 6개 삭제, 두 USB 없는 콜드 부팅을 확인했다. 실폰 재연결과 실제 본체의 독립 복구가 남아 실기 설치 및 물리 USB 제작은 HOLD다. [최신 검증](testing/GD13MY_NATIVE_UI_RENEWAL.md#renew-23-oem-설치-일반-복원과-저장-공간)

통합 홈 PC 후보에 지도 집 아이콘, 순정 마이 메뉴, 시작 화면 선택, 소스별 미디어 표시와 조작을 추가했다. 최신 PC 빌드는 `build/native-home-controls-v3/app/GD13MY`다. 순정 설치기로 APP 본 적용을 완료했고 두 FAT에서 125개 파일과 USB 없는 콜드 부팅을 확인했다. 순정 복원은 공식 APP 쓰기 중 시간 제한에 닿았다. 실기 설치는 **HOLD**다. [조작·미디어 검증](testing/GD13MY_HOME_CONTROLS.md)

통합 홈 PC 시험에서 살아 있는 순정 지도와 AV 소스, 순정 라디오 명령, 후방 우선권과 지도 복귀를 확인했다. 주소 검색과 네 개 내비 설정 탭, FM·AM 프리셋의 실제 컨트롤을 재배치했다. 정상 기준은 `0e72c4f`다. 실제 본체 설치는 **HOLD**다. [WinCE 화면 및 APP 검증](testing/GD13MY_NATIVE_HOME_TRIAL.md)

메뉴·검색·지도 조작부와 AV·전화 상태를 개선한 PC 후보의 APP 125개 및 ARM CRC 검증을 마쳤다. [화면별 결과](testing/GD13MY_NATIVE_FACES.md)

동의 버튼의 색과 테두리를 순정과 Android Auto의 공통 조작 스타일로 적용했다. 8KiB 클러스터 할당 증가 없이 PC 확인용 APP을 갱신했다. [검증과 해시](testing/GD13MY_NATIVE_NAVY_LAYOUT.md#동의-버튼-계열의-공통-디자인)

순정 볼륨과 음소거 팝업, 음향 방향 화살표와 DMB 검색 화면에 확정 네이비 디자인을 이어서 적용했다. APP 설치 후 용량은 직전과 같다. [검증과 해시](testing/GD13MY_NATIVE_NAVY_LAYOUT.md#볼륨음소거-팝업과-dmb-검색)

순정 음향·USB 업데이트와 Android Auto 대기·설정 화면에 확정 네이비 디자인을 적용했다. 후속 APP의 ARM CRC를 검증했고 실기 설치는 **HOLD**다. [검증과 해시](testing/GD13MY_NATIVE_NAVY_LAYOUT.md#음향업데이트android-auto-화면-후속)

승인된 네이비 UI를 순정 하위 메뉴에 적용한 APP을 별도로 빌드했다. WinCE에서 동의 버튼의 10px 상향과 터치, APP 125개 및 ARM CRC를 확인했다. 실기 설치는 **HOLD**다. [확정 디자인](testing/GD13MY_NATIVE_NAVY_LAYOUT.md#확정-디자인의-하위-화면-적용)

네이비 스킨은 `797c6b0`을 기준으로 분기한 시각 자원 후보다. 최종 APP 125개의 PC OEM 적용 및 USB 없는 콜드 부팅과 공식 119개 PC 복원을 확인했다. [자원 범위와 검증](testing/GD13MY_NATIVE_NAVY.md)

`4d83c63` 후속 PC 후보에서 목적지 3열 그리드, 지도 주·야간 조작, 주소 입력, 경로 정보, 내비 설정, FM1, DMB, iPod 대기와 부팅 경고를 작업했다. 목적지 순정 이벤트 8개의 위치·크기를 읽어 대조했다. APP 파일의 설치 사용량은 기존 후보와 같고 최종 후보로 OEM 적용과 순정 복원 콜드 부팅을 확인했다. 삼성폰 AOA 연결 뒤 AAP에서 응답이 없어 실폰 검증은 미완료다. 실기 설치는 **HOLD**다. [후속 후보와 화면별 검증](testing/GD13MY_REMAINING_UI.md)

`6aee528`의 APP은 동결됐다. DiskA 적용 최대 167,013,888바이트를 .061 WinCE에서 계측하고 공간 부족 오류 112와 마커 잔류를 확인했다. 읽기 전용 WinCE 진단과 별도 가속 계측 빌드를 준비했다. 실제 독립 복구 및 배포 TLS 자격 미확보로 설치는 **HOLD**다. [실기 사전 검사와 계측](testing/GD13MY_FIELD_INSTALL_PREFLIGHT.md)

`3072108`에서 엄격 TLS를 유지한 삼성폰 재연결과 AA 종료 뒤 수동 재실행을 확인했다. Windows 런처를 추가하고 800×480 UI를 정리했다. 최신 APP에서는 VID1 packed UYVY가 지원되는 DirectDraw 공급자로 전달된다. 12프레임 가상폰에서 LCD·PCM·카메라·재실행·자원 반환을 확인했다. 실기 설치는 **HOLD**다. [증거 수준과 배포 매체](testing/GD13MY_PRODUCT_AND_LAUNCHER.md)

최종 APP 125개를 새로운 OEM 준비 단계부터 적용했다. 공식 119개와 개조 파일 제거 6개를 일반 복원에서 확인했고 두 구성 모두 USB 없이 PC WinCE 순정 메뉴를 표시했다. [최종 OEM 설치와 복원](testing/GD13MY_PRODUCT_AND_LAUNCHER.md#최종-app의-oem-설치)

.061 후보의 AA 설정과 연결 화면을 800×480 한글 UI로 정리하고, 수동 초기화 실패 시 USB 스레드를 반환하고 순정 화면 복귀를 안내한다. 새 후보의 APP 125개와 ARM 설치기 CRC를 검증했다. ROM에서 강제 복구 GPIO와 MICOM UART의 분리를 확인했다. 실기 설치는 **HOLD**다. [AA 화면과 강제 복구 신호](testing/GD13MY_NATIVE_AA_POLISH.md)

최신 APP 125개를 새 OEM 업데이트 세션으로 적용한 뒤 USB 없는 순정 메뉴를 재현했다. 정상적으로 생성된 뒤 멈춘 로더의 PC 사본은 강제 부팅과 USB 후삽입으로 공식 119개를 복구했다. 실제 부품의 서비스 진입과 전원·하네스 근거가 남아 설치는 **HOLD**다. [최종 설치 안전성](testing/GD13MY_FINAL_INSTALL_SAFETY.md)

.061 일반 OEM 설치와 독립 TFAT16 복구를 별도의 로컬 USB 파일 세트로 검증했다. 설치 중단 사본에서 외부 USB의 순정 비상 복구, 공식 119개, USB 없는 가상 콜드 부팅의 순정 메뉴를 확인했다. 새 배포용 ARM DLL의 VID1 표시 실패와 핸들 종료 실패를 시험했다. 승인된 실기 독립 복구가 아직 입증되지 않아 설치는 **HOLD**다. [매체와 검증 범위](testing/GD13MY_DEPLOYMENT_RECOVERY_AND_VID1.md)

가상폰의 두 번째 USB 세션과 수동 재실행에서 영상과 비무음 PCM을 확인했다. DirectDraw는 후진 상태에서 USB를 분리·재연결한 뒤 영상과 McBSP PCM을 복원했다. PC 뷰어의 DMA 취소와 가상 MICOM 효과음 회귀를 확인했다. [AA 재연결과 오디오 안정화](testing/GD13MY_SECOND_SESSION_AUDIO.md)

Windows 뷰어에서 MICOM이 순정 앱에 초기 음소거로 응답하던 결함을 수정했다. 순정 미디어와 PC 믹서 음소거, 내비와 미디어 볼륨, 실험 장치 상태를 구분한다. AV 우선 부팅 뒤 순정 지도 진입도 감지한다. [실제 조작과 기능별 현황](testing/GD13MY_VIEWER_USABILITY_REGRESSION.md)

PC용 순정 DMB I2C1 검색, SPI3 DMA 모델과 순정 ARM TS 파서를 분리 검증했다. D3D11VA는 WinCE VID1과 순정 ARM DMB 영상 계약에서 확인했고, 호스트 LCD의 불투명 키 합성을 개선했다. 가상 라디오와 GNB 기동·GPS1 펄스를 뷰어에서 제어할 수 있다. [관측 범위](testing/GD13MY_AUTONOMOUS_STABILIZATION.md)

가상 WinCE VID1 호출 두 세션에서 D3D11VA 출력 40프레임과 최종 LCD 갱신을 확인했다. 순정 CCDC 버퍼와 DISPC를 거친 후방 카운트다운, COM4 기동 및 MICOM 버튼음 요청도 확인했다. 실기 설치 HOLD를 유지한다. [PC 안정화 시험](testing/GD13MY_AUTONOMOUS_STABILIZATION.md)

PC 뷰어의 VID2 합성과 실험 DirectDraw 공급자의 순정 GFX 키 페인트를 고쳤다. 최종 LCD, GDI 폴백, NEON과 실험 DSP의 소프트웨어 복귀를 검증했다. 가상 I2C2 시계의 순정 읽기가 성공했고 호스트 WGL·D3D11VA·DXVA2 선택 경로를 확인했다. [검증과 경계](testing/GD13MY_EMULATOR_HARDWARE_FIDELITY.md)

AA 오디오 STOP의 리스 반환, Windows AOA 재시도 한도, 뷰어 프레임 대기와 DiskA3 설정 저장을 개선했다. 실기 설치는 HOLD이며, 최신 APP과 순정 복원은 PC에서 무결성을 확인했다. [검증 및 장시간 시험 준비](testing/GD13MY_FINAL_STABILITY.md)

순정 영상·입력 계측 도구를 추가했다. 후방 경로는 PC 원시 표시와 WinCE 포커스 전환을, DMB 경로는 H.264 참조 프레임과 순정 앱의 튜너 검출 및 표면 인계 경계를 관측했다. 실제 장치의 영상 성능과 설치 판정은 기존 검증 조건을 따른다. [계측 결과](testing/GD13MY_NATIVE_VIDEO_INPUT_OBSERVATION.md)

손상된 사본에서 ROM의 WinCE 셸로 진입해 외부 USB의 별도 도구로 `FormatFatVersion=16`을 설정하고, 순정 `AVNRecovery.exe`로 복구했다. 공식 119개와 USB 없는 순정 부팅을 확인했다. 일반 APP 적용은 TFAT16을 유지했다. 실기 서비스 경로의 승인 및 동작은 추가 증거가 필요해 HOLD다. [후속 검증](testing/GD13MY_TFAT16_SERVICE_FOLLOWUP.md)

이전 복구 실패 이미지에서 외부 USB와 순정 설치기로 TFAT16 복구, 공식 APP 119개 및 USB 없는 콜드 부팅 순정 메뉴를 확인했다. PC 시험은 WinCE의 실제 레지스트리 API로 `moviDisk\FATFS`의 FAT 형식을 설정했다. 동일 설정을 실기 비상 진입 전에 공급할 승인된 서비스 경로는 미확인이라 설치는 HOLD다. 새 PC 후보는 자동 시작 설정 없이 순정 메뉴를 사용할 때 Android Auto DLL을 로드하지 않는다. [최신 재현과 판정](testing/GD13MY_TFAT16_RECOVERY.md)

현재 가속 후보의 최신 USB OEM 전체 설치와 콜드 부팅을 가상 WinCE에서 확인했다. 일반 순정 APP 복귀 뒤 OEM 삭제를 시험해 119개 공식 파일과 잔존 0개, USB 없는 순정 메뉴를 확인했다. 비상 FAT32 포맷은 16 KiB 조회값을 전달받고도 .061 고정 표에서 8 KiB를 골랐다. 독립 복구는 미입증이고 실기 설치는 HOLD다. [최신 설치·복구 검증](testing/GD13MY_OEM_RECOVERY_QUALIFICATION.md)

별도 가속 후보의 OEM APP 125개 적용과 USB 없는 가상 콜드 부팅 순정 메뉴를 확인했다. 정상 볼륨에서 공식 APP 119개 복귀와 콜드 부팅도 통과했고 후보 전용 파일 6개가 남았다. DirectDraw는 점유 후 GDI와 재시도를 구분하며, 실험 VID1은 지원 범위 밖 H.264 헤더를 h264bsd로 넘긴다. TFAT 16 KiB 조건은 순정 ARM FAT 감지와 4113 충돌 회피 조건을 통과했다. 이를 적용하는 승인된 비상 경로와 독립 복구는 미확인이고 실기 설치는 HOLD다. [현재 후보와 검증 한계](testing/GD13MY_ACCEL_RECOVERY_FOCUS.md)

순정 BT 우선으로 USB 채널 4·5와 영상을 함께 협상하는 경로를 가상 WinCE에서 통과했다. 소프트웨어 기본 가속 선택을 순정 AA 설정에 추가했고 실기 설치 HOLD를 유지한다. [시험 범위](testing/GD13MY_BT_COMPAT_RUNTIME_ACCEL.md)

Windows 뷰어는 순정 .061 드라이버가 승인한 WaveOut PCM을 기본 재생 장치에 출력하며 PC 음량·음소거를 제공한다. [지원 형식과 시험 범위](testing/GD13MY_GUEST_AUDIO.md)

가상 순정 비상 복구에서 `Application` 루트 엔트리를 포함한 상대 LBA 4113 쓰기가 드라이버에서 거부되는 것을 직접 확인했다. USB 장치 모드와 RAPI의 ROM 구성은 확인됐고 포트·권한·복구 가능성은 미확인이다. 별도 APP 125개 후보의 영상 수신 복사와 읽기 기한 진단을 개선해 가상 WinCE 및 순정 APP 검증을 통과했다. 실기 HOLD다. [직접 원인 및 신규 후보](testing/GD13MY_RECOVERY_WRITER_AND_VIDEO.md)

기본 GDI 후보의 영상 수신 예약과 ZLP 처리를 개선해 별도 APP을 만들었다. ARM 동일 첫 프레임에서 살아 있는 할당 요청 합계 최대치가 5,247,508 → 3,166,738바이트였다. [성능과 가상 WinCE 증거](testing/GD13MY_AUTONOMOUS_RECOVERY_RUNTIME.md)

비상 복구 이미지의 DiskA 등록은 성공했다. 루트에서 Application이 열리지 않아 순정 로더 조회가 실패한다. [ARM·WinCE 비교](testing/GD13MY_TFAT_LOADER_PATH.md)

독립 검토 수정본의 USB 44개, 기존 인계 상태에서의 순정 APP 적용 125개 및 USB 없는 콜드 부팅 순정 메뉴를 확인했다. 새 USB 자체의 처음부터 끝까지 이어진 WinCE 준비·인계는 미완료다. [현재 OEM 후보와 검증](testing/GD13MY_INDEPENDENT_OEM_FOLLOWUP.md)

기본 APP의 USB 처리와 별도 DSP의 할당 길이 검사를 수정하고 PC에서 검증했다. 공식 119개와 최신 125개의 차이 및 실기 HOLD 근거는 [독립 안전성 검토](testing/GD13MY_INDEPENDENT_SAFETY.md)에 있다.

최신 PC 후보 `build/gd13my-native-press-final/`의 APP 125개 및 OEM USB 44개를 검증했다. 순정 WinCE에서 Android Auto의 누름 강조와 취소·실행을 확인했다. 현재 폰의 승인된 신뢰 CA와 핀은 미확보다. 순정 포맷터의 고정 정렬과 기존 MBR 배치가 상대 LBA 4113을 만드는 과정은 확인했고, 독립 복구의 콜드 부팅은 미해결이라 실기 HOLD다. [최신 검증](testing/GD13MY_NATIVE_MENU_TLS_TFAT.md)

최신 APP 125개 후보의 일반 OEM 설치와 USB 없는 가상 콜드 부팅을 확인했다. 비상 복구 파티션 시작 1과 순정 드라이버 보호 구간이 어긋나고, ARM·MMC 대조로 상대 LBA 4113의 거부 위치를 분리했다. 공식 외부 복구 후 DiskA 마운트 실패가 재현돼 실제 기기 설치는 HOLD다. [OEM 설치·복구 점검](testing/GD13MY_OEM_RELEASE_CHECK.md)

별도 순정 BT·가속 통합 후보는 `build/gd13my-neon-bt-integrated/`다. 옵션형 NEON BGRA 및 DirectDraw NEON UYVY와 표시 드롭·USB 로그를 포함했다. 외부 USB 복구의 순정 콜드 부팅이 실패해 실기 HOLD를 유지한다. [최신 통합 검증](testing/GD13MY_NEON_BT_FINAL.md)

`build/gd13my-final-integrated/`에 GDI·순정 BT 기본, AA USB 선택 및 선택형 DiskA3 진단을 포함한 별도 APP 125개와 USB 44개를 보관한다. 순정 DiskA의 비상 재생성 뒤 루트 4113이 드라이버의 고정 보호 범위에 걸리므로 실기 HOLD다. [통합 검증](testing/GD13MY_INTEGRATION_QUALIFICATION.md) · [복구 재검증](testing/GD13MY_RECOVERY_RECHECK.md)

순정 BT 우선과 선택형 AA USB 오디오를 별도 125개 후보에 적용했다. 기존 가속 후보를 보존했고 실기 HOLD다. [오디오 검증](testing/GD13MY_STOCK_BT_AUDIO.md)

순정 VID1을 실제 호출하는 선택형 DSP·NEON UYVY 후보 125개를 별도로 제작했다. ARM 환경에서 호출과 폴백을 검증했다. 실기 HOLD. [실험 후보](testing/GD13MY_VID1_EXPERIMENT.md)

DSP 버퍼와 DPB 종료 계약은 ARM 대역에서 검증했다. 기존 GDI·NEON 후보를 보존했고, DiskA 복구는 루트 섹터 4113 누락을 확인한 상태다. 실기 HOLD. [최신 결과](testing/GD13MY_DSP_OWNERSHIP_TFAT.md)

독립 복구 시험에서 순정 APP 119개의 내용은 일치했지만 USB 없는 콜드 부팅에 실패했다. 별도 125개 NEON 후보의 GDI·DirectDraw 가상 시험과 DMA 버퍼 계약을 확인했다. [가속·복구 판정](testing/GD13MY_ACCEL_RECOVERY_RESUME.md)

첫 실기 GDI 기본 후보, OEM 설치 및 순정 UI 독립 복구 결과는 [최신 판정](testing/GD13MY_FIRST_UNIT_GATE.md)에 있다. 실기 HOLD.

2026-12-06 APP 전용 벤치 후보와 오디오 선점 시험 결과는 [최신 통합 검증](testing/GD13MY_OEM_APP_AUDIO_BENCH.md)에 있다. 실기 설치는 HOLD다.

2026-12-06 순정 WinCE에서 USB MUSB Mode 1 RX를 완료해 OEM 설치기 시작을 확인했다. 전체 OEM 설치와 123개 APP 후보의 실기 판정은 HOLD다. [루트 인계](../AGENT_README.md#2026-12-06-musb-mode-1-rx와-순정-설치기-로드). 아래 표는 2026-11-29 당시 상태다.

v8 게스트 자동 실행은 `b912009`에서 추가됐다. 실폰 USB 시험의 소스 기준은 `f004f6f`다.

대상: GD13MY.KOR.SOP.00.061, Windows CE 6.0 ARM. 정확한 SoC SKU 및 실기 클럭은 미확인. 목표는 순정 내비 내부의 USB AARE 투사이며 호스트는 에뮬레이션 및 USB 전달만 담당한다.

| 항목 | 확인 수준 | 근거 |
|---|---|---|
| 순정 지도 부팅 | 에뮬레이터 | [최신 인계](android-auto/aare/FINAL_HANDOFF.md) |
| AARE 800×480 영상·앱 목록 터치 | 이전 실폰+에뮬레이터 | [실폰 기록](android-auto/aare/REAL_PHONE_TEST_RESULTS.md) |
| AARE 1.6.0 APK 실폰 설치 | VERIFIED. 최초 ADB `unauthorized`, 사용자 승인 후 `adb install -r` Success. `net.prototux.aare` 1.6.0 / versionCode 10600, 실행 액티비티 확인. 앱 실행·USB/TLS는 미검증 | [설치 기록](android-auto/aare/AARE_APK_INSTALL_ATTEMPT.md) |
| USB 자동 실행·부팅 연결 대기 | ARM/API 및 v8 가상폰 첫 프레임 | [진행 기록](android-auto/aare/PROGRESS.md) |
| v8 실폰 자동 연결·재연결 | 두 옵션 ON에서 AOA 2, AAP 1.7, 상호 TLS, 첫 프레임, 터치, 순정 지도 복귀 및 재연결 확인. 새 USB DLL은 버전 OUT 실패 주입 뒤 실제 폰 재연결 및 첫 프레임까지 확인했다. 기존 AOA를 유지한 재시동의 첫 OUT 타임아웃은 남아 있다 | [실폰 재연결 시험](testing/AARE_PHYSICAL_USB_RECOVERY.md) |
| 회귀시험 | Python 98개 실행·환경 조건 1개 건너뜀, 관련 4모듈 39개 통과. ARM USB/TLS/투사 fixture 통과 | [실폰 재연결 시험](testing/AARE_PHYSICAL_USB_RECOVERY.md), [UI config 방향 재확인](android-auto/aare/TMAP_DISPLAY_UPSTREAM_CROSSCHECK.md) |
| GPU | WGL 선택 경로; readback 때문에 GDI 기본 유지 | [실지도 벤치](hardware/hardware-acceleration/REAL_MAP_BENCHMARK.md) |
| GPTimer | 전체 guest 처리량 +7.7%, 지도 구간 +0.9%; 체감 개선 미입증 | [실지도 벤치](hardware/hardware-acceleration/REAL_MAP_BENCHMARK.md) |
| 순정 지도 리소스 | 지도와 투사 창은 기존 구조에서 같은 프로세스에 의존한다. 가상폰 투사 구간 지도 swap/복사 0~6회, GPS 재설정 로그 지속, 분리 후 순정 메뉴 응답 확인 | [A 기준 측정](testing/AARE_STOCK_RESOURCE_BASELINE.md) |
| 순정 영상 출력 | 순정 HAL의 UYVY 광고 확인, ARM 메모리 video push 504.58 → 292.90 ms, 실제 표면 조건·후방 점유 미검증 | [영상 출력](testing/AARE_STOCK_RESOURCE_BASELINE.md#순정-영상-출력) |
| UYVY DirectDraw 명세 | CE6 API/호출 계약과 실패 처리 정리. 구현 전, 기본 BGRA/GDI 유지. 활성화 전 caps·CreateSurface·Lock pitch·Flip·카메라 인계 검증 필요 | [구현 명세](android-auto/aare/UYVY_DIRECTDRAW_IMPLEMENTATION_SPEC.md) |
| DSP | DECINIT·DECODE의 556B 입력과 4B 상태, 내장 DSP 실행 이미지와 H.264 디블록 코드 확인. 디코더 등록·기능 비트와 실제 지원은 판별 불가 | [펌웨어 판별](hardware/hardware-acceleration/GD13MY_DSP_PAYLOAD.md) |
| 영상 파이프라인 | 8단계 인벤토리 정리(USB-TLS-AAP-H264-색변환-복사-출력), BGRA 변환 병목 식별 | [파이프라인](android-auto/aare/VIDEO_PIPELINE_INVENTORY.md) |
| H.264 디코더 최적화 | ARM fixture에서 fast-copy 후보 반복 개선 확인, 실기 미검증으로 opt-in 유지; codegen/NEON 기본값 변경 없음 | [최적화 결과](android-auto/aare/H264_OPTIMIZATION_RESULTS.md) |
| 자동 실행 옵션별 실폰 동작 | 두 옵션 ON 검증. USB만 ON, 부팅만 ON, 모두 OFF, 후방카메라 선점 및 비정상 종료 복구 미검증. 약 2초 자동 동의는 v8에 없음 | [실폰 재연결 시험](testing/AARE_PHYSICAL_USB_RECOVERY.md) |
| 티맵 분할 | VideoConfiguration/Insets(미제공) 대조 완료. AARE 1.6.0 기준 `0x8009`는 HU→phone, `0x800A`는 phone→HU로 확인. GD13MY는 margin/insets/ui_config 미전송, 두 경로 모두 미구현, 수신한 `0x8009`는 거부 후 세션 종료. 증상 원인은 UNKNOWN | [티맵 증거](android-auto/aare/TMAP_DISPLAY_EVIDENCE.md), [방향 재확인](android-auto/aare/TMAP_DISPLAY_UPSTREAM_CROSSCHECK.md) |
| 실차 ±5% | 실측 기준 없음 | [가속 인계](hardware/hardware-acceleration/FINAL_HANDOFF.md) |
| 실차 설치 | 승인되지 않음; 복구 경로와 실제 MUSB 동작 미검증 | [실기 점검](android-auto/aare/HARDWARE_READINESS.md), [위험 평가](safety/PHASE6_BRICK_RISK_ASSESSMENT.md) |

이전 순정 Google Android Auto 신뢰 실패와 AARE 등록 인증서 성공은 다른 경로다. 실폰+에뮬레이터 성공은 실차 성공이 아니다. 기존 HARDWARE_READINESS의 자동 연결 설명은 v8 이전 상태이며 최신 자동 실행 상태는 PROGRESS와 FINAL_HANDOFF를 따른다.

2026-11-28 23:52부터 P0 복구 이미지 뷰어에서 AOA 2 전환까지 확인했으나 첫 AAP 버전 요청이 USB I/O 오류로 실패해 `AUTH_COMPLETE` 이전에 멈췄다. 사용자는 폰에서 Google Android Auto의 `통신 오류 16` 화면을 확인했다. v2/OAP 후보도 같은 지점에서 실패했고, 현재 완충 Android 로그에서는 AARE 액티비티가 accessory 이벤트를 받았지만 Google AA는 첫 activity를 띄우지 못했다. v2/OAP 과거 세션의 앱 소유권은 여전히 `UNKNOWN`이다. 2026-11-29에는 과거 수동 성공 이미지도 현재 폰/호스트에서 같은 bulk OUT `[Errno 5]`로 실패했다. Authenticity 자료 차이로 설명되지 않고, 현재 폰/호스트 USB 환경과 재열거 후 descriptor 상태가 남은 차이다. 이 재실행 세션의 AARE/FD 이벤트는 ADB가 device를 보지 못해 `UNKNOWN`이다. 설치 APK filter, 저장 preference, CE→host 오류 경로, 과거 성공 이미지 인증 자료를 진단해 커밋했으며 구현 방향은 상위 판단을 기다린다. manufacturer 후보는 보류하고 재연결·반복 조작을 요청하지 않는다. Google AA 강제 종료·비활성화는 최종 흐름에 포함하지 않는다. [진단 근거](android-auto/aare/USB_OWNERSHIP_DIAGNOSIS_20261129.md#8-과거-성공-이미지를-현재-폰호스트에서-재실행), [자동 연결 작업 상태](android-auto/aare/AARE_AUTO_CONNECT_STATUS.md), [최신 실폰 추적](testing/AARE_PHYSICAL_USB_RECOVERY.md#2026-11-29-과거-수동-성공-이미지-재실행)

사용자 보고: 티맵 분할 화면 차량 아이콘 위치 및 속도계 이상, 체감 성능 부족. 원인 및 수정 여부는 미검증. [다음 작업](NEXT_TASKS.md).

AARE 전용 정리는 복구 커밋과 분리된 소스 정리로 적용했다. Google AA 앱 제어 분기는 코드에 없었고, 레거시 `i30-ca`/`i30-client` 인증 선택기와 순정 메뉴 CA gate, 상태 문구 분기를 제거했다. 검증된 실폰 이미지와 인증서는 재빌드·변경하지 않았다. [AARE 전용 정리](android-auto/aare/AARE_ONLY_RECEIVER_CLEANUP_20261129.md).

2026-11-29 11:21에는 63 B AOA 구성의 두 WinUSB interface가 libusb에서 모두 interface 0으로 매핑되어 ADB 핸들이 AOA bulk에 쓰인 것이 확인됐다. 호스트 전송 어댑터에 AOA 경로 직접 WinUSB 핸들을 적용했고, 11:38 재연결 세션에서 `transport=winusb-direct`로 AAP Version Response → TLS 1.2 상호인증 → `AUTH_COMPLETE` → 서비스 탐색 → H.264 첫 프레임까지 실폰 복구를 VERIFIED했다. 초기 cycle의 `native=121`은 후속 증상이며 단일 폰 측 원인으로 확정하지 않는다. state DB hash는 baseline과 동일했다. [바인딩 진단과 수정](testing/USB_WINUSB_INTERFACE_BINDING_FIX_20261129.md), [작업 카드](testing/AARE_REGRESSION_TASK.md).

2026-11-29 AARE 전용 `2200e25` 재빌드: 신규 `i30usb.dll`/`i30nav.dll`/`i30aa.exe`와 v8 자동 실행 설정 이미지 `build/aare-only-v8-rebuild/gd13my-aare-only.img`를 만들었다. 신규 바이너리 대상 ARM/API 8/8, 단위 36/36 통과. 같은 이미지와 별도 상태 DB로 실폰 뷰어를 실행해 `transport=winusb-direct`, AAP Version Response, TLS 1.2 상호인증, `AUTH_COMPLETE`, 서비스 탐색, H.264 첫 프레임까지 VERIFIED했다. 사용자가 화면에서 확인한 Google AA `통신 오류 16`은 `표시되지 않음`이지만 오류 의미 자체는 UNKNOWN이다. 터치·분리·재연결·시동 재시작·후방카메라는 이번 사용자 범위에서 제외해 미확인이다. [빌드·검증 기록](testing/AARE_ONLY_FIRMWARE_BUILD_VERIFICATION_20261129.md), [작업 카드](testing/AARE_BUILD_TASK.md).

2026-11-29 연결 안정화 후속: 사용자가 기존 인계보다 우선해 지정한 순서(연결 끊김/재연결 개선 → 티맵 화면)로 작업했다. 호스트는 비정상 투사 해제 마커에서 가상 케이블을 세션당 최대 3회 재연결하고, 게스트는 비정상 종료가 남긴 드라이버 등록 키를 재사용하도록 수정했다. 가상폰 재연결 판정에 재인증·재연결 ACK를 포함했다. 기존 성공 이미지는 보존하고 `build/connect-stability-20261129/`와 `build/uiconfig-experiment-20261129/`에 별도 이미지를 만들었다. 단위 114개, ARM/API, 가상폰 재연결(재인증+ACK 포함)이 통과했다. UiConfig는 옵티인 와이어 경로만 이식했고 인셋은 0이며, 실폰 safe area 미측정이라 티맵 증상 해결은 주장하지 않는다. 실폰 재연결·시동·터치·후방카메라는 사용자 승인 대기다. [검증 기록](testing/AARE_CONNECT_STABILITY_VERIFICATION_20261129.md), [작업 카드](testing/AARE_CONNECT_STABILITY_TASK.md).

2026-11-29 TLS 자격 증명 분리 Phase 1: 별도 worktree의 `experiment/tls-credential-separation`에서 로컬 mTLS 시험 프로필만 코드·빌드 옵션으로 분리했다. 기본 AARE 인증 정책과 USB/AOA/AAP/영상 경로는 변경하지 않았고, 자격 증명 생성과 시험 프로필 mTLS 연결은 하지 않았다. 코드 커밋 `5c21644`, 인계 기록 커밋 `f7fdfc6`. 기본 ARM 빌드, 단위 114개(실패 0, skipped 11), ARM/API·정상 TLS·잘못된 pin/인증서 거부·서비스 탐색·영상 회귀가 통과했다. [Phase 1 상태와 Phase 2 인계](testing/TLS_CREDENTIAL_REFACTOR_STATUS.md).
