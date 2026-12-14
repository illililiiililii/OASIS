# 독립 복구 검사기의 ARM 종료 검사와 순정 Launch60

2026-12-14 · 168a8bf 이후 추가 시험 · 실기 HOLD

## 마지막 재검사

[기존 격리 시험](follow-up.md)에서 x64에서만 도달했던 마지막 단계를 [ARM 단위 시험](../../../tests/ce_recovery_final_arm.py)으로 분리했다. 로컬 검증 트리 57개, 2,678,807,408 B를 고정 매니페스트의 길이와 SHA-256으로 PC에서 전부 대조했다. 기존 빌드 도구의 constants를 통해 OEM CRC 및 MD5 자료와 APP 구조를 사용했다. 시험 입력은 매체 사본의 로컬 폴더다.

- ce_recovery_reader.c의 verify 안에서 마지막 seen 초기화부터 종료까지를 그대로 추출한다. LF 기준 블록 SHA-256 1b85f61fdaac7639d192f38025ef54bcbea133dd135f36835c188b61a6ec255a. 기존 inventory, scan_file, BearSSL과 같은 CRC 표 초기화 코드를 링크한다. 57개 열린 핸들을 가정하고 7개 조회 API만 대역으로 둔다. 임시 ARM ELF를 Unicorn Cortex-A8에서 실행한 후 정리한다. OEM 실행 코드 및 검사기 PE 수정은 없다.
- 기본 검사와 수동 목록 검사에서 각 10건을 확인했다. 정상 입력은 57개 크기를 모두 다시 확인했다. model.bin 59 B, APP.hdr 10,192 B, install.exe 346,112 B 합계 356,363 B를 되감고 다시 읽었다. 기본 종료 블록 반환 0, 수동 목록 반환 10이다. 두 경우 모두 설치 승인을 뜻하지 않는다.
- 경로 누락, 중복 열거, 마지막 파일 길이 상위 워드 변경, APP 페이로드 길이 변경, 헤더 되감기 실패, 헤더 단축 읽기, 모델·헤더·설치기 각각의 마지막 바이트 변조 등 9개 장애를 각 모드에 주입했다. 18건 모두 코드 6으로 거부했다. 모든 디렉터리 검색 핸들이 닫혔다. GNU 링크의 newlib 메모리 함수 wchar_t 폭 경고가 남는다.
- ARM에서 전체 2.68 GB 검사나 119개 압축 해제부터 이 블록까지 연속 실행한 결과는 아니다. 검사 종료 이후 매체 변경, 같은 길이의 비대상 파일 변경, 실제 CE 캐시·마운트와 설치기 재열기는 이 단위 시험에서 검증하지 않는다.

## APP 바깥 순정 서비스 경로

[기존 진입점 조사](../../testing/GD13MY_READER_ENTRY.md)에서 확인한 Launch60에 대해 [추가 정적 시험](../../../tests/ce_recovery_final_services.py)으로 .061 ROM SHA-256을 고정하고 XIP 섹션과 COREDLL 서수, ARM 분기 23개, 호출 11곳, 문자열 포인터 4개를 대조했다. 장치나 서비스를 실행하지 않았다.

- default.hv 0x30f7a의 servicesStart.exe는 0x113b0과 0x113e8에서 HKLM Services의 BusName을 조회한다. 조회 성공 및 형식 1일 때 0x1144c의 ActivateDeviceEx, 열기·조회 실패 또는 형식 불일치일 때 0x1145c의 ActivateDevice로 간다. 두 경로 모두 Services 문자열을 인수로 사용한다. 명령행 값이 없으면 0x11474의 60으로 SignalStarted를 호출하는 코드가 있다.
- 하이브 0x1f0c6에 BusName 값 services, 0x1f0fe에 Dll 값 ServicesEnum.dll을 확인했다. 이어지는 범위의 Dll 값은 timesvc.dll, OBEXSrVr.dll, dcomssd.dll, lpcd.dll이다. 이 인접성만으로 모든 하위 키와 실기 서비스 목록을 확정하지 않는다.
- ServicesEnum.dll의 0xc02b1868에 RegEnumKeyExW 호출이 있다. 0xc02b2464의 Entry 조회 도우미 반환이 0이면 0xc02b24fc를 거쳐 0xc02b2514 ActivateDeviceEx로 간다. 다른 분기는 Dll을 조회하고 플래그 조건을 거쳐 0xc02b24a4 LoadLibraryW 또는 0xc02b24ac LoadDriver, 0xc02b24c0 GetProcAddressW, 0xc02b24e0 간접 호출에 이른다.
- 이 증거는 등록된 서비스 초기화와 일치한다. 일반 USB의 검사기 실행이나 UI 응답 실패 판정을 수행하는 승인된 경로는 확인되지 않았다. 레지스트리와 드라이버를 개조하지 않았다. 모든 동적 서비스와 가변 하이브의 동작까지 배제할 수 없다. 기존 셸 진입 가능성은 여전히 순정 로더 실패 조건과 물리적 조작 가능성에 의존한다.

## 재현

```powershell
. ../Ops/Enter-GD13MY.ps1
$py=$env:GD13MY_PYTHON
$env:PYTHONPATH="$pwd/tools;$pwd/src"
$i=(Get-Content ../Reports/renew-27-media-index.json|ConvertFrom-Json).independent_recovery
& $py -B tests/ce_recovery_final_arm.py --manifest $i.manifest --tree $i.tree --gcc $env:GD13MY_HOME_CC --bearssl ../Workspace/work/renew-26-rear-nav-check/dependencies/bearssl-0.6 --zlib "$env:LOCALAPPDATA/i30-phase0-tools/ghidra_12.2_PUBLIC/Ghidra/Features/Decompiler/src/decompile/zlib"
& $py -B tests/ce_recovery_final_services.py D:/gd13my-h264-neon/firmware/extracted/GD13MY/BSP/0002dfc7_kernel
```

로컬 결과는 Workspace/accel7/recovery-final.jsonl 및 launch60.json에 보존했다.
