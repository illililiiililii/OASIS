# TI 자료 검증과 GD13MY 판정 경계

2026-12-14 · [파일별 버전·출처·SHA-256·권리 범위](ti-inventory.tsv) · 원본은 D:/GD13MY-Dev-Interim/Workspace/ti6 에만 보관한다. 추가 첨부된 [Gemini 보고서 대조](gemini.md)에서 두 SoC 계열의 속도 등급 및 DSS 계수 차이를 정리했다. PDF 전문을 내려받아 페이지 단위로 추출하고 아래 관련 표와 본문을 확인했다. 3,492쪽 전체를 사람이 정독한 범위로 확대하지 않는다.

## 실제 식별과 안전한 확인

- [SPRUF98Y](https://www.ti.com/lit/ug/spruf98y/spruf98y.pdf#page=189) pp.189–191 표 1-6~10, p.932. CONTROL_IDCODE 0x4830A204의 31:28은 리비전, 27:12는 Hawkeye다. ES1.0 B6D6, ES2.0 이후 표의 B7AE는 3530/3525 공통이다. OMAP35x 계열 확인 후 제품 구분은 0x4800244C 하위 16비트의 표준 패턴 0C00/4C00/1C00/5C00 순서로 3530/3525/3515/3503이다. SGX [14:13] 0 정상, 1 제한, 2 없음. IVA [12] 및 NEON/VFP [4]는 1이면 비활성이다. CONTROL_STATUS 0x480022F0(p.898)는 별개다.
- [Linux v3.0 control.h](https://github.com/torvalds/linux/blob/v3.0/arch/arm/mach-omap2/control.h#L344) 344–372와 [id.c](https://github.com/torvalds/linux/blob/v3.0/arch/arm/mach-omap2/id.c#L195) 195–201, 251, 292–307에서 오프셋 044C, 비트와 3630 계열 B891 분기를 대조했다. B891만으로 DM3730 품번 확정 불가. SPRS507H pp.1–5에서 두 부품 모두 IVA2.2, 3530만 SGX. SPRS685D pp.1–5는 37xx 비교용이다. SPRUF98Y p.192의 0x4830A20C 하위 4비트는 0이면 600/430, 8이면 720/520 MHz 등급이다. AM/DM37x 양산품은 SPRUGN4S pp.198–199에 따라 0x4800244C bit 9로 등급을 구분한다. 실시간 클럭은 별도로 확인해야 한다. BSP 6.13 p.5의 720/520 MHz도 일부 3530 동작점이다.
- 읽기 전용 확인은 외부 라벨과 승인된 서비스 로그의 실물 IDCODE, OMAP Status, OPP 기록을 우선한다. 누락 시 미확인으로 유지한다. 에뮬레이터 응답, 드라이버 이름, 정적 상수만으로 칩을 결정하지 않는다. 새 물리주소 매핑이나 클럭 변경은 하지 않는다.
- SPRUFN0A pp.7–10, TRM pp.212,966의 IVA MMU2 0x5D000000은 레지스터다. 예약 RAM 용량이 아니다. pp.1216–1217,1249–1256의 VRFB는 회전 주소 변환이다. pp.2303–2307,2410–2412는 YUV2/UYVY 4:2:2와 색 변환, 스케일링 경로를 보여 준다. p.2484 VIDFORMAT에 I420/NV12 열거값은 없다. WinCE 드라이버 내 변환과 오버레이 가용성은 별도 확인해야 한다. DSS VID1은 동명의 CE 스트림 장치와 구분한다. 후방 선점 검증 전 직접 점유 금지.
- [SPRZ278F](https://www.ti.com/lit/er/sprz278f/sprz278f.pdf) pp.13,23,26,61,81,102의 DISPC 축소, IVA 캐시 블록 길이, EDMA 우선순위, 리비전 식별과 DMA·인터럽트 잔류 시 IDLE 복귀 문제를 실리콘 리비전별로 대조해야 한다. DMB 교착 원인으로 확정하지 않는다.

## 코덱의 가능 범위

[SPRS542A](https://software-dl.ti.com/dsps/dsps_public_sw/codecs/OMAP35xx/OMAP35xx_latest/H264_Decoder_OMAP3530_Datasheet_2_01_007.pdf) pp.1–3 제품 예고 자료. OMAP3530 EVM v2.01은 XDM 1.0 IVIDDEC2, Baseline L3.0 기능, 복수 참조, 32–864 폭, planar 420과 interleaved 422를 명시한다. 422 바이트 순서·참조 상한은 별도다. 표 3에서 30fps 환산 평균/최악 MCPS는 864×480 1.4Mbps 191/270, 854×480 10Mbps 365/562다. 후자는 350MHz 예산을 넘는다. 800×480 실측도 비트레이트 상한도 아니다. 표 4 DEC_003 총 7091 KiB 중 외부 데이터 6429 KiB. 표 5 내부 scratch 56 KiB. GD용 코덱과 동일성, Main/High·720p 지원은 미확인이다. SPRUET5는 DM6467용으로 제외한다.

[IVIDDEC2](https://software-dl.ti.com/dsps/dsps_public_sw/sdo_sb/targetcontent/ce/2_26_01_09/exports/codec_engine_2_26_01_09/docs/html/ividdec2_8h_source.html) 231,330,395행의 inputID, outputID[], freeBufID[]가 분리된다. 완료와 재사용은 다르다. Codec Engine 2.26 API를 GD 요청 구조에 덧씌우지 않는다. DSP/BIOS Link 1.65 Programmer’s Guide pp.21–25의 PROC_attach/load/start와 Linux Bridge drv_interface.c를 구분한다. [gst-dsp](https://github.com/felipec/gst-dsp/blob/f2e7b9470918c6b764ee849134660985b8345c3d/tidsp/td_h264dec.c#L345) ZIP CRC 및 커밋 일치. 345–347행 CB1E9F0F 계열 UUID와 h264vdec_sn.dll64P, gstdspvdec.c 124–141행 의존성을 비교용으로 쓴다. 외부 노드 적재 권한은 없다. OpenMAX IL 1.1.2 pp.27–29의 포트별 버퍼 반환, MS CE5 UpdateOverlay와 DirectShow 문서는 구조 참고용이다. 실제 DDGPE 지원 증거로 쓰지 않는다.

## 배포처와 취득 제한

[DVSDK 05a](https://software-dl.ti.com/dsps/dsps_public_sw/sdo_sb/targetcontent/dvsdk/WinCE/1_00_00_05a/index_FDS.html)의 1.00.00.05 릴리스 노트 pp.1–5는 BSP R6.12.03, Codec Engine 2.24.01, DSPLINK 1.64, XDAIS 6.24.01.06, DirectShow 필터와 ES2.1 SD D1 2Mbps 동기 조건이다. [BSP 6.13](https://software-dl.ti.com/dsps/dsps_public_sw/sdo_sb/targetcontent/bsp/06_13_00b/index_FDS.html) pp.5–6은 Bsquare와 DVSDK 05를 명시한다. Adeneo 동일판 근거 없음. 설치 파일 MD5 8e60dcccdf0cd2d61927c86fb08c495b는 TI 목록과 일치한다. 일반 압축 도구의 내부 ZIP 판독 경고가 있었고 활성화 및 .lic 필요로 실행·설치하지 않았다. [SDK 01_00_00](https://software-dl.ti.com/sdoemb/sdoemb_public_sw/wince_sdk/01_00_00/index_FDS.html)은 후속 ARM-A8 BSP와 DVSDK 1.10 조합이다. DVSDK와 SDK 설치본은 수출 확인 양식이 있어 미취득이다. 별도 공개 미러에서 권한과 동일성이 입증된 대체 패키지는 찾지 못했다.

TI 목록과 bsp.pdf, dv.pdf, bsp100.pdf, bsp100license.pdf, dv110license.pdf, sgx.pdf의 MD5가 일치했다. filter.html과 dv110.html은 불일치하여 제외했다. MD5 대조는 발행 목록 비교에 한정한다. 코드·실행 파일·라이선스 원문은 저장소에 포함하지 않았다.
