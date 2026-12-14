# Gemini 최종 보고서 대조

원문 SHA-256 c0cb83dd55d5245c700566f65f46ac91ffc2622758721073b4cefb88e2e63822. 사용자가 추가 제공한 외부 보고서를 검토했다. 링크와 제안은 증거 후보로 다루고 본체에서 실행하지 않았다. [확보 파일·버전·출처](ti-inventory.tsv) 및 [자료별 판정](ti.md)을 함께 참조한다.

## §1–2, §10의 식별 절차 정정

|계열|0x4830A204 IDCODE|0x4800244C 하위 16비트|속도 등급|
|---|---|---|---|
|OMAP35x|[27:12] ES1.0 B6D6, 표의 ES2.0 이후 B7AE|3530 0C00, 3525 4C00, 3515 1C00, 3503 5C00|0x4830A20C 하위 4비트가 0이면 MPU/IVA 600/430, 8이면 720/520 MHz|
|AM/DM37x|ES1.0/1.1/1.2 전체값 0B89102F, 1B89102F, 2B89102F|DM3730 0C00, DM3725 4C00, AM3715 1C00, AM3703 5C00. 고속 등급은 각각 0E00, 4E00, 1E00, 5E00|양산품에 한해 **0x4800244C bit 9**가 0이면 800/600, 1이면 1000/800 MHz|

근거는 [SPRUF98Y pp.189–192 표 1-6~11 및 §1.5.2.1](https://www.ti.com/lit/ug/spruf98y/spruf98y.pdf#page=189), [SPRUGN4S pp.198–199 표 1-6~8](https://www.ti.com/lit/ug/sprugn4s/sprugn4s.pdf#page=198)이다. 주파수는 지원 등급이며 IVA가 없는 모델에 가속기가 생기지 않는다. [Linux v6.10 ti-cpufreq.c 37–40,162–210행](https://github.com/torvalds/linux/blob/v6.10/drivers/cpufreq/ti-cpufreq.c#L162)은 35x에서 SKU bit 3을, 36xx 분기에서 **서로 다른 주소**의 bit 9를 쓴다. OMAP3_CONTROL_DEVICE_STATUS와 구버전 CONTROL_OMAP_STATUS 명칭은 같은 주소의 소스별 표기다.

보고서 §2.2의 0x4830A20C bit 9 공용 판독은 잘못됐다. 0C00 하나로 3530을 확정할 수도 없다. 먼저 계열을 확인한다. [Linux id.c 224,423행](https://github.com/torvalds/linux/blob/v6.10/arch/arm/mach-omap2/id.c#L423)의 공유 명칭까지 고려해 실제 품번은 라벨과 대조한다. 예약값, 알 수 없는 ID, 0BAD0BAD 같은 비정상 응답은 판정 보류다. 그 값만으로 접근 실패 원인을 특정할 수 없다. 승인된 서비스 로그에 없는 경우 본체 판독은 미검증으로 남긴다.

## §2.3, §3.2, §8의 영상 출력 경계

[SPRUF98Y pp.2482–2484 표 15-215](https://www.ti.com/lit/ug/spruf98y/spruf98y.pdf#page=2484)의 VID1과 VID2 모두 VIDFORMAT [4:1]에서 0xA는 YUV2, 0xB는 UYVY co-sited 4:2:2이다. I420과 NV12는 열거되지 않는다. 소프트웨어 변환을 포함한 드라이버의 포맷 수용 여부는 별개다. 영상 장치 이름과 DSS 채널 번호는 동일시하지 않는다. 실기 DirectDraw UYVY 표시 성공으로 서술된 부분은 물리 LCD 증거가 없어 채택하지 않았다.

TRM 내부에도 차이가 있다. p.2306 표 15-47의 제한 범위 BT.601 GCb는 −100, BCb는 517이다. p.2411–2412 예시 GCb는 −11(0x07F5)인데 p.2426 예시의 0x079C는 11비트 부호 해석 시 −100이다. [Linux v3.0 dispc.c 716–717행](https://github.com/torvalds/linux/blob/v3.0/drivers/video/omap2/dss/dispc.c#L716)은 −100과 517을 쓴다. 현재 CE 소프트웨어 BGRA의 BCb 516과 비교할 때 색차 극값에서 1단계 반올림 차이가 가능하다. 표준 색상 패턴의 범위 및 크로마 위치를 먼저 맞추고, 디코드 원본 비교와 표시 후 색 비교를 분리한다. 레지스터를 직접 변경하지 않는다.

## §3–9, §11의 개발 자료와 가설

- 데이터시트 번호는 보고서의 SWCS032 대신 링크 원본 SPRS507H다. SGX와 IVA는 별도 기능이다. [SPRS542A pp.1–3](https://software-dl.ti.com/dsps/dsps_public_sw/codecs/OMAP35xx/OMAP35xx_latest/H264_Decoder_OMAP3530_Datasheet_2_01_007.pdf)에서 iVLCD와 iLF 및 XDM IVIDDEC2, Baseline과 WVGA 예시까지 확인했다. 해당 제품 예고 자료를 근거로 GD가 720p, Main/High 또는 800×480 30 fps를 소화한다고 추정하지 않는다.
- 6.13 BSP 릴리스 노트는 Bsquare를 명시한다. WinCE 제품군에 DSP/BIOS Link와 Codec Engine 구성이 존재하나 GD의 DSP1 계약을 확정하지 않는다. 함수 이름·UUID·파일 확장자 일치는 후보이며 메시지 배치, 호출 주체와 반환 수명까지 대조해야 한다. 별도 패키지의 라이선스도 상속되지 않는다.
- 보고서의 30 fps 유력, FFmpeg 메모리 예산, 실기에서 UYVY 표시 완료 등은 미입증이다. 소프트웨어 대역과 EVM 결과를 차량 성능 수치에 산입하지 않는다. 펌웨어 로드, 외부 코덱 실행, 강제 MMIO 및 후방 화면 점유 실험은 시행하지 않았다.
