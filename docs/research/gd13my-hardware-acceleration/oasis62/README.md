# OASIS 62 · 개선형 CE와 삼성폰 통합

**62.2 후속 개발** · [개선형의 설정 통합과 가상 CE 화면](integrated/README.md). 홈 제목은 ‘홈’, 설정은 내비설정 → 기타 → 편의 기능에서만 연다. linkH를 포함한 아래 실폰 결과는 변경 전 후보의 기록이다.

**최종 가상 CE·실폰 결합 시험 linkH 통과.** 기존 linkE에서 약 20초에 끊긴 화면 대기를 분리했다. 선택형 idle1은 순정 화면에 23.597 게스트 초 머문 뒤 같은 인증으로 홈에서 복귀하고 정상 종료했다. 음악 중 영상 정체는 남았다. 7회 가운데 linkB·C·F·H 통과, linkD·E·G 실패다. 실기 설치, 물리 DSP 및 원격 실행은 HOLD다.

확대 회귀 142건 통과 후 linkH 기록 검사를 한 건 추가했다. 최종 화면과 세션 기록 검사 9건이 통과했다. 중복 검사를 더해 전체 통과 수로 표기하지 않는다.

기반 16fce86, experiment/native-navy. [실폰·DSP 시험](PHONE.md) · [집계](results.json) · [음향](AUDIO.md) · [35개 기능](FEATURES.md) · [설정](SETTINGS.md) · [AV](AV.md) · [현장](../oasis40/FIELD.md)

## 사용자가 확인할 수 있는 변화

- 개선형 홈의 시스템 정보에서 선택 초기화로 들어가 한 항목을 되돌린다. [가상 CE에서 확인한 동작](SETTINGS.md). 순정 기타 설정과 빠른 설정의 시동 옵션 쓰기를 통일했다.
- 실폰 연결 중 내비 메뉴 키로 AA를 숨기고 현재 위치를 표시한다. 재입력하면 새 화면을 기다린다. 같은 투영 창이 있는 상태에서 실행 함수를 반복 호출해도 수동 AA를 종료시키지 않는다. 홈 버튼은 연결됨, 실행 중, 복귀 가능, 상태 확인을 구별한다. 실제 관측 경로와 남은 실패는 PHONE.md를 따른다.
- DMB 재생기 준비 플래그를 방송 신호로 해석하지 않는다. 무수신인데도 ‘수신 신호 있음’으로 나타난 faceA 관측에 따라 ‘DMB 화면 열기’로 교정했다. 재생기/서비스 준비와 수신은 별도다. 변경 문구의 실방송 회귀는 미확인이다.
- 기존 AV58의 PNG와 순정 비트맵을 개선형에서 재사용했다. 기본형에는 홈·GCF 의존성을 추가하지 않았다. 전면 개편이나 실차 출시 단계는 아니다.

|홈 시안|FM|
|---|---|
|![홈](home.png)|![FM](fm.png)|
|DMB|순정 SOUND 진입|
|![DMB](dmb.png)|![SOUND](sound.png)|
|초기화 확인|초기화 후|
|![초기화 확인](confirm.png)|![선택 적용](after.png)|

## 재현과 범위

- 가상 .061, 기존 PC 부팅 보조, 임시 쓰기 계층, 승인된 시험폰, 엄격한 인증. 도구나 기록을 설치 매체에 넣지 않는다. 가상 MICOM 버튼과 물리 버튼을 구분한다. ACK와 8초 제한은 유지한다.
- `tools/oasis50_live.py --home62 <새 이름>`은 오프라인 CE 후보다. `tools/oasis58_live.py`의 개선형 실폰 분기는 `--product61 home62 --enhanced --trace-primary61 --manual-exit --controls --prompt59 --probe60 --first dsp`를 사용했다. UI 조작에 맞추어 시험한 경로다. 새 이미지의 FM·DMB 전환은 기존 참조 그림으로 인증하지 않는다. 자동 SW 전환을 실행했다고 해석할 수 없다.
- `tools/build_ff10.py`의 compile_test에서 stream23 + strict57 + fusion58/trace58/reclaim59/prompt59/status61/observe61/route62를 사용했다. PC 전용 후보로 분리했으며 배포용 설치기를 생성하지 않았다. [구성 정책](../oasis56/PACKAGES.md)은 그대로다.
- ARM·호스트 회귀는 tests를 PYTHONPATH에 포함해 `python -B -m unittest test_oasis62_backup test_route62 test_startup62 test_oasis62_audio test_oasis62_av test_panel61 test_oasis58 test_oasis60`으로 확인한다. ARM 전환 정책은 64개 조건 조합과 요청 5종을 점검한다. 창 이벤트 통합은 별도의 CE·폰 결과로 판정한다.
- 개선형 GDdNavi.exe 4,648,448 B로 61 대비 +2,048 B. GDdmedia.exe 634,368 B, btHAbigP.exe 646,144 B. i30usb.dll 258,048 B, i30nav.dll 32,768 B. AV GCF 파일 크기 유지. faceB의 홈 시점 116,211,712 B, 설정 재조작 후 116,207,616 B 가용. 전체 게스트 한 페이지 차이로 누수 여부를 확정할 수 없다. 실제 FAT 점유와 설치 피크, GDI·핸들 장시간 추이는 미측정이다.

## 연결 중 홈

[순정 전체 지도](map.png) 왼쪽 위 집 버튼을 누르면 현재 세션에서 아래 화면이 열린다. ‘AA로 복귀’를 선택하면 현재 세션을 유지하고 다시 투영한다. 단기 성공과 장기 유휴·반복 전환 결함은 [실폰 기록](PHONE.md)에서 구분한다.

![실폰 인증을 유지한 채 가상 CE에서 확인한 복귀 버튼](resume.png)

## 회귀와 제한

- 위 회귀 묶음에 test_oasis62_map, test_oasis62_sessions, test_oasis56_idle, test_oasis57, test_oasis59, test_oasis61_field, test_resume61, test_ce_audio_preemption을 추가해 142개를 통과했다. 이 중 세션 검사는 실제로 측정한 수치의 일관성을 검사한다. 불합격 사례를 정상이라고 처리하지 않는 검사도 포함한다.
- GNU ARM의 libc wchar_t 폭 경고와 h264bsd의 POC 인덱스 경고는 계속 출력된다. 확인한 종속 소스는 같은 absFrameNum > 0 분기로 계산과 사용을 제한한다. 기존 원본을 바꾸지 않았고 본 시험의 DSP 처리 경로와 구분한다.
- [링크·화면 자료](PHONE.md)의 linkG부터 별도 `--idle62` 옵션을 사용했다. 61의 마지막 전체 비교 이후 기본형의 새 실폰 시험, 물리 A2DP 가청, 동시 안내·음악과 새 후보의 SW↔DSP 전환은 하지 않았다. 이미 확보한 실험을 새 후보의 통과로 옮겨 적지 않는다.
- 보존한 외부 자료와 [TI USB 대조](../oasis60/SDK.md)에서 실제 HCD 확인과 DSP 버퍼 검증 경계를 재사용했다. 외부 BSP·차량용 네트워크 드라이버를 제품에 교체 적용하지 않았다.
