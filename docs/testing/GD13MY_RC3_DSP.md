# RC3를 위한 .061 VID1·DMB 독립 대조

2026-12-13 KST. **실제 DSP와 설치 승인은 HOLD**. 시험 대상은 RC2 장치 빌드의 i30usb.dll SHA-256 705b7a19607718f7417948f95e6d580c6863f3656f7bd55ad5067b3cb0d4cafa다. 순정 ARM 코드, DLL API 모의 실행, FFmpeg와 ARM 소프트웨어 디코드를 분리했다. RC3 배포 소스에 추가할 VID1 인자 수정 근거는 발견하지 못했다. WinCE 게스트, 실물 USB, 본체 및 폰에는 접근하지 않았다. RC3가 다른 DLL이면 재검사가 필요하다.

## 이전 연구에서 바로잡을 부분

- 초기 하드웨어 가속 문서의 ExtEscape 선행 필수 가정은 확인되지 않았다. GDDTDMB.exe의 0x57d30에서 0x57e10 → 0x57310 DDrawInit이 먼저다. 표면 기술자를 읽어 +0x14, +0x18, +0x1c에 채운 뒤 0x57f80 → 0x556dc에서 ExtEscape(0x18a9c, 8, {1,1})를 호출한다. 같은 .061 ddi.dll 확장 구간 RVA 0x43dc를 ARM에서 실행하면 이 입력의 반환은 0, 대조 입력 0x18a94, 4, {1}은 1이었다. DMB에서 0을 돌려줘도 신호 조건을 만족한 모의 실행은 VID_INIT까지 진행했다. 실제 GDI의 전체 라우팅과 하드웨어 부작용은 미확인이다. AA에 이 호출을 복제하지 않았다.
- DMB 0x57330의 BIC는 너비 하위 4비트를 지운다. 높이는 0x5732c에서 보존한다. 메모리 정렬과 H.264 가시 영역은 별도다. 640×360의 실제 x264 입력은 640×368로 부호화되고 아래 8줄이 잘린다. AA의 VID1 후보 선별은 crop을 허용하지 않는다. 이번 스트림은 소프트웨어로만 처리됐다.
- 0x22081c는 인코더 정리다. [앞선 반환 경로 검증](GD13MY_VID1_FOLLOWUP.md)에서 수정한 디코더 정리 0x220810이 RC2에 반영돼 있다. 모의 ARM 제어 결과가 좋아도 실제 DPB 반환을 뜻하지 않는다.
- GDDTDMB가 쓰는 VID1: 스트림 장치와 디스플레이 컨트롤러 영상 파이프 이름은 구분한다. VID2:로 바꾸면 디코더 경합을 피할 수 있다는 근거는 없다.

## 순정 바이너리와 ABI

국내 .061 APP은 stock-diska.img FAT에서 추출한 GDDTDMB.exe 및 LibVideo.dll, ROM은 BSP/0002dfc7_kernel에서 추출한 videodev.dll, dsp_bridge.dll과 복원한 ddi.dll·camera.dll·ddraw.dll 구간을 사용했다. 지문과 추출 방식은 [기존 영상 감사](GD13MY_VIDEO_AUDIT.md)와 같다. 새 도구는 DMB 및 ddi 코드 구간 SHA-256과 브리지 전체 SHA-256을 검사한다. DSP 브리지 PE ImageBase는 0x10000000이며 DSP_Init, DSP_IOControl의 선호 VA는 각각 0x10255520, 0x10255ba4다. 실제 적재 주소는 미관측이다.

|단계|직접 검증한 범위|남은 조건|
|---|---|---|
|장치 열기|DMB 0x56514의 VID1: 및 videodev 0x1000ac28의 DSP1: 리터럴. AA의 CreateFileW 호출을 모의 핸들로 검사|실제 장치 존재와 동시 소유권|
|DSP 적재|0x102557b8의 표 0x10254410을 0x10257530 InitShuttle에 전달해 각 쓰기 함수 진입에서 목적지·길이·소스 해시 대조. 50구간 2,437,588바이트 일치|실제 쓰기와 초기화·리셋·인터럽트·DSP alive 미실행|
|디코더 생성|DMB 0x5587c, 0x220808 및 모의 슬롯 3. 순정 videodev 0x1000999c에서 codec 6이 0x0802·0x0803으로 변환됐다|DSP 코덱 가용 마스크 및 메모리 확보|
|입력|DMB 0x5b8d8에서 조립해 0x55958, 0x22080c 호출. AA ARM 입력 버퍼를 읽어 전송 전 Annex B와 바이트 비교|실제 DSP 입력 DMA|
|응답|videodev 0x1000a68c → 0x228080. 명령·응답·슬롯을 전달하는 양쪽 기술자는 12바이트씩이다. DSP_IOControl에서 INIT 224/12, DECODE 64/48 바이트 길이 쌍을 넣은 기술자를 RunCmd 직전까지 검증했다. 양쪽 길이를 각각 8로 줄인 4건 모두 거부|RunCmd·메일박스·DSP 실행과 캐시 가시성|
|표시|모의 DECODE 시 같은 ARM 입력을 FFmpeg로 풀고 UYVY로 변환한 뒤 AA의 packed 콜백에서 전량 비교. 실제 ARM h264bsd 결과도 별도 I420 대조|DSP 생성 픽셀과 실제 DirectDraw·LCD 표시|
|반복 반환|모의 디코더 정리, 매핑 2개 반환, 핸들·힙 누수 확인, 같은 모듈에서 재개방과 IDR 1장 재확인. 순정 ARM 테이블 슬롯 제거도 별도 확인|DMA·DPB 참조 종료, 실제 핸들 반환, 장시간 동시 실행|

tools/verify_ce_vid1_dmb.py는 순정 ARM 명령을 실행한다. 표면 기술자와 DMB 신호, 장치 응답을 공급하고 직접 표시·물리 쓰기·RunCmd를 실행하지 않는다. 정상 4종에서 INIT·DECODE·CLEANUP의 556바이트 요청과 4바이트 결과 호출 형태를 확인했다. 각 요청의 16개 워드(코덱, 크기 2개, 표면 크기 2개, 피치, 입출력 VA/PA, 입력 크기, 슬롯, CSC 3개, 별도 슬롯)를 같은 합성 주소·피치·중립 보정값으로 맞춰 비교했다. 실제 인자는 192개 모두 일치했다. 요청 전체가 항상 같거나 물리 주소가 실제로 유효하다는 뜻은 아니다. AA가 VID1을 호출하기 전 PA 필드는 0이고 videodev가 VA를 변환한다. 0x1000a8f8의 LockPages 경로와 0x1000b1fc 이후의 VA→PA 기록, 0x10009af8의 명령 조립은 기존 대조와 일치한다. DSP가 내려준 별도 상태와 드라이버 결과의 해석도 [이전 시험](GD13MY_VID1_FOLLOWUP.md)대로 유지했다.

## 실제 H.264 입력

PyAV 19.0.2, libx264, 8비트 4:2:0, 저지연, 단일 스레드, B 프레임 0, 참조 1, 이동 패턴 4장이다. SPS의 profile_idc 66/77/100과 level_idc를 확인했다. 모든 행에서 FFmpeg가 네 장을 서로 다른 픽셀로 풀었다. 30fps·목표 1,500kbps로 생성했다. 표의 세 수치는 네 장의 부호화 길이로 계산한 Baseline/Main/High 순서의 짧은 구간 kbps다. 시작 IDR과 헤더가 포함되어 설정률을 넘을 수 있다. 지속 전송률, 실측 처리 fps 및 DSP 규격 상한을 나타내지 않는다.

|가시 해상도|세 프로파일 SPS Level|Baseline / Main / High kbps|Baseline 경로|
|---|---|---|---|
|320×240|2.0|1052 / 537 / 601|모의 VID1 + 별도 SW 대조|
|352×288|2.0|1316 / 674 / 701|모의 VID1 + 별도 SW 대조|
|640×360|3.0|2156 / 1258 / 1275|crop으로 SW만 사용|
|720×480|3.0|2528 / 1430 / 1436|모의 VID1 + 별도 SW 대조|
|800×480|3.1|2736 / 1566 / 1762|모의 VID1 + 별도 SW 대조|

추가 320×240 Baseline 15fps, 목표 384kbps, Level 1.2는 동일 방식으로 약 542kbps였다. 이 입력도 모의 VID1과 별도 SW 대조를 통과했다. VID1 경계에 도달한 5종 모두 정상 4장과 재개방 IDR이 일치했다. Baseline 6종에서 실제 ARM h264bsd 가시 I420 총 24장이 FFmpeg와 바이트 단위로 일치했다. 모의 VID1용 UYVY는 FFmpeg가 만든 소프트웨어 표본이므로 DSP 정확도 자료로 사용하지 않는다.

**Main/High 10종은 모두 첫 push에서 -1이고 장치 열기 및 IOCTL 0건이다.** AA는 Baseline을 요구하며 소프트웨어 폴백 역시 이 스트림을 처리하지 못한다. 실폰이 이 프로파일을 보냈다는 증거는 없으며, 이 결과로 TI DSP 자체의 Main/High 지원 여부를 판단할 수 없다. 현 배포 경로는 800×480, 30fps, density 160을 광고한다. 낮은 규격의 로컬 입력이 통과해도 폰이 320×240·15fps나 더 낮은 비트율을 협상할 수 있다는 근거는 없다. 임의의 열거값이나 폰 출력 크기 변경을 RC3에 넣지 않았다.

## 실기 확인 준비

- 별도 실험 자료는 C:/Users/Admin/astra27/rc3/dsp/vector.jsonl 및 vectors/의 16개 디렉터리다. 각각 input.h264, reference.i420, vector.json을 저장했다. 16쌍 모두 디스크에서 다시 읽어 SHA-256을 대조했다. 공식 앱이나 인증 자료를 포함하지 않는다.
- 승인 전에는 실기에 적용하지 않는다. 승인된 정지 벤치에서는 기존 ce_field_preflight의 VID1/DSP1 발견과 실제 디코드 성공을 구분한다. 확장 진단 별도 빌드의 vid_init_try_ok, vid_decode_try_ok, vid_fail_sw_pictures, vid_return_ok_unknown, ddraw_submit_ok, dsp_fallback을 외부 시계에 맞춘다. 장치용 기본 빌드에는 확장 계측을 추가하지 않았다. 실제 DSP 확인에는 소프트웨어 전환이 없는 명령·완료 기록과 UYVY 피치·순서·표시 영상의 대조가 더 필요하다. 하드웨어 캡처 기능을 새로 배포하지 않았다.
- 순정 DMB는 0x57534에서 0xa110c의 픽셀 형식을 복사하며 +8의 FourCC는 UYVY다. AA의 UYVY 직접 표시 경로는 이미 있고 RGB 변환을 피하지만 프로세스 간 전달과 표면 복사는 남는다. LibVideo의 후방 입력은 CAM1: 및 오버레이를 사용한다. DMA 참조나 잠긴 표면 수명이 입증되지 않은 상태에서 VID1 출력을 순정 표면 주소에 직접 쓰지 않는다. 후방 선점·복귀, DMB 병행 및 메모리 회수 실패 시 시험을 중단한다.

## 재실행

저장소 루트에서 기존 ARM 시험 환경을 사용한다. 아래에서 --vectors는 생략할 수 있고 지정하는 경우 새 디렉터리여야 한다.

```powershell
$build = 'C:/Users/Admin/astra27/rc28b/device'
$rom = 'C:/Users/Admin/astra27/aa/video'
python -B tools/verify_ce_vid1_driver.py "$rom/videodev.dll"
python -B tools/verify_ce_vid1_dmb.py $build "$rom/dsp_bridge.dll" "$rom/GDDTDMB.exe" "$rom/ddi.dll.0x1000" --rom-exports ../Tools/phase1-rom.json
python -B tools/verify_ce_vid1_matrix.py $build --rom-exports ../Tools/phase1-rom.json
```

## RC3 surface handoff

Run `tools/verify_ce_rc3_surfaces.py BUILD i30ddraw.dll --rom-exports phase1-rom.json` with the RC3 device build and symbol map. The four 800×480 Baseline packets hash to `bec898abb65eb361a708c4eca942863b6c6664d99d827a4585adfa874d1cadcf` together. The ARM software decoder matched FFmpeg I420. Both scalar and NEON conversions in the provider test produced identical UYVY rows (concatenated SHA-256 `88c9f1ab1cad69075196a5519bcc7913c2c1807970afd8d7b83ea3b3bb8ead27`). Separately the FFmpeg-backed VID1 double supplied packed UYVY with its own chroma resampling. The linked packed copy produced that input unchanged (`10e3f4945a65cef55c01e27bef80b0384a8edbd7136cf890d2fb2bca05592ea5`). All three paths preserved pitch guards, released the COM objects on loss of foreground during unlock and reopened after the safety callback permitted display again. The test connects the stages in Python. It cannot establish DMA coherence, LCD scanout or physical DSP throughput.

## RC3 장치 DLL 재검사

2026-12-13. [RC3 식별 해시](GD13MY_RC3_GATE.md)의 i30usb.dll로 위 두 명령을 다시 실행했다. DMB와 AA의 생성·입력·해제 요청은 네 해상도에서 각 16워드씩 192워드가 일치했다. 브리지 경계의 50구간 합계는 2,437,588바이트다. 12바이트 기술자 두 쌍을 받고 짧은 요청 네 건을 거부했다. 실제 전송과 DSP 실행은 관측하지 못했다.

16개 스트림 중 Baseline 다섯 건(320×240 두 조건 포함)은 FFmpeg가 만든 UYVY 네 장씩을 모의 VID1에서 ARM 콜백까지 대조했다. 640×360 Baseline은 소프트웨어 경로로만 네 장이 일치했다. Main/High 열 건은 장치를 열기 전에 거부됐다. 이 결과로 DSP 지원 목록을 추정하거나 AA에 낮은 해상도를 추가하지 않는다.

- dmb-final.log SHA-256 `33a3de66f562fdb41504075da23163a2e8628e0543819d3ec302a51ace3f8dd6`
- matrix-final.log SHA-256 `ed8b833f9d0cfb347357d13ba4a24a84d9683f67fe39d93e4cd113ed3b178a35`
