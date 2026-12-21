# .061 설치기와 복구 자료

[세 파일의 전체 변경 행](restore.diff) · [SHA-256, CRC, ARM 분기, 57개 출처와 해시](restore.json) · [현장 제한](../oasis40/FIELD.md)

`python tools/gates44_restore.py`는 원본과 PC 매체 트리를 읽고 고정된 순정 install.exe의 일부 함수를 Unicorn에서 실행한다. 파일·경로·문자열·UI 경계는 대역이다. 실제 파일 오류를 발생시키거나 설치기를 부팅하지 않았다. Ghidra에서 확인한 조건을 Capstone의 ARM 분기와 대조했다. 주소는 .061 install.exe VA다. 검증 대상 install.exe SHA-256은 `cfe2ea0e84f2bc4fce518315e7e432a89321e2935bc413b0bcaef6774735272a`다.

## 복구 범위

- `D:\i30_2013` 배포본과 `normal_restore` PC 트리는 44개씩이다. 41개는 바이트 동일하다. GD13MY/install.ini 2497→2811 B에서 BSP·ACC·MAP·MICOM 설치를 끄고 APP·ACC·MAP format을 0으로 바꿨다. APP 설치는 유지한다. 추가된 del은 NAVI의 본체 인증서와 키 PEM 두 파일, i30aa.exe·i30ddraw.dll·i30nav.dll·i30usb.dll을 대상으로 한다. 실행하면 기존 사용자 PEM도 지울 수 있다. DER·예외 파일은 이 목록으로 제거되지 않는다. 실제 인증 자료를 수정하지 않았다.
- install.crc 1107 B는 본문 CRC da46babf→9aca293a 및 INI 길이·CRC fe08fa3f→64a01023을 반영한다. i30_2013.ver 2215→2216 B는 두 메타 파일의 CRC·크기 필드를 갱신한다. 모델 버전 상승은 없다. 순정 APP 페이로드와 동일해도 이 매체는 PC 재구성본이다.
- `independent_recovery`는 기존 44개 위치 중 순정 동일 41개와 별도 설정 3개, GD13MY 파일을 루트에도 둔 12개(순정 동일 10개와 이 구성의 INI·CRC), 3072 B TFAT16.exe 한 개다. 57개를 고정 매니페스트와 다시 해시 대조했다. 루트 중복은 하위 파일과 일치한다. 비상용 INI는 APP만 선택하고 format·partitioning·reset mode·new ui는 0이다. [TFAT16](../../../testing/GD13MY_TFAT16_SERVICE_FOLLOWUP.md)은 포맷 프로필을 바꾸는 별도 정비 도구다. 순정 배포물이나 읽기 전용 진단에 포함되지 않는다.
- 주 복구 후보는 **정상 경로의 무포맷 APP 복원**이다. 로더·업데이트 UI, 전원, 쓰기 범위, 사용자 데이터 보호, 동일 버전 허용이 확인된 경우에만 별도 검토한다. [기존 A009 PC 복원](../oasis42/audit.json)의 준비/적용/콜드 단계에서 파티션 0·1·2의 기록 섹터는 각각 4/0/10005, 173395/0/0, 0/0/903이었다. 적용 후 APP 119개와 콜드 스냅샷 일치. 준비·부팅 때 설정 파티션 기록이 있으므로 전 과정을 APP 파티션만 기록한다고 표현할 수 없다. 순정 전체 업데이트는 BSP·MICOM과 지도·설정까지 선택한다. 어느 쪽도 실기 삽입 승인이 없다.

## 결정 분기

1. INI 구성요소 읽기와 선택은 `branches`에 수록했다. 원본은 BSP/APP/ACC/MAP/MICOM, 다른 두 구성은 APP만 선택한다. 보호 해제 준비에서 APP 전용은 /DiskA다. 세 manifest의 본문 CRC는 각각 da46babf, 9aca293a, 417241c9로 일치하고 단일 바이트 손상은 거부됐다. [기존 전체 파일 루프와 헤더·페이로드 시험](../../../testing/GD13MY_FIRST_UNIT_GATE.md)을 재사용했다. CRC는 출처 인증이 아니다.
2. 모델 검사 0x1d71c는 +0x1ba가 켜진 경우 첫 점 또는 문자열 끝까지 비교한다. .061 기준 같은 GD13MY의 .060/.061/.062는 1, GD14MY는 0이었다. [동일 버전의 PC 준비 경로](../../../testing/GD13MY_FIRST_UNIT_GATE.md)는 통과했지만 실제 MICOM·UI·전원 조건의 허용까지 보장하지 않는다.
3. 마커가 없고 별도 옵션이 없으면 Temp·DiskB 모두 단계 2다. 0x20af4에서 이 단계의 검증 실패는 0x217d8, 통과는 준비·마커 저장 후 재시작 인계 0x204cc로 이어진다. 마커가 있으면 Temp는 4, DiskB는 3이다. 후속 단계는 같은 전체 검증을 반복하지 않고 0x20b8c로 간다. 준비 후 매체를 바꾸지 않는다. 단계와 INI reset mode는 별개다.
4. 일반 단계 3·4의 format=0은 0x14404다. 일반 format=1은 0x144ac다. **비상 단계 1은 format 키를 읽기 전에 0x143e8에서 /DiskA를 0x133e8에 넘긴다.** [저장소 프로필](../../../testing/GD13MY_ACCEL_RECOVERY_FOCUS.md)에 따라 파티션 생성과 포맷 처리가 갈린다. 무조건 FormatVolumeEx가 실행된다는 뜻은 아니다. 비상 실행에는 무포맷 보장을 적용하지 않는다.
5. 0x1cad8에서 /DiskA/install.a를 CREATE_ALWAYS, 공유 0으로 열고 +0x1b9에 따라 1(USB) 또는 2(deck)를 한 바이트 쓰고 FlushFileBuffers와 CloseHandle을 호출한다. 모의 시험에서 일반 열기·쓰기·flush 실패는 0, 성공 반환과 실제 0바이트 조합 및 close 실패는 1이었다. 비상 단계 1은 열기 실패에도 1이다. 구성요소 실패 귀환 0x211c4는 끝 정리를 건너뛴다. 정상 끝 경로 0x21654 → 0x21668 DeleteFileW는 삭제 성공·실패 모두 0x21694로 진행했다. 마커 유무로 성공을 단정하지 않는다.
6. [순정 진입과 재개](../oasis40/FIELD.md)에서 UComH는 0x156b0에 마커를 보고 준비된 부팅이면 USB 출현 후 복사·실행을 요청할 수 있다. 삽입만으로 항상 설치된다는 증거는 없다. 복구 USB를 일반 진단 USB처럼 꽂지 않는다.
7. [APP 이전 진입](../../../testing/GD13MY_RENEW27_RECOVERY_FOLLOWUP.md)은 ROM AutoStartUp → 외부 AVNRecovery.exe 또는 내부 사본 → Temp → install.exe 비상 요청이다. PC의 가상 강제 입력과 포맷 프로필 설정이 전제였다. [로더 생성 실패 시 Explorer](../../../testing/GD13MY_OEM_APP_AUDIO_BENCH.md)와 이미 실행된 뒤 멎은 UI는 다르다. 실제 강제 진입 수단과 정상 복귀는 미확인이다. 확인 전에는 실기 설치 HOLD다.
