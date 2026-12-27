# OASIS 87 · GD 내수형 근거와 정비 문의

## 기종부터 대조

[현대모비스 매뉴얼 검색](https://www.mobis-as.com/multi_prod_manual.do)에서 현대 → i30 → 내수 → 표준 네비게이션으로 찾았다. PC 보관본은 astra87에 두었다. 공개 열람 자료이며 재배포용 진단 키트에는 포함하지 않는다. 파일 바이트와 SHA-256은 개발 PC 수신본의 재검사용이다.

|연식·제조사 원본|확인한 부분|길이와 SHA-256|
|---|---|---|
|[2013 A5MS1CKR10](https://www.mobis-as.com/multi-product/FileDown.do?fileId=A5MS1CKR10&ifId=254)|PDF 296~297, 책 8-2~3. 800×480, AV111A5DG와 AV210A5DG를 모두 명시. 이 중 어느 본체이며 어떤 소프트웨어가 들어 있는지 명판·버전으로 별도 확인|72,055,334 B · `856947cf2d329ec492d0fcf827d37faff9c492160d44de316e35578357a56d53`|
|[2014 A5MS1CKR20](https://www.mobis-as.com/multi-product/FileDown.do?fileId=A5MS1CKR20&ifId=253)|PDF 23·283. 초기화 주의와 AV210A5DG 확인. 2013년 AV111A5DG 전용 복귀 절차로 전용할 근거 없음|110,056,345 B · `6104256c5301fe7b90c3312c348e069d2d3f2ce885bf071daec8d1756f79c844`|

2013년판에서 현장에 직접 필요한 부분

- PDF 17·19의 전면 사진과 버튼 설명으로 현위치·목적지·내비메뉴의 위치를 대조한다. 전원·음량 노브와 RESET은 다르다.
- PDF 24~25의 일반 시동 및 종료는 ACC/ON, 이전 소스, FM1과 0.8초 이상 전원 조작을 설명한다. 초기화는 프리셋, 음향·표시 설정에 영향을 줄 수 있다. Explorer 뒤 RESET을 일상적 복귀 시험으로 쓰지 않는다.
- PDF 39의 GPS 수신 및 수동 설정은 사용자 시계다. 그 화면만으로 TLS가 사용하는 UTC, 시간대 부호, 전원 차단 후 RTC 보존을 입증하지 못한다.
- PDF 294가 설명하는 R 진입·해제, 가이드와 경고문을 각각 살핀다. 검정·부분 표시가 허용되는 시간 수치나 진단상 예외 규정은 여기서 확인되지 않는다.
- PDF 300~301과 [공식 AVN 서비스망](https://www.mobis-as.com/multi_prod_as_center.do)에서 고장 상담과 정비처를 확인할 수 있다. [문의처](https://www.mobis-as.com/faqLoad.do) 1588-7278. [현대차 업데이트 종료 공지](https://update.hyundai.com/KR/KO/updateNoticeView/bWj0vy)는 지도 업데이트 범위다. 부품·재기록 서비스 제공 여부는 해당 센터에 확인해야 한다.

## 독립 복구의 판정 경계

제조사 자료에서 정상 PWR 종료와 현장 고장 상담 경로는 확인했다. Explorer 뒤 워치독 복원 버튼, APP과 관리자가 모두 죽은 경우의 고객용 재설치 수단, 동일 버전 APP만 따로 복구해 준다는 보장은 확인하지 못했다. 86의 [정비 확인서](../oasis86/service.html)에 명판과 센터 답변을 남긴다. APP과 관리자를 각각 시작할 수 없을 때도 **부팅 이전** 접근이 가능한지, USB나 서비스 장비가 필요한지, 파티션 재구성 여부, 기존 설정 보존, 동일 모델 복구 이미지 보유를 별도로 확인한다.

한글 모델명·영문 WinCE/Gen2·중문 起亚K5 原厂导航·러시아어 восстановление Hyundai i30 등으로 조사했다. 같은 연식에도 형식이 다르다. [중국 K5 개조 사례](https://club.autohome.com.cn/bbs/threadowner/496b72b5f0ecded5/73028849-1.html)는 2016년 K5, [HG 개조 코드](https://github.com/Suoliman/WindowsCE-car-mod)는 다른 보드다. XDA·러시아권 및 해외 LG/별도 D-Audio 복구 사례에서 국내 GD13MY .061의 양쪽 APP 부재를 충족하는 제조사 복구 근거를 찾지 못했다. 타 기종 암호·파일·업데이트 순서는 채택하지 않았다.

## 업데이트 연한과 진단 매체

[현대차 종료 공지](https://update.hyundai.com/KR/KO/updateNoticeView/bWj0vy)는 i30 2013을 포함하는 표준형 2세대 GD를 명시하고 2024년 12월 31일까지의 업데이트 제공을 공지했다. 모비스 1588-7278, 현대오토에버 1577-5159가 병기돼 있다. 일반 업데이트 종료가 정비용 재기록 지원 종료를 의미하지는 않는다. 이 방문에서는 현장 다운로드를 전제로 하지 않는다.

신규 D의 헤더 확인에는 [Microsoft CreateFileW의 볼륨 접근 제약](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew)과 [FileX User Guide의 Hidden Sectors 설명](https://download.microsoft.com/download/2/c/b/2cb3177a-fe68-4fd6-8d62-9411fb341982/Azure_RTOS_FileX_User_Guide.pdf#page=38)을 참고했다. 이 프로젝트가 선택한 매체 형상은 모든 FAT32 장치의 성립 조건이 아니다.

## 북미 현대차 정비 공문에서 구분한 두 방식

NHTSA 공개 원본을 별도로 내려받아 문서 종료와 파일 해시를 확인했다. 현장 매체에 넣지 않는다.

- [HMA 14-01-050, 2014년 11월, PDF 7~10면](https://static.nhtsa.gov/odi/tsbs/2014/SB-10060615-2273.pdf#page=7). 미국 딜러용 Elantra MD 절차는 동작 중인 순정 설정에서 대상 버전을 확인한 뒤 전용 갱신 SD로 교체한다. 해당 카드의 자동 시작과 재부팅 후 버전 재확인이 명시돼 있다. GD .061의 USB와 플랫폼·사양이 다르고, APP 불능 상태의 시작 동작은 확인되지 않는다. 자동 인식만으로 부트 이전 복구 수단으로 분류하지 않는다. 4,100,420 B · `6f70574c7273ff5624b576614cdd389b1decfdf7142463ee75cdd16ce0515d0e`.
- [HMA 21-01-080H, 2021년 12월, PDF 11~12면](https://static.nhtsa.gov/odi/tsbs/2021/MC-10206363-0001.pdf#page=11). 북미 AVN 4.0의 USIM 정보 정비에서 Recovery라는 이름의 SD가 나온다. 절차 D의 본체 설정·시스템 정보와 화면의 갱신 확인이 선행된다. 여기서 말하는 복구는 메뉴가 죽은 2세대 기기의 독립 복구와 다르다. 1,624,669 B · `19a398dd5f77b5dc838ec29281537b835f0cb10879526cfa54cd177d35dcee75`.

.061에서는 실제 가상 관리자 부재 부팅과 [마커가 사라지는 순서](CYCLE.md)를 적용 기준으로 삼는다. 서비스센터에 '복구 USB가 있다'는 답만 받았을 때도 화면 메뉴 또는 관리자의 매체 감지가 반드시 필요한 절차인지와, 기동 불가 상태에서 장비로 별도 재기록 가능한지를 구분해 확인한다.
