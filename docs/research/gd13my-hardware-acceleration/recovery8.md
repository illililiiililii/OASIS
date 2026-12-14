# Launch25의 DiskA3 보정 읽기와 레지스트리 영향

2026-12-14 · .061 순정 XIP의 ARM 루틴 6조건 · 독립 복구 HOLD

[이전 Launch60 분석](recovery7.md)과 별도로 [Launch25 시험](../../../tests/ce_recovery_launch25.py)을 추가했다. 순정 ROM SHA-256은 272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e다. 파일과 레지스트리를 전부 메모리 대역으로 제공하고, APP·USB·설치기는 제공하지 않았다. WinCE 인스턴스나 실제 저장장치를 이용하지 않았다.

## 결과

default.hv 0x30e36의 Launch25와 0x30eaa의 Launch100을 읽어 순서가 바뀐 상황도 확인하도록 Launch100을 먼저 열거했다. 마지막 행은 호출 자체는 같은 시작 주소로 하되 열거 응답에서만 Launch25를 생략한 대조군이다. 실제 부팅 시 해당 레코드가 없으면 실행된다는 의미는 없다.

|가상 조건|파일 열기 시도|Sleep 요청 합계|TOUCH 값 쓰기 요청|SignalStarted|
|---|---:|---:|---:|---|
|보정 파일 두 개 존재|1|0 ms|2|25|
|cgf만 존재|2|0 ms|2|25|
|두 파일 모두 없음, 오류 2|2|0 ms|0|25|
|마운트 지연, 세 번째 50 ms 대기 뒤 cgf 성공|5|150 ms|2|25|
|경로 없음, 오류 3 지속|22|1000 ms|0|25|
|파일 없음, Launch25 레코드 생략|2|0 ms|0|없음|

- XIP의 0x11c30 호출 대상을 확인한 뒤 0x11700부터 반환까지 Unicorn에서 실행했다. COREDLL 서수로 매핑한 호출만 대역으로 처리한다. 인식하지 못한 API, 예상 외의 실행 범위, 파일 경로나 열기 모드는 시험을 실패시킨다.
- 0x11758은 DiskA3 System의 calib.bak를 먼저 연다. 실패하면 0x1178c에서 calib.cgf를 시도한다. 경로 없음은 0x117e4 Sleep 이후 0x1180c로 간다. 해당 파일은 모두 GENERIC_READ, 공유 0, OPEN_EXISTING이다. 50 ms는 요청값이고 총 실제 부팅 지연을 나타내지 않는다.
- 0x11924 및 0x119a4에서 길이와 합성 보정 데이터를 읽은 뒤 0x119e8에서 HKLM의 HARDWARE\DEVICEMAP\TOUCH를 연다. 0x11a20의 CalibrationData는 읽은 데이터와 동일한 REG_SZ다. 0x11a68의 CalibCheck는 REG_DWORD 0이다. 0x11a8c에서 0x1157c로 분기한다. 0x115c4의 RegCreateKeyExW는 기존 HKLM init 열기로 모델링했다. 0x11614와 0x11698의 열거, 0x1164c의 Launch 접두사, 0x11660의 파일명 일치, 0x116c0의 숫자 변환을 거쳐 0x116c4가 SignalStarted를 요청했다.

## 안전 판단과 한계

APP이 없어도 이 루틴 자체는 레지스트리에 보정값을 설정할 수 있다. 따라서 향후 독립 복구 매체의 무쓰기 시험에서는 순정 시작 루틴이 요청한 보정값과 복구 검사기·설치기의 쓰기를 호출 주체별로 따로 기록해야 한다. 두 요청이 실제 비휘발성 하이브의 섹터 변경으로 이어지는지, 같은 값 재설정 시 물리 쓰기가 생기는지는 미검증이다. 이 시험에서 디스크 쓰기를 관측했다고 주장하지 않는다.

시험한 경로는 보정과 시작 통지로 끝났다. 보정 파일이 없는 것만으로 셸이나 복구 검사기를 요청하지 않았다. SignalStarted(25)는 UI 준비 또는 검증기 시작 확인으로 사용할 수 없다. 다른 프로세스나 실기 서비스 진입의 가능성은 별도다. 기존 복구 검사기 18건을 반복하지 않았고 변경 후 매체 고정, APP 부재 시 승인된 검사기 호출, 실기 강제 복구 입력은 미해결이다.

## 재현

~~~powershell
. ../Ops/Enter-GD13MY.ps1
$env:PYTHONPATH="$pwd/tools;$pwd/src"
& $env:GD13MY_PYTHON -B tests/ce_recovery_launch25.py D:/gd13my-h264-neon/firmware/extracted/GD13MY/BSP/0002dfc7_kernel
~~~

정상 종료 시 JSON의 sites에는 분석한 함수 범위의 호출 지점, cases에는 조건별 실제 대역 호출과 확인한 경로가 나온다. fs 의존성의 pkg_resources 지원 종료 경고가 있었다.
