# 82 후방 첫 합성 및 통신 경계

순정 .061 GDdmedia의 호출 경계를 개선형 27에서 관측했다. tools/oasis82_owner.py로 새 태그와 child 접두 태그를 각각 실행하고 tests/check82_owner.py에 두 폴더를 순서대로 제공한다. 원본 해시, COREDLL 247, 진입·복귀 순서와 81의 합성 판정을 함께 검사한다.

|첫 카메라 DMA 기준 게스트 틱|owner82a|child82a|
|---|---:|---:|
|0x5350c|4928|4981|
|0x5351c → 0x26a4c|4936|4989|
|0x53520|7720|7913|
|0x5314c|7720|7913|
|이후 복사 구간 길이|1035|936|

81의 +8324는 한 회의 관찰이다. 두 회 모두 첫 8쌍 판정 및 전경 23,223픽셀 보존 통과. 최초 검정은 남았다. child82a에서 0x26c24 → 0x81654 → SetWindowPos → 0x26c28이 +5138에서 +7762까지 2624틱(내부 2924틱의 89.7%)이다. HWND 다음 인자는 -1, 800, 0이고 반환은 1이다. 카메라 관측 프레임은 2에서 3으로 진행했다. 경과량에는 다른 스레드 실행도 포함된다. 앞쪽 4981틱과 창 배치 중 동기 메시지·그리기·스케줄링 시간을 따로 추적해야 한다. 창 강제 이동이나 대기 삭제는 적용하지 않았다.

[TI WinCE 6.15 릴리스 노트 §3.1](https://software-dl.ti.com/dsps/dsps_public_sw/sdo_sb/targetcontent/bsp/latest/exports/bsp_omapwince_06_15_00_releasenotes.pdf)의 SDOCM00069240은 WaitforVsync 활성 시 성능 저하에 관한 알려진 문제다. .061 ddi.dll에서 해당 옵션 문자열을 확인하지 못했고 81에서 추적한 DDI c08e8620 → c08e9e08 CPU 경로만으로 창 배치 중 수직 동기를 특정할 수 없다. tests/test_oasis82_latch.py에서 GFX 주소 변경 후 이전 활성 주소 유지, GO 기록 직후 새 주소 활성·GO 해제·IRQSTATUS 0을 확인했다. PC 모델의 즉시 반영과 실제 패널 주사 완료를 구별한다.

## USB

[TI Linux PSP](https://software-dl.ti.com/dsps/dsps_public_sw/sdo_tii/psp/LinuxPSP/OMAP_03_00/03_00_00_02/index_FDS.html)는 별도 OS 자료다. tests/test_gd13my_usb_storage.py의 PC MUSB 시험에서 512B 수신 후 1·3·4·511B 꼬리는 Mode 1 잔량 512, EP IRQ만 발생했다. 채널 중지 후 길이를 지정한 Mode 0에서 꼬리까지 바이트 일치, DMA IRQ 한 번과 잔량 0 확인. .061 HCD가 항상 같은 순서로 전환한다는 증거는 없다.

[NXP 프로그래밍 가이드 Fig. 2](https://media.digikey.com/pdf/Data%20Sheets/NXP%20PDFs/ISP1582%2C83.pdf)와 별도 UFN 드라이버 ISP1582Function.dll을 비교했다. tests/check82_isp.py는 ROM의 RVA 269c부터 ARM을 실행하며 1eb0·226c 레지스터 접근은 미연결 PC 모형으로 대체하고 대기·로그를 생략한다. 선택적 MODE 리셋 후 MODE=6, ID 읽기, scratch=1234h, 인터럽트 구성 56h, 허용 마스크 3ffdf1h, scratch와 마스크 재독 순이다. 리셋 유무 × scratch 정상·오류 4건에서 마지막 반환값은 모두 마스크였다. 보조 함수 반환만으로 초기화 성공을 판정하지 않는다. DMA 구성 전체, 배선, VBUS 및 열거는 미검증이며 AA 호스트 MUSB와 구분한다.
