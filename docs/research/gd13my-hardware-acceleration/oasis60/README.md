# OASIS 60 · 전송 분리와 제품 정보

기준 81caa6197a40cf6375b8050aeca2460a90fd2f9e. [전송·실폰](PHONE.md) · [실행 집계](results.json) · [DSP·ARM](DSP.md) · [TI·CERF·HG 확보 경로와 라이선스](SDK.md) · [35개 기능](FEATURES.md) · [현장](../oasis40/FIELD.md)

## 적용 판단

1. 실제 GD HCD의 단축 IN 완료 여부를 설치 전 확인한다. HG 사례를 단서로 .061의 기존 가상 보정을 관찰 전용으로 바꾸자 첫 302/512 B에서 추가 수신을 기다렸고 인증이 완료되지 않았다. 이 PC 조건을 실차 결함으로 확정하거나 순정 모듈에 변경하지 않았다.
2. 59 pauseK는 조립 중, 60 pauseB는 다음 영상 시작 전에도 정체했다. 64 KiB 선읽기는 음악 중 74.222초 공백을 해소하지 못했다. USB 음악 채널을 광고하지 않는 별도 후보 guideD에서 앱 재생 표시·터치·정지·정상 종료, 호스트 영상 조각 최대 4.535초, USB 음악 0. A2DP 출력은 미확인이라 기본 채택하지 않는다. Windows 수신 사전 검사에서 열거 1, 활성 1, 활성·페어링 동시 충족 0. 페어링 상태가 실제로 확인되는 시험폰이 필요하다. 장치명은 수집 결과에 남기지 않는다.
3. PC DSP→SW→DSP 자동 전환은 운영자 입력 없이 성공했다. AAC 두 번째 재합류와 DSP 정상 종료를 같은 실행에서 입증하지 못했다. 음향 공백과 영상 공백은 별개로 계측한다. 다음에 포커스 철회 중 DATA와 유효 음악 ACK를 같은 세션별로 집계한다. 기존 ACK와 보호 시간은 유지했다.
4. [59 후방 대조](../oasis59/REVERSE.md)에서 같은 미연결 입력 경로의 실패가 일관되게 재현되지 않았다. 이번 가상 제품 정보 위 후방 선점과 실폰 fifoA 복귀는 각각 통과했으나 iPod 선점, 부분 지도 잔류, CE 유휴 정지를 종결하지 않는다. 순정 관리자·복구·설치 연구는 재개하지 않았다.

## 개선형 home60

실폰 4회는 home59, 아래는 폰 없는 별도 home60 전체 CE 부팅이다. 화면용 60.1은 독립 개발 버전이다. 순정 모델·업데이트 버전·설치 검사·지도 정보는 바꾸지 않았다. 기본형은 순정 화면을 유지한다. 현재 화면은 개선형 PC 후보 한정이며 [무료 구성 원칙](../oasis56/PACKAGES.md)을 따른다.

[시스템 정보](system.png) → [제품 정보](product.png). 연결 관리에서 OASIS 명칭, 개발 빌드, 구성, 기반 .061, 가용 메모리를 조회한다. 영상 가속은 AA 대기 또는 확인 중만 표시한다. SW/DSP 실제 표시 소스는 현재 PC 로그로만 확인 가능하다. 기본형 표시, 새 공조·전화·BT·USB 화면, 동적 홈 연결과 활성 디코더 연결은 남아 있다.

- uiE에서 영문 양끝이 잘려 2행 수정 후 uiF 재부팅. GDdNavi.exe 4,643,328 B, SHA-256 dd7abe882de09ef192499cbfc0e8a604ec0122b8f08e6d348418e54f8c04db73. 미디어·BT 기존 구성. 제품 정보 전환 시 패널 76,068픽셀 차이, 지도·헤더·하단 바로가기 0.
- 제품 정보에서 후방 영상 번호가 바뀌는 것을 확인 후 해제 및 홈 복귀. 시스템↔제품 12왕복, 패널 기준 픽셀 24회 일치. 첫 진입 이후 반복 중 가용 RAM 표본 116,158,464 B. guest_stopped. GDI·스레드·장시간 누수나 설치 중 최고 점유를 확인한 결과는 아니다.
- D 가용 약 22.44 → 22.09 GiB. astra60 파일 길이 합 약 314 MB, TI 하위 약 252 MB. 삭제·프로그램 제거·재부팅 없음. 기존 후보, A009, Gate 0 보존. A010과 배포기 동결, NEON 종료, 실기 설치 및 물리 DSP HOLD.

## 재현

저장소 환경의 Python 및 tests 모듈 경로, $w=Workspace/astra60, $sdk=$w/ti, $j=이 문서 디렉터리. 실폰 자료와 CE 이미지는 비공개다. 기존 103개 회귀 통과, 완료·LCD 판정 추가 후 관련 18개 통과(기존 16개 중복). 도구 체인 wchar_t 크기 경고 잔존.

```powershell
& $py -B -m unittest test_oasis57 test_oasis58 test_oasis59 test_oasis60 test_gd13my_peripherals.HostMusbTests test_ce_audio_preemption
& $py -B tools/oasis58_review.py $w/fifoA $w/pauseB $w/stockC $w/guideD
& $py -B tools/oasis60_station.py --lcd $j/system.png $j/product.png
powershell.exe -NonInteractive -NoProfile -ExecutionPolicy RemoteSigned -File tools/oasis60_audio_sources.ps1
```

오프라인 CE 실행은 tools/oasis50_live.py --home60 및 새 실행 이름을 쓴다. 연결 관리 → 시스템 정보 → 제품 정보의 가상 터치 좌표는 (241,30), (584,320), (640,114), 돌아가기 (640,317)이다.
