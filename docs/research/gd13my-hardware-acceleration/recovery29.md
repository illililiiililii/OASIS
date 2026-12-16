# OASIS 29 독립 복구 매체의 마지막 재검사

187d106 이후 선택형 진단이다. 수동 모드는 모든 파일이 일치해도 10(HOLD)을 반환한다. 설치 호출은 없다.

기존 [종료 검사](recovery7.md)는 열린 57개 파일의 크기를 대조하고 3개만 다시 해시했다. 빌드 옵션 `--rehash-all`은 최종 검사에서 **기존 핸들 57개 전부**를 되감아 다시 읽고 고정된 SHA-256과 해당 OEM CRC·MD5를 검사한다. 이어 디렉터리와 핸들 크기를 다시 검사한다. 추가 읽기는 2,678,451,045바이트다. 스캔 도중 먼저 읽은 데이터가 동일 길이로 다시 바뀌거나 CE 캐시가 오래된 데이터를 반환하면 놓칠 수 있다. 핸들 해제 후 설치기 재열기와 매체 교체, 독립 기동, FAT 손상 복구는 미해결이다. 실제 USB·본체·WinCE 사용 없음.

- x64 MSVC 수동 모드로 PC에 보존한 57개 2,678,807,408바이트의 검사를 두 번 실행했다. 정상 입력은 10, 최종 common/map.spd.001의 마지막 바이트를 읽은 직후 메모리에서만 뒤집은 입력은 6이었다. Scan 110040바이트. 실행본 SHA-256 156d1939a10388b9b3be93a48460d1048845cabf10fd44f4b36e071c515cca10.
- [ARM 종료 블록](recovery29-arm.jsonl) 14건. PC에서 원본 전체 해시를 먼저 확인한 뒤, ARM ELF 전용으로 57개 파일의 앞부분 합계 424979바이트와 재계산한 기대값을 사용했다. 실제 헤더·설치기 길이를 유지하고 페이로드는 65537바이트로 두어 읽기 경계를 넘겼다. 일반/수동 각 정상 1건(0/10)과 세 파일 동일 길이 변조, 재열거 후 크기 변경, 되감기 실패, 짧은 읽기 각 거부(6). 무옵션 원본 ARM 회귀 20건도 통과했다. API는 대역이다.
- 수동 ARM CE PE 컴파일과 import 검사 통과. SHA-256 4b826e307999308df02b012b8fd8be438beb9c99077ba16ec1a1ddc261f57ea3. newlib 메모리 함수 wchar_t 4/2 경고가 남았다. 기동 및 장시간 읽기는 미검증이다. 실행 파일은 저장소에 넣지 않았다.

## 재현

기본 저장소에서 x64 VS 개발자 PowerShell을 사용한다. 출력 경로는 신규 폴더로 정한다. 아래 명령은 설치 작업을 수행하지 않는다.

```powershell
. ../Ops/Enter-GD13MY.ps1
$env:PYTHONPATH="tools;src;tests"
$i=(Get-Content ../Reports/renew-27-media-index.json|ConvertFrom-Json).independent_recovery
$a=@('--manifest',$i.manifest,'--tree',$i.tree,'--gcc',$env:GD13MY_HOME_CC,'--bearssl','../Workspace/work/renew-26-rear-nav-check/dependencies/bearssl-0.6','--zlib',"$env:LOCALAPPDATA/i30-phase0-tools/ghidra_12.2_PUBLIC/Ghidra/Features/Decompiler/src/decompile/zlib")
$py=$env:GD13MY_PYTHON
& $py tests/ce_recovery_final_arm.py @a
& $py tests/ce_recovery_final_arm.py @a --rehash-all
& $py tools/build_ce_recovery_reader.py @a --manual-inventory --rehash-all --host --output ../Workspace/recovery29-control
foreach ($f in 0,29) {
    & ../Workspace/recovery29-control/host-inventory.exe $i.tree ignore $f
    Write-Output $LASTEXITCODE
}
& $py tools/build_ce_recovery_reader.py @a --manual-inventory --rehash-all --rom ../Tools/phase1-rom.json --output ../Workspace/recovery29-arm
```

## OASIS 29 · APP 없는 순정 탐색기에서 수동 검사

[실행별 근거와 SHA-256](oasis29/explorer.json) · [실행기](../../../tools/oasis29_explorer.py) · [판정](../../../tests/oasis_explorer29_results.py)

- 빈 DiskA는 순정 APP 119개를 모두 확인한 뒤 폐기용 사본의 파일과 디렉터리만 파일시스템으로 제거했다. MBR과 파티션은 보존했다. 다시 열어 파일과 하위 디렉터리가 없고 소유 클러스터는 루트 하나임을 확인했다. 이전 삭제 순서에서 항목 12개가 남은 사본은 폐기 대상으로 제외했다.
- WinCE 순정 런처에서 UComH_New.EXE 오류 2 뒤 보정과 바탕화면 진입. 시작 → Programs → Windows Explorer → DiskB → CHECK.EXE에서 File → Open으로 실행했다. 실제 기기에서 이 화면이 열리는지는 알 수 없다. 강제 복구 입력, 자동 실행, OEM 설치, APP 주입을 쓰지 않았다.
- 가상 매체 루트에는 진단 EXE와 USB 하위 폴더만 있다. 진단 대상 57개는 복사본이며 59바이트 Model.bin 마지막 한 바이트만 변경하여 크기 검사 이후의 거부를 시험했다. ARM 진단기 SHA-256 c69ed84892192b367690d56079bdee9bfcbe4d59a3c3c2048f95e3643360e6cb. 해당 매체는 설치 금지다.
- 3·4는 과거 축소 배치 시험 자료에서 로더 실행 실패 후 각각 두 번 본문 검사 거부. APP 0개 증거에는 포함하지 않는다. 7은 축소 MBR과 원본 크기 사본 조합을 준비 단계에서 거부했다.
- APP 없는 5·6은 각각 시간표 입력과 수동 입력이다. MMC 쓰기 보호 거절 1회, 변경 0섹터. 탐색기 대기 중 진단기 진입을 관측하지 못했다. 10은 같은 사본에서 별도 신호 관찰만 하고 종료했다. CMD24 LBA 7999505 직후 CSRE=0, IE=ISE=0x10330033, 응답 0x04000900 읽기 두 번과 STAT=1 읽기 45번. 초기 표본에서 CERR 조건이 없었다. 거부와 대기의 직접적인 인과관계는 미확정이다. 다음 계측은 긴 구간의 DATA·PSTATE·리셋·IRQ 전이 및 호출 PC가 필요하다.
- APP 없는 8·9는 동일한 사본에서 설정 파티션만 RAM 쓰기 허용. 5와 8은 같은 입력 시간표, 9는 직접 터치로 확인했다. 부팅 중 DiskA3의 CMD24 다섯 번, 서로 다른 네 섹터 변경. DiskA와 지도에 변경 없음. 두 부팅에서 각각 두 번 본문 검사 단계 거부와 HOLD 확인. **독립 수동 검사기 진입과 손상 거부**까지만 성립한다. 설정 RAM 변경이 있으므로 전체 무기록으로 판정하지 않는다. 검사 종료 뒤의 매체 고정, 실제 장치의 셸 진입, 전원 중단 시 원복, 무인 복구는 미확인이다.

재현은 격리된 새 Workspace/oasis29에서 위 ARM 빌드 출력을 oasis29/reader로 지정한다. 도구와 ROM을 고정하고 기존 작업 디렉터리를 덮어쓰지 않는다. tools/oasis29_empty.py 이후 tools/oasis29_explorer.py에 순서대로 2(음성 매체 준비), 5, 8을 각각 단일 인자로 준다. 2는 실행 후 panel.txt에서 stop으로 종료하며 최초 파일 준비 중 변경 감지 시 원본 대조가 끝나기 전 실행하지 않는다. 6·9는 별도 UI 입력, 10은 초기 신호 관찰 후 stop이다. 원본 runN.json은 stdout, explorer-N은 해당 실행의 로그 폴더다. tests/oasis_explorer29_results.py는 기존 보존 실행 전체를 대조한다.

[가상 USB 메모리](oasis29/memory.json)에서 이전 매핑 방식과 단일 핸들 방식의 58파일 전체 검증 및 임의·경계 읽기 해시가 일치했다. 호스트 최대 작업 집합은 2,774,380,544 → 94,310,400바이트였다. 임의 읽기는 약 5.66 → 14.14ms로 느려졌다. 각 1회이며 WinCE RAM, 실물 매체 성능, 물리 캐시 우회와 무관하다.

## OASIS 29 · 전원 중단 뒤 복구 가능성 분리

[모델](../../../tools/oasis29_shadow.py)은 불변 바이트열을 받아 사설 메모리에서만 계산한다. 쓰기 API, 실기 설치 경로 및 부팅 연동은 없다. 순정 기준은 검증된 compact 이미지의 DiskA 전체 SHA-256 f9adfafa29ceb4b35027e522b1919ffcaba3ddf75942b374096f6b440464b022이다. 손상 볼륨의 FAT 해석에 의존하지 않는다. 주소 순서·길이·체크포인트 해시·전체 예상 결과를 먼저 검사하며 예약 영역 변경, 잘린 기록과 잘못된 대상을 거부한다.

1. [쓰기 범위를 미리 아는 대조](oasis29/undo.json). tests/oasis_shadow29.py는 PC26의 6780개 완료 기록 전체를 사용해 원본 175659섹터(인덱스 포함 90640044바이트)를 보존했다. 3147·3554·3555·6779·6780 직후와 4629의 앞 843섹터만 반영한 가정, 총 6가지. 복구 도중 재중단 8개 조건 후 각각 기준 해시와 일치했다. 4629 부분 기록은 실제 컨트롤러 관측이 아니다. 원본 묶음의 1바이트 오염·마지막 레코드 삭제·대상 불일치·잘못된 목표 해시도 거부했다.
2. [사후 차이 계산](oasis29/restart.json). tests/oasis_restart29.py는 3555, 공간 부족 27C, 복구 중단 8, 반환 후 콜드 부팅의 손상 상태를 입력으로 구성했다. 복구 계획은 쓰기 이력 없이 전체 순정 사본과 비교했다. 달랐던 섹터는 각각 70644, 127165, 127150, 128192개다. 절반에서 끊고 이전 계획을 버린 뒤 다시 계산해 4건 모두 원본과 완전히 일치했다. 최초 탐색 때 수집한 손상 및 재중단 해시를 기록으로 고정하여 별도 재실행한 JSON도 일치했다.
3. [정상 FAT·불완전 APP](oasis29/app.json). tests/oasis_app29.py는 파일 0개(루트 1개 소유)와 uComH_New.exe 1바이트 오염(322418개 소유)을 모두 파일 계층에서 거부했다. 고정 해시를 서로 바꾼 음성 대조도 거부했다. 변경된 5064섹터 및 1섹터를 사설 메모리에서 원래 값으로 돌린 뒤 각각 공식 APP 119개 전부와 FAT를 재검증했다.

재현은 프로젝트 Python과 PYTHONPATH=tools;src;tests로 위 세 스크립트를 각각 실행한다. 변경 후 현재 해시를 스스로 신뢰하면 다른 장치도 통과할 수 있다. 실험의 고정 해시는 장치 식별·세션·백업 세대 인증을 대체하지 않는다. 외부 독립 실행 주체와 신뢰점, 본체별 원본 보존, 매체 고정, 파티션 형상 확인, 실제 MMC 완료·flush·재읽기 및 설정 보존이 필요하다. 이 실험은 DiskA3를 복구하거나 사용자 설정을 덮지 않는다. 실물에 섹터를 직접 기록하는 방식은 승인하지 않는다.

## OASIS 29 · 정상 대조 실행 조건

- 11번 준비 중 신규 복사본에서 Windows 변경 알림이 발생하여 실행을 거부했다. 12번은 독립 목록과 실제 57개 해시, 별도 CHECK.EXE를 재비교해 검사에 진입했다. 4MiB UART 한도로는 전체 로그가 잘릴 가능성이 높아 패널에서 정상 종료했다. 두 실행 모두 정상 대조 통과로 세지 않는다.
- tools/oasis29_explorer.py 13은 같은 읽기 공유·변경 감시·전체 해시 대조를 유지하고 APP 없는 사본에서 한 번만 실행한다. 정상 가상 USB 목록 8dac8a6f0370472da2f7566ae53b444f026e7f3379c4c1c8f743671225759a70. 루트의 진단기와 USB 아래 순정 57개를 분리한다. 설정 파티션 RAM만 허용하고 DiskA·지도는 읽기 전용이다. 장시간 수동 검사에 한해 관찰기 한도 14400초, UART 상한 64MiB. 종료 문구를 받으면 패널 종료를 요청한다.
- Workspace/oasis29/explorer-13/oem.serial.log를 확인한다. 결과 판정에는 실행 프로세스의 정상 종료, run13.err 확인 및 tests/oasis_inventory29.py 13을 모두 요구한다. 거부·시간 초과·기록 잘림·추가 변경이면 HOLD를 유지한다. 검사기가 두 번의 전체 내용 검사와 마지막 열거를 마쳐도 실제 장치 식별과 독립 복원을 증명하지 않는다. tests.test_oasis29_inventory는 판독기 음성 대조용이다.
