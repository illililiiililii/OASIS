# OASIS 77 · 현장용 순서표

PC에서 준비한 두 폴더는 D:\GD13MY-Dev-Interim\Workspace\astra77\Field77 아래에 있다. 차량 설치·원격 실행·물리 DSP 제출은 계속 HOLD. 진단도 단계별 실행 허가 후에만 진행한다. 확인할 수 없는 조건은 중단으로 처리한다.

## 1. 매체 없는 순정 확인부터

1. 정차한 정비 환경에서 전원 유지와 복구 담당자, AV111A5DG / GD13MY.KOR.SOP.00.061, 원래 부팅·시각·경고음·후방 상태를 기록한다. 순정 시동 초반 후방 해제 지연은 독립 P0이다.
2. **USB를 꽂기 전에** 이 본체에서 확인한 서비스 절차로 Explorer 진입 및 정상 복귀를 확인한다. 정상 APP 없이도 가능한지 따로 기록한다. 확인된 입력 방법이 없으면 여기서 종료한다. 암호 추측, APP 제거, 보정 화면이나 가상 장치 절차 대입은 하지 않는다.
3. Explorer에서 숨김·시스템 항목을 포함해 DiskA 루트의 install.a 부재와 업데이트 대기 해제를 확인한다. 마커 존재·판독 불가·재시작 반복·부팅 이상이면 어떤 USB도 삽입하지 않는다. 마커를 지우지 않는다.

## 2. PC에서 별개 매체 확인

- Gate0\USB 안의 **OASIS43 폴더 하나만** 승인한 빈 진단 USB 루트로 복사한다. ZIP, USB 상위 폴더, 설명서, 설치·복구·DSP·SW 파일을 섞지 않는다. SW는 별도 매체에서 SW\USB 아래 같은 이름의 폴더를 사용한다. 두 매체의 로그는 미리 들어 있는 NEW 상태 그대로 둔다.
- PC에서 안전 제거 후 다시 연결해 문자와 실제 USB를 확인한다. 다음 예의 X를 해당 문자로 바꾼다. PowerShell에서 실행한다.

```powershell
Set-Location D:\GD13MY-Dev-Interim\Repo
. ..\Ops\Enter-GD13MY.ps1
.\tools\oasis77_usb.ps1 Gate0 X
```

- SW 전용에는 Gate0 대신 SW를 쓴다. USB 단일 MBR FAT32 32 KiB, 쓰기 가능, 여유 4 MiB 이상(PC 준비 기준), 루트·파일·로그·SHA-256, 재검사 시 동일 볼륨을 요구한다. 숨김 폴더, 설치 트리거, 해시 불일치, 권한·검사 오류가 하나라도 있으면 사용하지 않는다. 기존 디스크 포맷이나 강제 삭제는 하지 않는다. 통과한 뒤 안전 제거한다.

## 3. 승인된 단계 하나만 실행

1. 스마트폰과 다른 USB를 분리하고 단일 포트에 진단 USB만 연결한다. 업데이트 안내, VBUS 이상, 포트 재설정, 화면·입력·안전 기능 이상 시 중단한다. 이미 쓰기가 진행 중이면 매체를 빼거나 전원을 끄지 말고 정비 절차를 따른다.
2. Explorer에서 **\DiskB\OASIS43\gate0_probe.exe** 한 번만 실행한다. 내부 복사, 장치 핸들 시험, 설치 프로그램 실행은 없다. 기존 로그에 기록한 뒤 동기화·재독한다. 작업 목록에서 종료와 USB 쓰기 종료를 확인한다. 확인 불가 시 재실행이나 강제 제거를 하지 않는다. 순정 복귀·후방·경고음 상태도 확인한다.
3. 안전하게 회수한 뒤 PC 로컬의 서로 다른 두 새 폴더에 gate0_probe.log만 각각 독립 복사한다. 필요하면 같은 before.png와 after.png 화면 쌍을 각 폴더에 추가한다. 개인정보가 담긴 원본은 로컬에만 보관한다.

```powershell
& $env:GD13MY_PYTHON -B tools/oasis77_field.py review D:\Gate77\A D:\Gate77\B
```

4. 종료 코드 3은 마커 관련 중단, 2는 검토 필요, 다른 오류는 판독 실패다. 0도 설치 허가가 아니다. APP 119개, 추가 파일, 관리자·RBMedia, RTC, RAM, DiskA 계열과 DiskB, 호스트 드라이버를 검토한다. block은 CE 보고값이다. 실제 FAT 배치와 클러스터, 불량 블록, 쓰기 건강도는 이 조사로 판정할 수 없다.
5. Gate 0 결과 검토 후 별도 승인 시에만 새 SW 전용 매체로 1~2를 반복한다. 실행 파일은 **\DiskB\OASIS43\sw_decode_bench.exe**다. 기본 짧은 두 디코더·두 변환 비교만 수행한다. 화면 출력과 물리 DSP는 열지 않는다. sw_decode_bench.log만 두 폴더에 각각 복사하고 `& $env:GD13MY_PYTHON -B tools/oasis77_field.py review-sw D:\Gate77\SW1 D:\Gate77\SW2`로 확인한다. 오류·과열·메모리 압박·영상/음향/입력 이상이면 확장하지 않는다.

## 4. PC 연결과 설치 판단

- PC와 순정 미디어 포트는 둘 다 호스트로 취급한다. 일반 USB A–A 직결과 VBUS 병렬 공급은 금지한다. [USB-IF](https://compliance.usb.org/index.asp?For=&UpdateFile=Cables+and+Connectors) · [Windows CE USB 장치 클래스](https://learn.microsoft.com/en-us/windows-hardware/drivers/install/system-defined-device-setup-classes-available-to-vendors)
- 순정 BSP 커널 272b17f4…c91e의 ROM 264개에서 repllog.exe, rapisrv.exe, rndisfn.dll, serialusbfn.dll, ISP1582Function.dll, musbotg.dll, musbhcd.dll을 확인했다. default.hv에 DefaultClientDriver/Serial_Class, USBFNS1, RndisFn, PrefixUFN, InitialRoleMaster, HCD가 있다. 문자열만으로 단자 배선과 활성 역할은 알 수 없다. 이 PC에 WcesComm·RapiMgr 서비스가 검출되지 않았다. ActiveSync, RAPI, RNDIS 및 네트워크 경로는 미확인이다. 별도 승인된 서비스 포트와 장치 열거, 연결 승인 전에는 드라이버 변경·브리지·원격 실행을 하지 않는다. 현재 지원 범위는 수동 실행, 로그 두 사본 판독과 선택적 화면 비교다. 실시간 뷰어는 PC 가상 CE 전용이다.
- 기존 가상 CE의 probe3과 48 probe 로그 양쪽에서 PDCI(등록 DLL ISP1582Function.dll) 아래 UFN1, MUSBOTG 아래 OTG1·HCD1과 DiskB USB 저장소를 확인했다. review가 isp1582_registered와 pdci_active_nodes를 별도로 출력한다. 현장에서도 같은 등록이 보여도 서비스 접점이나 USB 클라이언트 사용을 입증하지 않는다. PC의 `./tools/oasis77_link.ps1`은 현재 Windows CE 클래스, RNDIS·USB 네트워크·직렬 후보와 동기화 서비스의 개수만 읽는다. 장치를 찾으려고 연결하거나 모드를 전환하지 않는다. PC 사전 조사에서 이들 개수는 모두 0이었다.
- PC 전용 기준본은 Workspace 아래 astra42/A009-PC-ONLY-HOLD/USB(과거 SW 후보), accel10/RETURN-FOUR-NOT-FOR-USB/USB(118개), astra46/APP-return45-PC-HOLD/USB(119개)다. `tools/oasis77_field.py lab`으로 고정 매니페스트와 매체별 44개 파일을 대조한다. 세 구성 모두 진단 USB에서 제외한다. RBMedia 무결성·배치 확인 시 118개 보존형을 우선 검토한다. 순정 전체 업데이트와 비상 파티션 처리는 대체 복구로 쓰지 않는다.
- 가상 DiskA 설치 시작 대비 최대 순증 1,667,072 B, 전체 복원 시작 대비 200,192 B다. 전자는 여유 부족을 찾는 하한으로만 사용한다. 실물 공간·기록 범위·독립 복구·후방 P0 검증 전 설치 HOLD. AA는 PC 가상 CE에서 먼저 시험한다. 순정 상태에서 USB 진단 EXE로 AA를 띄우지 않는다. 이후 별도 설치 승인 시 SW 수동 실행부터 검토한다.
