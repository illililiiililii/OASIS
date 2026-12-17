# OASIS 순정 부팅: 파티션 오류와 쓰기 경계 독립 대조

기준 Sol `6aabba7`, 2026-12-17 KST. **Launch25와 Launch100은 다르다.** 순정 `default.hv`의 Launch25는 `AVNSysInit.exe`, Launch100은 `AutoStartUp.exe`다. 이번 `OpenPartition` 분기는 Launch100이며 Launch25 자체에서 발생했다고 분류하지 않는다. Launch25의 보정 파일·레지스트리 호출과 SignalStarted는 [기존 시험](recovery8.md)의 범위에 둔다.

## 고정 입력과 호출

입력 `D:/gd13my-h264-neon/firmware/extracted/GD13MY/BSP/0002dfc7_kernel` SHA-256 `272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e`. 원본 `D:/i30_2013/GD13MY/BSP.hdr` 및 `BSP.spd.000`의 kernel 멤버와 관련된 추출본이다. [inventory.tsv](inventory.tsv)의 NK XIP `AutoStartUp.exe` 초기화 섹션 연결 해시는 `0426542256ba7c31ae38db1ed1a4dc78df9190c444bd7a072e7fc767ca4ecda8`, `AVNSysInit.exe`는 `02394b9a9e0ddbe04d7a8c371c58f380b885ee3b31c203ea2a8dfb8af017c414`다. 이들은 압축 원본 파일이나 kernel 전체 해시가 아니다. AutoStartUp 이미지 기준 VA `0x10000`; entry `0x12160` → `0x12188` BL `0x120e8` → `0x1211c` BL `0x11cf8`.

`0x11d08` → `0x11b90`의 `0x11c18` OpenPartition 실패는 `0x11c24` 실패 분기 → `0x11c38` 실패 표시 → `0x11c98` 다음 항목이다. 두 항목을 처리한 후 `0x11cb0` 성공 로그는 조건부이고 `0x11cc0`은 0 반환이다. 호출자는 그 값의 성공 검사를 하지 않고 `0x11d0c` → `0x11894`로 진행해 `GIO1:`를 열고 IOCTL `0x220c0c`를 호출한다. `0x1192c`의 결과가 정확히 1일 때만 `0x11d14`를 지나 강제 분기로 간다. 오류·그 밖의 값은 일반 분기다. 이 IOCTL에 대응하는 실제 버튼·핀이나 승인된 서비스 절차는 확인하지 못했다.

## 이번 ARM 격리 대조

[재현 스크립트](../../../tests/ce_startup_force_boundary.py) · [원본 JSON](terra-startup-force-boundary.json), LF 정규화 SHA-256 `f214e9b5f50dbe77c53b4e9a35e2006b7ad2fb72dd9c07c662d241e0bf6359c4`. 기존 42조건 대조와 달리 `0x11894` 함수 자체의 원래 ARM을 실행하고 GIO 열기·IOCTL만 RAM 대역으로 처리했다. 보정 완료, 파일·프로세스, 저장소 API는 가상 응답이다. 파티션 속성 설정, 복사 성공 가능 지점, EXE 삭제는 **호출 직전 중단**한다. 두 CopyFile 실패는 실패 응답만 공급했으며 어떠한 파일도 쓰지 않았다.

| 합성 API 조건 | 실제 ARM에서 도달한 다음 경계 |
|---|---|
| Part00 열기·조회 성공 | `0x11c6c`에서 기존 속성 `0x10 OR 2`, `0x11c70` SetPartitionAttributes 직전 정지. 강제 입력 검사보다 앞선다. |
| Part00·Part02 열기 실패, GIO IOCTL 성공·값 1 | 2000ms Sleep **요청** 뒤 `0x11d38` DiskB→Temp CopyFileW 직전 정지. 실제 기다림과 복사 없음. |
| 위와 같고 두 CopyFile 실패 응답 | DiskB, DiskA 복사 실패 뒤 `ShellExecuteEx(\\Windows\\explorer.exe)` 요청. Shell 응답도 대역이다. |
| 두 파티션 실패, GIO 값 0, install.a·.up 존재 | `0x11ae0` 기존 UComH EXE DeleteFileW 직전 정지. 이후 이동·설치 결과는 이 실행에서 미관측. |
| 두 파티션 실패, GIO 값 0, 마커 없음, 로더 생성 실패 | 로더 요청 다음 Explorer 요청. |
| 두 파티션 실패, GIO 열기 실패 또는 IOCTL 실패, 로더 생성 성공 | 일반 로더 요청 후 반환. 이 모델에서 Explorer 요청 없음. UI 응답성은 검사하지 않았다. |

위 호출 직전 주소는 **이 분기에서 확인한 API 요청 경계**이지 사용자가 통제할 수 있는 독립 중단점이 아니다. SetPartitionAttributes의 실제 저장장치 효과와 하위 flush, 다른 Launch 프로세스의 레지스트리 기록·WinCE 초기화 쓰기 여부는 범위 밖이다. 특히 파티션 성공일 때 속성 변경 요청은 강제 입력 판정보다 먼저 일어나므로, GIO 확인을 무쓰기 사전 검사로 간주할 수 없다. `OpenPartition` 오류 자체는 파일시스템 전체 마운트 실패나 설치 차단의 증거가 아니다.

재현: 원본 ROM을 건드리지 않는 별도 checkout에 해시 고정 `tools/vendor/wince-decompr/wincedecompr.py`를 준비한 뒤 `PYTHONPATH=src;tools;tests`에서 `python -W ignore -B tests/ce_startup_force_boundary.py D:/gd13my-h264-neon/firmware/extracted/GD13MY/BSP/0002dfc7_kernel`. Unicorn·Capstone 및 기존 파서 의존성이 필요하다. 실제 본체, USB, WinCE 게스트, 매체 쓰기는 사용하지 않았다. AV111A5DG에 적용되는 공식 APP 비의존 서비스 진입 원문은 이번 범위에서 확보하지 못했다. 실기 설치와 RC6는 계속 HOLD다.
