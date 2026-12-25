# 84 · 미디어 정보

순정 내비설정 → 기타 → 편의 기능 → 시작 및 연결 → 연결 관리 → 미디어 접근 및 소리 선호. 기존 5행과 하단 갱신 영역을 유지했다. 마지막 홈 소스와 재생 상태를 한 줄에 모으고, 음악 출력 설정과 Wave 장치의 현재 점유를 서로 다른 행으로 옮겼다. 설정을 표시하는 행은 읽기 전용이다. 사용자가 설정을 바꾸려면 기존 시작 및 연결 탭을 사용한다.

|화면|확인한 조작|검증 경계|
|---|---|---|
|[개선형 31](bluetooth.png)|route84a. USB→Bluetooth→USB, 갱신, 뒤로, 재진입, 저장 원장 복원|가상 CE의 실제 설정. 변경 영역 (594,361,699,378), 12쌍 일치. 음향 장치 미점유와 실제 가청 여부는 다름|
|[시험용 32](held.png)|states84a. AA 대기→준비→해제→점유→해제, DSP·SW 두 주기|가상 CE에 이벤트 주입. 15~25번 11장, 이전 기준과 제목·점유·재생·동작 영역 대조. 실폰 아님|
|홈 미디어 제어|양쪽 모두 83의 recheck83 AV 포함|연결 기기 없이 직접 재생 토글은 ARM 검증까지. 3번의 다른 소스 직접 선택은 남음|

`python -B tools/oasis84_route.py route84a`와 `states84a`를 실행한 결과다. 재실행 시 새로운 태그를 쓴다. 31은 GDdNavi 6204416B, GDdmedia 634368B, BT 646144B로 30과 동일. 32는 내비만 512B 증가한 시험용이다. 신규 이미지 리소스나 타이머를 추가하지 않았다. 30의 해시를 재확인했다.

기본형 pre84base와 개선형 pre84home63에서 PC DSP·borrow83·sat84 조합 해시 및 이미지 재독 통과. 31의 세 파일 합계 7484928B. `--paired84`는 31만 선택하며 preflight만 허용한다. 실제 CE의 31·32 화면 시험은 통합 음향 스트림 시험과 구분한다.

```
python -B tools/oasis58_live.py --preflight --name pre84home63 --first dsp --prompt59 --probe60 --product61 home63 --enhanced --paired84 --trace-primary61 --manual-exit --controls --stage64 late71 --independent69 --lc78 --sat84 --prefix81 --borrow83 --ddi76
```
