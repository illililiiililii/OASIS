# OASIS 93 · A011-R15 설치 전 판정

**설치 HOLD.** 2027-01-02 KST. .061에서 순정 관리자 경로로 한 번 설치하고 복원한 PC 시험본이다. 기존 92와 R14 자료는 그대로 둔다. 인증·실폰·물리 DSP·차량·USB 매체 작업은 하지 않았다.

## 실측과 한계

- [이전 비교](../oasis92/REPORT.md)와 같은 지도 준비 후 조건에서 [R15 복원](MatchedA011R15EnhancedUndo26.json)은 2.544434초였다. 순정 2.480408초보다 64ms 길고 R14 첫 복원보다 1.328초 줄었다. R14 두 번째 복원 6.392731초와 RAM 대조 2.560455초는 서로 다른 조건이며 R15 두 번째 복원 결과는 없다.
- [개선형](partial.json)은 2.168335초 첫 영상부터 2.272339초 전경 완성까지 일부만 표시됐다. 세 번째 W1C의 검정 한 픽셀 경계가 불명확하여 8·64쌍 판정은 실패다. 전경 23,223픽셀이 이후 모두 나와도 승인하지 않는다. 순정과 R15 복원도 첫 8쌍 미통과다.
- [정상 복원](restore-retained.json)에서 APP 119→126→119개, 설정 18개 중 GPS 실행 로그만 바뀌고 지도 영역 쓰기 0. 원본 RBMedia 위치를 유지했다. [두 FAT가 같아도](closure.json) 표식 삭제 뒤 미완료인 지점이 설치·복원 각각 11개다. 관리자 .up은 이전 파일과 데이터 체인을 공유한다. 관리자 기동 불능 시 독립 복구를 입증하지 못했다.
- [설치 구간](install-window.json)과 [복원 구간](restore-window.json) 모두 어긋난 의존성이 생길 수 있다. [RAM 순서 비교](order.json)는 설치된 판본에 포함하지 않았다. [후속 계산](repeat-model.json)은 봉인 후 별도 기록이다. 첫 주기 양쪽에서 예측과 실제가 각 21회였다. 복원된 관리자 시작 클러스터는 201645다. 같은 관리자와 해제 순서라면 다음 설치는 19회로 예상한다. 해당 횟수는 전원 차단 허가 또는 2회차 실행 증거가 아니다.
- 격리 AA [후방](aa.json)·[음향 경로](controls.json)·[FM 및 DMB](tuner.json)에서 각 42장과 동일 세션 복귀를 확인했다. RAM에서 125개를 유지하고 임시 실험 수신기로 가상 상대와 통신했다. 2244는 1742 기준 예상 외 시계 차이 7장으로 전체 화면 비교 실패다. 실제 차량·상용 앱·실물 출력·USB 재연결을 증명하지 않는다. [ARM AAC](aac.json)와 [SOUND 정책](sound.json)은 별도 시험이며 편의 기능은 9/35를 유지한다.

## 재확인

[외부 검산값과 시험 목록](receipt.json) · [패키지 구분](bundle.json) · [의존성](contract.json)

PC의 `OASIS93_FIELD_PC-HOLD` 아래 `00_종합보고.md`에 가상 CE 화면과 01~09 역할을 정리했다. 각 판본의 지도 파일은 기존 읽기 전용 원본과 하드링크를 공유한다. 덮어쓰거나 속성을 변경하지 않는다. 보관 폴더 루트에서 아래와 같이 확인한다.

```powershell
python -E -B -S -X utf8 .\verify.py a194cb5565240cf816c3e241e1845fdede8f6dc35e75da437d65cd3a75c7e4e2
```

아래는 저장소 루트의 기존 개발 환경 전용이다. 가상 CE를 새로 부팅하지 않는다. 정상 종료한 가상 시험 기록을 보존하고, 경로가 같은 루트 미추적 파일을 불러오지 않도록 tools·tests·src 순서를 우선한다.

```powershell
$py = "$env:LOCALAPPDATA\i30-phase2-venv\Scripts\python.exe"
$env:PYTHONDONTWRITEBYTECODE = '1'
. ..\Ops\Enter-GD13MY.ps1
$env:PYTHONPATH = "$PWD\tools;$PWD\tests;$PWD\src;$PWD\..\Workspace\astra89\numeric89;$env:PYTHONPATH"
$env:PYTHONUTF8 = '1'
& $py -B -P tests/check_oasis93_bundle.py
& $py -B -P tests/check_oasis93_completion.py
& $py -B -P tests/check_oasis93_repeat.py
```

회귀는 37개 모듈 232건과 별도 배치 모듈 3건을 통과했다. ARM 시험 링크에 기존 wchar_t 크기 경고가 남아 있다. 전체 프로젝트 전수 통과로 확대하지 않는다. 현장 분석은 키트의 07 도구를 저장소 없이 실행해 합성 G1~G4, 중복 수집 차단, 사본 불일치, 단일 표식 중단 및 AA 중단 후 재접속을 대조했다. 분석 성공 시에도 설치 HOLD다.
