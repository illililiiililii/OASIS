# GD13MY .061 원본 전수 인벤토리

2026-12-14. 설치 원본의 해당 차종 GD13MY와 COMMON만 정적 검사했다. [파일별 인덱스](inventory.tsv) · [선별 수입 API와 ARM 호출 후보](inventory-api.tsv). 동일 파일명이 있는 경로는 경로 전체로 구분한다. ROM 내부 DSP 이미지나 인증서·원문 문자열·기기 식별 자료를 저장소에 배포하지 않는다.

## 범위

- DiskA 119개 중 PE32 58개, BSP raw·logo·kernel, MICOM micom, 루트 설치·복구기와 메타데이터를 분석했다. ACC.spd.000은 0 B다. GD, GD14MY 패키지와 본체 사용자 데이터는 대상 밖이다.
- 160개 CE BIN 레코드의 합 검사를 거쳐 NK ROMHDR 0x854f47ec(파일 +0x149758b)의 모듈 189개와 일반 파일 75개를 읽었다. 일반 파일 PE32 26개, boot/default/user.hv를 포함한다. XIP 열의 해시는 O32 순으로 초기화된 섹션을 풀어 연결한 바이트에 대한 값이다. 모듈의 원시 저장 바이트와 다르다. 나머지 해시는 파일 전체 기준이다.
- DiskA2 지도 914개 3,346,862,982 B를 세 볼륨에서 전부 압축 해제해 청크별 MD5·크기·경계·개수와 파일 SHA-256을 확인했다. 모든 파일 내용에서 MZ→PE, ELF, CE BIN 시그니처를 찾았고 적중은 0개였다. 이 구역의 대용량 지도·ASR 자산은 개별 텍스트·DSP 테이블 전수 추출 대상에 넣지 않았다. 전용 압축이나 암호화된 자산 내부까지 배제할 수 없다.
- 지도 외 399건 중 PE32/XIP 합계 275건이다. 가져오기 18,256건, 내보내기 슬롯 11,471건, 4자 이상 ASCII/ASCII 범위 UTF-16LE 문자열 941,310건, 동일 실행 섹션 내 A32 BL 후보 359,190건을 인덱싱했다. 컨테이너와 그 내부 파일의 문자열은 중복될 수 있다. 한글 전용 문자열, 바이너리에서 동적으로 조합하는 이름은 누락될 수 있다.
- API 표의 literal 열은 PC 기준 리터럴에서 IAT 주소를 얻은 뒤 같은 레지스터의 LDR PC 또는 IP 간접 분기로 끝나는 정적 후보, direct_bl은 그 지점으로 분기하는 BL 후보의 RVA다. Thumb·간접 테이블·인라인 경로를 모두 복원한 그래프가 아니다. 데이터나 레지스터 재할당으로 오탐 가능하므로 핵심 지점은 아래에서 별도 판독했다. 라이브러리 중복 시 서수 이름은 동명 마지막 후보에서 조회하며 사설 인덱스에 원래 서수를 보존한다.
- 아래 주소는 모듈 RVA이며 .hv와 ceconfig.h는 파일 오프셋이다. 하이브는 문자열 및 상호 참조 수준이며 로드 성공·현재 활성 장치·레지스트리 경로 확정은 별도다.

## 내장 이미지

이름과 독립적으로 0x83c00000 이상 0x84000000 미만 목적지, 양수 길이, 같은 모듈의 읽을 수 있는 소스 VA로 이루어진 연속 12바이트 기술자 3개를 검색했다. 정렬된 겹침 적중 48개는 모두 NK/file/dsp_bridge.dll에 모였다. RVA 0x254410부터 50개와 0 종결자를 [기존 SHA 고정 파서](../../../tools/inspect_gd13my_dsp.py)로 별도 검증했다. 총 2,437,588 B다. 이 검색은 다른 주소 대역·독자 압축·다른 ABI의 DSP 코드를 배제하지 못한다. install.exe 파일 +0x36e80 및 BSP/raw +0x27b2c의 CE BIN 표식은 전체 이미지로 검증되지 않아 NK 개수에 더하지 않았다.

## 기능별 대조

|기능|순정 근거|해석과 한계|
|---|---|---|
|USB|Av/GDdmedia.exe 5339c에서 R3에 IAT 8f708을 읽고 R0=0, LR=PC, LDR PC로 LibUSB!lUSBmmPlay 호출. LibUSB.dll ba90 BL 15d40 → LibMMCodec!lmmCodecOpen, 반환값 0이 아니면 baf4로 분기. a898 BL 15c90 → lmmCodecPlay|파일 재생 스택이 있다. 두 지점이 같은 실행에서 항상 이어지지는 않는다. LibUSB의 19da4 FreeDirectShow 로그는 DirectShow 필터 설치 증거로 부족하다.|
|범용 코덱|LibMMCodec.dll 내보내기 38개. Init 165b4, Open 165d0, Play 165ec, NotifyDMBState 167d0. VID1: 66e94, H264 ac24, WMV 9640, DivX abec, Xvid ac18, MPEG4 65e7c, AC3DEC 5efd8, AACDEC 5f098, Vorbis 64534. 170c8 → DirectDrawCreate, 15758 → DeviceIoControl|확장자·FourCC 표와 재생 승인 조건을 구분한다. 외부 H.264 NAL을 받아 영상 버퍼로 반환하는 명시적 공개 API를 찾지 못했다.|
|CD·DVD|CDPCore.exe 68b0 디스크 상태, LibCDP.dll MP3 e3d8, WMA e42c, 7180 BL b650 Open, 71b0 BL b660 Play. NK dvd_deck.dll은 DSK/IDE 계열 내보내기, default.hv 23692 DECK_UDFS, 23712 CDROM/DVD 드라이브, 261fa DVD_DECK.dll|광학 드라이브와 데이터·오디오 처리 근거. DVD-Video 메뉴, MPEG-2 영상 재생, 전용 DSP 디코더 사용은 미확인이다.|
|iPod|GDdmedia에서 LibIPOD 34개 수입. LibIPOD는 WS2 3개, LibComm 2개, LibSound 1개 등. 직접 LibMMCodec·DDRAW 수입 없음|제어·오디오 연동 가능. iPod 동영상이나 범용 H.264 재사용 근거 부족.|
|DMB|Tdmb/GDDTDMB.exe VID1: 12e5c, CAM1: 14cc8, 47398 → DirectDrawCreate. LibVideo.dll 1af0 → 61ec → lmmCodecNotifyDMBState|[기존 요청 대조](../../testing/GD13MY_RC3_DSP.md)에 더해 모드 간 통지 경계를 확인했다. 통지는 슬롯 배타 소유 보장이 아니다.|
|AUX·후방|LibAUX.dll 1264 등 lSetAuxSignalStatus 후보. LibVideo.dll CAM1: 7b18, UYVY b0ec, 3208 → DirectDrawCreate. GDdmedia 121a8에서 R3에 IAT 8f7a4를 읽어 R0=0으로 lVideoShowRearView 호출. 16314와 16328은 lVideoSetTDMBOnRearView 후보|상태 전달·표시권 경합 가능. 인자 0의 실제 화면과 DMA 완료는 미확인. AA가 이 핸들을 재사용하거나 카메라를 해제하면 안 된다.|
|지도|NAVI/GDdNavi.exe가 libGLES_CM 53개 수입. 133084 BL 28c264 → eglSwapBuffers, 1491a4 BL 28c4d4 → glDrawArrays. DiskA2/Map/IMAGE/EGL_DATA의 주야간 buildings PVR 및 DDS 5개. ceconfig.h 13b7 OMAPSGXGPE, 1408 GLES1, 147d GLES2. default.hv 11324 PowerVR|순정 지도는 EGL/GLES 호출을 포함한다. SGX 실물 모델·실가동과 영상 코덱 가속은 별도다. AA의 CPU→텍스처 업로드와 지도 문맥 경쟁을 고려해야 한다.|
|부팅·진단|BSP logo 768,072 B. uComH_New.exe 32138 DECK 경로, 32288 장치 활성화 진단. GDdmedia 30ddc lTDMBSendEngineering, 610bc lVideoSetEngMode 후보. NK USB_TEST.exe, omap_shell.dll ParseCommand, da48 DSS 진단 도움말|부팅 영상 디코더·독립 AA 시험 API는 미확인. 진단 명령을 실행하지 않았다.|
|클럭·표시|omap_shell.dll e3c8…e698 도움말의 MPU/IVA2 MHz 쌍 600/430, 550/396, 500/360, 250/180, 125/90 두 단계. ddi.dll 1168 YUY2, 11a4 UYVY, 11cc YV12, 11e0 NV12, 11f4 I420, 32e2 DDGPE|선택지와 포맷 명칭이다. 활성 클럭과 오버레이 지원 매트릭스는 실측 필요.|

## 재현

저장소에서 프로젝트 Python으로 아래 순서를 사용한다. PRIVATE는 Git 밖의 전용 로컬 작업 폴더다. 두 번째 명령에서 이전 실행의 원문 색인을 교체한다.

```text
python tools/accel_inventory_map.py D:/i30_2013/COMMON PRIVATE
python tools/accel_inventory.py D:/i30_2013 PRIVATE
python tools/accel_inventory_export.py PRIVATE docs/research/gd13my-hardware-acceleration
```

PRIVATE/map.json은 지도 파일별 해시와 시그니처, strings.jsonl은 경로·RVA 또는 파일 오프셋·인코딩·원문, symbols.json은 ROM 구성과 경로별 원본 수입 심벌·IAT RVA·내보내기·BL·간접 분기 후보·문자열 위치·내장 구조를 담는다. 출력된 TSV의 빈 칸과 하이픈은 미관측 또는 비대상이다.
