# GD13MY.KOR.SOP.00.061 영상 가속 선택

## 2026-12-14 · Astra 9 · fe25087 + Terra 9a2fe59 검토 · 실기 HOLD

[최신 점검표](checklist.md) · [Terra 재현](lcd9.md) · [재설치](fat9.md) · [스냅샷](binding9.md) · [CE](runtime9.md)

RC5 123개 일치, RBMedia만 연속인 대조군 첫 판독 가능 LCD 2.618초, 설치 원형 184.641초. 순정 복원 후 재설치 13단절로 불합격. RC6 금지. NEON 강제 사용 금지. 4프레임을 검증한 정수 연산 DLL은 실험 전용이다.

## 2026-12-14 · 7831397 / Astra 8 · 실기 HOLD

[진행표](checklist.md) · [AA 통합 비교](runtime8.md) · [DMB와 후진 지연](av8.md) · [DSP](dsp8.md) · [Bluetooth](bt8.md) · [복구](recovery8.md)

기존 RC5 OEM 사본은 파일 검사를 통과해도 후진 신호 처리가 늦다. 배치 대조용 사본과 decoder.bench를 배포하지 않는다.

## 2026-12-14 · 168a8bf 이후 · 실기 HOLD

[원문 행별 진행표](checklist.md) · [ARM 디코더 비교](arm7.md) · [순정 미디어와 교착](dispatch7.md) · [DSP](dsp7.md) · [Bluetooth](bt7.md) · [독립 복구](recovery7.md)

7778286의 후방 표시권 재검사와 종료 리스너 대기, f16b14b의 순정 대조, 58f9120 이후 ARM 실험을 구분한다. FFmpeg 실험은 Cortex-A8 ELF와 UYVY 메모리까지 진행했다. RC5는 그대로 보존한다. 카메라와 독립 복구 P0가 열려 있으며 RC6 제작과 물리 설치는 보류한다.

[복구 마지막 재확인과 VID1 주소 겹침 시험](follow-up.md) · 2026-12-14 · 격리 시험, RC5 불변

2026-12-14 · 기준 8150392, renew-28-rc5 · 실기 설치 HOLD

## 원본에서 확인한 것

- [공식 문서·개발 패키지](ti.md)와 [해시·배포처·권리](ti-inventory.tsv), [Gemini 원문 정정](gemini.md)을 함께 읽는다. 35x와 37x의 퓨즈값이 겹친다. 커널 배너 EVM 3530과 SGX 드라이버만으로 실장 부품을 확정하지 않는다.
- [순정 기능별 인벤토리](inventory.md), [모듈 및 파일](inventory.tsv), [수입 API·호출 후보](inventory-api.tsv). 공개 표에는 함수 원문, 개인 자료, 바이너리를 넣지 않았다. 간접 호출과 미등록 압축 포맷까지 완전하다는 보장은 없다.
- [실제 XIP 및 DSP 메모리, 카메라](dsp-mapping.md). CE RAM 공백과 14+6+4+8 MiB 매핑이 일치한다. 물리 장치 가용량이나 연속 할당 성공을 보증하지 않는다.
- [ARM 시험 및 성능](trials.md) · [기계 판독 결과](results.json) · [Bluetooth와 실폰](bluetooth.md)

### 범용 코덱 판정

GDDMedia → LibUSB 및 LibCDP에서 공통 LibMMCodec의 Open/Play로 들어간다. 이름 기반 코덱 분류와 실제 허용을 구별하기 위해 [ARM 검사](../../../tools/verify_gd13my_mm_admission.py)를 D:/i30_2013/GD13MY에 실행했다. 원본 DLL SHA-256 b152e2238304acd3aa2dae947a17872ec3cff7165995faa87f802d09543bbfc2, 선호 베이스 0x100000. 가상 구조체를 넣고 실제 분기 명령을 다음 로그 진입 직전 또는 크기 검사 통과점까지만 실행했다. 32건 통과.

- VA 0x106ea8의 [r6+0xc]와 0x106ec4의 [r6+0x30]이 각각 영상·음성 분류값으로 추정된다. 앞 값이 6, 9, 17이고 뒤가 1이면 0x106f34–48 → 0x108704, 문자열 VA 0x160840 H264(H263) 거부다. 320×240도 동일하다. 뒤가 0x40이면 이보다 앞에서 WMA 거부가 나온다.
- 앞 값 10~14일 때 0x106f84–98은 [r6+0x10]과 [r6+0x14]를 부호 없는 720, 480과 비교한다. 720×480이면 0x1070d4로 계속하지만 721×480, 720×481, 800×480은 크기 오류 문자열 VA 0x161a80으로 간다. 해당 경로가 DMB의 최대 크기를 정하지 않는다. 영상 분류값을 VID1의 코덱 번호와 동일시하지 않는다.
- 공개 API가 이미 연결된 AA 압축 프레임과 반환 표면을 직접 지원한다는 근거가 없어 범용 미디어 플레이어 이식은 제외한다. 이 분기만으로 다른 플레이어 경로의 H.264 지원을 전면 부정할 수도 없다.

### 드라이버와 영상 경계

[ABI·IOCTL](../../Antigravity-search/hardware-acceleration/03_DRIVER_CALL_CONTRACT.md), [내장 이미지와 DSP 명령](../../hardware/hardware-acceleration/GD13MY_DSP_PAYLOAD.md), [TI 코덱 대조](../../hardware/hardware-acceleration/TI_GD13MY_CODEC_COMPARISON.md), [프레임 계약](../../hardware/hardware-acceleration/GD13MY_H264_FRAME_CONTRACT.md)을 이번 XIP 검사와 결합했다. GDDTDMB → VID1: → videodev → DSP1: → dsp_bridge의 계약을 사용한다. Windows용 TI DVSDK의 DSPLINK·Codec Engine 설치나 표준 DSP/BIOS Bridge UUID 노드 API와의 바이너리 호환성은 입증되지 않았다. 독자 래퍼의 제조사도 미확인이다.

VID1의 0x220800/804는 할당·해제, 808/80c/810은 초기화·디코딩·정리다. 뒤 세 값의 상위 자리는 0x220이다. DMB의 320×240 사용, videodev의 384000 픽셀 메모리 분기, DSP 실제 거부를 분리한다. 800×480은 1,500 매크로블록이며 30 fps면 초당 45,000개다. 새 x264 시험의 SPS level_idc는 31이다. TI 제품 예시만으로 같은 레벨이나 VBV, 참조 프레임 수, 지연된 출력 및 DMA 반환을 승인할 수 없다. 1280×720과 실시간 Main/High는 실행 대상에서 제외했다. [기존 실제 UYVY 사본 검사와 대역 구분](../standard-gen4-gd/implementation.md)을 유지한다.

### 선택 기준

비용은 단일 프레임의 최소 저장량이다. 코드·디코더 내부 참조·stride·표면 복제·USB·TLS 힙을 별도로 더해야 한다. 800×480에서 I420 576,000 B, UYVY 768,000 B, BGRA 1,536,000 B다. 아래의 CPU 전망은 실제 하드웨어 점유율 측정치가 아니다.

|방식|비용과 기대 효과|통합 난도와 판단|
|---|---|---|
|범용 LibMMCodec|플레이어 내부 버퍼·CPU 미상. 파일 재생 상태까지 관리해야 함|높음. 위 거부와 표시권 문제로 제외|
|DMB 래퍼 재사용|입력과 UYVY 외 참조·DSP 전용 풀 필요. CPU 절감 가능|높음. DMB 중복 슬롯과 화면 전환 위험으로 격리|
|TI WinCE 코덱|XDM·Link·Bridge 호환 작업과 전용 메모리 필요. EVM 수치 전용|매우 높음. 권리·ABI 검증 전 외부 이미지 실행 금지|
|현행 경량 VID1 호출|슬롯·이력·출력 필요. 직접 표시하면 복사 감소 가능. 기준 사본은 768,000 B 추가|높음. 세션별 출력 식별과 캐시 완료 보증 전 실험 한정|
|FFmpeg ARMv7 NEON|I420과 참조 버퍼, 스레드·라이브러리 비용 추가. 가속률 미상|높음. 호스트 참조 디코더만 사용. CE ABI·라이선스·실측 근거 부족|
|h264bsd + NEON 패킹 + UYVY|복호화는 ARM 소프트웨어. 추가 I420 IPC 복사 후 RGB 없이 출력 가능|중간. 실제 구현·ARM 검증. 표시권 문제로 오버레이 기본값 제외|

30 fps 기준 BGRA 대신 UYVY 표면 쓰기만 줄이면 초당 23.04 MB 차이다. 기존 WM_COPYDATA용 I420 추가 복사만 초당 17.28 MB이고 프로세스 간 전달과 캐시 비용도 있다. 전체 대역폭 절감량으로 보고하지 않는다. 입력 표면을 직접 공유하는 방식은 DMA 완료와 후방카메라 소유권이 검증되기 전까지 제외한다. 2세대의 안전 기준은 소프트웨어와 GDI, AA 자동 실행 OFF다.

## 다음 실기 검증 조건

승인된 서비스 환경에서 부품과 리비전, 실제 BSP, 기존 진단의 비개인 기능 비트만 대조한다. MMIO 쓰기와 임의 주소 매핑은 하지 않는다. 실제 후진 시각·카메라 준비·첫 표시·후진 해제·새 AA 프레임을 분리하고 순정 DMB 선국 도중 미디어로 이동하는 대조군을 둔다. DMB와 AA의 동시 DSP 할당이나 VID2 직접 점유는 하지 않는다. 실기 검증 전까지 후방 지연, APP 없는 독립 복구, DiskA 축소 및 본체 형상은 P0로 유지한다. 기존 5회 일반 복원 결과의 범위는 변경하지 않는다.
