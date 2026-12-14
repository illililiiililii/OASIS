# mspart의 실제 쓰기 거부 분기와 강제 진입 재시도

[recovery9](recovery9.md)에서 AutoStartUp의 속성 설정 실패 뒤에도 후속 실행 요청이 나가는 것을 확인했다. 이번에는 [ce_recovery10.py](../../../tests/ce_recovery10.py)로 같은 순정 .061 ROM에서 mspart.dll까지 추출해 파티션의 메모리 속성과 요청 전달 여부를 확인했다. 파일과 장치의 실제 쓰기는 없다. 독립 복구 P0 및 실기 HOLD를 유지한다.

~~~powershell
. ../Ops/Enter-GD13MY.ps1
$env:PYTHONPATH="$pwd/tools;$pwd/src"
$res = & $env:GD13MY_PYTHON -B tests/ce_recovery10.py D:/gd13my-h264-neon/firmware/extracted/GD13MY/BSP/0002dfc7_kernel
if ($LASTEXITCODE) { throw 'ARM protection check failed' }
$res | ConvertFrom-Json | Select-Object boundary_and_io_cases,forwarded_first,incomplete_or_stale_rejections
~~~

ROM SHA-256 `272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e`. Unicorn으로 메모리에 올린 각 순정 진입점과 하위 ARM 분기를 실행한다. mspart의 네 export와 COREDLL import 4개를 대조한다. 문자열 비교·복사, 하위 DeviceIoControl, GetLastError는 대역이다. 가상 SG 요청은 한 섹터용이고 경계 초과 대조에만 두 섹터 길이를 주었다. 하위 장치 호출 대상은 메모리 기록기뿐이다.

## 실제 분기

mspart.dll 기준 주소 0xc0340000, 아래 숫자는 RVA다.

- PD_OpenPartition 0x1a6c, PD_SetPartitionAttrs 0x2504 및 PD_GetPartitionInfo 0x2804는 0x3a00에서 저장소 +0x40부터 파티션 이름을 비교한다. 0x253c에서 지정한 속성을 파티션 +0x60에 기록한다. 초기 속성 0, 2, 0x10, 0x12, 0x80, 0x82에 각각 2를 OR한 결과를 대조했다. 설정 호출 중 합성 데이터 영역에서 관찰한 ARM 쓰기는 그 위치의 4바이트 한 번뿐이었다. 조회 시 0x2880–0x2884에서 +0x60으로 전달했다. AutoStartUp의 API 구조체 +0x120과 PD 내부 구조체 +0x60 사이 FSDMGR 변환은 재현하지 않았다.
- PD_DeviceIoControl 0x207c에서 일반·구형 읽기 요청은 0x1ab4, 쓰기 요청은 0x1bf4로 분기했다. 범위 초과는 양쪽 모두 오류 9로 끝났다. 유효 범위의 쓰기는 0x1c54–0x1c60에서 속성 마스크 2가 있으면 오류 5로 거부되고 아래 장치 호출은 0건이다. 같은 조건의 읽기는 하위 대역까지 도달한다.
- 하위 대역에서 관측한 섹터는 상대 섹터에 파티션 시작을 더한 값이고 반환 시 요청의 상대 섹터가 복원됐다. 하위 실패 시 일반 요청과 구형 요청이 각각 한 번씩 도달한 뒤 합성 오류 1117이 반환됐다. 상위에 구형 요청을 제공한 경우도 동일했다. 초기 속성 6종 × 요청 4종 × 경계·실패 4조건으로 96건을 확인했다.
- 이 범위에서 속성 비트에 실제 거부 효과가 있다. 실제 매체의 초기값, 부팅 간 유지, 다른 IOCTL이나 물리 디스크 계층의 보호, 삭제·생성·포맷·MBR 제어, 캐시된 파일 쓰기까지 일반화할 수 없다. 속성 실패가 곧 실제 쓰기 또는 손상을 의미하지 않는다.

## APP 없는 합성 시작과 재시도

[기존 시작 대역](../../../tests/ce_recovery_startup9.py)의 두 파티션 초기값 0x10, 0x82를 적용했다. 각 파티션은 동일한 합성 형상으로 분리 모델링했다. AutoStartUp에서 성공 응답을 받은 설정 요청만 mspart에 재생하고 속성 재조회와 요청 결과를 대조했다. 설정 실패 시 기존 값 유지, 후속 직접 요청 시 파티션 접근 가능을 가정했다. 저장소를 계속 열 수 없는 실제 상황과는 구별한다.

|첫 시작 조건|건수|Part00 하위 쓰기 전달|두 파티션의 보호 근거 충족|
|---|---:|---:|---:|
|양쪽 성공|2|0|2|
|Part00 성공, Part02 단계 실패|6|0|0|
|Part00 단계 실패|24|24|0|
|저장소 열기 실패|2|2|0|

일반·강제 분기 합산이다. Part02의 기존 0x82는 설정 오류와 무관하게 시험한 쓰기를 거부했다. 별도 재시작 34회에서 합성 오류를 제거하고 초기 상태부터 새로 실행하자 두 파티션 모두 쓰기를 거부했다. 이 수치는 합성 분기별 건수이며 실기 확률이나 실제 재복구 성공 횟수가 아니다.

`require_protection`은 이 오프라인 대역의 요청 순서·성공 여부·양쪽 재조회 값 전부가 맞아야 다음 검증 단계의 근거로 인정한다. 누락·순서 변경·중복·상태 불일치 12건을 추가 거부했다. 순정 AutoStartUp에 차단 코드가 삽입된 것은 아니다.

별도 4조건에서 강제 판정 참, 복사 성공 대역 뒤 Temp의 AVNRecovery와 Explorer의 실행 요청을 모두 실패시켰다. 다음 시작에서 강제 입력이 없으면 Explorer만 요청했다. 강제 입력을 다시 준 경우에만 Temp 경로를 다시 요청했고 실패하면 Explorer를 요청했다. APP 소실만으로 독립 자동 복구가 재요청된다는 근거는 없다. 실제 입력 매핑, 사전검사 선행 보장, 매체 불변성, 전원 중단 후 재복구 및 파티션 형상 보존은 계속 미확인이다.
