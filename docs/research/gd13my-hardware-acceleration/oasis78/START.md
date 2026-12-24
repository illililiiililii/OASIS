# 78 · 현장 시작 순서

**오늘 허용된 범위는 PC 준비까지다.** USB 작성·연결·실행은 별도 승인 후 단계별로 진행한다. 실기 설치, 물리 DSP, 원격 실행은 HOLD다. [77 원 절차와 중단 조건](../oasis77/FIELD77.md) 및 [키트 해시](../oasis77/kit.json)를 그대로 사용한다.

1. 정차, 전원 유지와 복구 담당자, .061 식별, 순정 부팅·경고음·화면·후방 기준, 실제 본체에서 검증한 독립 Explorer 진입과 정상 복귀를 **매체 없이** 먼저 확인한다. 설치 대기·부팅 이상·시동 후 후방 해제 지연·경고음 이상 또는 DiskA 루트 install.a 부재 확인 불가 시 중단한다. 마커 삭제, 비상 모드와 설정 변경은 하지 않는다.
2. 준비물은 Windows PC, 진단 전용 빈 매체와 SW 전용 빈 매체 각 하나, 현장 기록 수단이다. 복원·설치 매체와 구분한다. PC에서 아래 첫 세 줄로 로컬 원본만 점검할 수 있다. 선택 옵션 --maps는 읽기 전용 지도 3그룹 9경로의 링크·해시도 확인한다.
3. USB 작성 승인 후 Gate0/USB 아래 OASIS43 폴더 하나만 해당 USB 루트에 복사한다. 빈 FAT32 단일 MBR 파티션, 32 KiB 할당 단위 및 여유 4 MiB 이상은 현 키트 검사 조건이다. 포맷이나 강제 삭제를 하지 않는다. PC에서 안전 제거·재연결 후 매체 문자를 확인하고 아래 네 번째 줄의 X를 바꿔 검사한다. 숨김 항목 포함 추가 파일, 설치 트리거, 해시·볼륨 불일치나 판독 오류는 중단이다.
4. 연결 및 실행 승인 후 정상 순정에서 단일 포트에 진단 매체만 연결한다. 업데이트 안내·포트 재설정·전원 불안정·후방·경고·입력 이상 시 중단한다. 이미 쓰기 중이면 강제 제거·전원 차단 금지. Explorer에서 `\DiskB\OASIS43\gate0_probe.exe` 한 번만 실행한다. 종료 및 쓰기 완료를 확인하고 정상 복귀 후 회수한다.
5. PC에서 두 빈 로컬 폴더에 gate0_probe.log를 각각 독립 복사해 마지막 줄로 판독한다. 원본에는 쓰지 않는다. 종료 코드 3은 install.a 존재 또는 조회 불가, 2는 검토 필요, 1은 판독 실패다. **0이어도 수동 검토가 필요하다.** APP 119개와 추가 파일, RBMedia 해시·실제 배치, UComH, UTC·RAM·여유 공간, 전원·복구 경로를 따로 확인한다. 가상 설치 순증 1667072 B는 실물 공간 승인 기준으로 쓸 수 없다.

```powershell
Set-Location D:\GD13MY-Dev-Interim\Repo
. ..\Ops\Enter-GD13MY.ps1
& $env:GD13MY_PYTHON -B tools/oasis78_preflight.py
.\tools\oasis77_usb.ps1 Gate0 X
& $env:GD13MY_PYTHON -B tools/oasis77_field.py review D:\Gate77\A D:\Gate77\B
```

SW 비교는 진단 결과 검토와 별도 승인 후 SW/USB의 OASIS43만 별도 매체에 사용한다. 위 검사 프로필은 SW, 실행 파일은 sw_decode_bench.exe, 회수 파일은 sw_decode_bench.log, 판독은 review-sw와 서로 다른 두 SW 폴더다. 한 GOP, 두 디코더와 기존·개선 변환 비교만 수행한다. 실제 LCD 출력이나 DSP를 사용하지 않는다.

## PC 통신 조건

`tools/oasis78_usb.py D:/i30_2013/GD13MY`는 .061 BSP와 default.hv 해시를 확인하고 Drivers 키 0x71f에서 하위 키·형제·값 연결을 따라간다. 기본 선택은 USB/FunctionDrivers의 DefaultClientDriver = Serial_Class다.

|등록|구성|VID/PID|
|---|---|---|
|Serial_Class|serialusbfn.dll, USBFNS1:, COM, USB Cable:, 하위 클래스·프로토콜 FF/FF|045E/00CE|
|USBSER_Class|serialusbfn.dll, USBFNS2:, COM|045E/0079|
|RNDIS|rndisfn.dll|045E/0301|

PDCI는 ISP1582Function.dll, UFN, EndpointCount 7이다. MUSBOTG의 HCD는 musbhcd.dll이다. 이 값은 출고 등록 정보다. 실제 부팅 중 선택, 배선, PC의 COM 번호·RNDIS 네트워크·ActiveSync 연결은 입증하지 않는다. 일반 USB A–A 직결, VBUS 병렬 연결, 클라이언트 전환, 페어링과 임의 실행은 하지 않는다. 서비스용 장치 단자와 전기적 역할이 확인되고 별도 승인된 경우에만 PC 열거 전후를 비교한다. `tools/oasis77_link.ps1`은 PC의 범용 후보 ID와 클래스별 개수만 읽는다. 일치해도 장치 신원을 보증하지 않는다. 이 PC는 후보 3종과 동기화 서비스가 모두 0개였다. 현 상태에서는 독립 실행과 로그 수동 회수만 준비했다.
