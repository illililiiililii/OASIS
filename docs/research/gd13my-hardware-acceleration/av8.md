# 순정 AV 수신기와 FAT 순회 표본 대조

2026-12-14. [dispatch7](dispatch7.md)의 같은 UART, 후진 표본과 순정 .061 APP 및 NK를 이용했다. 본체와 WinCE를 실행하지 않았다. 후방카메라 P0 유지.

## 수신 시점

GDdmedia.exe의 CBase 진입 VA 0x208a4에서 R1의 상위 바이트 [15:8]로 LibComm!lCommGetProtocol을 호출한다. 반환이 NULL이면 0x20f08에서 즉시 0으로 끝난다. 유효하면 첫 바이트로 기기 ID를 갱신하고 0x20940에서 lCommRetailMsg를 호출한다. E0 02 1B 03은 이 로그 뒤 0x20964에서 LibSystem!lSystemSetLoadLevel(3)을 호출하고 E0 03 95 04 00은 0x20df8 방향으로 갈라진다. [ARM 시험](../../../tools/verify_av8.py)은 정상과 NULL 각 2건을 검증한다. 합성 R1=0x06e0과 외부 API 대역을 썼다. 지연 자체는 모사하지 않았다.

- 첫 uComH 128.677초 호출의 UART 486257–580255 중 CHMITDMB 927은 579840, CBase Start shot show는 579898, CBase ImmediateMsgProc E0 1B 03은 580008에서 나타난다. OnMsgReproc은 580291이다. 0x565ec의 DMB 상태·서비스명 갱신 경로는 LibDMB 조회, 0x7d678, IsShotHide(0x1f39c)를 거쳐 0x5675c에서 927을 출력한다. 로그에 나온 시점에서 이미 이 경로가 진행 중이다. 동일 스레드 여부는 모른다.
- 뒤의 28.868초 호출은 793858–818827이고 CBase E0 95 04 로그는 817818이다. 처음 후진 때와 달리 이때는 이미 MICOM 메시지가 UART에 도착했다. 두 경우 모두 로그 순서상 CBase의 해당 분기 내부보다 메시지 처리 시작 전의 지연이 의심된다. UART 버퍼와 로그 자체의 대기도 가능하다. 경과 시간의 정확한 분배에는 수신 측 진입/복귀 추적이 필요하다.

## 파일시스템 측 검증

NK XIP exfat.dll 코드 VA 시작 0xc02c1000, 길이 81665. 위 첫 호출 중 UART 범위에 들어간 PC 127개 중 53개가 이 모듈에 있다. 이 중 5개는 0xc02cd840–0xc02cd8bf다. 아래 호출 관계 중 0xc02cda68/LR 0xc02ce964, 0xc02cd840/LR 0xc02cdaa8, 0xc02cf540/LR 0xc02cd994, 0xc02d01e0/LR 0xc02cf26c는 서로 다른 시점의 관찰 쌍이다.

1. 0xc02ce8f0은 객체 +0xc의 볼륨 +0x18 포인터를 취한다. 0xc02ccfe0은 해당 객체 +0x38을 IAT 0xc02d5084에 넘긴다. 0xc02ce948에서 가상 슬롯 +0xc로 현재 클러스터의 다음 값을 조회한다.
2. 0xc02cda68은 플래그 2/4/8로 분기한다. 8 경로 0xc02cd840은 인덱스 ×4로 +0x38 가상 슬롯을 호출한다. 플래그 0x20이 없으면 결과 상위 4비트를 지운다. FAT32 계열 조회의 근거다. 이 표본만으로 볼륨 이름을 알 수 없고 DiskA의 TFAT16 오류로 귀속할 수 없다. 0xc02cd974 → 0xc02cf540 → 0xc02cf1f8 → 0xc02d01e0은 오프셋을 범위 및 섹터 위치와 대조하는 경로다.
3. 0xc02ce97c에서 0xc02d0500이 연속 범위를 늘리고 0xc02ce994는 다음 값이 현재+1이면 0xc02ce948로 복귀한다. 0xc02ce9a4의 0xc02ccff4는 가상 슬롯 +0x40 호출 후 같은 객체 +0x38을 IAT 0xc02d5088에 넘긴다. exfat.dll 두 번째 섹션을 CE 형식으로 해제한 후 COREDLL 수출표와 대조했다. 스텁 0xc02d3fcc → 0xc02d5084 → 0x4002bd80 EnterCriticalSection, 0xc02d3fdc → 0xc02d5088 → 0x4002be78 LeaveCriticalSection이다. 실제 경쟁 스레드나 대기 시간은 알 수 없다.

실제 ARM 루프에 합성 4 KiB 연속 클러스터와 두 가상 슬롯을 연결했다. IAT 쌍, 0xc02cf540 이하 조회, 정리 슬롯은 대역이다. 1/16/256/1024개에서 각각 170/1985/31025/123953개 코드 훅을 관측했고 전체 구간에 진입과 해제 각각 1회였다. 16번째 조회가 23 오류를 반환해도 해제까지 실행됐다. 연속 구간에 선형 비용이 발생한다. 저장장치 지연이나 128초 재현의 증거로 해석할 수 없다.

추가로 8개는 coredll!memset+0x2c(PC 0x40061dec, LR 0x13ffc)다. APP의 GDDPComH.exe 0x13fec–0x13ff8은 길이 0x4000, 값 0으로 0x17494 → COREDLL #1047을 호출한다. 동일 복귀 주소의 DrFish.exe 호출은 #1094다. Bluetooth 프로세스가 실행됐을 가능성이 있으나 PC 표본에는 PID가 없다.

## 재현 및 대조

```powershell
python -B tools/verify_av8.py D:/i30_2013/GD13MY ../Workspace/accel7/dispatch-run C:/Users/Admin/astra27/rc3/stock-onoff C:/Users/Admin/astra27/rc3/rc2-onoff ../Workspace/rc5/oem-scan-cancel
```

선택한 폴더에는 같은 실행의 serial.log와 rear.jsonl이 필요하다. 첫 E0 02 1B 03 00 0A 0A 수신부터 CBase 로그까지 앞뒤 표본으로 둘러싼 호스트 시간 상한을 표시한다. 출력 끝 네 열은 총 표본, exfat 코드, 4바이트 FAT 조회, 위 memset 쌍 순이다. 이 구간은 SendMessageW 자체보다 넓다.

| 실행 | 최초 명령 SysMag | 호스트 구간 상한 | exfat/표본 |
|---|---|---:|---:|
| dispatch-run RC5 | 8분 16초 | 129.991초 | 53/128 |
| stock-onoff | 11분 46초 | 3.019초 | 0/2 |
| rc2-onoff | 11분 42초 | 3.002초 | 1/2 |
| RC5 oem-scan-cancel | 11분 18초 | 3.003초 | 0/2 |

같은 RC5 dispatch-run의 두 번째 전환은 1.003초 이하, 뒤의 후진은 30.138초 이하(8/29)였다. 부팅 시점과 튜너 조건 차이가 있어 개조 영향과 에뮬레이터 한계를 분리할 근거로는 부족하다. 다음 대조는 같은 시점에 순정과 RC5에서 송신 창, 수신 TID, 0x208a4/0x208c8/0x20940/0x20944, 파일시스템 0xc02ce8f0/0xc02ce9a4의 객체·호출자·반복 횟수를 함께 기록한다. 매 클러스터 로그는 측정 부하가 커지므로 집계만 한다. AA 시작 전에도 발생하는 지연이므로 디코더 종료 단축만으로 해결할 수 없다. 순정 동기 메시지, 파일시스템 잠금 및 카메라 경로는 변경하지 않았다.
