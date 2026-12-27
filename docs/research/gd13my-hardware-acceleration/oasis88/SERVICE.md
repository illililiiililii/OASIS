# GD13MY .061 순정 셸 진입 후의 복귀 경계

## 새로 실행한 코드

[검사 코드](../../../../tests/check88_exit.py)와 [4개 ARM 기록](exit.json)에서 원본 uComH_New.exe와 동일 ROM의 COREDLL 내보내기 표를 교차 대조했다. 실차나 PC에서 프로세스 종료 API를 호출하지 않았다.

- 이전의 [전면 키 입력 및 창 닫기](../oasis87/ENTRY.md)에서 관찰한 시스템 종료 상태의 Explorer 분기 0x17764부터 ARM 명령을 실행했다. 셸 생성은 성공과 실패, 기존 관리 객체의 핸들은 0과 0x1111로 나눈 실험이다. 성공 때 새 PROCESS_INFORMATION에는 다른 식별값을 넣었다.
- 0x177b0의 thunk 0x38588은 COREDLL #493 CreateProcessW다. 0x177b8 이후 성공 로그만 조건부다. 0x147c8에서 기존 객체 +0x500 값이 있으면 #553 CloseHandle로 넘긴다. 이 지점에서 새 Explorer 프로세스 핸들을 기다리거나 다시 AV를 실행하지 않는다.
- 네 실행 모두 0x177d4 → 0x385d8 → #544 TerminateProcess로 진입했다. 순정 COREDLL의 RVA 0x19718과 0x164b8 핸들 해석 경로를 실제 실행해 0x1974c 시스템 호출 직전 인수 0x42와 100을 확인했다. 첫 인수는 이번에 생성한 셸 핸들에서 읽은 값이 아니다. 이 실험은 시스템 호출 성공, 커널의 대상 판정이나 물리 워치독 재개를 입증하지 않는다.
- 앞선 가상 CE의 File → Close 후 FM·현위치 불응은 단순히 폴더 창을 한 개 더 닫으면 해결된다고 볼 근거가 없다. Explorer 생성 실패도 자동으로 관리 화면으로 돌아간다고 가정할 수 없다. 관리자 수동 실행, 강제 재시작, 설치 플래그 조작은 적용하지 않았다.

## 제조사 근거와 현장 판단

|경로|확인한 범위|남은 제약|
|---|---|---|
|전원 노브·ACC|[2013년 내수 설명서 A5MS1CKR10](https://www.mobis-as.com/multi-product/FileDown.do?fileId=A5MS1CKR10&ifId=254) PDF 24~25, 296~297. AV111A5DG·AV210A5DG, 일반 켜기와 끄기, 초기화 주의|절전·전원 유지 여부는 본체에서 확인해야 한다. 가상 시동 종료는 시험 종료다.|
|RESET|외부 버튼의 초기화와 설정 손실 주의는 [모비스 원본과 기종별 대조](../oasis87/SOURCES.md) 참고|.061에서 이 버튼의 전기적 범위와 펌웨어 재실행 경로는 확인되지 않았다. 일반 Explorer 복귀 절차로 채택하지 않는다.|
|새 커널|독립 volatile journal 재부팅으로 설치 전후 APP 파일을 재독했다.|전원 단절·잔류 쓰기·차량 MICOM과 절전 복귀는 재현하지 않는다.|
|업데이트 및 복원|[현대차 종료 공지](https://update.hyundai.com/KR/KO/updateNoticeView/bWj0vy)는 GD i30 2013을 표준형 2세대 종료 대상에 포함한다. 기한은 2024년 12월 31일이다.|현장 재다운로드를 전제로 삼지 않는다. 서비스 종료 사실만으로 정비 수단의 존재나 부재를 단정하지 않는다.|

국내 사례와 해외 사례를 구분했다. [2010 모하비 사용자 기록](https://kurapa.com/auto/7430/%EA%B8%B0%EC%95%84%EC%9E%90%EB%8F%99%EC%B0%A8-%EB%AA%A8%ED%95%98%EB%B9%84-%EC%88%9C%EC%A0%95-%EB%84%A4%EB%B9%84-%EB%8F%99%EC%9D%98%ED%95%A8-%EB%B2%84%ED%8A%BC-%EC%95%88%EB%88%8C%EB%A6%B4-%EB%95%8C-%ED%95%B4/)은 전면 키 조사 배경이다. [미국 9C1 정비 공지](https://static.nhtsa.gov/odi/tsbs/2025/MC-11018575-0001.pdf#page=1)는 Bluelink 서비스 관련 핀홀 리셋이고 [유럽 Connect-S 안내](https://ownersmanual.hyundai.com/ivi/Connect-S/AVNT/EUR/English/010_Troubleshooting_8.html)도 다른 플랫폼이다. 어느 쪽도 GD13MY 내수형의 APP·관리자 동시 장애 시 USB에서 독립 부팅한다는 근거를 제공하지 않는다. 국내외 공개 검색에서 이 동시 장애에 적용할 제조사 절차를 찾지 못했다.

[현대차 단말기 문의](https://update.hyundai.com/KR/KO/cs)의 모비스 1588-7278 또는 [AVN 지정 정비 네트워크](https://www.mobis-as.com/multi_prod_as_center.do)에 명판과 .061 버전을 제시해 전원·워치독을 정상화하는 공식 방법, 관리자 미실행 시 접수·복구 가능 여부와 설정 손실 범위를 확인한다. 문의나 예약은 대행하지 않았다.
