# i30 GD AV111A5DG 본체 식별 및 A001 사전 진단

**본체 기록과 A001 설치 HOLD.** 사진은 자동차의 기존 AVN을 식별하고 필요한 정비 자료를 좁히는 데 사용했다.

## 라벨과 순정 버전

- 원본 라벨을 회전·확대해 품번 `96560-A5010GU`와 별도 표시 `G51`을 읽었다. 모션 블러로 S와 5가 비슷해 보이는 모델명은 같은 품번의 선명한 라벨과 KC 등록 목록에 표시된 `AV111A5DG`로 대조했다. 확보한 자료에서 G51의 의미나 PCB 리비전 대응은 확인되지 않았다. [동일 품번 라벨 사진](https://s3.ap-northeast-2.amazonaws.com/gparts/productImage/2101/28/21012843169/6.jpg) · [해당 부품 목록](https://www.gparts.co.kr/goods/viewGoodsInfo.do?goodsCd=20210112630200040055) · [KC 등록 재게시 목록](https://fccid.io/company/Hyundai-Mobis-Co-L-T-D?page=7)
- S/W `GD13MY.KOR.SOP.00.061`, FIRMWARE `GD13_I.KOR.SOP.150226.013`, NAVI APP `GD13MY.KOR.SOP.250107.13`, MAP `KOR.18.42.62`를 원본 시스템 정보 사진에서 확인했다. 현대 공식 목록도 i30 2013 표준형 2세대에 같은 S/W와 지도를 명시한다. `GD.KOR.SOP.00.071` 및 `GD14MY.KOR.SOP.00.053`은 공식 목록의 별도 대상이다. [현대 공식 버전 목록](https://update.hyundai.com/KR/KO/updateNoticeView/software-version)
- KC 재게시 목록의 식별자는 `KCC-CMM-HMO-AV111A5DG`이고 등록일은 2012-09-19로 기재됐다. 국립전파연구원 검색 페이지에서 해당 상세 원문은 확보하지 못했다. 제조사 WPC에서는 차량과 맞는 품번을 확인할 때 차대번호가 필요하다. 차대번호나 시리얼을 저장소에 남기지 않는다. [국립전파연구원](https://www.rra.go.kr/ko/license/A_c_search.do) · [현대모비스 WPC](https://www.mobis-as.com/wpc_login_new.do)

## 칩과 오디오의 확인 범위

| 항목 | 순정 이미지와 벤치 근거 | 실물 확인 항목 |
| --- | --- | --- |
| SoC·OS | .061 커널은 TI OMAP3530·Cortex-A8을 표기하고 CE 6.0 ARM/Thumb ABI를 사용한다. TI의 720 MHz ARM·520 MHz C64x+는 고속 등급 데이터시트 상한이다. | 실장 SKU, 실리콘 리비전, 실제 클럭 |
| RAM | ROMHDR 초기 RAM 범위 19 MiB, OEM 주소표 256 MiB 매핑. 둘은 각각 주소 영역 정보다. | CE가 보고하는 총량·가용량과 실제 칩 용량 |
| MMC | 부트로더 iNAND 표기와 `moviDisk.dll`을 확인했다. PC 비교용 이미지는 4,094,689,280바이트다. 기준 DiskA 256 MiB, DiskA2 3,584 MiB, DiskA3 64 MiB. | 컨트롤러가 보고하는 실제 기하·공간과 실장 칩 모델 |
| 영상 DSP | `VID1`, `DSP1`, `videodev.dll`, `dsp_bridge.dll`과 C64x+ 적재 자료를 확인했다. | 물리 DMA 완료·버퍼 반환, 캐시, 후방/DMB와의 소유권 |
| 오디오·앰프 | 순정 Wave API → `saf7730wav.dll`이 등록된다. 가상 .061의 순정 안내를 McBSP2 DMA에서 호스트 WAV까지 포착했다. 별도 오디오 DSP의 물리 칩과 최종 출력 배선은 확인되지 않았다. | 차량 옵션별 헤드유닛 내장 출력·외부 앰프 연결, 실제 가청 출력과 선점·복귀 |

[커널·드라이버 근거](../hardware/HARDWARE.md) · [주소 매핑](../research/gd13my-hardware-acceleration/dsp-mapping.md) · [TI 데이터시트](https://www.ti.com/lit/ds/symlink/omap3530.pdf) · [가상 순정 안내 PCM](GD13MY_EMULATOR_HARDWARE_FIDELITY.md#순정-내비-안내-음성)

동일 i30 GD로 판매되는 `96560-A5200GU`와 수출형 다른 부품의 커넥터 자료는 대조용이다. 판매 자료의 A5010GU 내장 출력 표기는 현재 차량 앰프 구성의 근거로 사용하지 않았다. AV111A5DG용 회로는 대상 차량 옵션으로 현대 GSW의 AVN 및 오디오 회로를 조회해 확인한다. 동일 부품의 서비스 동작을 확인할 수 있는 공개 정비 원문은 확보하지 못했다. [현대 GSW 정비 자료 범위](https://gsw.hyundai.com/common/policyPop.action?kind=user) · [유사 품번 목록](https://k-spare.com/hyundai-i30-gd-used-head-unit-assy-avn-96560-a5010gu.html)

## 본체에 쓰기 전 확인 순서

1. 정상 부팅 상태에서 순정의 `내비메뉴 → 시스템정보 → S/W정보`를 읽고 사진과 대조한다. 소프트웨어 정보 조회 화면은 순정 UI가 열릴 때 사용할 수 있다. [제조사 버전 확인 절차](https://update.hyundai.com/KR/KO/cs/faq/2351)
2. GSW/WPC 또는 해당 품번을 다루는 공식 정비 경로에서 PCB 리비전, 오디오 회로 변형, APP과 독립적으로 열리는 읽기 전용 진단 환경의 적용 조건을 확인한다. 공개 자료의 다른 모델 핀맵이나 가상 WinCE의 입력 신호를 해당 본체에 적용하지 않는다.
3. 동일 본체의 승인된 서비스 경로가 확인되면 안정된 정차 또는 벤치 환경에서 **업데이트 매체 없이** 진입과 순정 부팅 복귀를 확인한다. 읽기 전용 실행이 허용되는 환경에 한해 `i30-field-preflight-layout-v2.exe`를 외부 진단 매체에서 수동 실행한다. 이 도구는 WinCE의 CPU 정보, `Ident\HardwareVersion`, RAM, DiskA/A2/A3의 기하와 가용량, RTC, 표식 및 필수 APP 헤더를 읽고 결과를 화면과 디버그 출력에 표시한다. WinCE가 저장소 기동 과정에서 하는 별도 쓰기는 실기 측정 범위다.
4. APP 파일이 없던 가상 WinCE의 Explorer에서 수동으로 실행한 `CHECK.EXE`와 순정 자료는 `APP-LESS-CHECK-HOLD`에 별도 보관했다. 실제 서비스 진입, 저장소 전체 읽기 권한 및 복구 쓰기 절차는 확인되지 않았다. 순정 비상 경로의 포맷과 반복 시 DiskA 축소 이력 때문에 이를 A001의 안전 복구 경로로 승인하지 않는다. [A001 복구 근거와 사전 조건](GD13MY_FIRST_VEHICLE_TRIAL.md#app-없는-복구-진입과-전원-중단)

새 진단 EXE의 SHA-256은 `4adc6254847142c2f11266357c62eb40462bfd3c2fa8009d8f4924f7feaea65f`다. 이전 코드는 DiskA2의 여유 공간 정책이 0이면 형상 불일치나 조회 실패를 전체 로컬 판정에서 놓쳤다. 새 빌드는 해당 지도 볼륨까지 판정하고 DiskA 32 MiB와 DiskA3 8 MiB 여유 기준을 유지한다. 동일 소스의 PC 대역에서 불일치·조회 실패를 거부했고 CE 6.0 ARM 빌드 및 ROM import 대조를 마쳤다. 실물에서 실행하지 않았다.

## A001 기능 상태

| 기능 | 현재 상태 |
| --- | --- |
| OEM 설치 | 사진의 .061과 후보의 OEM 모델이 일치한다. 후보 아카이브와 순정 설치기 CRC·MD5 경계는 PC에서 대조했다. 이 정확한 APP의 용량 자격, 대상의 독립 복구·저장장치 내구, 승인 TLS 등록은 HOLD다. |
| DSP | A001 기본 영상은 h264bsd 소프트웨어다. A001 장치 빌드의 VID1 제출은 물리 안전 계약이 확인될 때까지 차단한다. 별도 DSP 진단기는 장치 등록 등 읽기 전용 점검에 사용한다. 정수 FFmpeg는 A001 장치 빌드 범위 밖이다. |
| AA 자동 실행 | 수동 AA와 선택형 USB/부팅 자동 시작 경로가 포함돼 있다. A001에 자동 시작 설정 파일을 넣지 않았다. 실제 대상의 인증, 실패 뒤 순정 화면 복귀 및 케이블을 뽑았다 꽂은 뒤 재실행은 벤치에서 확인한다. |
| 순정 Bluetooth | 기본은 순정 Bluetooth 우선이다. A2DP 음악, HFP 양방향 통화·마이크, 안내와 차량 경고음 우선권, 순정 앰프 출력은 실제 차량에서 확인한다. |
| AA USB 음향 | 채널 4 미디어 PCM과 WaveOut, 선택형 WaveIn 경로가 빌드됐다. CE에는 별도 내비·알림 싱크가 구현되지 않았고 실제 차량 스피커 가청 출력은 미확인이다. A002의 변환기와 믹서 실험은 이 A001 빌드 밖에 있다. |

[A001 아카이브·진단·시험 절차](GD13MY_FIRST_VEHICLE_TRIAL.md) · [순정 BT 우선과 USB 오디오](GD13MY_STOCK_BT_AUDIO.md)
