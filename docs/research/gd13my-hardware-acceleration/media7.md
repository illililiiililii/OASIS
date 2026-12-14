# .061 매체 경로와 후진 지연 재검토

2026-12-14 · 168a8bf 이후 격리 분석. 원본은 [인벤토리 SHA-256](inventory.tsv)과 대조했다. 주소는 별도 지정이 없는 한 모듈 RVA 16진수다. CE 게스트나 실제 장치를 조작하지 않았다.

## 정적 링크와 동적 연결

[독립 검색기](../../../tools/media7_static.py)에서 1,313개 항목의 해시를 재대조했다. 지도 914개는 기존 조사에서 검색하지 않은 H.264 이진 상수를 위해 청크 경계를 포함해 읽었다. 275개 PE·XIP 모듈에서 A32 PC 상대 리터럴과 IAT 분기, 직접 BL 호출을 연결했다. 아래는 인수 레지스터의 가까운 리터럴 후보 수다. 조건 실행·인라인 조합·다단계 간접 분기·Thumb·재배치·레지스터 덮어쓰기 때문에 완전한 그래프는 아니다.

|함수|호출 후보|UTF-16LE 인수 후보|
|---|---:|---:|
|CreateFileW|314|123|
|LoadLibraryW|296|199|
|GetProcAddressW|790|697|

- 검색어에 해당하는 장치 열기는 Av/LibMMCodec 15680과 Tdmb/GDDTDMB 46540의 VID1, LibVideo 1f38·3cac 및 GDDTDMB 48db4의 CAM1, NK/module/ddi 2cd44 및 NK/file/videodev ac4c의 DSP1이다.
- NK/module/imaging.dll a730은 a5a4 반환이 0이 아닐 때 a748에서 CreateCodecInstance 이름을 로드하고 a74c에서 검색한다. 성공 시 a758–a764는 원래 R1과 R2를 R0과 R1로 옮겨 주소를 간접 호출한다. 실패 시 887b0009를 반환한다. 두 호출처 a954, aaa8도 확인했다. 이 팩토리 호출만으로 H.264 스트림 지원을 판정할 수 없다.
- 고정 H.264 디블로킹 alpha·beta 비제로 꼬리, QPc 말단, 4×4 지그재그의 8/16/32비트 리틀엔디언 12종을 검색했다. 로컬 h264bsd 양성 대조 DLL 7f5adec6…e96d2에서 alpha·beta 8비트, QPc 32비트가 적중했다. 순정은 NK/file/dsp_bridge.dll만 4종 모두 8비트로 적중했다. [50개 DSP 전송표](../../../tools/inspect_gd13my_dsp.py)에서 각 패턴은 0부터 센 2번 세그먼트 안이다.

|항목|파일 오프셋|PE VA|DSP 목적지|
|---|---|---|---|
|alpha|e3500|100e4100|83ce38c8|
|beta|e3538|100e4138|83ce3900|
|QPc|e3466|100e4066|83ce382e|
|zigzag4|e4120|100e4d20|83ce44e8|

모듈별 첫 적중을 출력한다. 독립된 규격 표가 같은 DSP 세그먼트에 모이는 결과는 내장 AVC 연산 루틴 가설을 강화한다. 인코더와 디코더 구별이나 분기 도달·실행을 입증하지 않는다. 계산형 표·다른 패킹·미해제 전용 압축도 남아 있다.

## 범용 코덱의 실제 경계

- Av/LibCDP.dll 7168은 상태 +10, +14를 0으로 지우고 R1을 R0으로 옮겨 7180에서 lmmCodecOpen을 호출한다. 반환 0은 1로, 그 외는 0으로 변환한다. 71b0에서 별도 Play를 호출한다. LibUSB.dll ba78에서 저장한 R1을 ba8c에 R0으로 돌려 ba90에서 같은 Open을 부른다. 반환 비영이면 baf4, 0이면 baac에서 상태 +8에 1을 쓴다. NK dvd_deck.dll DSK_IOControl 236c, IDE_IOControl 2530은 저장장치 인터페이스다. 이 증거로 DVD-Video 재생과 국내형 장착 여부는 알 수 없다.
- LibMMCodec.dll 165d0 Open은 인수를 R1로 바꾸고 R0=5fd998로 1d92c에 분기한다. 파일 판정의 6ce4에서 R6=238590, 6ea8에서 읽는 +c와 17d20·119d4의 238598+4는 같은 VA 23859c다. 영상 종류 다음 두 워드는 폭·높이다. [기존 입구 대조](../../../tools/verify_gd13my_mm_admission.py)의 6·9·17 거절과 하위 초기화 진입을 구분해야 한다.
- [ARM 대조](../../../tools/media7_arm.py)는 동일 DLL의 17d08과 1197c를 각각 별도 진입해 10종 × 320×240·800×480을 비교한다. **종류 10~14가 6f84에서 720×480 제한을 받는 경로는 두 VID1 초기화 지점을 건너뛴다.** 다른 시험값 1·6·9·15·17은 17d34–17d50에서 종류와 크기를 61d520에 쓰고 1197c 경로에서는 11aac 직전 스택 요청에 종류, 폭, 높이, 피치=폭×2를 전달한다. 해당 초기화 함수를 별도 호출한 시험이므로 실제 파일 상위 거절을 통과한 것이 아니다.
- 17dbc에서 본체 객체 +54가 1이면 17dd8에서 DirectDraw 초기화를 시도한다. 17e4c와 17e9c는 vtable +4c·+68인 Lock·Unlock 형태다. 17f34–3c에서 표면 치수와 피치를 요청 +18·+14·+1c로 전달한다. 17fc4와 11aac는 15a1c의 INIT(220808), 169ec와 11c0c는 15af0의 DECODE(22080c)를 사용한다. 두 요청은 556 B, 상태 4 B다. ARM 대역에서 INIT 상태 80004005만 세 번, 0과 1은 한 번 요청했다. DECODE는 셋 모두 한 번이었다.
- 28c4 → 15648 → 15680에서 VID1을 열고 28e0–28e8 → 15780 → 157e0에서 220800으로 0x4c1f20 B 할당을 요청한다. BOOL 성공이면 상태 워드가 80004005여도 이 래퍼가 0을 반환한다. 초기 미기록 상태에서 BOOL 실패면 상위 28c0이 0을 반환한다. 같은 VID1을 공유하는 이 래퍼를 AA 대안으로 채택할 이득은 확인되지 않았다.
- LibIPOD.dll 505c → 354c → 2978 → 29b4는 lCommSendData(a5,28,1,버퍼)와 첫 바이트 1을 ARM에서 확인했다. LibAUX.dll 1264–70은 객체 +4를 LibVideo!lSetAuxSignalStatus에 보낸다. LibVideo 140c → 2afc에서 +e0 저장을 확인했다. 두 동작은 제어 전달이다. 자체 동영상 복호화는 확인되지 않았다.
- GDdNavi.exe 133074–84는 +704와 +6f8 값을 R1과 R0으로 가져와 28c264로 분기한다. libGLES_CM!eglSwapBuffers 472c4 → 472c8 → 6debc에서 libIMGEGL!IMGeglSwapBuffers로 이어진다. glDrawArrays 1ba98은 1baa0–a8에서 R2·R1·R0을 보존하고 1bab4에서 470c4를 호출한다. [기존 API 표](inventory-api.tsv)의 지도 GL 경로이며 H.264 하드웨어 복호화 증거는 아니다.
- ddi.dll fd88 → 2cd18에서 DSP1을 열고 fdb0 → 2cd58 → 2cde4에서 228068, 입력 20 B, 출력 4 B를 쓴다. 인수는 {0, [r4+c], [r4+c], [r4+8], 0x44}다. 잘못된 핸들이나 0 주소·길이를 거부한다. [videodev 예약 영역 요청](dsp-mapping.md)과 같은 형태여서 DDI와 DSP 매핑의 연계를 확인했다. 실제 캐시 유지·화면 소유권 또는 AA의 무복사 사용 허가는 아니다.

## P0 · DMB 종료와 후방카메라

**순정 동기 호출.** GDdmedia.exe 16300–0c에서 lVideoSetVideoAuthority(31)를 호출한다. LibVideo.dll 112c → 1910 → 1af0에서 LibMMCodec!lmmCodecNotifyDMBState(0)를 먼저 호출하고 반환 뒤 1afc에서 +7c를 지운다. LibMMCodec 167d0 → 1e364의 재시작은 통지 0, +5c=1, +60=0일 때다. 1d760–774에서 +60에 28c0의 결과를 저장한다. 재시작 순서는 Fini(1d8a8), Init(1d718, 20000), Play(1db8c)다. 여섯 대조군에서 +284=1 유지 시 Sleep(10) 150회 뒤 +284를 지웠다. 유효 핸들에서는 293c가 FREE(220804), 디코더 정리(220810), 인코더 정리(22081c)를 순서대로 요청하고 닫는다. 무효 핸들은 세 IOCTL이 없었다. 대기 1.5초는 Sleep 요청의 합이고 IOCTL이나 화면 전환 시간 상한이 아니다. AA가 정리 절차를 복제해 다른 슬롯을 건드려서는 안 된다.

**후방 우선권 지연 가능성.** LibVideo 1148 → 1c84에서 요청이 기존 +18과 같으면 즉시 반환한다. 새 요청은 1cac에서 +18을 먼저 기록한다. 후진 요청 1, +8=15 또는 16, +7c<2이면 1d08에서 SendMessageW([객체+38], b002, 25, 7)를 동기 호출한다. 그 뒤 1d1c에서 SetThreadPriority(…,2), 1d98에서 16c8을 호출한다. +8=15인 ARM 대조에서 +7c=2이면 메시지를 생략했고 이전 요청 1이면 세 호출 모두 생략했다. 후진 요청 비트와 실제 준비 및 첫 표시 관측을 반드시 분리한다. COREDLL 서수 868, 514, 496은 NK의 SendMessageW, SetThreadPriority, Sleep이다.

**UART 중단 경계.** [대조 도구](../../../tools/media7_uart.py)는 각 CBase 14 A5 다음 60줄에서 최초 표식을 추적했다. 행 번호는 latin1 splitlines 기준이다. RC3·RC5는 복수 전환을 시간 순으로 묶었다. 다른 런의 부팅 시점, 선국 상태와 장치 조건까지 동일하다고 가정하지 않는다.

|런·로그 해시 앞 12자리|14 A5|Voice 오류|HandleRPwr_On|1B 03|전체 TDMB_OFF·후진 1|
|---|---|---|---|---|---|
|view-dmb1 56dd8d4f132e|27360|27362 끝|없음|없음|0·0|
|stock-onoff 6c44342c4f8a|46340|46358|46377|46380|2·2|
|rc2-onoff afb0ea24fc48|44506|44524|44545|44548|2·2|
|rc3-onoff e826c0678469|44471,56839|44482,56850|44506,56867|44509,56870|3·3|
|oem-scan-cancel c77d65f7e24e|45131,55849,65179|45141,55862,65188|45159,55881,65211|45162,55884,65214|3·4|

**새로 좁힌 가설.** 7개 진행 사례에도 Voice 오류가 있었다. uComH_New.exe ea08에서 ea60 → c714는 Voice(eb) 창을 조회한다. 실패 시 c750에서 오류를 기록해도 ea70 → c760으로 Bluetooth(c9)에 전달한다. 5e1c는 등록 객체의 ID, +40=1과 +38 핸들을 확인한다. bc64 → bc98은 유효 창에 SendMessageW(…,4a,0,&COPYDATA)를 동기 호출한다. 그 뒤에야 ea80에서 HandleRPwr_On 기록이 나온다. ARM 대역은 EB 창 없이 C9 비활성·활성·전송 진입 정지 세 경우로 비교했다. 활성 창에서 송신 반환 0도 다음 기록에 도달했다. 전송 진입에서 인위적으로 정지하면 오류 이후 기록이 나오지 않았다. 실제 정지 런에서 이 호출 진입을 확인할 수 없다. 같은 Voice 오류를 출력하는 다른 호출처도 있다. 다섯 로그에서 SetNotifyDMBState 문자열은 0건이고 실패 런에는 TDMB_OFF·LibVideo 후진 1 기록 자체가 없어 그 뒤의 VID1 정리나 후진 동기 호출을 근본 원인으로 확정할 수 없다.

다음에는 폐기 가능한 게스트에서 ea60·ea70·bc98 진입 및 반환, C9 수신 스레드 대기, 1af0·1d08, IRQ 진전과 실제 scanout을 같은 시계로 대조한다. 이 시험에서는 이전 로그만 읽었다. 순정 IPC 우회와 실제 본체 조작은 하지 않는다.

## 재현

저장소의 기존 프로젝트 Python 및 도구 경로를 사용한다. 원본 파일이나 개인 USB 캡처를 공개하지 않는다. 셸 인수는 로컬의 이전 로그와 대조 DLL 경로다.

```powershell
. ../Ops/Enter-GD13MY.ps1
$env:PYTHONPATH="$pwd/tools;$pwd/src"
$py=$env:GD13MY_PYTHON
& $py -B tools/media7_static.py D:/i30_2013 --control ../Workspace/accel6/default-worker/i30usb.dll
& $py -B tools/media7_arm.py D:/i30_2013/GD13MY
$a='C:/Users/Admin/astra27'
& $py -B tools/media7_uart.py "$a/rc28b/view-dmb1" "$a/rc3/stock-onoff" "$a/rc3/rc2-onoff" "$a/rc3/rc3-onoff" ../Workspace/rc5/oem-scan-cancel
```
