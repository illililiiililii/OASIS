# RC3 저장장치 검사기와 복구 범위

실기 **HOLD**. RC2의 파티션 유지 일반 복원 방식은 그대로 유지한다. 이 문서의 수치는 보존한 RC2 1회차를 PC에서 읽기 전용으로 재구성한 대조 결과다. 새 WinCE 부팅, 기존 5회 복원 반복, 매체 기록은 수행하지 않았다. RC3의 별도 결과를 판정할 때 아래 명령의 엄격 모드를 적용한다.

## 검사 범위 보완

- 기존 geometry 검사의 FAT 두 사본 일치와 Application 디렉터리 체인만으로는 두 사본에 동시에 남은 미소유 클러스터를 검출할 수 없다. `verify_gd13my_rc3_storage.py`는 해시로 고정한 합성 DiskA 전체를 RAM에서 갱신한다. FAT 사본 전체의 바이트 일치, 예약 항목, 패딩을 확인한 뒤 공통 FAT의 루트부터 모든 디렉터리와 파일 체인을 추적한다. 클러스터 공유·순환·경계 초과·길이 오류·미소유 할당을 거부한다. 디렉터리 끝 표시 이후에도 해당 체인의 할당은 소유한 것으로 센다.
- 순정과 후보의 APP.hdr 및 APP.spd.000 해시를 먼저 대조한다. 실제 파일 경로를 대소문자 구별 없이 비교하고, 압축 해제한 파일별 SHA-256까지 대조한다. 준비 단계에만 값 01인 한 바이트 install.a를 허용한다. 이 검사는 합성 FAT32 전용이며 WinCE 복구 코드에 포함되지 않는다.
- 공통 `validate_stage`는 단계별 OEM 흐름과 순서, 준비 UI 명령 존재, 가상 USB 프로필, USB 없이 메뉴 렌더링, 이전 단계 섹터 수, 기록 성공 횟수, 오류 카운터, 수집된 직렬 로그의 쓰기 실패를 대조한다. MBR·예약부·지도·세 보호 구간·적용 중 설정 쓰기·콜드 부팅 중 APP 쓰기를 거부한다. 보고 범위의 각 LBA와 516바이트 저널 레코드를 일대일 대조한다.
- 저널은 최종 섹터별 덮어쓰기 결과다. 모든 요청의 시간순 기록이나 전원 차단 내구성을 증명하지 않는다. 합성 설정 파티션은 쓰기 범위와 저널을 검증한다. 개별 설정값 보존은 별도 기능 시험이 필요하다. 이전 저널 주입 여부는 섹터 수만으로 고유하게 식별할 수 없으므로 실행 인자의 경로·순서와 원본 저널 해시도 함께 보존한다. 최초 산출 해시를 신뢰 가능한 위치에 고정한 뒤 재대조해야 자료 교체를 식별할 수 있다.

## 보존 자료 재검증

`C:/Users/Admin/astra27/rc28b/run`의 단계별 보고서·직렬 로그와 저널 4개를 사용했다. SHA-256 묶음은 `fe54eb22f6ec39dbb5753e38272160953abfd1d29e0df4ca786f2eee1e7c8e22`다. 두 콜드 부팅에는 저널이 없어 보고 범위만 검토했다. 첫 콜드 부팅의 설정 쓰기 1129섹터는 복원 준비에 계승되지 않았다. 이 예외는 고정된 RC2 묶음에만 `--rc2-history`로 허용한다.

| 단계 | APP 파일 | 소유 클러스터 | 미소유 | 변경 섹터 APP / 지도 / 설정 |
|---|---:|---:|---:|---|
| 순정 시작 | 119 | 322418 | 0 | — |
| 설치 준비 | 119 | 322419 | 0 | 4 / 0 / 10318 |
| 설치 적용 | 123 | 324667 | 0 | 330810 / 0 / 0 |
| 설치 후 콜드 | — | — | — | 0 / 0 / 1129 |
| 복원 준비 | 123 | 324668 | 0 | 4 / 0 / 9983 |
| 복원 적용 | 119 | 322419 | 0 | 328548 / 0 / 0 |
| 복원 후 콜드 | — | — | — | 0 / 0 / 895 |

다섯 시점 모두 FAT 두 사본이 동일했다. 순정 복원 후 남은 한 클러스터는 Application 디렉터리 체인 4 → 322421에 속한다. 119개 파일은 순정과 일치하나 전체 디스크는 초기 상태와 해시가 다르다. 설치 후 compact SHA-256 `9e427a9fdedfa306dfafe087ab500a22b4e87c4d498bb657a779f7f99e16f697`은 별도 candidate.img와 일치했다. 복원 후 compact 값은 `70fe4d3e149312554eb3041efa362e2f5e3d23a969e9a3c9acdcfe2dfafecf57`이다.

설치 준비와 복원 준비 직렬 로그에 각각 10595311, 10693257바이트 잘림이 있다. 모든 단계의 보존 로그에 OpenPartition 오류 2가 두 번씩 있다. 쓰기 범위 준수와 부팅 시 보호 속성 재적용 성공은 별개다. [선행 형상 조사](GD13MY_RC28_GEOMETRY.md)의 실기 보류 조건을 유지한다.

## RC3 실행 기록 요구 사항

기존 OEM 호출의 두 cold 단계에도 각각 해당 폴더의 `writes.bin`을 `--ram-journal`로 저장한다. rollback-prepare부터는 fresh-prepare, apply, cold-candidate 순서로 각 저널을 `--update-journal`로 물려주고 이후 각 단계에서 직전 저널까지 누적한다. `--settings-journal`로 대체하지 않는다. 여섯 단계의 저널이 모두 있어야 엄격 검사를 통과한다. 아래의 후보 경로와 두 해시는 고정된 빌드 기록에서 지정한다.

```powershell
$env:PYTHONPATH='tools;src'
$py="$env:LOCALAPPDATA/i30-phase2-venv/Scripts/python.exe"
$a='C:/Users/Admin/astra27'
& $py tools/verify_gd13my_rc3_storage.py "$a/geometry/stock-guarded.img" "$a/rc3/run" "$bundle/USB/GD13MY" D:/i30_2013/GD13MY --expected-header $headerSha --expected-payload $payloadSha
& $py -m unittest discover -s tests -p test_gd13my_rc3_storage.py
```

재검증 시 `--expected-evidence`에 최초 승인된 evidence_sha256을 준다. RC1·RC2 고정 자료에 대한 기존 verify 함수 통과, 신규 단위 시험 11개와 PC 사전 검사 시험 5개 통과를 확인했다.

## 독립 복구의 남은 P0

1. 과거 followup/missing.img를 읽어 보니 Application 111개만 빠졌다. 순정 Model.bin 59바이트와 Shared의 DLL 7개가 원본과 일치한다. missing-recovery-cut의 마지막 TFAT16 루트에도 INSTALL.A, MODEL.BIN, Application이 존재한다. retry는 9430섹터를 계승했다. 두 기록 모두 공식 APP 119개 전체 누락에서 복구에 진입한 증거로 쓸 수 없다.
2. 가상 강제 진입 시 위 두 저널의 MBR 첫 항목은 시작 1, 길이 524287 → 524286이었다. 순정 강제 경로는 일반 복원의 format 설정 검사 전에 포맷 분기로 진입한다. [파티션 계산 조사](GD13MY_GEOMETRY_AUDIT.md)와 일치한다. 보정값이나 드라이버 패치를 적용하지 않는다. 실제 저장소 프로필·MBR·BPB·속성과 승인된 서비스 입력이 확인될 때까지 강제 진입을 배포하지 않는다.
3. AVNRecovery.exe의 정적 수입은 COREDLL.dll, install.exe는 COREDLL.dll과 FATUTIL.dll이다. Shared DLL을 정적으로 수입하지 않는다는 사실만으로 동적 의존성이나 실기 진입을 보장할 수 없다. 현재 ce_recovery_reader.c는 DiskA의 Model.bin을 검사한다. 이 파일도 소실되면 본체를 식별할 독립 근거가 없다. 수동 매체 목록 검사는 일치해도 종료값 10으로 보류한다.
4. WinCE 검사기는 검사 중 열린 파일들을 종료 시 닫는다. 그 뒤 순정 설치기의 재열기와 매체 교체를 통제할 수 없다. PC CheckedImage의 64KiB 단위 재검사는 같은 객체를 통해 읽는 동안만 적용된다. 순정 설치기의 소비 시점까지 동일 매체를 보장할 수단, APP 밖의 승인된 실행점, 실제 UI 응답과 일시 지연을 구분하는 판정 및 전원 차단 후 재시도 억제가 모두 확인되기 전까지 무인 복구를 활성화하지 않는다.

## APP 119개 전체 누락 추가 실험

2026-12-13 KST. `tools/build_gd13my_empty_control.py`로 과거 followup/missing.img의 해시를 고정했다. 새 폴더의 별도 FAT32 사본에 부트 정보와 두 FAT의 예약·루트 엔트리만 유지하고 실제 빈 루트와 두 사본을 확인했다. SHA-256 `5ad63aef8d7df29cd2cad1c02687894db471437f40e8430089895edd7052423d`. Model.bin, Shared, Application, INSTALL.A가 전부 없고 선행 복구 저널은 0섹터다.

로컬 `C:/Users/Admin/astra27/rc3/empty`의 recovery.json, audit.json, boot.json을 대조했다. PC의 --recovery-preflight로 고정 이미지 `d23bfd6ff3976f6f53b0d834764beef3ea54919520899374866d5d3f0a79e60c`의 56개 파일, 공식 119개를 확인했다. verify_gd13my_fat16_profile.py의 가상 강제 입력 및 시험용 FormatFatVersion=16을 사용했다. 순정 모델·MICOM 검사, CRC, 헤더 MD5와 강제 포맷 분기를 거쳐 전체 적용이 완료됐다. 저널 `c38d7bcb6d1d527b60b63cb6081f17146104741d8d2ca427d3bed77de716f682`은 322928섹터다. audit_gd13my_fat16_recovery.py에서 두 FAT 일치, 양쪽에서 119개 일치, 소유 클러스터 20235개, 마커 제거와 로더 경로를 확인했다. 그 저널로 USB 없는 콜드 부팅을 수행해 순정 메뉴까지 확인했다. 이때 DiskA 0, 지도 0, DiskA3 1335섹터를 기록했다.

**강제 경로는 P0**. TFAT16 재생성으로 첫 파티션 시작 LBA 1, 길이 524287이 됐다. MBR과 moviDisk의 첫 검사 구간 4098~4113 전부에 0이 아닌 데이터가 남았다. ASR IAMH 파일의 클러스터 238, 239와 겹쳤다. 나머지 두 검사 구간은 저널에서 발견되지 않았다. [기존 조사](GD13MY_ASTRA_DISK.md)와 일치한다. 최종 저널로 물리 기기의 보호 속성, 요청 단위나 쓰기 성공을 보장할 수 없다.

순정 강제 실행은 이 PC 구성에서 DiskA 파일 없이 가능했다. 가상 입력 및 시험용 프로필 설정이 필요했다. 네이티브 검사기가 직접 선행한 자동 복구가 아니다. PC 독립 복구 성공과 본체의 안전한 독립 진입은 별도다. APP 밖에 승인된 실행점과 본체 식별 근거를 확보하지 못했으므로 자동 복구와 비상 매체 배포를 보류한다.
