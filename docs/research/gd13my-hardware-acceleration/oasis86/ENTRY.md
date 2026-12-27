# .061 순정 Explorer 경계

**가상 CE 확인용이다. 설치·차량 실행 지시가 아니다.** Explorer는 일반 설정의 하위 페이지가 아니다. 관리자 종료 경로에 워치독 중지 요청, AV·내비 등 종료 처리, Explorer 실행이 같이 있다. 창 X로 탐색기만 닫는 것과 차량의 순정 기능 정상화는 다르다. 정비 전원 및 정상 복귀 수단을 먼저 확인해야 한다. 차량에서 움직이거나 후진하거나 경고음에 의존할 수 있는 상황에서는 사용하지 않는다.

## 근거

- [기존 FM 터치 조사](../oasis63/STOCK.md), [관리자 분기](../oasis64/README.md), [자동 기동](../../../testing/GD13MY_READER_ENTRY.md)와 구분한다. .061 UComH_New.exe SHA-256 `be9fbee622233b65a6f6c5775cee98fa93017ccf115ab53beb181a2ca6b3c029`에서 0x199fc WinOff의 uCom 수신, 0x19af0 장치 0x60, 0x19b00 → 0x1b378이 세 전면 키를 판정한다. 상태는 객체 +0x51c. 0x19b10에서 인자 12, 0x19b24에서 객체 0x442f8의 가상 표 0x3bd50 +4 → 0x172ac CStateSystemShutdown::onEntry. 0x175f0의 12 분기 → 0x17764 explorer.exe → 0x177b0. 0x177b8은 성공일 때의 문자열이다. 출력 종료 과정에 물리 워치독이 실제로 어떻게 반응할지는 미확인이다.
- 내비 전면 키 **현위치 → 내비메뉴 두 번 → 목적지 두 번**을 두 세트, 마지막에 **현위치 한 번**. 총 11번이다. 내비게이션의 화면상 즐겨찾기나 FM 모서리 탭이 아니다. 처음 한 번이 더 있는 [국내 2010 모하비 사용자 사례](https://kurapa.com/auto/7430/%EA%B8%B0%EC%95%84%EC%9E%90%EB%8F%99%EC%B0%A8-%EB%AA%A8%ED%95%98%EB%B9%84-%EC%88%9C%EC%A0%95-%EB%84%A4%EB%B9%84-%EB%8F%99%EC%9D%98%ED%95%A8-%EB%B2%84%ED%8A%BC-%EC%95%88%EB%88%8C%EB%A6%B4-%EB%95%8C-%ED%95%B4/)와 비교했다. 상태 1에서 현위치 재입력은 1에 머문다. 사례의 파일 삭제·설정 변경은 적용하지 않는다. 이 사례 자체가 i30 서비스 절차를 보증하지 않는다.
- [순정 ARM 검사](../../../../tests/check86_panel.py)에서 11회·12회 각각 마지막에만 도달했다. 마지막 키 누락과 도중 오입력은 불발. 네 조건 모두 인접한 보정 분기는 불발이다. 코드를 바꾸거나 해당 함수에서 셸을 호출하지 않았다. 다른 조합 탐색·암호 추측·업데이트 조작 금지.
- [모비스 타 기종 조작 설명서](https://www.mobis-as.com/multi-product/FileDown.do?fileId=2VMS1B5K00&ifId=942#page=8)는 키 구분만 참고한다. [유럽 사례](https://www.hyundaiclub.net/viewtopic.php?start=165&t=31620)의 TestMode/MyShell과 [HG 프로젝트](https://github.com/Suoliman/WindowsCE-car-mod)의 전제도 적용하지 않는다. [현대 공식 지원](https://update.hyundai.com/KR/KO/cs/faq/2358)은 표준형 2세대 FAT32 및 단말기 문의처를 안내한다. GD13MY.KOR.SOP.00.061에서 임의 진단 EXE를 시작하는 공식 USB 메뉴나 앱과 독립된 수동 복구를 공개 자료로 확인하지 못했다. 모비스 1588-7278에 AV111A5DG 본체의 서비스 종료·콜드 재기동 및 APP 불능 시 복구 절차를 확인할 수 있다.

## 가상 CE

stock86a · 순정 APP과 가상 MICOM, 기존 뷰어의 내비 시작 및 보정 보조 있음. 설치 USB 없음. 지도 준비 후 첫 버튼 16781893틱, 마지막 18289655틱, 종료 분기 18526925틱, Explorer 성공 로그 18928301틱. 11회 모두 뷰어의 전면 키 경로 사용. 임의 프로세스 호출 없음. [바탕화면](shell.png) 하단을 터치해 [Start → Programs → Windows Explorer](programs.png) → [My Device](device.png)에서 DiskA, DiskA2, DiskA3 확인. DiskB는 이때 연결하지 않았다. [View → Options](options.png)의 숨김·보호 파일과 확장자 숨기기가 모두 켜져 화면상의 파일 부재만으로 install.a 부재를 판정할 수 없다. 대화창 오른쪽이 화면에서 잘리는 현상도 있다. 설정 변경 없이 이 가상 실행을 종료했다.
